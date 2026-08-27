"""Configuration globale de l'application Maintenance Manager."""
from __future__ import annotations

import os
from pathlib import Path

APP_NAME = "Maintenance Manager"
APP_VERSION = "1.0.0"

# Racine des données : par défaut à côté du code (utilisation portable),
# surchargeable par la variable d'environnement MM_DATA_DIR (installation Windows).
BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.environ.get("MM_DATA_DIR", BASE_DIR / "data")).resolve()

DB_PATH = DATA_DIR / "maintenance.db"
MANUALS_DIR = DATA_DIR / "manuels"
PHOTOS_DIR = DATA_DIR / "photos"
DOCS_DIR = DATA_DIR / "documents"
EXPORTS_DIR = DATA_DIR / "exports"
BACKUP_DIR = DATA_DIR / "sauvegardes"

HOST = os.environ.get("MM_HOST", "127.0.0.1")
PORT = int(os.environ.get("MM_PORT", "8000"))


def ensure_dirs() -> None:
    for d in (DATA_DIR, MANUALS_DIR, PHOTOS_DIR, DOCS_DIR, EXPORTS_DIR, BACKUP_DIR):
        d.mkdir(parents=True, exist_ok=True)
