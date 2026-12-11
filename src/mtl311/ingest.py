from __future__ import annotations
import argparse
import hashlib
import json
import logging
import select
import shutil
import time
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import duckdb
import requests
from mtl311 import config

log = logging.getLogger("mtl311.ingest")

CSV_NAME = "requetes311.csv"
PARQUET_NAME = "data.parquet"
MANIFEST_NAME = "_manifest.json"

# Si la ville change son schéma, on veut échouter tôt et clairement.
REQUIRED_COLUMNS = {
    "ID_UNIQUE",
    "NATURE",
    "ACTI_NOM",
    "ARRONDISSEMENT",
    "DDS_DATE_CREATION",
    "DERNIER_STATUT",
    "DATE_DERNIER_STATUT",
}

@dataclass
class IngestResult:
    snapshot_date: str
    source: str
    sha256: str
    bytes: int
    row_count: int
    columns: list[str]
    ingested_at: str
    skipped: bool = False



""" ---------------- Extraction ------------------------------------------------ """
def download(url: str, dest: Path, retries: int = 3, timeout: int = 60) -> Path:
    """ Télécharge les fichiers avec des reprises en cas d'échec """
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    for attempt in range(1, retries + 1):
        try:
            with requests.get(url, stream=True,  timeout=timeout) as resp:
                resp.raise_for_status()
                with tmp.open("wb") as f:
                    for chunk in resp.iter_content(chunk_size=1 << 20):
                        f.write(chunk)
            tmp.replace(dest)
            return dest
        except requests.RequestException as exc:
            log.warning("Telechargement échoué (essaie %s/%s) : %s", attemps, retries, exc)
            if attempt == retries:
                raise
        time.sleep(2**attempt)
    raise RuntimeError("inaccessible")


def sha256_of(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:  f.read( 1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


""" --------- Chargement du bronze """

def csv_to_bronze(csv_path: Path, out_dir: Path, snapshot_date: str, source: str):
    """ Converti le CSV en Parquet avec DuckDB, toutes les colonnes en VARCHAR. """
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_parquet = out_dir / (PARQUET_NAME + ".tmp")
    ingested_at = datetime.now(UTC).isoformat(timespec="seconds")

    con = duckdb.connect()
    try:
        rel = con.read_csv(str(csv_path), all_varchar=True, header=True)
        columns = rel.columns
        missing = REQUIRED_COLUMNS - set(columns)
        if missing:
            raise ValueError(f"Colonnes manquantes dans la source : {sorted(missing)}")

        con.register("src", rel)
        con.execute(
            f"""
            COPY (
                SELECT *, CAST(? AS DATE) AS _snapshot_date, CAST(? AS TIMESTAMPTZ) AS _ingested_at, ? AS _source FROM src) TO '{tmp_parquet}' (FORMAT PARQUET, COMPRESSION ZSTD) """,
                [snapshot_date, ingested_at, source],
        )
        row_count = con.execute(f"SELECT count(*) FROM read_parquet('{tmp_parquet}')").fetchone()[0]
    finally:
        con.close()

    if row_count == 0:
        tmp_parquet.unlink(missing_ok=True)
        raise ValueError("La source est vide : on refuse d'écraser la partition bronze")

    tmp_parquet.replace(out_dir / PARQUET_NAME)
    return row_count, columns



""" -------- Orchestration de l'étape ------------------------------- """
def partition(base: Path, snapshot_date: str) -> Path:
    return base / f"snapshot_date={snapshot_date}"


def latest_manifest(bronze_dir: Path, exclude: str) -> dict | None:
    """Manifeste du snapshot le plus récent, en excluant la date en cours de chargement."""
    manifests = sorted(
        p
        for p in bronze_dir.glob(f"snapshot_date=*/{MANIFEST_NAME}")
        if p.parent.name != f"snapshot_date={exclude}"
    )
    if not manifests:
        return None
    # Les dates ISO (AAAA-MM-JJ) se trient correctement comme du texte
    return json.loads(manifests[-1].read_text())


def run(snapshot_date: date, source_url: str=config.SOURCE_URL, source_file: Path | None = None, landing_dir: Path = config.LANDING_DIR, bronze_dir: Path = config.BRONZE_DIR, force: bool = False,) -> IngestResult:
    snap = snapshot_date.isoformat()
    landing_csv = partition(landing_dir, snap) / CSV_NAME
    bronze_part = partition(bronze_dir, snap)
    manifest_path = bronze_part / MANIFEST_NAME

    # 1. Extraction
    if source_file is not None:
        landing_csv.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_file, landing_csv)
        source = str(source_file)
    else:
        log.info(f"Téléchargement de {source_url}")
        download(source_url, landing_csv)
        source = source_url

    digest = sha256_of(landing_csv)

    # 2a. Source identique au dernier snapshot → rien de nouveau, on n'écrit rien.
    previous_snapshot = latest_manifest(bronze_dir, exclude=snap)
    if previous_snapshot and previous_snapshot.get("sha256") == digest and not force:
        log.info(
            "Source identique au snapshot du %s : rien de nouveau, on saute.",
            previous_snapshot["snapshot_date"],
        )
        shutil.rmtree(landing_csv.parent)  # on ne garde pas une copie inutile du CSV
        return IngestResult(**{**previous_snapshot, "skipped": True})

    # 2. Meme fichier déjà chargé pour cette date -> rien à faire.
    if manifest_path.exists() and not force:
        previous = json.loads(manifest_path.read_text())
        if previous.get("sha256") == digest:
            log.info(f"Snapshot {snap} déjà ingéré (checksum identique), on saute...")
            return IngestResult(**{**previous, "skipped": True})


    # 3. Chargement bronze
    row_count, columns = csv_to_bronze(landing_csv, bronze_part, snap, source)

    result = IngestResult(
        snapshot_date=snap,
        source=source,
        sha256=digest,
        bytes=landing_csv.stat().st_size,
        row_count=row_count,
        columns=columns,
        ingested_at=datetime.now(UTC).isoformat(timespec="seconds"),
    )

    manifest_path.write_text(json.dumps(asdict(result), indent=2, ensure_ascii=False))
    log.info(f"Snapshot {snap} : {row_count} lignes écrites dans {bronze_part}")
    return result


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="Ingestion des requêtes 311 -> bronze")
    parser.add_argument("--date", type=date.fromisoformat, default=datetime.now(ZoneInfo("America/Toronto")).date(), help="Date du snapshot (AAA-MM-DD), heure de Toronto")
    parser.add_argument("--source-file", type=Path, default=None, help="Utiliser un csv local plutot que de télécharger")
    parser.add_argument("--force", action="store_true", help="Recharger même si le checksum est sidentique")
    args = parser. parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    result = run(args.date, source_file=args.source_file, force=args.force)
    print(json.dumps(asdict(result), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()

