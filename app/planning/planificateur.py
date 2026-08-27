"""Planification automatique des interventions de maintenance."""
from __future__ import annotations

from datetime import date, timedelta

from app.database import db
from app.maintenance.frequences import (
    TYPE_CALENDAIRE, TYPE_COMPTEUR, Frequence, ajouter_mois, frequence_depuis_tache,
    parse_date, prochain_seuil_compteur,
)


def planifier_tache(tache_id: int, depuis: date | None = None,
                    intervenant_id: int | None = None, heure: str = "08:00") -> int | None:
    """Crée la prochaine occurrence planifiée d'une tâche validée."""
    tache = db.query_one("SELECT * FROM taches WHERE id = ?", (tache_id,))
    if not tache or tache["statut"] != "validee":
        return None
    existante = db.query_one(
        "SELECT id FROM planning WHERE tache_id = ? AND statut IN ('planifiee','en_cours')",
        (tache_id,))
    if existante:
        return existante["id"]

    freq = frequence_depuis_tache(tache)
    base = depuis or parse_date(tache.get("derniere_execution")) or date.today()
    date_prevue, seuil = _calculer_echeance(tache, freq, base)
    if date_prevue is None:
        return None
    if seuil is not None and tache.get("derniere_valeur_compteur") is None:
        # Mémorise la valeur de référence du compteur au moment de la planification
        db.execute("UPDATE taches SET derniere_valeur_compteur = ? WHERE id = ?",
                   (seuil - (freq.valeur or 0), tache_id))
    return db.execute(
        "INSERT INTO planning (tache_id, machine_id, date_prevue, heure_prevue,"
        " intervenant_id, seuil_compteur, priorite) VALUES (?,?,?,?,?,?,?)",
        (tache_id, tache["machine_id"], date_prevue.isoformat(), heure,
         intervenant_id, seuil, tache.get("priorite", "normale")),
    )


def _calculer_echeance(tache: dict, freq: Frequence, base: date) -> tuple[date | None, float | None]:
    if freq.type == TYPE_CALENDAIRE and freq.valeur:
        if freq.unite == "jours":
            return base + timedelta(days=int(freq.valeur)), None
        if freq.unite == "mois":
            return ajouter_mois(base, int(freq.valeur)), None
    if freq.type == TYPE_COMPTEUR and freq.valeur:
        compteur = _compteur_de(tache, freq)
        actuelle = compteur["valeur_actuelle"] if compteur else 0.0
        seuil = prochain_seuil_compteur(freq, tache.get("derniere_valeur_compteur"), actuelle)
        estimation = _estimer_date_compteur(compteur, seuil) if compteur else None
        return (estimation or date.today() + timedelta(days=30)), seuil
    # Conditionnelle / ponctuelle : pas de planification automatique
    return None, None


def _compteur_de(tache: dict, freq: Frequence) -> dict | None:
    if tache.get("compteur_id"):
        return db.query_one("SELECT * FROM compteurs WHERE id = ?", (tache["compteur_id"],))
    unite_map = {"heures": "h", "metres": "m", "cycles": "cycles", "coupes": "coupes"}
    return db.query_one(
        "SELECT * FROM compteurs WHERE machine_id = ? AND unite = ? LIMIT 1",
        (tache["machine_id"], unite_map.get(freq.unite or "", freq.unite or "")))


def _estimer_date_compteur(compteur: dict, seuil: float | None) -> date | None:
    """Estime la date d'atteinte du seuil à partir de la vitesse moyenne observée."""
    if not seuil:
        return None
    releves = db.query(
        "SELECT valeur, date_releve FROM releves_compteur WHERE compteur_id = ?"
        " ORDER BY date_releve DESC LIMIT 10", (compteur["id"],))
    restant = seuil - (compteur["valeur_actuelle"] or 0)
    if restant <= 0:
        return date.today()
    if len(releves) >= 2:
        d1, d2 = parse_date(releves[-1]["date_releve"]), parse_date(releves[0]["date_releve"])
        delta_jours = (d2 - d1).days if d1 and d2 else 0
        delta_valeur = releves[0]["valeur"] - releves[-1]["valeur"]
        if delta_jours > 0 and delta_valeur > 0:
            vitesse = delta_valeur / delta_jours
            return date.today() + timedelta(days=max(1, int(restant / vitesse)))
    return date.today() + timedelta(days=30)


def planifier_toutes(machine_id: int | None = None) -> int:
    """Planifie toutes les tâches validées sans occurrence en cours."""
    sql = "SELECT id FROM taches WHERE statut = 'validee'"
    params: list = []
    if machine_id:
        sql += " AND machine_id = ?"
        params.append(machine_id)
    total = 0
    for t in db.query(sql, params):
        if planifier_tache(t["id"], depuis=date.today()) is not None:
            total += 1
    return total


def replanifier_apres_intervention(planning_id: int, date_realisation: date,
                                   valeur_compteur: float | None = None) -> int | None:
    """Après une intervention réalisée, crée la prochaine échéance (l'historique reste intact)."""
    occ = db.query_one("SELECT * FROM planning WHERE id = ?", (planning_id,))
    if not occ:
        return None
    db.execute(
        "UPDATE taches SET derniere_execution = ?, derniere_valeur_compteur = COALESCE(?, derniere_valeur_compteur)"
        " WHERE id = ?", (date_realisation.isoformat(), valeur_compteur, occ["tache_id"]))
    return planifier_tache(occ["tache_id"], depuis=date_realisation,
                           intervenant_id=occ.get("intervenant_id"))


def lister_planning(debut: str | None = None, fin: str | None = None,
                    machine_id: int | None = None, intervenant_id: int | None = None,
                    statut: str | None = None) -> list[dict]:
    sql = (
        "SELECT p.*, t.nom AS tache_nom, t.numero_fiche, t.duree_prevue, t.type_maintenance,"
        " t.frequence_type, t.frequence_valeur, t.frequence_unite, t.consigne_securite,"
        " m.nom AS machine_nom, u.nom AS intervenant_nom"
        " FROM planning p JOIN taches t ON t.id = p.tache_id"
        " JOIN machines m ON m.id = p.machine_id"
        " LEFT JOIN utilisateurs u ON u.id = p.intervenant_id WHERE 1=1")
    params: list = []
    if debut:
        sql += " AND p.date_prevue >= ?"
        params.append(debut)
    if fin:
        sql += " AND p.date_prevue <= ?"
        params.append(fin)
    if machine_id:
        sql += " AND p.machine_id = ?"
        params.append(machine_id)
    if intervenant_id:
        sql += " AND p.intervenant_id = ?"
        params.append(intervenant_id)
    if statut:
        sql += " AND p.statut = ?"
        params.append(statut)
    sql += " ORDER BY p.date_prevue, p.heure_prevue"
    return db.query(sql, params)


def maintenance_du_jour(jour: date | None = None) -> list[dict]:
    j = (jour or date.today()).isoformat()
    return lister_planning(debut=j, fin=j, statut="planifiee")


def en_retard(jour: date | None = None) -> list[dict]:
    j = (jour or date.today()).isoformat()
    return [p for p in lister_planning(fin=j) if p["date_prevue"] < j
            and p["statut"] in ("planifiee", "en_cours")]


def affecter(planning_id: int, intervenant_id: int | None, date_prevue: str | None = None,
             heure_prevue: str | None = None) -> None:
    champs, params = ["intervenant_id = ?"], [intervenant_id]
    if date_prevue:
        champs.append("date_prevue = ?")
        params.append(date_prevue)
    if heure_prevue:
        champs.append("heure_prevue = ?")
        params.append(heure_prevue)
    params.append(planning_id)
    db.execute(f"UPDATE planning SET {', '.join(champs)} WHERE id = ?", params)
    db.journaliser("planning", planning_id, "affectation", str(intervenant_id))


def creer_intervention_urgente(machine_id: int, titre: str, description: str,
                               intervenant_id: int | None, priorite: str = "critique",
                               date_prevue: str | None = None,
                               categorie: str = "urgente",
                               utilisateur_id: int | None = None) -> dict:
    """Crée une tâche ponctuelle urgente + son occurrence de planning."""
    from app.maintenance.taches import creer_tache

    tache_id = creer_tache({
        "machine_id": machine_id, "nom": titre, "categorie": categorie,
        "type_maintenance": "Urgence" if categorie == "urgente" else "Corrective",
        "frequence_type": "ponctuelle", "frequence_texte": "Intervention ponctuelle",
        "instructions": description, "priorite": priorite,
        "statut": "validee", "origine": "manuelle",
    }, etapes=[l.strip() for l in description.splitlines() if l.strip()] or [titre],
        utilisateur_id=utilisateur_id)
    planning_id = db.execute(
        "INSERT INTO planning (tache_id, machine_id, date_prevue, heure_prevue,"
        " intervenant_id, priorite) VALUES (?,?,?,?,?,?)",
        (tache_id, machine_id, date_prevue or date.today().isoformat(), "08:00",
         intervenant_id, priorite))
    return {"tache_id": tache_id, "planning_id": planning_id}
