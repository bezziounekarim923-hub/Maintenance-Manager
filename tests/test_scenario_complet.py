"""Scénario d'acceptation du cahier des charges (§55) — 37 étapes de bout en bout.

Ce test rejoue, sans donnée simulée, l'enchaînement complet imposé au chapitre 56 :
MANUEL → ANALYSE → VALIDATION → GAMME → PLAN → PLANIFICATION → ORDRE DE TRAVAIL →
TECHNICIEN → CHECKLIST → INTERVENTION → MESURES → ANOMALIE → CLÔTURE → HISTORIQUE →
KPI → RAPPORT.

Chaque étape vérifie que la donnée est réellement enregistrée puis relue par le module
suivant, et que les permissions sont appliquées.
"""
from datetime import date, timedelta

import pytest

AUJOURDHUI = date.today().isoformat()
DEMAIN = (date.today() + timedelta(days=1)).isoformat()


@pytest.fixture(scope="module")
def scenario(tmp_path_factory):
    """Deux sessions distinctes : le bureau des méthodes et le technicien."""
    from fastapi.testclient import TestClient

    from app.api.serveur import app
    from outils import generer_manuels_test as g

    dossier = tmp_path_factory.mktemp("scenario")
    ancien, g.DOSSIER = g.DOSSIER, dossier
    try:
        manuel = g.plan_tableau()
    finally:
        g.DOSSIER = ancien

    with TestClient(app) as methodes, TestClient(app) as technicien:
        methodes.post("/api/connexion",
                      json={"identifiant": "admin", "mot_de_passe": "admin"})
        yield {"methodes": methodes, "technicien": technicien, "manuel": manuel}


def test_scenario_complet(scenario):
    m = scenario["methodes"]          # bureau des méthodes / administrateur
    t = scenario["technicien"]        # poste du technicien
    etat = {}

    # ---------------------------------------------------------------- #
    # Étapes 1 à 3 — Administrateur : compte technicien et connexion
    # ---------------------------------------------------------------- #
    # 1. L'administrateur crée le compte du technicien avec ses habilitations (§19)
    r = m.post("/api/utilisateurs", json={
        "nom": "Rachid Benali", "identifiant": "rachid", "mot_de_passe": "1234",
        "role": "intervenant", "matricule": "T-104", "service": "Maintenance",
        "atelier": "Découpe", "habilitations": "Habilitation électrique BR ; consignation",
        "disponibilite": "disponible"})
    assert r.status_code == 200
    etat["technicien_id"] = r.json()["id"]

    # 2. Le technicien se connecte depuis son propre PC (base centrale partagée, §1)
    r = t.post("/api/connexion", json={"identifiant": "rachid", "mot_de_passe": "1234"})
    assert r.status_code == 200
    assert r.json()["role"] == "intervenant"

    # 3. Son espace est vide tant que rien ne lui a été attribué
    assert t.get("/api/mes-interventions").json() == []

    # ---------------------------------------------------------------- #
    # Étapes 4 à 6 — Fiche machine, criticité et compteur (§5, §6)
    # ---------------------------------------------------------------- #
    # 4. Création de la fiche machine complète
    r = m.post("/api/machines", json={
        "nom": "Presse hydraulique PH-200", "code": "M-PH200", "designation": "Presse 200 T",
        "reference": "PH200", "marque": "HydroTech", "modele": "200T",
        "numero_serie": "SN-88421", "numero_interne": "INV-2019-77", "fabricant": "HydroTech",
        "site": "Usine de Sétif", "atelier": "Découpe", "ligne_production": "Ligne 2",
        "localisation": "Hall B, poste 4", "criticite": "critique",
        "date_mise_en_service": "2019-05-12", "etat": "en_service"})
    assert r.status_code == 200
    etat["machine_id"] = r.json()["id"]

    # 5. La fiche est bien relue depuis la base centrale
    machine = m.get(f"/api/machines/{etat['machine_id']}").json()
    assert machine["criticite"] == "critique"
    assert machine["localisation"] == "Hall B, poste 4"

    # 6. Ajout d'un compteur horaire (§6)
    r = m.post(f"/api/machines/{etat['machine_id']}/compteurs",
               json={"nom": "Heures de fonctionnement", "unite": "h", "valeur_actuelle": 7500})
    etat["compteur_id"] = r.json()["id"]

    # ---------------------------------------------------------------- #
    # Étapes 7 à 10 — Manuel, analyse automatique, traçabilité (§7, §8, §10, §47)
    # ---------------------------------------------------------------- #
    # 7. Import du manuel constructeur en PDF
    with open(scenario["manuel"], "rb") as f:
        r = m.post("/api/manuels",
                   files={"fichier": ("manuel_PH200_V1.pdf", f, "application/pdf")},
                   data={"machine_id": str(etat["machine_id"]),
                         "nom": "Manuel constructeur PH-200", "fabricant": "HydroTech",
                         "version": "V1"})
    assert r.status_code == 200
    etat["manuel_id"] = r.json()["id"]
    assert r.json()["nb_pages"] >= 1

    # 8. Le PDF est conservé sur le serveur et reste consultable (§7)
    assert m.get(f"/api/manuels/{etat['manuel_id']}/fichier").status_code == 200

    # 9. L'analyse automatique propose des tâches, elle n'en valide aucune (§47, §48)
    analyse = m.post(f"/api/manuels/{etat['manuel_id']}/analyser").json()
    assert analyse["nb_taches"] >= 5
    # 10. Chaque proposition cite sa source dans le manuel (§10)
    assert any(tache.get("page_source") for tache in analyse["taches"])
    assert all(tache.get("origine", "constructeur") == "constructeur"
               for tache in analyse["taches"])

    # ---------------------------------------------------------------- #
    # Étapes 11 à 14 — Validation humaine obligatoire (§9)
    # ---------------------------------------------------------------- #
    # 11. Les propositions sont enregistrées au statut « proposée »
    r = m.post(f"/api/manuels/{etat['manuel_id']}/taches",
               json={"machine_id": etat["machine_id"], "taches": analyse["taches"]})
    assert r.json()["nb"] == analyse["nb_taches"]
    proposees = [x for x in m.get("/api/taches?statut=proposee").json()
                 if x["machine_id"] == etat["machine_id"]]
    assert len(proposees) == analyse["nb_taches"]

    # 12. Rien n'est planifié tant que l'humain n'a pas validé
    assert [o for o in m.get("/api/planning").json()
            if o["machine_id"] == etat["machine_id"]] == []

    # 13. Le bureau des méthodes complète une gamme avant validation (§9 « modifier »)
    cible = proposees[0]
    r = m.put(f"/api/taches/{cible['id']}", json={
        "duree_interne": 45, "justification": "Temps constaté sur nos 3 dernières campagnes",
        "epi": "Gants, lunettes, chaussures de sécurité",
        "etat_machine_requis": "Machine à l'arrêt et consignée",
        "consigne_securite": "Consigner l'énergie hydraulique et poser le cadenas.",
        "nb_intervenants": 1})
    assert r.status_code == 200

    # 14. Validation : les gammes reçoivent un code et sont planifiées (§12)
    ids = [x["id"] for x in proposees]
    r = m.post("/api/taches/valider", json={"ids": ids, "planifier": True})
    assert r.json()["validees"] == len(ids)
    assert r.json()["planifiees"] >= 1
    gammes = [x for x in m.get("/api/taches?statut=validee").json()
              if x["machine_id"] == etat["machine_id"]]
    assert all(x["code_gamme"] and x["code_gamme"].startswith("GM-") for x in gammes)

    # ---------------------------------------------------------------- #
    # Étapes 15 à 17 — La donnée constructeur n'est jamais écrasée (§10)
    # ---------------------------------------------------------------- #
    gamme = m.get(f"/api/taches/{cible['id']}").json()
    # 15. Le temps interne remplace le temps retenu…
    assert gamme["duree_interne"] == 45
    # 16. …mais la valeur du constructeur reste lisible
    assert gamme["duree_prevue"] == cible["duree_prevue"]
    # 17. …et la règle interne est justifiée
    assert "campagnes" in (gamme["justification"] or "")

    # ---------------------------------------------------------------- #
    # Étapes 18 à 20 — Compétences, charge et arrêt machine (§17 à §20)
    # ---------------------------------------------------------------- #
    # 18. Le technicien reçoit une compétence sur la gamme
    r = m.put(f"/api/utilisateurs/{etat['technicien_id']}/competences",
              json={"competences": [{"tache_id": g["id"], "niveau": "confirme"}
                                    for g in gammes]})
    assert r.status_code == 200

    # 19. Déclaration d'un arrêt machine planifié
    r = m.post("/api/arrets", json={
        "machine_id": etat["machine_id"], "type_arret": "planifie", "date_arret": DEMAIN,
        "heure_debut": "08:00", "heure_fin": "16:00",
        "libelle": "Arrêt hebdomadaire de production"})
    assert r.status_code == 200
    etat["arret_id"] = r.json()["id"]

    # 20. L'outil propose les tâches réalisables pendant cet arrêt (§18)
    prepa = m.get(f"/api/arrets/{etat['arret_id']}/taches-realisables").json()
    assert prepa["duree_disponible"] == 480
    realisables = [x for x in prepa["taches"] if x["tient_dans_arret"]]
    assert realisables

    # ---------------------------------------------------------------- #
    # Étapes 21 à 23 — Ordre de travail et transmission automatique (§21, §22)
    # ---------------------------------------------------------------- #
    # 21. Création de l'ordre de travail multi-gammes
    planning_ids = [x["planning_id"] for x in realisables[:3]]
    r = m.post("/api/ordres-travail", json={
        "machine_id": etat["machine_id"], "arret_id": etat["arret_id"],
        "date_prevue": DEMAIN, "heure_debut": "08:00", "heure_fin": "12:00",
        "responsable_id": etat["technicien_id"], "planning_ids": planning_ids,
        "consignes": "Consigner la presse avant toute intervention."})
    assert r.status_code == 200
    ot = r.json()
    etat["ot_id"] = ot["id"]
    # 22. Le numéro respecte le format imposé OT-AAAA-NNNNN
    assert ot["numero"].startswith(f"OT-{date.today().year}-")
    assert len(ot["numero"]) == 13
    assert len(ot["lignes"]) == len(planning_ids)

    # 23. Le technicien voit l'OT immédiatement, sans aucun envoi manuel de fichier (§22)
    mes_ot = t.get("/api/mes-interventions").json()
    assert [x["numero"] for x in mes_ot] == [ot["numero"]]
    assert mes_ot[0]["nb_taches"] == len(planning_ids)

    # ---------------------------------------------------------------- #
    # Étape 24 — Notification de l'attribution (§34)
    # ---------------------------------------------------------------- #
    notifs = t.get("/api/notifications").json()
    assert notifs["non_lues"] >= 1
    assert any(n["type"] == "ot_attribue" and ot["numero"] in n["titre"]
               for n in notifs["notifications"])

    # ---------------------------------------------------------------- #
    # Étape 25 — Le technicien ne voit que ses propres travaux (§2, §45)
    # ---------------------------------------------------------------- #
    assert t.get("/api/utilisateurs").status_code == 403
    assert t.get("/api/kpi").status_code == 403
    assert t.post("/api/machines", json={"nom": "Machine pirate"}).status_code == 403
    assert t.get("/api/mon-planning").status_code == 200

    # ---------------------------------------------------------------- #
    # Étapes 26 à 30 — Exécution : checklist, mesures, photo, anomalie (§24 à §28)
    # ---------------------------------------------------------------- #
    detail_ot = t.get(f"/api/ordres-travail/{etat['ot_id']}").json()
    ligne = detail_ot["lignes"][0]

    # 26. Le technicien démarre la première opération
    r = t.post("/api/interventions/demarrer", json={"planning_id": ligne["planning_id"]})
    assert r.status_code == 200
    etat["intervention_id"] = r.json()["id"]

    # 27. La checklist de la gamme est présentée avec ses étapes numérotées (§12, §25)
    inter = t.get(f"/api/interventions/{etat['intervention_id']}").json()
    assert inter["checklist"]
    assert inter["checklist"][0]["ordre"] == 1

    # 28. Saisie des points de contrôle et des mesures (§14)
    checklist = [{"id": c["id"], "etat": "ok", "valeur_mesuree": c.get("valeur_cible"),
                  "observation": ""} for c in inter["checklist"]]
    r = t.post(f"/api/interventions/{etat['intervention_id']}/enregistrer",
               json={"checklist": checklist, "observations": "Contrôles réalisés",
                     "valeur_compteur": 7620})
    assert r.status_code == 200

    # 29. Une photo est jointe à l'intervention (§28)
    r = t.post(f"/api/interventions/{etat['intervention_id']}/photo",
               files={"fichier": ("apres.png", _png(), "image/png")})
    assert r.status_code == 200

    # 30. Déclaration d'une anomalie critique avec photo (§27, §28)
    r = t.post("/api/anomalies", json={
        "machine_id": etat["machine_id"], "tache_id": ligne["tache_id"],
        "intervention_id": etat["intervention_id"], "composant": "Flexible hydraulique",
        "description": "Suintement d'huile au raccord haute pression",
        "gravite": "critique", "etat": "ouverte"})
    assert r.status_code == 200
    etat["anomalie_id"] = r.json()["id"]
    assert t.post(f"/api/anomalies/{etat['anomalie_id']}/photo",
                  files={"fichier": ("fuite.png", _png(), "image/png")}).status_code == 200

    # ---------------------------------------------------------------- #
    # Étape 31 — Le bureau des méthodes est alerté de l'anomalie critique (§34)
    # ---------------------------------------------------------------- #
    notifs_m = m.get("/api/notifications").json()["notifications"]
    assert any(n["type"] == "anomalie_critique" and n["gravite"] == "critique"
               for n in notifs_m)

    # ---------------------------------------------------------------- #
    # Étapes 32 et 33 — Clôture, temps prévu/réel et prochaine échéance (§29, §32)
    # ---------------------------------------------------------------- #
    # 32. Clôture de l'intervention
    r = t.post(f"/api/interventions/{etat['intervention_id']}/cloturer", json={
        "resultat": "conforme_observation", "duree_reelle": 55,
        "observations": "Contrôles conformes, une anomalie déclarée.",
        "signature": "Rachid Benali", "consigne_lue": True, "valeur_compteur": 7620})
    assert r.status_code == 200
    cloture = r.json()
    assert cloture["resultat"] == "conforme_observation"

    # 33. La prochaine échéance est calculée automatiquement
    assert cloture["prochaine_occurrence"] is not None
    suivante = m.get("/api/planning").json()
    assert any(o["tache_id"] == ligne["tache_id"] and o["date_prevue"] > AUJOURDHUI
               for o in suivante)

    # ---------------------------------------------------------------- #
    # Étape 34 — Tâche non réalisée : motif fermé + commentaire obligatoire (§26)
    # ---------------------------------------------------------------- #
    autre = detail_ot["lignes"][1]
    motifs = [x["code"] for x in t.get("/api/motifs-non-realisation").json()]
    assert "piece_indisponible" in motifs
    # Un motif hors liste est refusé
    assert t.post(f"/api/planning/{autre['planning_id']}/non-realisee",
                  json={"motif": "pas_envie", "commentaire": "..."}).status_code == 400
    # Le commentaire est obligatoire
    assert t.post(f"/api/planning/{autre['planning_id']}/non-realisee",
                  json={"motif": "piece_indisponible", "commentaire": " "}).status_code == 400
    r = t.post(f"/api/planning/{autre['planning_id']}/non-realisee", json={
        "motif": "piece_indisponible",
        "commentaire": "Joint torique 40x3 absent du magasin, commande en cours."})
    assert r.status_code == 200
    assert r.json()["statut"] == "non_realisee"
    assert r.json()["motif_non_realisation"] == "piece_indisponible"

    # ---------------------------------------------------------------- #
    # Étape 35 — Replanification par le bureau des méthodes (§35)
    # ---------------------------------------------------------------- #
    nouvelle_date = (date.today() + timedelta(days=10)).isoformat()
    r = m.post(f"/api/planning/{autre['planning_id']}/reporter", json={
        "nouvelle_date": nouvelle_date, "motif": "piece_indisponible",
        "commentaire": "Replanifié après réception de la pièce"})
    assert r.status_code == 200
    reports = m.get("/api/reports").json()
    report = next(x for x in reports if x["id"] == autre["planning_id"])
    assert report["date_prevue"] == nouvelle_date
    assert report["date_initiale"] and report["date_initiale"] != nouvelle_date
    assert report["motif_report"] == "piece_indisponible"

    # ---------------------------------------------------------------- #
    # Étape 36 — Historique, KPI et audit (§31, §37, §42)
    # ---------------------------------------------------------------- #
    historique = t.get("/api/mon-historique").json()
    assert any(x["id"] == etat["intervention_id"] for x in historique)

    kpi = m.get("/api/kpi").json()
    assert kpi["preventif"]["realisees"] >= 1
    assert kpi["anomalies"]["total"] >= 1

    ecarts = m.get("/api/ecarts-temps").json()
    assert any(x["tache_id"] == ligne["tache_id"] for x in ecarts["par_gamme"])
    assert ecarts["total_reel"] >= 55

    audit = m.get("/api/audit").json()
    actions = {(x["type_objet"], x["action"]) for x in audit}
    assert ("ordre_travail", "creation") in actions
    assert ("planning", "report") in actions
    assert ("planning", "non_realisee") in actions
    assert ("intervention", "cloture") in actions
    # Le technicien n'a pas accès au journal d'audit
    assert t.get("/api/audit").status_code == 403

    # ---------------------------------------------------------------- #
    # Étape 37 — Rapports et impressions (§38, §39)
    # ---------------------------------------------------------------- #
    rapport = m.get("/api/rapports/anomalies").json()
    assert rapport["critiques"] >= 1
    assert set(rapport) >= {"critiques", "hautes", "moyennes", "faibles"}

    pdf_ot = m.get(f"/api/export/ordre-travail/{etat['ot_id']}")
    assert pdf_ot.status_code == 200 and pdf_ot.content[:4] == b"%PDF"
    pdf_inter = m.get(f"/api/export/intervention/{etat['intervention_id']}")
    assert pdf_inter.status_code == 200 and pdf_inter.content[:4] == b"%PDF"
    pdf_machine = m.get(f"/api/export/machine/{etat['machine_id']}")
    assert pdf_machine.status_code == 200 and pdf_machine.content[:4] == b"%PDF"


def _png() -> bytes:
    """Plus petit PNG valide possible, pour tester le stockage des photos."""
    import base64
    return base64.b64decode(
        "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmM"
        "IQAAAABJRU5ErkJggg==")
