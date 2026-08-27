"""Génération des alertes (calendrier, compteurs, anomalies)."""
from __future__ import annotations

from datetime import date, timedelta

from app.database import db
from app.maintenance.frequences import TYPE_COMPTEUR, frequence_depuis_tache

NIVEAUX = {"retard": "🔴", "aujourdhui": "🟠", "3jours": "🟡", "7jours": "🔵",
           "compteur": "⚠️", "anomalie": "🔴"}


def alertes_calendrier(aujourd_hui: date | None = None) -> list[dict]:
    j = aujourd_hui or date.today()
    limite = (j + timedelta(days=7)).isoformat()
    occurrences = db.query(
        "SELECT p.*, t.nom AS tache_nom, t.numero_fiche, m.nom AS machine_nom,"
        " u.nom AS intervenant_nom FROM planning p JOIN taches t ON t.id=p.tache_id"
        " JOIN machines m ON m.id=p.machine_id LEFT JOIN utilisateurs u ON u.id=p.intervenant_id"
        " WHERE p.statut IN ('planifiee','en_cours') AND p.date_prevue <= ?"
        " ORDER BY p.date_prevue", (limite,))
    alertes = []
    for o in occurrences:
        d = o["date_prevue"]
        delta = (date.fromisoformat(d) - j).days
        if delta < 0:
            niveau, message = "retard", f"Maintenance en retard de {abs(delta)} jour(s)"
        elif delta == 0:
            niveau, message = "aujourdhui", "Maintenance à réaliser aujourd'hui"
        elif delta <= 3:
            niveau, message = "3jours", f"Maintenance dans {delta} jour(s)"
        else:
            niveau, message = "7jours", f"Maintenance dans {delta} jours"
        alertes.append({
            "type": "calendrier", "niveau": niveau, "icone": NIVEAUX[niveau],
            "message": message, "planning_id": o["id"], "machine": o["machine_nom"],
            "tache": o["tache_nom"], "numero_fiche": o["numero_fiche"],
            "date_prevue": d, "intervenant": o["intervenant_nom"],
        })
    return alertes


def alertes_compteur(marge: float | None = None) -> list[dict]:
    param = db.query_one("SELECT valeur FROM parametres WHERE cle='alerte_compteur_avance'")
    seuil_alerte = marge if marge is not None else float((param or {}).get("valeur") or 50)
    alertes: list[dict] = []
    deja_traitees: set[int] = set()

    # 1) Échéances compteur figées dans le planning
    occurrences = db.query(
        "SELECT p.*, t.nom AS tache_nom, t.numero_fiche, t.compteur_id, t.frequence_unite,"
        " m.nom AS machine_nom FROM planning p JOIN taches t ON t.id = p.tache_id"
        " JOIN machines m ON m.id = p.machine_id"
        " WHERE p.seuil_compteur IS NOT NULL AND p.statut IN ('planifiee','en_cours')")
    unite_map = {"heures": "h", "metres": "m", "cycles": "cycles", "coupes": "coupes"}
    for o in occurrences:
        compteur = (db.query_one("SELECT * FROM compteurs WHERE id=?", (o["compteur_id"],))
                    if o.get("compteur_id") else
                    db.query_one("SELECT * FROM compteurs WHERE machine_id=? AND unite=? LIMIT 1",
                                 (o["machine_id"], unite_map.get(o["frequence_unite"] or "", ""))))
        if not compteur:
            continue
        restant = o["seuil_compteur"] - compteur["valeur_actuelle"]
        deja_traitees.add(o["tache_id"])
        if restant <= seuil_alerte:
            alertes.append({
                "type": "compteur", "niveau": "retard" if restant <= 0 else "compteur",
                "icone": "🔴" if restant <= 0 else "⚠️",
                "message": (f"Maintenance N° {o['numero_fiche'] or o['tache_id']} "
                            + (f"dépassée de {abs(restant):.0f} {compteur['unite']}"
                               if restant <= 0 else
                               f"dans {restant:.0f} {compteur['unite']}")),
                "tache_id": o["tache_id"], "planning_id": o["id"], "machine": o["machine_nom"],
                "tache": o["tache_nom"], "compteur": compteur["nom"],
                "seuil": o["seuil_compteur"], "valeur_actuelle": compteur["valeur_actuelle"],
            })

    # 2) Tâches compteur validées sans occurrence planifiée
    taches = db.query(
        "SELECT t.*, m.nom AS machine_nom FROM taches t JOIN machines m ON m.id=t.machine_id"
        " WHERE t.statut='validee' AND t.frequence_type='compteur'")
    for t in taches:
        if t["id"] in deja_traitees:
            continue
        freq = frequence_depuis_tache(t)
        if freq.type != TYPE_COMPTEUR or not freq.valeur:
            continue
        unite_map = {"heures": "h", "metres": "m", "cycles": "cycles", "coupes": "coupes"}
        compteur = (db.query_one("SELECT * FROM compteurs WHERE id=?", (t["compteur_id"],))
                    if t.get("compteur_id") else
                    db.query_one("SELECT * FROM compteurs WHERE machine_id=? AND unite=? LIMIT 1",
                                 (t["machine_id"], unite_map.get(freq.unite or "", ""))))
        if not compteur:
            continue
        base = t.get("derniere_valeur_compteur")
        base = base if base is not None else compteur["valeur_actuelle"]
        prochain = base + freq.valeur
        restant = prochain - compteur["valeur_actuelle"]
        if restant <= seuil_alerte:
            alertes.append({
                "type": "compteur", "niveau": "retard" if restant <= 0 else "compteur",
                "icone": "🔴" if restant <= 0 else "⚠️",
                "message": (f"Maintenance N° {t['numero_fiche'] or t['id']} "
                            + (f"dépassée de {abs(restant):.0f} {compteur['unite']}"
                               if restant <= 0 else
                               f"dans {restant:.0f} {compteur['unite']}")),
                "tache_id": t["id"], "machine": t["machine_nom"], "tache": t["nom"],
                "compteur": compteur["nom"], "seuil": prochain,
                "valeur_actuelle": compteur["valeur_actuelle"],
            })
    return alertes


def alertes_anomalies() -> list[dict]:
    anomalies = db.query(
        "SELECT a.*, m.nom AS machine_nom FROM anomalies a JOIN machines m ON m.id=a.machine_id"
        " WHERE a.etat IN ('ouverte','en_cours') ORDER BY"
        " CASE a.gravite WHEN 'critique' THEN 0 WHEN 'majeure' THEN 1 ELSE 2 END,"
        " a.date_detection")
    icones = {"critique": "🔴", "majeure": "🟠", "mineure": "🟡"}
    return [{
        "type": "anomalie", "niveau": a["gravite"], "icone": icones.get(a["gravite"], "🟡"),
        "message": f"Anomalie {a['gravite']} non résolue : {a['description'][:80]}",
        "anomalie_id": a["id"], "machine": a["machine_nom"], "etat": a["etat"],
    } for a in anomalies]


def toutes_les_alertes() -> list[dict]:
    ordre = {"retard": 0, "critique": 0, "aujourdhui": 1, "majeure": 1, "compteur": 2,
             "3jours": 3, "mineure": 4, "7jours": 5}
    alertes = alertes_calendrier() + alertes_compteur() + alertes_anomalies()
    return sorted(alertes, key=lambda a: ordre.get(a["niveau"], 9))


def tableau_de_bord(aujourd_hui: date | None = None) -> dict:
    j = (aujourd_hui or date.today())
    j_iso = j.isoformat()
    fin_semaine = (j + timedelta(days=7)).isoformat()
    un = lambda sql, p=(): (db.query_one(sql, p) or {}).get("n", 0)  # noqa: E731
    return {
        "en_retard": un("SELECT COUNT(*) n FROM planning WHERE statut IN ('planifiee','en_cours')"
                        " AND date_prevue < ?", (j_iso,)),
        "aujourdhui": un("SELECT COUNT(*) n FROM planning WHERE statut IN ('planifiee','en_cours')"
                         " AND date_prevue = ?", (j_iso,)),
        "cette_semaine": un("SELECT COUNT(*) n FROM planning WHERE statut IN ('planifiee','en_cours')"
                            " AND date_prevue BETWEEN ? AND ?", (j_iso, fin_semaine)),
        "realisees": un("SELECT COUNT(*) n FROM interventions WHERE resultat IS NOT NULL"
                        " AND resultat <> 'non_realisee'"),
        "anomalies_ouvertes": un("SELECT COUNT(*) n FROM anomalies WHERE etat IN ('ouverte','en_cours')"),
        "anomalies_critiques": un("SELECT COUNT(*) n FROM anomalies WHERE etat IN ('ouverte','en_cours')"
                                  " AND gravite='critique'"),
        "machines_en_service": un("SELECT COUNT(*) n FROM machines WHERE etat='en_service'"),
        "machines_en_maintenance": un("SELECT COUNT(*) n FROM machines WHERE etat='maintenance'"),
        "machines_en_panne": un("SELECT COUNT(*) n FROM machines WHERE etat='en_panne'"),
        "machines_total": un("SELECT COUNT(*) n FROM machines"),
        "taches_a_valider": un("SELECT COUNT(*) n FROM taches WHERE statut='proposee'"),
        "manuels": un("SELECT COUNT(*) n FROM manuels"),
    }
