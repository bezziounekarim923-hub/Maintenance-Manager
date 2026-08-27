"""Sauvegarde et restauration des données (base, manuels, photos, documents)."""
from __future__ import annotations

import shutil
import zipfile
from datetime import datetime, date
from pathlib import Path

from app.config import BACKUP_DIR, DATA_DIR, DB_PATH, ensure_dirs
from app.database import db


def sauvegarder(nom: str | None = None) -> Path:
    ensure_dirs()
    horodatage = datetime.now().strftime("%Y%m%d_%H%M%S")
    archive = BACKUP_DIR / (nom or f"sauvegarde_{horodatage}.zip")
    conn = db.get_connection()
    conn.commit()
    try:
        conn.execute("PRAGMA wal_checkpoint(FULL)")
    except Exception:
        pass
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as zf:
        if DB_PATH.exists():
            zf.write(DB_PATH, "maintenance.db")
        for dossier in ("manuels", "photos", "documents"):
            racine = DATA_DIR / dossier
            if not racine.exists():
                continue
            for fichier in racine.rglob("*"):
                if fichier.is_file():
                    zf.write(fichier, str(Path(dossier) / fichier.relative_to(racine)))
    db.execute("INSERT OR REPLACE INTO parametres (cle, valeur) VALUES ('derniere_sauvegarde', ?)",
               (datetime.now().isoformat(timespec="seconds"),))
    return archive


def lister_sauvegardes() -> list[dict]:
    ensure_dirs()
    return sorted(
        [{"nom": f.name, "taille_ko": round(f.stat().st_size / 1024, 1),
          "date": datetime.fromtimestamp(f.stat().st_mtime).strftime("%d/%m/%Y %H:%M")}
         for f in BACKUP_DIR.glob("*.zip")],
        key=lambda x: x["date"], reverse=True)


def restaurer(nom_archive: str) -> None:
    archive = BACKUP_DIR / nom_archive
    if not archive.exists():
        raise FileNotFoundError(archive)
    db.close_connection()
    with zipfile.ZipFile(archive) as zf:
        for membre in zf.namelist():
            if membre == "maintenance.db":
                with zf.open(membre) as src, open(DB_PATH, "wb") as dst:
                    shutil.copyfileobj(src, dst)
            else:
                cible = DATA_DIR / membre
                cible.parent.mkdir(parents=True, exist_ok=True)
                with zf.open(membre) as src, open(cible, "wb") as dst:
                    shutil.copyfileobj(src, dst)
    db.get_connection()


def sauvegarde_auto_si_necessaire() -> Path | None:
    """Sauvegarde automatique quotidienne / hebdomadaire selon les paramètres."""
    param = db.query_one("SELECT valeur FROM parametres WHERE cle='sauvegarde_auto'")
    mode = (param or {}).get("valeur") or "quotidienne"
    if mode == "desactivee":
        return None
    derniere = db.query_one("SELECT valeur FROM parametres WHERE cle='derniere_sauvegarde'")
    if derniere and derniere.get("valeur"):
        try:
            d = datetime.fromisoformat(derniere["valeur"]).date()
        except ValueError:
            d = None
        if d:
            delta = (date.today() - d).days
            if (mode == "quotidienne" and delta < 1) or (mode == "hebdomadaire" and delta < 7):
                return None
    return sauvegarder()
