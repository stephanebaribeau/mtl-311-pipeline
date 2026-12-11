"""Exploration rapide de la couche bronze (à lancer après mtl311-ingest)."""

import duckdb

BRONZE = "data/bronze/requetes_311/*/*.parquet"

con = duckdb.connect()
con.execute(f"CREATE VIEW bronze AS SELECT * FROM read_parquet('{BRONZE}')")

print("\n=== Nombre de lignes par snapshot ===")
con.sql("SELECT _snapshot_date, count(*) AS n FROM bronze GROUP BY 1 ORDER BY 1").show()

print("\n=== Répartition par NATURE ===")
con.sql("SELECT NATURE, count(*) AS n FROM bronze GROUP BY 1 ORDER BY 2 DESC").show()

print("\n=== Colonnes ===")
con.sql("DESCRIBE bronze").show(max_rows=50)

print("\n=== Exemple de 5 lignes ===")
con.sql("SELECT * FROM bronze LIMIT 5").show(max_width=250)