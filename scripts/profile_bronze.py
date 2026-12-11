""" Profilage de la couche bronze : valider les hypothèses avant de modéliser dans la base de données. """
import duckdb

BRONZE = "data/bronze/requetes_311/*/*.parquet"

con = duckdb.connect()
con.execute(f"CREATE VIEW bronze AS SELECT * FROM read_parquet('{BRONZE}', hive_partitioning=false)")

def section(titre: str, sql: str) -> None:
    print(f"\n=== {titre} ===")
    con.sql(sql).show(max_rows=40, max_width=200)

section("1. Unicité de ID_UNIQUE (hors Information)", """
    SELECT
        count(*)                  AS lignes,
        count(ID_UNIQUE)          AS avec_id,
        count(DISTINCT ID_UNIQUE) AS ids_distincts
    FROM bronze
    WHERE NATURE <> 'Information'
""")

section("1b. Exemples d'ID en double (s'il y en a)", """
    SELECT ID_UNIQUE, count(*) AS n
    FROM bronze
    WHERE ID_UNIQUE IS NOT NULL
    GROUP BY 1 HAVING count(*) > 1
    ORDER BY n DESC
    LIMIT 5
""")

section("2. Dates : plage et valeurs non convertibles", """
    SELECT
        min(DDS_DATE_CREATION) AS creation_min,
        max(DDS_DATE_CREATION) AS creation_max,
        count(*) FILTER (WHERE DDS_DATE_CREATION IS NULL) AS creation_nulle,
        count(*) FILTER (WHERE DDS_DATE_CREATION IS NOT NULL
                         AND try_cast(DDS_DATE_CREATION AS TIMESTAMP) IS NULL) AS creation_invalide,
        count(*) FILTER (WHERE DATE_DERNIER_STATUT IS NOT NULL
                         AND try_cast(DATE_DERNIER_STATUT AS TIMESTAMP) IS NULL) AS statut_invalide
    FROM bronze
""")

section("3. Valeurs de DERNIER_STATUT", """
    SELECT DERNIER_STATUT, count(*) AS n FROM bronze GROUP BY 1 ORDER BY n DESC
""")

section("4. Coordonnées : format et plage", """
    SELECT
        any_value(LOC_LAT) FILTER (WHERE LOC_LAT IS NOT NULL) AS exemple_lat,
        count(*) FILTER (WHERE LOC_LAT LIKE '%,%') AS lat_avec_virgule,
        count(*) FILTER (WHERE LOC_LAT IS NOT NULL
                         AND try_cast(LOC_LAT AS DOUBLE) IS NULL) AS lat_invalide,
        min(try_cast(LOC_LAT AS DOUBLE))  AS lat_min,
        max(try_cast(LOC_LAT AS DOUBLE))  AS lat_max,
        min(try_cast(LOC_LONG AS DOUBLE)) AS long_min,
        max(try_cast(LOC_LONG AS DOUBLE)) AS long_max
    FROM bronze
""")

section("5. Canaux d'origine", """
    SELECT PROVENANCE_ORIGINALE, count(*) AS n FROM bronze GROUP BY 1 ORDER BY n DESC
""")

section("6. Arrondissements", """
    SELECT count(DISTINCT ARRONDISSEMENT) AS nb_arrondissements FROM bronze
""")