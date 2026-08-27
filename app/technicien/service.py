"""Espace technicien (§22, §23, §26, §36, §51).

Le technicien ne voit que ce qui le concerne : ses ordres de travail, son planning,
ses anomalies et son historique. Rien ne lui est transmis manuellement : tout provient
de la base centrale dès que le bureau des méthodes a planifié le travail.
"""
from __future__ import annotations

from datetime import date, timedelta

from app.database import db
from app.methodes.bureau import duree_texte

# Motifs normalisés de non-réalisation (§26)
MOTIFS_NON_REALISATION = {
    "machine_indisponible": "Machine indisponible",
    "piece_indisponible": "Pièce indisponible",
    "manque_de_temps": "Manque de temps",
    "probleme_securite": "Problème de sécurité",
    "panne": "Panne",
    "acces_impossible": "Accès impossible",
    "autre": "Autre",
}

STATUTS_PLANNING = {
    "brouillon": "Brouillon", "planifiee": "Planifié", "en_attente": "En attente",
    "en_cours": "En cours", "realisee": "Terminé", "non_realisee": "Non réalisé",
    "annulee": "Annulé", "reportee": "Reporté", "bloquee": "Bloqué",
}


def mes_ordres_travail(utilisateur_id: int, inclure_termines: bool = False) -> list[dict]:
    """Ordres de travail attribués au technicien (§22)."""
    sql = ("SELECT DISTINCT o.*, m.nom AS machine_nom, m.code AS machine_code,"
           " m.localisation, m.atelier, m.criticite,"
           " (SELECT COUNT(*) FROM planning p2 WHERE p2.ordre_travail_id = o.id) AS nb_taches,"
           " (SELECT COUNT(*) FROM planning p3 WHERE p3.ordre_travail_id = o.id"
           "   AND p3.statut = 'realisee') AS nb_realisees"
           " FROM ordres_travail o"
           " JOIN machines m ON m.id = o.machine_id"
           " LEFT JOIN planning p ON p.ordre_travail_id = o.id"
           " WHERE (o.responsable_id = ? OR p.intervenant_id = ?)")
    params: list = [utilisateur_id, utilisateur_id]
    if not inclure_termines:
        sql += " AND o.statut IN ('ouvert','en_cours')"
    sql += " ORDER BY o.date_prevue, o.heure_debut"
    lignes = db.query(sql, params)
    for l in lignes:
        l["duree_estimee_texte"] = duree_texte(l["duree_estimee"])
        l["avancement"] = (round(l["nb_realisees"] / l["nb_taches"] * 100)
                           if l["nb_taches"] else 0)
    return lignes


def mon_planning(utilisateur_id: int, debut: str | None = None,
                 fin: str | None = None) -> list[dict]:
    debut = debut or date.today().isoformat()
    fin = fin or (date.today() + timedelta(days=30)).isoformat()
    lignes = db.query(
        "SELECT p.*, t.code_gamme, t.nom AS tache_nom, t.type_maintenance, t.duree_prevue,"
        " t.duree_interne, t.epi, t.etat_machine_requis, t.consigne_securite,"
        " m.nom AS machine_nom, m.code AS machine_code, m.localisation, m.atelier,"
        " o.numero AS numero_ot"
        " FROM planning p JOIN taches t ON t.id = p.tache_id"
        " JOIN machines m ON m.id = p.machine_id"
        " LEFT JOIN ordres_travail o ON o.id = p.ordre_travail_id"
        " WHERE p.intervenant_id = ? AND p.date_prevue BETWEEN ? AND ?"
        " AND p.statut NOT IN ('annulee')"
        " ORDER BY p.date_prevue, p.heure_prevue", (utilisateur_id, debut, fin))
    for l in lignes:
        l["duree"] = int(l.get("duree_interne") or l.get("duree_prevue") or 0)
        l["duree_texte"] = duree_texte(l["duree"])
        l["statut_libelle"] = STATUTS_PLANNING.get(l["statut"], l["statut"])
    return lignes


def mon_tableau_de_bord(utilisateur_id: int) -> dict:
    """Accueil du technicien (§36)."""
    aujourdhui = date.today().isoformat()

    def compter(condition: str, params: tuple) -> int:
        r = db.query_one(f"SELECT COUNT(*) AS n FROM planning p WHERE {condition}", params)
        return int(r["n"]) if r else 0

    base = "p.intervenant_id = ?"
    indicateurs = {
        "aujourdhui": compter(f"{base} AND p.date_prevue = ? AND p.statut IN"
                              " ('planifiee','en_attente')", (utilisateur_id, aujourdhui)),
        "en_cours": compter(f"{base} AND p.statut = 'en_cours'", (utilisateur_id,)),
        "terminees": compter(f"{base} AND p.statut = 'realisee' AND p.date_prevue = ?",
                             (utilisateur_id, aujourdhui)),
        "en_retard": compter(f"{base} AND p.statut IN ('planifiee','en_attente')"
                             " AND p.date_prevue < ?", (utilisateur_id, aujourdhui)),
        "cette_semaine": compter(
            f"{base} AND p.statut IN ('planifiee','en_attente') AND p.date_prevue BETWEEN ? AND ?",
            (utilisateur_id, aujourdhui,
             (date.today() + timedelta(days=7)).isoformat())),
    }
    anomalies = db.query(
        "SELECT a.*, m.nom AS machine_nom FROM anomalies a"
        " JOIN machines m ON m.id = a.machine_id"
        " WHERE a.declaree_par = ? AND a.etat NOT IN ('resolue','cloturee')"
        " ORDER BY a.date_detection DESC LIMIT 10", (utilisateur_id,))
    indicateurs["anomalies_ouvertes"] = len(anomalies)

    return {
        "indicateurs": indicateurs,
        "ordres_travail": mes_ordres_travail(utilisateur_id),
        "aujourdhui": [o for o in mon_planning(utilisateur_id, aujourdhui, aujourdhui)],
        "retards": db.query(
            "SELECT p.id, p.date_prevue, p.statut, t.code_gamme, t.nom AS tache_nom,"
            " m.nom AS machine_nom FROM planning p JOIN taches t ON t.id = p.tache_id"
            " JOIN machines m ON m.id = p.machine_id"
            " WHERE p.intervenant_id = ? AND p.statut IN ('planifiee','en_attente')"
            " AND p.date_prevue < ? ORDER BY p.date_prevue", (utilisateur_id, aujourdhui)),
        "anomalies": anomalies,
    }


def mes_anomalies(utilisateur_id: int, etat: str | None = None) -> list[dict]:
    sql = ("SELECT a.*, m.nom AS machine_nom, m.code AS machine_code, t.code_gamme"
           " FROM anomalies a JOIN machines m ON m.id = a.machine_id"
           " LEFT JOIN taches t ON t.id = a.tache_id"
           " WHERE a.declaree_par = ?")
    params: list = [utilisateur_id]
    if etat:
        sql += " AND a.etat = ?"
        params.append(etat)
    return db.query(sql + " ORDER BY a.date_detection DESC", params)


def mon_historique(utilisateur_id: int, limite: int = 100) -> list[dict]:
    return db.query(
        "SELECT i.*, t.code_gamme, t.nom AS tache_nom, m.nom AS machine_nom,"
        " o.numero AS numero_ot FROM interventions i"
        " LEFT JOIN taches t ON t.id = i.tache_id"
        " JOIN machines m ON m.id = i.machine_id"
        " LEFT JOIN planning p ON p.id = i.planning_id"
        " LEFT JOIN ordres_travail o ON o.id = p.ordre_travail_id"
        " WHERE i.intervenant_id = ? AND i.heure_fin IS NOT NULL"
        " ORDER BY i.date_intervention DESC, i.id DESC LIMIT ?", (utilisateur_id, limite))


def declarer_non_realisee(planning_id: int, motif: str, commentaire: str,
                          utilisateur_id: int | None = None) -> dict:
    """Le technicien ne peut pas réaliser la tâche : motif normalisé + commentaire obligatoire."""
    if motif not in MOTIFS_NON_REALISATION:
        raise ValueError("Motif de non-réalisation invalide")
    if not (commentaire or "").strip():
        raise ValueError("Le commentaire est obligatoire pour une tâche non réalisée")
    occ = db.query_one(
        "SELECT p.*, t.nom AS tache_nom, t.code_gamme, m.nom AS machine_nom FROM planning p"
        " JOIN taches t ON t.id = p.tache_id JOIN machines m ON m.id = p.machine_id"
        " WHERE p.id = ?", (planning_id,))
    if not occ:
        raise ValueError("Intervention introuvable")

    db.execute(
        "UPDATE planning SET statut = 'non_realisee', motif_non_realisation = ?,"
        " commentaire_non_realisation = ? WHERE id = ?",
        (motif, commentaire.strip(), planning_id))
    db.journaliser("planning", planning_id, "non_realisee",
                   f"{MOTIFS_NON_REALISATION[motif]} — {commentaire.strip()}", utilisateur_id)

    from app.notifications import service as notifications
    notifications.notifier_methodes(
        "tache_non_realisee",
        f"Tâche non réalisée : {occ['code_gamme'] or ''} {occ['tache_nom']}",
        f"{occ['machine_nom']} — motif : {MOTIFS_NON_REALISATION[motif]}. {commentaire.strip()}",
        lien="/planning", objet_type="planning", objet_id=planning_id,
        emetteur_id=utilisateur_id)
    return db.query_one("SELECT * FROM planning WHERE id = ?", (planning_id,)) or {}
