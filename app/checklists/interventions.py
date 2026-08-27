"""Checklists et exécution des interventions."""
from __future__ import annotations

from datetime import date, datetime

from app.database import db
from app.planning import planificateur


def generer_checklist(tache_id: int) -> list[dict]:
    """Génère la checklist d'une tâche à partir de ses étapes (procédure du manuel)."""
    etapes = db.query("SELECT * FROM etapes WHERE tache_id = ? ORDER BY ordre", (tache_id,))
    if not etapes:
        tache = db.query_one("SELECT * FROM taches WHERE id = ?", (tache_id,))
        base = ["Vérifier les conditions de sécurité",
                (tache or {}).get("nom", "Réaliser l'opération"),
                "Effectuer le contrôle final"]
        return [{"ordre": i, "description": d} for i, d in enumerate(base, 1)]
    checklist = [{
        "ordre": e["ordre"], "etape_id": e["id"], "description": e["description"],
        "mesure_nom": e["mesure_nom"], "mesure_unite": e["mesure_unite"],
        "mesure_min": e["mesure_min"], "mesure_max": e["mesure_max"],
        "mesure_limite": e["mesure_limite"],
        "mesure_limite_type": e.get("mesure_limite_type") or "min",
    } for e in etapes]
    if not any("securite" in (c["description"] or "").lower() for c in checklist):
        checklist.insert(0, {"ordre": 0, "etape_id": None,
                             "description": "Vérifier les conditions de sécurité"})
    checklist.append({"ordre": len(checklist) + 1, "etape_id": None,
                      "description": "Effectuer le contrôle final"})
    for i, c in enumerate(checklist, start=1):
        c["ordre"] = i
    return checklist


def evaluer_mesure(valeur: float | None, mini: float | None, maxi: float | None,
                   limite: float | None, limite_type: str = "min") -> str | None:
    """Évalue une mesure par rapport aux seuils *issus du manuel* (jamais inventés).

    Retourne :
      - ``"conforme"``    : valeur dans la plage nominale et dans la limite ;
      - ``"hors_plage"``  : hors de la plage nominale mais limite d'usure respectée
        (intervention conforme avec observation) ;
      - ``"hors_limite"`` : limite d'usure/de sécurité franchie -> non conforme ;
      - ``None``          : aucune valeur saisie ou aucun seuil connu dans le manuel.

    Conventions de limite : « min » = la valeur ne doit pas descendre en dessous
    (épaisseur, rugosité) ; « max » = la valeur ne doit pas dépasser (jeu, température).
    """
    if valeur is None:
        return None
    if limite is not None:
        if limite_type == "max" and valeur > limite:
            return "hors_limite"
        if limite_type == "min" and valeur < limite:
            return "hors_limite"
    if mini is not None and maxi is not None:
        if mini <= valeur <= maxi:
            return "conforme"
        return "hors_plage" if limite is not None else "hors_limite"
    if mini is not None and maxi is None:
        if limite is None:
            # Une seule valeur de référence, sans limite : simple information
            return None
        return "conforme"
    return "conforme" if limite is not None else None


def demarrer_intervention(planning_id: int, intervenant_id: int | None) -> int:
    occ = db.query_one("SELECT * FROM planning WHERE id = ?", (planning_id,))
    if not occ:
        raise ValueError("Occurrence de planning introuvable")
    existante = db.query_one(
        "SELECT id FROM interventions WHERE planning_id = ? AND heure_fin IS NULL", (planning_id,))
    if existante:
        return existante["id"]
    intervention_id = db.execute(
        "INSERT INTO interventions (planning_id, tache_id, machine_id, intervenant_id,"
        " date_intervention, heure_debut) VALUES (?,?,?,?,?,?)",
        (planning_id, occ["tache_id"], occ["machine_id"],
         intervenant_id or occ.get("intervenant_id"), date.today().isoformat(),
         datetime.now().strftime("%H:%M")))
    lignes = [(intervention_id, c.get("etape_id"), c["ordre"], c["description"])
              for c in generer_checklist(occ["tache_id"])]
    db.executemany(
        "INSERT INTO checklist_resultats (intervention_id, etape_id, ordre, description)"
        " VALUES (?,?,?,?)", lignes)
    db.execute("UPDATE planning SET statut='en_cours' WHERE id = ?", (planning_id,))
    db.journaliser("intervention", intervention_id, "demarrage", "", intervenant_id)
    return intervention_id


def get_intervention(intervention_id: int) -> dict | None:
    inter = db.query_one(
        "SELECT i.*, t.nom AS tache_nom, t.numero_fiche, t.instructions, t.consigne_securite,"
        " t.securite_obligatoire, t.materiel, t.epi, t.duree_prevue, t.etat_machine_requis,"
        " m.nom AS machine_nom, u.nom AS intervenant_nom"
        " FROM interventions i LEFT JOIN taches t ON t.id = i.tache_id"
        " LEFT JOIN machines m ON m.id = i.machine_id"
        " LEFT JOIN utilisateurs u ON u.id = i.intervenant_id WHERE i.id = ?", (intervention_id,))
    if not inter:
        return None
    inter["checklist"] = db.query(
        "SELECT c.*, e.mesure_nom, e.mesure_unite, e.mesure_min, e.mesure_max, e.mesure_limite,"
        " e.mesure_limite_type FROM checklist_resultats c LEFT JOIN etapes e ON e.id = c.etape_id"
        " WHERE c.intervention_id = ? ORDER BY c.ordre", (intervention_id,))
    inter["photos"] = db.query(
        "SELECT * FROM pieces_jointes WHERE type_parent='intervention' AND parent_id = ?",
        (intervention_id,))
    inter["anomalies"] = db.query(
        "SELECT * FROM anomalies WHERE intervention_id = ?", (intervention_id,))
    return inter


def enregistrer_checklist(intervention_id: int, resultats: list[dict]) -> None:
    for r in resultats:
        mesure = db.query_one(
            "SELECT e.mesure_min, e.mesure_max, e.mesure_limite, e.mesure_limite_type"
            " FROM checklist_resultats c LEFT JOIN etapes e ON e.id = c.etape_id"
            " WHERE c.id = ?", (r["id"],)) or {}
        valeur = r.get("valeur_mesuree")
        valeur = float(valeur) if valeur not in (None, "") else None
        resultat_mesure = evaluer_mesure(
            valeur, mesure.get("mesure_min"), mesure.get("mesure_max"),
            mesure.get("mesure_limite"), mesure.get("mesure_limite_type") or "min")
        db.execute(
            "UPDATE checklist_resultats SET date_validation=datetime('now'),"
            " motif_non_realisation=COALESCE(?, motif_non_realisation),"
            " validee_par=COALESCE(?, validee_par) WHERE id=?",
            (r.get("motif_non_realisation"), r.get("validee_par"), r["id"]))
        db.execute(
            "UPDATE checklist_resultats SET etat=?, valeur_mesuree=?, resultat_mesure=?,"
            " commentaire=? WHERE id = ? AND intervention_id = ?",
            (r.get("etat", "non_realisee"), valeur, resultat_mesure,
             r.get("commentaire"), r["id"], intervention_id))


def cloturer_intervention(intervention_id: int, donnees: dict,
                          utilisateur_id: int | None = None) -> dict:
    """Clôture : résultat, durée réelle, replanification automatique."""
    inter = db.query_one("SELECT * FROM interventions WHERE id = ?", (intervention_id,))
    if not inter:
        raise ValueError("Intervention introuvable")
    if donnees.get("checklist"):
        enregistrer_checklist(intervention_id, donnees["checklist"])

    lignes = db.query("SELECT * FROM checklist_resultats WHERE intervention_id = ?",
                      (intervention_id,))
    resultat = donnees.get("resultat")
    if not resultat:
        if any(l["resultat_mesure"] == "hors_limite" for l in lignes):
            resultat = "non_conforme"
        elif any(l["etat"] == "anomalie" or l["resultat_mesure"] == "hors_plage"
                 for l in lignes):
            resultat = "conforme_observation"
        elif lignes and all(l["etat"] == "realisee" for l in lignes):
            resultat = "conforme"
        else:
            resultat = "non_realisee"

    heure_fin = donnees.get("heure_fin") or datetime.now().strftime("%H:%M")
    duree = donnees.get("duree_reelle") or _duree_minutes(inter.get("heure_debut"), heure_fin)
    valeur_compteur = donnees.get("valeur_compteur")
    db.execute(
        "UPDATE interventions SET heure_fin=?, duree_reelle=?, valeur_compteur=?, resultat=?,"
        " observations=?, signature=?, consigne_lue=?, motif_non_realisation=?,"
        " commentaire_non_realisation=? WHERE id = ?",
        (heure_fin, duree, valeur_compteur, resultat, donnees.get("observations"),
         donnees.get("signature"), 1 if donnees.get("consigne_lue") else 0,
         donnees.get("motif_non_realisation"), donnees.get("commentaire_non_realisation"),
         intervention_id))

    if valeur_compteur and inter.get("machine_id"):
        _maj_compteur_principal(inter["machine_id"], float(valeur_compteur), utilisateur_id)

    statut_planning = "realisee" if resultat != "non_realisee" else "non_realisee"
    prochaine = None
    if inter.get("planning_id"):
        db.execute("UPDATE planning SET statut=? WHERE id = ?",
                   (statut_planning, inter["planning_id"]))
        if resultat != "non_realisee":
            prochaine = planificateur.replanifier_apres_intervention(
                inter["planning_id"], date.today(),
                float(valeur_compteur) if valeur_compteur else None)
    db.journaliser("intervention", intervention_id, "cloture", resultat, utilisateur_id)
    _notifier_cloture(intervention_id, resultat, donnees, utilisateur_id)
    if inter.get("planning_id"):
        occ = db.query_one("SELECT ordre_travail_id FROM planning WHERE id = ?",
                           (inter["planning_id"],))
        if occ and occ.get("ordre_travail_id"):
            from app.methodes.bureau import rafraichir_statut_ot
            rafraichir_statut_ot(occ["ordre_travail_id"])
    return {"intervention_id": intervention_id, "resultat": resultat,
            "prochaine_occurrence": prochaine}


def _notifier_cloture(intervention_id: int, resultat: str, donnees: dict,
                      utilisateur_id: int | None) -> None:
    """Le bureau des méthodes voit immédiatement le résultat de l'intervention (§32, §34)."""
    from app.notifications import service as notifications

    detail = db.query_one(
        "SELECT i.duree_reelle, t.code_gamme, t.nom AS tache_nom, t.duree_prevue,"
        " t.duree_interne, m.nom AS machine_nom, u.nom AS intervenant_nom"
        " FROM interventions i LEFT JOIN taches t ON t.id = i.tache_id"
        " JOIN machines m ON m.id = i.machine_id"
        " LEFT JOIN utilisateurs u ON u.id = i.intervenant_id WHERE i.id = ?",
        (intervention_id,)) or {}
    libelles = {"conforme": "conforme", "conforme_observation": "conforme avec observation",
                "non_conforme": "NON CONFORME", "non_realisee": "non réalisée"}
    prevu = int(detail.get("duree_interne") or detail.get("duree_prevue") or 0)
    reel = int(detail.get("duree_reelle") or 0)
    notifications.notifier_methodes(
        "intervention_terminee",
        f"Intervention terminée : {detail.get('code_gamme') or ''} {detail.get('tache_nom') or ''}",
        f"{detail.get('machine_nom') or ''} — {detail.get('intervenant_nom') or ''} :"
        f" {libelles.get(resultat, resultat)}. Temps prévu {prevu} min / réel {reel} min.",
        lien="/historique", objet_type="intervention", objet_id=intervention_id,
        emetteur_id=utilisateur_id)
    if donnees.get("motif_non_realisation"):
        notifications.notifier_methodes(
            "tache_non_realisee",
            f"Tâche non réalisée : {detail.get('tache_nom') or ''}",
            f"Motif : {donnees.get('motif_non_realisation')} — "
            f"{donnees.get('commentaire_non_realisation') or ''}",
            lien="/planning", objet_type="intervention", objet_id=intervention_id,
            emetteur_id=utilisateur_id)


def valider_par_responsable(intervention_id: int, utilisateur_id: int | None) -> None:
    db.execute(
        "UPDATE interventions SET valide_responsable=1, validee_par=?,"
        " date_validation=datetime('now') WHERE id = ?", (utilisateur_id, intervention_id))
    db.journaliser("intervention", intervention_id, "validation_responsable", "", utilisateur_id)


def _duree_minutes(debut: str | None, fin: str | None) -> int | None:
    if not debut or not fin:
        return None
    try:
        h1, m1 = (int(x) for x in debut.split(":")[:2])
        h2, m2 = (int(x) for x in fin.split(":")[:2])
        return max(0, (h2 * 60 + m2) - (h1 * 60 + m1))
    except ValueError:
        return None


def _maj_compteur_principal(machine_id: int, valeur: float, utilisateur_id: int | None) -> None:
    compteur = db.query_one(
        "SELECT * FROM compteurs WHERE machine_id = ? ORDER BY id LIMIT 1", (machine_id,))
    if not compteur:
        return
    db.execute("UPDATE compteurs SET valeur_actuelle=?, date_maj=datetime('now') WHERE id=?",
               (valeur, compteur["id"]))
    db.execute("INSERT INTO releves_compteur (compteur_id, valeur, utilisateur_id) VALUES (?,?,?)",
               (compteur["id"], valeur, utilisateur_id))


def historique(machine_id: int | None = None, tache_id: int | None = None,
               intervenant_id: int | None = None, limite: int = 200) -> list[dict]:
    sql = ("SELECT i.*, t.nom AS tache_nom, t.numero_fiche, m.nom AS machine_nom,"
           " u.nom AS intervenant_nom FROM interventions i"
           " LEFT JOIN taches t ON t.id = i.tache_id"
           " LEFT JOIN machines m ON m.id = i.machine_id"
           " LEFT JOIN utilisateurs u ON u.id = i.intervenant_id WHERE 1=1")
    params: list = []
    if machine_id:
        sql += " AND i.machine_id = ?"
        params.append(machine_id)
    if tache_id:
        sql += " AND i.tache_id = ?"
        params.append(tache_id)
    if intervenant_id:
        sql += " AND i.intervenant_id = ?"
        params.append(intervenant_id)
    sql += " ORDER BY i.date_intervention DESC, i.id DESC LIMIT ?"
    params.append(limite)
    return db.query(sql, params)
