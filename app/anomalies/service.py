"""Gestion des anomalies et des actions correctives."""
from __future__ import annotations

from app.database import db

GRAVITES = ("critique", "majeure", "mineure")
ETATS = ("ouverte", "en_cours", "resolue")


def creer_anomalie(donnees: dict, utilisateur_id: int | None = None) -> int:
    anomalie_id = db.execute(
        "INSERT INTO anomalies (machine_id, tache_id, intervention_id, composant, description,"
        " gravite, action_corrective, responsable_id, etat, declaree_par)"
        " VALUES (?,?,?,?,?,?,?,?,?,?)",
        (donnees["machine_id"], donnees.get("tache_id"), donnees.get("intervention_id"),
         donnees.get("composant"), donnees.get("description", ""),
         donnees.get("gravite", "mineure"), donnees.get("action_corrective"),
         donnees.get("responsable_id"), donnees.get("etat", "ouverte"), utilisateur_id))
    db.journaliser("anomalie", anomalie_id, "creation", donnees.get("description", "")[:200],
                   utilisateur_id)
    return anomalie_id


def modifier_anomalie(anomalie_id: int, donnees: dict, utilisateur_id: int | None = None) -> None:
    champs = ("composant", "description", "gravite", "action_corrective",
              "responsable_id", "etat")
    valeurs = {c: donnees[c] for c in champs if c in donnees}
    if not valeurs:
        return
    set_clause = ", ".join(f"{c} = ?" for c in valeurs)
    params = [*valeurs.values(), anomalie_id]
    db.execute(f"UPDATE anomalies SET {set_clause} WHERE id = ?", params)
    if valeurs.get("etat") == "resolue":
        db.execute("UPDATE anomalies SET date_resolution = datetime('now') WHERE id = ?",
                   (anomalie_id,))
    db.journaliser("anomalie", anomalie_id, "modification", str(valeurs), utilisateur_id)


def lister_anomalies(machine_id: int | None = None, etat: str | None = None,
                     gravite: str | None = None) -> list[dict]:
    sql = ("SELECT a.*, m.nom AS machine_nom, t.nom AS tache_nom, t.numero_fiche,"
           " u.nom AS responsable_nom FROM anomalies a JOIN machines m ON m.id=a.machine_id"
           " LEFT JOIN taches t ON t.id=a.tache_id"
           " LEFT JOIN utilisateurs u ON u.id=a.responsable_id WHERE 1=1")
    params: list = []
    if machine_id:
        sql += " AND a.machine_id = ?"
        params.append(machine_id)
    if etat:
        sql += " AND a.etat = ?"
        params.append(etat)
    if gravite:
        sql += " AND a.gravite = ?"
        params.append(gravite)
    sql += (" ORDER BY CASE a.gravite WHEN 'critique' THEN 0 WHEN 'majeure' THEN 1 ELSE 2 END,"
            " a.date_detection DESC")
    anomalies = db.query(sql, params)
    for a in anomalies:
        a["photos"] = db.query(
            "SELECT * FROM pieces_jointes WHERE type_parent='anomalie' AND parent_id=?", (a["id"],))
    return anomalies


def get_anomalie(anomalie_id: int) -> dict | None:
    a = db.query_one(
        "SELECT a.*, m.nom AS machine_nom, t.nom AS tache_nom FROM anomalies a"
        " JOIN machines m ON m.id=a.machine_id LEFT JOIN taches t ON t.id=a.tache_id"
        " WHERE a.id = ?", (anomalie_id,))
    if a:
        a["photos"] = db.query(
            "SELECT * FROM pieces_jointes WHERE type_parent='anomalie' AND parent_id=?",
            (anomalie_id,))
    return a
