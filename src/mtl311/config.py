""" Configuration centrale du pipeline.

Tout ce qui peut changer d'un environnement à l'autre passe par des variables d'environnement,
avec des valeurs par défaut pour le dev local. """

import os
from pathlib import Path

SOURCE_URL = os.getenv(
    "MTL311_SOURCE_URL",
    "https://donnees.montreal.ca/dataset/5866f832-676d-4b07-be6a-e99c21eb17e4"
    "/resource/2cfa0e06-9be4-49a6-b7f1-ee9f2363a872/download/requetes311.csv",
)

DATA_DIR = Path(os.getenv("MTL311_DATA_DIR", "data"))

LANDING_DIR = DATA_DIR / "landing" / "requetes_311"

# Couche bronze!
BRONZE_DIR = DATA_DIR / "bronze" / "requetes_311"

