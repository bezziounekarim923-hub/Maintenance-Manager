"""Cycle complet sur une tâche à compteur, depuis un plan de maintenance en tableau.

manuel PDF -> analyse -> validation -> planning (seuil compteur) -> checklist
-> intervention avec mesure hors limite -> non conforme -> anomalie -> historique
-> prochaine échéance calculée sur le compteur.
"""
from datetime import date

import pytest


@pytest.fixture(scope="module")
def plan_tableau(tmp_path_factory):
    from outils import generer_manuels_test as g

    dossier = tmp_path_factory.mktemp("plan")
    ancien, g.DOSSIER = g.DOSSIER, dossier
    try:
        return g.plan_tableau()
    finally:
        g.DOSSIER = ancien


def test_cycle_compteur_et_mesure(client, plan_tableau):
    # 1. Machine + compteur heures à 7500 h
    machine_id = client.post("/api/machines", json={
        "nom": "MASTER 500", "reference": "M500", "site": "Usine 1",
        "atelier": "Découpe", "etat": "en_service"}).json()["id"]
    compteur_id = client.post(f"/api/machines/{machine_id}/compteurs", json={
        "nom": "Heures", "unite": "h", "valeur_actuelle": 7500}).json()["id"]

    # 2. Import + analyse du plan de maintenance en tableau
    with open(plan_tableau, "rb") as f:
        manuel_id = client.post(
            "/api/manuels",
            files={"fichier": ("plan_maintenance_tableau.pdf", f, "application/pdf")},
            data={"machine_id": str(machine_id), "nom": "Plan de maintenance",
                  "version": "V1"}).json()["id"]
    analyse = client.post(f"/api/manuels/{manuel_id}/analyser").json()
    assert analyse["methode"] == "tableau"
    assert analyse["nb_taches"] == 10

    # 3. Enregistrement des propositions, puis validation par le responsable
    client.post(f"/api/manuels/{manuel_id}/taches",
                json={"machine_id": machine_id, "taches": analyse["taches"]})
    proposees = [t for t in client.get("/api/taches?statut=proposee").json()
                 if t["machine_id"] == machine_id]
    assert len(proposees) == 10
    # Traçabilité : manuel + page + n° de fiche
    for tache in proposees:
        assert tache["manuel_id"] == manuel_id
        assert tache["page_source"]
        assert tache["numero_fiche"]

    reponse = client.post("/api/taches/valider",
                          json={"ids": [t["id"] for t in proposees], "planifier": True})
    assert reponse.json()["validees"] == 10

    # 4. Planning : la tâche « 1500 heures » vise le seuil 9000 h
    planning = client.get("/api/planning").json()
    filtre = next(t for t in proposees if t["numero_fiche"] == "60")   # filtre hydraulique
    occ = next(o for o in planning if o["tache_id"] == filtre["id"])
    assert occ["seuil_compteur"] == 9000

    # La tâche conditionnelle (n° 90) n'est jamais planifiée automatiquement
    conditionnelle = next(t for t in proposees if t["numero_fiche"] == "90")
    assert not [o for o in planning if o["tache_id"] == conditionnelle["id"]]

    # 5. Checklist issue de la procédure du manuel
    intervention_id = client.post("/api/interventions/demarrer",
                                  json={"planning_id": occ["id"]}).json()["id"]
    checklist = client.get(f"/api/interventions/{intervention_id}").json()["checklist"]
    descriptions = [c["description"] for c in checklist]
    # Les étapes de la procédure du manuel, dans l'ordre, encadrées par les
    # étapes de sécurité ajoutées systématiquement.
    procedure = ["Dépressuriser le circuit", "Déposer le filtre usagé",
                 "Monter le filtre neuf", "Contrôler l'absence de fuite"]
    positions = [descriptions.index(e) for e in procedure]
    assert positions == sorted(positions)
    assert descriptions[0].lower().startswith("vérifier les conditions de sécurité")

    # 6. Clôture avec compteur relevé à 9010 h
    resultats = [{"id": c["id"], "etat": "realisee"} for c in checklist]
    cloture = client.post(f"/api/interventions/{intervention_id}/cloturer", json={
        "checklist": resultats, "observations": "Filtre remplacé", "signature": "Karim",
        "valeur_compteur": 9010, "consigne_lue": True}).json()
    assert cloture["resultat"] == "conforme"

    # 7. Prochaine échéance : compteur relevé lors de l'intervention + 1500 h
    suivante = next(o for o in client.get("/api/planning").json()
                    if o["tache_id"] == filtre["id"] and o["statut"] == "planifiee")
    assert suivante["seuil_compteur"] == 9010 + 1500

    # 8. Historique inaltérable
    historique = client.get(f"/api/historique?machine_id={machine_id}").json()
    assert len(historique) == 1
    assert historique[0]["resultat"] == "conforme"

    # 9. Mesure hors limite sur la tâche de rugosité -> non conforme + anomalie
    rugosite = next(t for t in proposees if t["numero_fiche"] == "70")
    occ_rug = next(o for o in client.get("/api/planning").json()
                   if o["tache_id"] == rugosite["id"])
    inter2 = client.post("/api/interventions/demarrer",
                         json={"planning_id": occ_rug["id"]}).json()["id"]
    checklist2 = client.get(f"/api/interventions/{inter2}").json()["checklist"]
    etape_mesure = next(c for c in checklist2 if c["mesure_nom"])
    assert etape_mesure["mesure_unite"] == "µm"
    assert etape_mesure["mesure_min"] == 10.0 and etape_mesure["mesure_max"] == 12.0
    assert etape_mesure["mesure_limite"] == 6.0
    assert etape_mesure["mesure_limite_type"] == "min"

    resultats2 = []
    for c in checklist2:
        ligne = {"id": c["id"], "etat": "realisee"}
        if c["id"] == etape_mesure["id"]:
            ligne.update({"valeur_mesuree": 4.5, "etat": "anomalie"})   # sous la limite
        resultats2.append(ligne)
    cloture2 = client.post(f"/api/interventions/{inter2}/cloturer", json={
        "checklist": resultats2, "observations": "Rouleau usé", "signature": "Karim",
        "consigne_lue": True}).json()
    assert cloture2["resultat"] == "non_conforme"

    detail = client.get(f"/api/interventions/{inter2}").json()
    ligne_mesure = next(c for c in detail["checklist"] if c["etape_id"] == etape_mesure["etape_id"]) \
        if "etape_id" in checklist2[0] else next(c for c in detail["checklist"]
                                                 if c["valeur_mesuree"] is not None)
    assert ligne_mesure["resultat_mesure"] == "hors_limite"

    anomalie_id = client.post("/api/anomalies", json={
        "machine_id": machine_id, "tache_id": rugosite["id"], "intervention_id": inter2,
        "composant": "Rouleau supérieur", "description": "Rugosité 4,5 µm < limite 6 µm",
        "gravite": "critique", "action_corrective": "Remplacer le rouleau"}).json()["id"]

    alertes = client.get("/api/alertes").json()
    assert any(a["type"] == "anomalie" for a in alertes)

    # 10. Historique complet et export PDF de la fiche machine
    historique = client.get(f"/api/historique?machine_id={machine_id}").json()
    assert len(historique) == 2
    assert {h["resultat"] for h in historique} == {"conforme", "non_conforme"}

    export = client.get(f"/api/export/machine/{machine_id}")
    assert export.status_code == 200 and export.content[:4] == b"%PDF"

    client.put(f"/api/anomalies/{anomalie_id}", json={"etat": "resolue"})
    assert any(a["id"] == anomalie_id
               for a in client.get("/api/anomalies?etat=resolue").json())


def test_mesure_conforme_dans_la_plage(client):
    from app.checklists.interventions import evaluer_mesure

    assert evaluer_mesure(11.0, 10.0, 12.0, 6.0, "min") == "conforme"
    assert evaluer_mesure(8.0, 10.0, 12.0, 6.0, "min") == "hors_plage"
    assert evaluer_mesure(0.3, 0.2, 0.5, 0.8, "max") == "conforme"
    assert evaluer_mesure(4.0, 10.0, 12.0, 6.0, "min") == "hors_limite"
    assert evaluer_mesure(0.9, 0.2, 0.5, 0.8, "max") == "hors_limite"
    assert evaluer_mesure(None, 10.0, 12.0, 6.0, "min") is None


def test_pas_de_planification_sans_validation(client, plan_tableau):
    """Une tâche proposée mais non validée ne doit jamais apparaître au planning."""
    machine_id = client.post("/api/machines", json={
        "nom": "MASTER 600", "reference": "M600", "etat": "en_service"}).json()["id"]
    with open(plan_tableau, "rb") as f:
        manuel_id = client.post(
            "/api/manuels", files={"fichier": ("plan.pdf", f, "application/pdf")},
            data={"machine_id": str(machine_id), "nom": "Plan", "version": "V1"}).json()["id"]
    analyse = client.post(f"/api/manuels/{manuel_id}/analyser").json()
    client.post(f"/api/manuels/{manuel_id}/taches",
                json={"machine_id": machine_id, "taches": analyse["taches"]})

    planning = [o for o in client.get("/api/planning").json()
                if o["machine_id"] == machine_id]
    assert planning == []
    assert date.today()  # garde-fou de lisibilité
