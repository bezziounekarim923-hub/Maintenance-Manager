"""Bibliothèque des manuels : import, versions, analyse, création des tâches proposées."""
from __future__ import annotations

import shutil
import unicodedata
from datetime import datetime
from pathlib import Path

from app.config import MANUALS_DIR, ensure_dirs
from app.database import db
from app.manuals.analyzer import analyser_manuel, nb_pages_pdf


def _nom_sur(nom: str) -> str:
    base = unicodedata.normalize("NFKD", nom).encode("ascii", "ignore").decode()
    return "".join(c if c.isalnum() or c in "._- " else "_" for c in base).strip() or "manuel.pdf"


def importer_manuel(fichier_source: str | Path, donnees: dict,
                    utilisateur_id: int | None = None) -> dict:
    """Copie le manuel dans la bibliothèque et l'enregistre en base."""
    ensure_dirs()
    source = Path(fichier_source)
    if not source.exists():
        raise FileNotFoundError(source)
    horodatage = datetime.now().strftime("%Y%m%d%H%M%S")
    nom_fichier = f"{horodatage}_{_nom_sur(source.name)}"
    destination = MANUALS_DIR / nom_fichier
    shutil.copy2(source, destination)
    try:
        pages = nb_pages_pdf(destination)
    except Exception:
        pages = None

    machine_id = donnees.get("machine_id")
    if machine_id and donnees.get("activer", True):
        db.execute("UPDATE manuels SET actif = 0 WHERE machine_id = ?", (machine_id,))
    manuel_id = db.execute(
        "INSERT INTO manuels (machine_id, nom, fabricant, version, date_document,"
        " numero_document, langue, fichier, nb_pages, actif, importe_par)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (machine_id, donnees.get("nom") or source.stem, donnees.get("fabricant"),
         donnees.get("version") or "V1", donnees.get("date_document"),
         donnees.get("numero_document"), donnees.get("langue", "fr"), nom_fichier,
         pages, 1 if donnees.get("activer", True) else 0, utilisateur_id))
    db.journaliser("manuel", manuel_id, "import", nom_fichier, utilisateur_id)
    return {"id": manuel_id, "fichier": nom_fichier, "nb_pages": pages}


def chemin_manuel(manuel_id: int) -> Path | None:
    m = db.query_one("SELECT fichier FROM manuels WHERE id = ?", (manuel_id,))
    if not m:
        return None
    chemin = MANUALS_DIR / m["fichier"]
    return chemin if chemin.exists() else None


def lister_manuels(machine_id: int | None = None) -> list[dict]:
    sql = ("SELECT man.*, m.nom AS machine_nom, u.nom AS importe_par_nom,"
           " (SELECT COUNT(*) FROM taches t WHERE t.manuel_id = man.id) AS nb_taches"
           " FROM manuels man LEFT JOIN machines m ON m.id = man.machine_id"
           " LEFT JOIN utilisateurs u ON u.id = man.importe_par WHERE 1=1")
    params: list = []
    if machine_id:
        sql += " AND man.machine_id = ?"
        params.append(machine_id)
    sql += " ORDER BY man.date_import DESC"
    return db.query(sql, params)


def activer_version(manuel_id: int, utilisateur_id: int | None = None) -> None:
    """Active une version de manuel : les prochaines tâches créées utiliseront cette version.
    L'ancien manuel et son historique sont conservés."""
    m = db.query_one("SELECT * FROM manuels WHERE id = ?", (manuel_id,))
    if not m:
        raise ValueError("Manuel introuvable")
    if m["machine_id"]:
        db.execute("UPDATE manuels SET actif = 0 WHERE machine_id = ?", (m["machine_id"],))
    db.execute("UPDATE manuels SET actif = 1 WHERE id = ?", (manuel_id,))
    db.journaliser("manuel", manuel_id, "activation_version", m["version"] or "", utilisateur_id)


def supprimer_manuel(manuel_id: int, utilisateur_id: int | None = None) -> None:
    chemin = chemin_manuel(manuel_id)
    db.execute("DELETE FROM manuels WHERE id = ?", (manuel_id,))
    if chemin and chemin.exists():
        chemin.unlink(missing_ok=True)
    db.journaliser("manuel", manuel_id, "suppression", "", utilisateur_id)


def analyser(manuel_id: int, langue: str = "fr") -> dict:
    """Analyse le PDF et retourne les propositions (sans écrire en base).

    `langue` : version à exploiter dans un manuel multilingue (fr par défaut).
    """
    chemin = chemin_manuel(manuel_id)
    if not chemin:
        raise FileNotFoundError("Fichier du manuel introuvable")
    resultat = analyser_manuel(chemin, langue)
    resultat["manuel_id"] = manuel_id
    return resultat


def enregistrer_propositions(manuel_id: int, machine_id: int, taches: list[dict],
                             utilisateur_id: int | None = None) -> list[int]:
    """Enregistre les tâches détectées avec le statut « proposée » (validation humaine requise)."""
    from app.maintenance.taches import creer_tache

    from app.maintenance.frequences import analyser_frequence
    from app.manuals.langues import normaliser_nombres_en_lettres

    ids: list[int] = []
    for t in taches:
        # §9 : l'agent des méthodes peut corriger la périodicité avant enregistrement
        saisie = (t.get("frequence_saisie") or "").strip()
        if saisie:
            f = analyser_frequence(normaliser_nombres_en_lettres(saisie))
            t = {**t, "frequence_type": f.type, "frequence_valeur": f.valeur,
                 "frequence_unite": f.unite, "frequence_texte": saisie,
                 "condition_declenchement": f.condition, "origine_frequence": "methodes"}
        donnees = {
            "machine_id": machine_id, "manuel_id": manuel_id,
            "numero_fiche": t.get("numero_fiche"), "nom": t.get("nom", "Tâche sans nom"),
            "type_maintenance": t.get("type_maintenance"),
            "frequence_type": t.get("frequence_type"),
            "frequence_valeur": t.get("frequence_valeur"),
            "frequence_unite": t.get("frequence_unite"),
            "frequence_texte": t.get("frequence_texte"),
            "condition_declenchement": t.get("condition_declenchement"),
            "duree_prevue": t.get("duree_prevue"),
            "etat_machine_requis": t.get("etat_machine_requis"),
            "materiel": t.get("materiel"), "epi": t.get("epi"),
            "personnel": t.get("personnel"), "instructions": t.get("instructions"),
            "consigne_securite": t.get("consigne_securite"),
            "securite_obligatoire": 1 if t.get("consigne_securite") else 0,
            "page_source": t.get("page_source"), "statut": "proposee", "origine": "extraction",
        }
        etapes: list = []
        mesures = t.get("mesures") or []
        for i, description in enumerate(t.get("etapes") or [], start=1):
            etape = {"ordre": i, "description": description}
            etapes.append(etape)
        # Rattache les mesures détectées à des étapes dédiées
        for m in mesures:
            etapes.append({
                "ordre": len(etapes) + 1,
                "description": f"Mesurer : {m['nom']}"
                               + (f" ({m['unite']})" if m.get("unite") else ""),
                "mesure_nom": m["nom"], "mesure_unite": m.get("unite"),
                "mesure_min": m.get("mini"), "mesure_max": m.get("maxi"),
                "mesure_limite": m.get("limite"),
                "mesure_limite_type": m.get("limite_type", "min"),
            })
        ids.append(creer_tache(donnees, etapes, utilisateur_id))
    db.journaliser("manuel", manuel_id, "extraction_taches", f"{len(ids)} tâches", utilisateur_id)
    return ids
