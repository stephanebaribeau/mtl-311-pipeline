# Pipeline 311 Montréal

Pipeline ELT de bout en bout sur les demandes de services citoyennes (requêtes 311)
de la Ville de Montréal : ingestion quotidienne, modélisation avec dbt,
orchestration, tests de qualité, puis une couche IA.

> Source : Ville de Montréal, *Demandes de services citoyennes (Requêtes 311)*,
> données ouvertes, licence CC-BY 4.0.

## Démarrage

    python -m venv env
    .\env\Scripts\Activate.ps1
    python -m pip install -e ".[dev]"
    python -m pytest
    mtl311-ingest


## Feuille de route

| Étape | Contenu | Statut |
|---|---|---|
| 1. Ingestion | Téléchargement idempotent → bronze Parquet partitionné par snapshot | ✅ |
| 2. Modélisation dbt | staging typé et testé ✅ · historique des statuts (SCD2) · schéma en étoile | 🚧 |
| 3. Orchestration | Dagster : assets, planification quotidienne, backfill | ⏳ |
| 4. Qualité & CI | tests dbt, GitHub Actions, Docker | ⏳ |
| 5. Analytique & IA | tableau de bord, prévision du volume de requêtes, classification | ⏳ |