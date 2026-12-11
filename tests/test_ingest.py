from datetime import date
from pathlib import Path
import duckdb
import pytest
from mtl311 import ingest

FIXTURE = Path(__file__).parent / "fixtures" / "requetes311_sample.csv"

@pytest.fixture
def dirs(tmp_path):
    return {"landing_dir": tmp_path / "landing", "bronze_dir": tmp_path / "bronze"}


def count_bronze(bronze_dir: Path) -> int:
    return duckdb.sql(f"SELECT count(*) FROM read_parquet('{bronze_dir}/*/*.parquet')").fetchall()[0][0]


def test_ingest_writes_bronze_partition(dirs):
    result = ingest.run(date(2026,11,23), source_file=FIXTURE, **dirs)
    assert result.row_count == 5
    part = dirs["bronze_dir"] / "snapshot_date=2026-11-23"
    assert (part / "data.parquet").exists()
    assert (part / "_manifest.json").exists()


def test_bronze_keeps_text_and_adds_metadata(dirs):
    ingest.run(date(2026,11,23), source_file=FIXTURE, **dirs)
    rel = duckdb.sql(f"SELECT * FROM read_parquet('{dirs['bronze_dir']}/*/*.parquet')")
    types = dict(zip(rel.columns, map(str, rel.types)))
    assert types["DDS_DATE_CREATION"] == "VARCHAR"
    assert {"_snapshot_date", "_ingested_at", "_source"} <= set(rel.columns)

def test_rerun_same_day_is_idempotent(dirs):
    ingest.run(date(2026,11,23), source_file=FIXTURE, **dirs)
    second = ingest.run(date(2026,11,23), source_file=FIXTURE, **dirs)
    assert second.skipped
    assert count_bronze(dirs["bronze_dir"]) == 5


def test_force_reloads_without_duplicates(dirs):
    ingest.run(date(2026,11,23), source_file=FIXTURE, **dirs)
    ingest.run(date(2026,11,23), source_file=FIXTURE, force=True, **dirs)
    assert count_bronze(dirs["bronze_dir"]) == 5

def test_schema_change_fails_loudly(dirs, tmp_path):
    bad = tmp_path / "bad.csv"
    bad.write_text("FOO,BAR\n1,1\n")
    with pytest.raises(ValueError, match="Colonnes manquantes"):
        ingest.run(date(2026,11,23), source_file=bad, **dirs)


def test_cli_main_runs_end_to_end(tmp_path, monkeypatch):
    # main() lit les dossiers de config via run() : on les redirige vers tmp_path
    monkeypatch.setenv("MTL311_DATA_DIR", str(tmp_path))
    real_run = ingest.run

    def run_in_tmp(snapshot_date, **kw):
        return real_run(
            snapshot_date,
            landing_dir=tmp_path / "landing",
            bronze_dir=tmp_path / "bronze",
            **kw,
        )

    monkeypatch.setattr(ingest, "run", run_in_tmp)

    # Sans --date : la date par défaut utilise le fuseau America/Toronto
    ingest.main(["--source-file", str(FIXTURE)])

    assert list((tmp_path / "bronze").glob("snapshot_date=*/data.parquet"))

def test_unchanged_source_on_new_day_is_skipped(dirs):
    ingest.run(date(2026, 12, 9), source_file=FIXTURE, **dirs)
    second = ingest.run(date(2026, 12, 10), source_file=FIXTURE, **dirs)

    assert second.skipped
    assert not (dirs["bronze_dir"] / "snapshot_date=2026-12-10").exists()
    assert not (dirs["landing_dir"] / "snapshot_date=2026-12-10").exists()
    assert count_bronze(dirs["bronze_dir"]) == 5  # aucune ligne en double