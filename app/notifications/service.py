"""Notifications internes (§34).

Le bureau des méthodes et les techniciens travaillent sur la même base centrale :
aucune transmission manuelle de fichier n'est nécessaire. Les événements importants
génèrent une notification consultable dans l'application.
"""
from __future__ import annotations

from app.database import db

TYPES = {
    "ot_attribue": ("📋", "info"),
    "ot_modifie": ("✏️", "info"),
    "intervention_terminee": ("✅", "info"),
    "tache_non_realisee": ("⛔", "attention"),
    "anomalie": ("⚠️", "attention"),
    "anomalie_critique": ("🔴", "critique"),
    "retard": ("⏰", "attention"),
    "report": ("📅", "attention"),
}


def notifier(type_: str, titre: str, message: str = "", *, destinataire_id: int | None = None,
             destinataire_role: str | None = None, lien: str | None = None,
             objet_type: str | None = None, objet_id: int | None = None,
             emetteur_id: int | None = None) -> int:
    """Crée une notification pour un utilisateur précis ou pour tout un rôle."""
    _, gravite = TYPES.get(type_, ("🔔", "info"))
    return db.execute(
        "INSERT INTO notifications (destinataire_id, destinataire_role, type, titre, message,"
        " lien, objet_type, objet_id, gravite, emetteur_id) VALUES (?,?,?,?,?,?,?,?,?,?)",
        (destinataire_id, destinataire_role, type_, titre, message, lien, objet_type,
         objet_id, gravite, emetteur_id))


def notifier_methodes(type_: str, titre: str, message: str = "", **kwargs) -> None:
    """Informe le bureau des méthodes (responsables + administrateurs)."""
    for role in ("responsable", "administrateur"):
        notifier(type_, titre, message, destinataire_role=role, **kwargs)


def lister(utilisateur: dict, seulement_non_lues: bool = False, limite: int = 50) -> list[dict]:
    sql = ("SELECT n.*, u.nom AS emetteur_nom FROM notifications n"
           " LEFT JOIN utilisateurs u ON u.id = n.emetteur_id"
           " WHERE (n.destinataire_id = ? OR n.destinataire_role = ?)")
    params: list = [utilisateur["id"], utilisateur["role"]]
    if seulement_non_lues:
        sql += " AND n.lue = 0"
    sql += " ORDER BY n.date_creation DESC LIMIT ?"
    params.append(limite)
    lignes = db.query(sql, params)
    for l in lignes:
        l["icone"] = TYPES.get(l["type"], ("🔔", "info"))[0]
    return lignes


def nb_non_lues(utilisateur: dict) -> int:
    r = db.query_one(
        "SELECT COUNT(*) AS n FROM notifications WHERE lue = 0"
        " AND (destinataire_id = ? OR destinataire_role = ?)",
        (utilisateur["id"], utilisateur["role"]))
    return int(r["n"]) if r else 0


def marquer_lue(notification_id: int, utilisateur: dict) -> None:
    db.execute(
        "UPDATE notifications SET lue = 1, date_lecture = datetime('now') WHERE id = ?"
        " AND (destinataire_id = ? OR destinataire_role = ?)",
        (notification_id, utilisateur["id"], utilisateur["role"]))


def tout_marquer_lu(utilisateur: dict) -> int:
    return db.execute(
        "UPDATE notifications SET lue = 1, date_lecture = datetime('now') WHERE lue = 0"
        " AND (destinataire_id = ? OR destinataire_role = ?)",
        (utilisateur["id"], utilisateur["role"]))
