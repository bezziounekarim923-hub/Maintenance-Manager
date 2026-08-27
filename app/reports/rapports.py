"""Rapports et statistiques."""
from __future__ import annotations

from datetime import date, timedelta

from app.database import db


def _periode(debut: str | None, fin: str | None) -> tuple[str, str]:
    fin = fin or date.today().isoformat()
    debut = debut or (date.today() - timedelta(days=90)).isoformat()
    return debut, fin


def rapport_maintenance(debut: str | None = None, fin: str | None = None) -> dict:
    d, f = _periode(debut, fin)
    total = db.query_one(
        "SELECT COUNT(*) n FROM planning WHERE date_prevue BETWEEN ? AND ?", (d, f))["n"]
    par_statut = {r["statut"]: r["n"] for r in db.query(
        "SELECT statut, COUNT(*) n FROM planning WHERE date_prevue BETWEEN ? AND ?"
        " GROUP BY statut", (d, f))}
    # Les interventions réellement effectuées sur la période (même si l'échéance
    # d'origine était planifiée en dehors de la période)
    realisees = db.query_one(
        "SELECT COUNT(*) n FROM interventions WHERE date_intervention BETWEEN ? AND ?"
        " AND resultat IS NOT NULL AND resultat <> 'non_realisee'", (d, f))["n"]
    non_realisees = db.query_one(
        "SELECT COUNT(*) n FROM interventions WHERE date_intervention BETWEEN ? AND ?"
        " AND resultat = 'non_realisee'", (d, f))["n"] + par_statut.get("non_realisee", 0)
    retard = db.query_one(
        "SELECT COUNT(*) n FROM planning WHERE statut IN ('planifiee','en_cours')"
        " AND date_prevue < ?", (date.today().isoformat(),))["n"]
    base = max(total, realisees + non_realisees)
    return {
        "periode": {"debut": d, "fin": f},
        "total_planifiees": total,
        "realisees": realisees,
        "non_realisees": non_realisees,
        "en_retard": retard,
        "reportees": par_statut.get("reportee", 0),
        "annulees": par_statut.get("annulee", 0),
        "taux_realisation": round(100 * realisees / base, 1) if base else 0.0,
    }


def rapport_anomalies(debut: str | None = None, fin: str | None = None) -> dict:
    d, f = _periode(debut, fin)
    lignes = db.query(
        "SELECT gravite, etat, COUNT(*) n FROM anomalies WHERE date(date_detection) BETWEEN ? AND ?"
        " GROUP BY gravite, etat", (d, f))
    resultat = {"periode": {"debut": d, "fin": f}, "total": 0, "critiques": 0, "hautes": 0,
                "moyennes": 0, "faibles": 0, "ouvertes": 0, "en_cours": 0, "en_attente": 0,
                "resolues": 0, "cloturees": 0}
    cle_gravite = {"critique": "critiques", "haute": "hautes", "moyenne": "moyennes",
                   "faible": "faibles"}
    cle_etat = {"ouverte": "ouvertes", "en_cours": "en_cours", "en_attente": "en_attente",
                "resolue": "resolues", "cloturee": "cloturees"}
    for l in lignes:
        resultat["total"] += l["n"]
        resultat[cle_gravite.get(l["gravite"], "moyennes")] += l["n"]
        resultat[cle_etat.get(l["etat"], "ouvertes")] += l["n"]
    return resultat


def rapport_machine(machine_id: int) -> dict:
    machine = db.query_one("SELECT * FROM machines WHERE id = ?", (machine_id,))
    if not machine:
        raise ValueError("Machine introuvable")
    interventions = db.query(
        "SELECT i.*, t.nom AS tache_nom, t.numero_fiche, u.nom AS intervenant_nom"
        " FROM interventions i LEFT JOIN taches t ON t.id=i.tache_id"
        " LEFT JOIN utilisateurs u ON u.id=i.intervenant_id"
        " WHERE i.machine_id=? ORDER BY i.date_intervention DESC", (machine_id,))
    return {
        "machine": machine,
        "nb_taches": db.query_one("SELECT COUNT(*) n FROM taches WHERE machine_id=?",
                                  (machine_id,))["n"],
        "interventions": interventions,
        "nb_interventions": len(interventions),
        "temps_total": sum(i["duree_reelle"] or 0 for i in interventions),
        "anomalies": db.query("SELECT * FROM anomalies WHERE machine_id=?"
                              " ORDER BY date_detection DESC", (machine_id,)),
        "compteurs": db.query("SELECT * FROM compteurs WHERE machine_id=?", (machine_id,)),
    }


def rapport_intervenant(debut: str | None = None, fin: str | None = None) -> list[dict]:
    d, f = _periode(debut, fin)
    return db.query(
        "SELECT u.id, u.nom, COUNT(i.id) AS nb_interventions,"
        " COALESCE(SUM(i.duree_reelle),0) AS temps_total,"
        " COALESCE(AVG(i.duree_reelle),0) AS temps_moyen,"
        " SUM(CASE WHEN i.resultat='conforme' THEN 1 ELSE 0 END) AS conformes"
        " FROM utilisateurs u LEFT JOIN interventions i ON i.intervenant_id=u.id"
        " AND i.date_intervention BETWEEN ? AND ?"
        " GROUP BY u.id, u.nom ORDER BY nb_interventions DESC", (d, f))


def statistiques(debut: str | None = None, fin: str | None = None) -> dict:
    d, f = _periode(debut, fin)
    maint = rapport_maintenance(d, f)
    inters = db.query(
        "SELECT * FROM interventions WHERE date_intervention BETWEEN ? AND ?", (d, f))
    durees = [i["duree_reelle"] or 0 for i in inters if i["duree_reelle"]]
    return {
        "periode": {"debut": d, "fin": f},
        "taux_realisation": maint["taux_realisation"],
        "taux_retard": round(100 * maint["en_retard"] / maint["total_planifiees"], 1)
        if maint["total_planifiees"] else 0.0,
        "nb_interventions": len(inters),
        "temps_total_minutes": sum(durees),
        "temps_moyen_minutes": round(sum(durees) / len(durees), 1) if durees else 0.0,
        "nb_anomalies": rapport_anomalies(d, f)["total"],
        "par_machine": db.query(
            "SELECT m.nom, COUNT(i.id) n, COALESCE(SUM(i.duree_reelle),0) minutes"
            " FROM machines m LEFT JOIN interventions i ON i.machine_id=m.id"
            " AND i.date_intervention BETWEEN ? AND ? GROUP BY m.id ORDER BY n DESC", (d, f)),
        "par_intervenant": rapport_intervenant(d, f),
    }


def recherche_globale(terme: str, limite: int = 30) -> dict:
    like = f"%{terme}%"
    return {
        "machines": db.query(
            "SELECT id, nom, reference, marque, modele, etat FROM machines"
            " WHERE nom LIKE ? OR reference LIKE ? OR marque LIKE ? OR modele LIKE ?"
            " OR numero_serie LIKE ? OR numero_interne LIKE ? LIMIT ?",
            (like, like, like, like, like, like, limite)),
        "taches": db.query(
            "SELECT t.id, t.nom, t.numero_fiche, t.statut, m.nom AS machine_nom FROM taches t"
            " LEFT JOIN machines m ON m.id=t.machine_id"
            " WHERE t.nom LIKE ? OR t.numero_fiche LIKE ? OR t.instructions LIKE ?"
            " OR t.type_maintenance LIKE ? LIMIT ?", (like, like, like, like, limite)),
        "manuels": db.query(
            "SELECT id, nom, fabricant, version, machine_id FROM manuels"
            " WHERE nom LIKE ? OR fabricant LIKE ? OR numero_document LIKE ? LIMIT ?",
            (like, like, like, limite)),
        "interventions": db.query(
            "SELECT i.id, i.date_intervention, i.resultat, i.observations, t.nom AS tache_nom,"
            " m.nom AS machine_nom, u.nom AS intervenant_nom FROM interventions i"
            " LEFT JOIN taches t ON t.id=i.tache_id LEFT JOIN machines m ON m.id=i.machine_id"
            " LEFT JOIN utilisateurs u ON u.id=i.intervenant_id"
            " WHERE i.observations LIKE ? OR u.nom LIKE ? OR i.date_intervention LIKE ?"
            " OR t.nom LIKE ? LIMIT ?", (like, like, like, like, limite)),
        "anomalies": db.query(
            "SELECT a.id, a.description, a.gravite, a.etat, m.nom AS machine_nom FROM anomalies a"
            " JOIN machines m ON m.id=a.machine_id"
            " WHERE a.description LIKE ? OR a.composant LIKE ? LIMIT ?", (like, like, limite)),
    }
