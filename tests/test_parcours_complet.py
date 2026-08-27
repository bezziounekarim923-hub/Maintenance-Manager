"""Test de bout en bout : machine -> manuel -> analyse -> validation -> planning
-> checklist -> intervention -> anomalie -> historique -> rapports -> PDF."""
from datetime import date, timedelta


def test_parcours_complet(client, manuel_exemple):
    # 1. Machine
    r = client.post("/api/machines", json={
        "nom": "MASTER 400.0", "reference": "M400", "marque": "MasterTech",
        "modele": "400.0", "site": "Usine 1", "atelier": "Découpe", "etat": "en_service"})
    assert r.status_code == 200
    machine_id = r.json()["id"]

    # Compteur heures
    r = client.post(f"/api/machines/{machine_id}/compteurs",
                    json={"nom": "Heures de fonctionnement", "unite": "h",
                          "valeur_actuelle": 8450})
    compteur_id = r.json()["id"]

    # 2. Import du manuel
    with open(manuel_exemple, "rb") as f:
        r = client.post("/api/manuels",
                        files={"fichier": ("manuel_master_400.pdf", f, "application/pdf")},
                        data={"machine_id": str(machine_id), "nom": "Manuel MASTER 400.0",
                              "fabricant": "MasterTech", "version": "V1"})
    assert r.status_code == 200
    manuel_id = r.json()["id"]
    assert r.json()["nb_pages"] >= 8

    # 3. Analyse
    r = client.post(f"/api/manuels/{manuel_id}/analyser")
    analyse = r.json()
    assert analyse["nb_taches"] >= 8

    # 4. Enregistrement des propositions (statut « proposée »)
    r = client.post(f"/api/manuels/{manuel_id}/taches",
                    json={"machine_id": machine_id, "taches": analyse["taches"]})
    assert r.json()["nb"] == analyse["nb_taches"]
    proposees = [t for t in client.get("/api/taches?statut=proposee").json()
                 if t["machine_id"] == machine_id]
    assert len(proposees) == analyse["nb_taches"]

    # Rien n'est planifié tant que le responsable n'a pas validé
    assert [o for o in client.get("/api/planning").json()
            if o["machine_id"] == machine_id] == []

    # 5. Validation + planification automatique
    ids = [t["id"] for t in proposees]
    r = client.post("/api/taches/valider", json={"ids": ids, "planifier": True})
    assert r.json()["validees"] == len(ids)
    assert r.json()["planifiees"] >= 5

    planning = [o for o in client.get("/api/planning").json()
                if o["machine_id"] == machine_id]
    assert planning
    tache47 = next(t for t in proposees if t["numero_fiche"] == "47")
    occ47 = next(o for o in planning if o["tache_id"] == tache47["id"])
    attendu = (date.today() + timedelta(days=7)).isoformat()
    assert occ47["date_prevue"] == attendu

    # 6. Affectation
    utilisateurs = client.get("/api/utilisateurs").json()
    r = client.post(f"/api/planning/{occ47['id']}/affecter",
                    json={"intervenant_id": utilisateurs[0]["id"], "heure_prevue": "09:00"})
    assert r.status_code == 200

    # 7. Intervention + checklist
    r = client.post("/api/interventions/demarrer", json={"planning_id": occ47["id"]})
    intervention_id = r.json()["id"]
    inter = client.get(f"/api/interventions/{intervention_id}").json()
    assert len(inter["checklist"]) >= 5

    resultats = [{"id": c["id"], "etat": "realisee"} for c in inter["checklist"]]
    r = client.post(f"/api/interventions/{intervention_id}/cloturer", json={
        "checklist": resultats, "observations": "RAS", "signature": "Ahmed",
        "valeur_compteur": 8500, "consigne_lue": True})
    assert r.json()["resultat"] == "conforme"
    assert r.json()["prochaine_occurrence"]

    # 8. Historique conservé + nouvelle échéance créée
    historique = client.get(f"/api/historique?machine_id={machine_id}").json()
    assert len(historique) == 1 and historique[0]["resultat"] == "conforme"
    suivantes = [o for o in client.get("/api/planning").json()
                 if o["tache_id"] == tache47["id"] and o["statut"] == "planifiee"]
    assert len(suivantes) == 1

    # 9. Anomalie
    r = client.post("/api/anomalies", json={
        "machine_id": machine_id, "tache_id": tache47["id"], "composant": "Rouleau de mesure",
        "description": "Encrassement anormal", "gravite": "majeure",
        "action_corrective": "Nettoyage renforcé"})
    anomalie_id = r.json()["id"]
    assert client.get("/api/anomalies?etat=ouverte").json()

    # 10. Alertes et tableau de bord
    tb = client.get("/api/tableau-de-bord").json()
    assert tb["indicateurs"]["anomalies_ouvertes"] >= 1
    assert tb["indicateurs"]["realisees"] >= 1

    client.post(f"/api/compteurs/{compteur_id}/releve", json={"valeur": 8980})
    alertes = client.get("/api/alertes").json()
    assert any(a["type"] == "compteur" for a in alertes)

    # 11. Rapports + exports PDF
    assert client.get("/api/rapports/maintenance").json()["realisees"] >= 1
    assert client.get("/api/statistiques").json()["nb_interventions"] >= 1
    for url in (f"/api/export/checklist/{tache47['id']}",
                f"/api/export/planning?debut={date.today()}&fin={date.today() + timedelta(days=30)}",
                "/api/export/historique", "/api/export/anomalies", "/api/export/rapport",
                f"/api/export/machine/{machine_id}",
                f"/api/export/intervention/{intervention_id}"):
        rep = client.get(url)
        assert rep.status_code == 200, url
        assert rep.content[:4] == b"%PDF"

    # 12. Recherche globale
    recherche = client.get("/api/recherche?q=rouleaux").json()
    assert recherche["taches"]

    # 13. Résolution de l'anomalie
    client.put(f"/api/anomalies/{anomalie_id}", json={"etat": "resolue"})
    assert client.get("/api/anomalies?etat=resolue").json()

    # 14. Sauvegarde
    assert client.post("/api/sauvegardes").json()["fichier"].endswith(".zip")


def test_authentification_requise():
    from fastapi.testclient import TestClient
    from app.api.serveur import app

    with TestClient(app) as anonyme:
        assert anonyme.get("/api/machines").status_code == 401


def test_droits_intervenant(client):
    client.post("/api/utilisateurs", json={
        "nom": "Ahmed", "identifiant": "ahmed", "mot_de_passe": "test", "role": "intervenant"})
    from fastapi.testclient import TestClient
    from app.api.serveur import app

    with TestClient(app) as c:
        c.post("/api/connexion", json={"identifiant": "ahmed", "mot_de_passe": "test"})
        assert c.get("/api/planning").status_code == 200
        assert c.post("/api/machines", json={"nom": "X"}).status_code == 403


def test_assistant_prochaine_etape(client):
    """L'assistant du tableau de bord indique toujours l'action suivante."""
    etape = client.get("/api/prochaine-etape").json()
    assert etape["titre"] and etape["explication"] and etape["lien"]
    assert set(etape["compteurs"]) >= {"machines", "manuels", "taches_proposees",
                                       "sans_intervenant", "planifiees"}
