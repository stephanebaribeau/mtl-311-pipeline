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