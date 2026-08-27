"""Bureau des méthodes : arrêts, ordres de travail, charge, compétences, reports, KPI.

Couvre les chapitres 5, 12, 18, 19, 20, 21, 23, 24, 27, 31, 35 et 41 du cahier des charges.
"""
from datetime import date, timedelta

import pytest


@pytest.fixture(scope="module")
def contexte(tmp_path_factory):
    """Machine + gammes validées et planifiées, prêtes pour la préparation."""
    from fastapi.testclient import TestClient

    from app.api.serveur import app
    from outils import generer_manuels_test as g

    dossier = tmp_path_factory.mktemp("bm")
    ancien, g.DOSSIER = g.DOSSIER, dossier
    try:
        manuel = g.plan_tableau()
    finally:
        g.DOSSIER = ancien

    with TestClient(app) as c:
        c.post("/api/connexion", json={"identifiant": "admin", "mot_de_passe": "admin"})
        machine_id = c.post("/api/machines", json={
            "nom": "Ligne de découpe DEC-1", "reference": "DEC1", "code": "M001",
            "criticite": "critique", "etat": "en_service"}).json()["id"]
        c.post(f"/api/machines/{machine_id}/compteurs",
               json={"nom": "Heures", "unite": "h", "valeur_actuelle": 7500})
        with open(manuel, "rb") as f:
            manuel_id = c.post("/api/manuels",
                               files={"fichier": ("plan.pdf", f, "application/pdf")},
                               data={"machine_id": str(machine_id), "nom": "Plan",
                                     "version": "V1"}).json()["id"]
        analyse = c.post(f"/api/manuels/{manuel_id}/analyser").json()
        c.post(f"/api/manuels/{manuel_id}/taches",
               json={"machine_id": machine_id, "taches": analyse["taches"]})
        taches = [t for t in c.get("/api/taches?statut=proposee").json()
                  if t["machine_id"] == machine_id]
        c.post("/api/taches/valider", json={"ids": [t["id"] for t in taches],
                                            "planifier": True})
        yield {"client": c, "machine_id": machine_id, "taches": taches}


# --------------------------------------------------------------------------- #
# §5 criticité, §12 gammes
# --------------------------------------------------------------------------- #

def test_criticite_et_code_gamme(contexte):
    c, machine_id = contexte["client"], contexte["machine_id"]
    machine = c.get(f"/api/machines/{machine_id}").json()
    assert machine["criticite"] == "critique"
    assert machine["code"] == "M001"

    taches = [t for t in c.get("/api/taches").json() if t["machine_id"] == machine_id]
    codes = {t["code_gamme"] for t in taches}
    assert "GM-0010" in codes and "GM-0060" in codes   # fiches n° 10 et 60
    for t in taches:
        assert t["code_gamme"].startswith("GM-")


def test_donnee_constructeur_et_regle_interne(contexte):
    """§41 : la recommandation constructeur reste visible à côté de la règle interne."""
    c = contexte["client"]
    tache = next(t for t in c.get("/api/taches").json()
                 if t["machine_id"] == contexte["machine_id"] and t["numero_fiche"] == "10")
    assert tache["frequence_valeur"] == 7 and tache["duree_prevue"] == 15

    c.put(f"/api/taches/{tache['id']}", json={
        "frequence_interne_valeur": 7, "frequence_interne_unite": "jours",
        "duree_interne": 25, "jour_prefere": "lundi",
        "regle_interne": "Réalisé chaque lundi pendant l'arrêt hebdomadaire",
        "justification": "Temps réel constaté supérieur au temps constructeur"})
    modifiee = c.get(f"/api/taches/{tache['id']}").json()
    # Donnée constructeur inchangée
    assert modifiee["duree_prevue"] == 15
    assert modifiee["frequence_valeur"] == 7
    # Règle interne enregistrée séparément
    assert modifiee["duree_interne"] == 25
    assert modifiee["jour_prefere"] == "lundi"
    assert "arrêt hebdomadaire" in modifiee["regle_interne"]
    assert modifiee["justification"]


# --------------------------------------------------------------------------- #
# §18 arrêts machine
# --------------------------------------------------------------------------- #

def test_arret_et_taches_realisables(contexte):
    c, machine_id = contexte["client"], contexte["machine_id"]
    jour = (date.today() + timedelta(days=2)).isoformat()
    arret_id = c.post("/api/arrets", json={
        "machine_id": machine_id, "libelle": "Arrêt hebdomadaire",
        "date_arret": jour, "heure_debut": "08:00", "heure_fin": "14:00",
        "type_arret": "hebdomadaire"}).json()["id"]

    proposition = c.get(f"/api/arrets/{arret_id}/taches-realisables").json()
    assert proposition["duree_disponible"] == 6 * 60
    assert proposition["duree_disponible_texte"] == "6 h"
    assert proposition["taches"], "aucune gamme proposée pour l'arrêt"
    # Chaque ligne indique sa durée et si elle tient dans la fenêtre
    for ligne in proposition["taches"]:
        assert ligne["code_gamme"].startswith("GM-")
        assert isinstance(ligne["tient_dans_arret"], bool)
    retenues = [l for l in proposition["taches"] if l["tient_dans_arret"]]
    assert sum(l["duree"] for l in retenues) <= proposition["duree_disponible"]

    # Affectation à l'arrêt : les dates sont calées sur le jour de l'arrêt
    ids = [l["planning_id"] for l in retenues[:3]]
    assert c.post(f"/api/arrets/{arret_id}/affecter",
                  json={"planning_ids": ids}).json()["nb"] == 3
    planning = {o["id"]: o for o in c.get("/api/planning").json()}
    for pid in ids:
        assert planning[pid]["date_prevue"] == jour
    apres = c.get(f"/api/arrets/{arret_id}/taches-realisables").json()
    assert apres["total_retenu"] > 0 and apres["charge_pourcent"] > 0
    contexte["arret_id"] = arret_id
    contexte["planning_ids"] = ids


# --------------------------------------------------------------------------- #
# §19 / §24 ordres de travail
# --------------------------------------------------------------------------- #

def test_ordre_de_travail(contexte):
    c = contexte["client"]
    utilisateurs = c.get("/api/utilisateurs").json()
    responsable = utilisateurs[0]["id"]

    ot = c.post("/api/ordres-travail", json={
        "planning_ids": contexte["planning_ids"], "arret_id": contexte["arret_id"],
        "responsable_id": responsable, "commentaire": "Arrêt hebdomadaire"}).json()

    assert ot["numero"].startswith(f"OT-{date.today().year}-")
    assert len(ot["lignes"]) == 3
    assert ot["duree_totale"] == sum(l["duree"] for l in ot["lignes"])
    assert ot["duree_totale_texte"]
    assert ot["responsable_nom"]
    assert ot["types_travaux"]

    # Les occurrences pointent bien sur l'OT et héritent du responsable
    planning = {o["id"]: o for o in c.get("/api/planning").json()}
    for pid in contexte["planning_ids"]:
        assert planning[pid]["intervenant_nom"]

    liste = c.get("/api/ordres-travail").json()
    assert any(o["numero"] == ot["numero"] and o["nb_taches"] == 3 for o in liste)

    # Impression de l'ordre de travail
    pdf = c.get(f"/api/export/ordre-travail/{ot['id']}")
    assert pdf.status_code == 200 and pdf.content[:4] == b"%PDF"
    contexte["ot_id"] = ot["id"]


# --------------------------------------------------------------------------- #
# §20 charge, §21 compétences
# --------------------------------------------------------------------------- #

def test_charge_et_competences(contexte):
    c = contexte["client"]
    charge = c.get("/api/charge?jours=7").json()
    assert len(charge["dates"]) == 7
    assert charge["capacite_jour"] == 480
    for u in charge["intervenants"]:
        assert len(u["jours"]) == 7
        for j in u["jours"]:
            assert j["niveau"] in ("normale", "elevee", "surcharge")

    intervenants = [u for u in c.get("/api/utilisateurs").json()
                    if u["role"] in ("intervenant", "responsable")]
    if not intervenants:
        c.post("/api/utilisateurs", json={"nom": "Ahmed", "identifiant": "ahmed_bm",
                                          "mot_de_passe": "test", "role": "intervenant"})
        intervenants = [u for u in c.get("/api/utilisateurs").json()
                        if u["role"] in ("intervenant", "responsable")]
    intervenant = intervenants[0]
    c.put(f"/api/utilisateurs/{intervenant['id']}/competences",
          json={"competences": [{"competence": "hydraulique", "niveau": "expert"},
                                "mecanique"]})
    comps = c.get(f"/api/utilisateurs/{intervenant['id']}/competences").json()
    assert {x["competence"] for x in comps} == {"hydraulique", "mecanique"}
    assert next(x for x in comps if x["competence"] == "hydraulique")["niveau"] == "expert"

    tache = next(t for t in c.get("/api/taches").json()
                 if t["machine_id"] == contexte["machine_id"])
    c.put(f"/api/taches/{tache['id']}", json={"competence": "hydraulique"})
    propositions = c.get(f"/api/taches/{tache['id']}/intervenants-compatibles").json()
    assert propositions[0]["competent"] is True
    assert propositions[0]["id"] == intervenant["id"]


# --------------------------------------------------------------------------- #
# §27 report
# --------------------------------------------------------------------------- #

def test_report_conserve_la_date_initiale(contexte):
    c = contexte["client"]
    occ = next(o for o in c.get("/api/planning").json()
               if o["machine_id"] == contexte["machine_id"])
    # La date initiale est celle de la toute première planification : elle ne bouge plus
    date_initiale = occ.get("date_initiale") or occ["date_prevue"]
    nouvelle = (date.fromisoformat(occ["date_prevue"]) + timedelta(days=5)).isoformat()

    # Le motif est obligatoire
    assert c.post(f"/api/planning/{occ['id']}/reporter",
                  json={"nouvelle_date": nouvelle, "motif": ""}).status_code == 400

    reporte = c.post(f"/api/planning/{occ['id']}/reporter", json={
        "nouvelle_date": nouvelle, "motif": "Production non arrêtée"}).json()
    assert reporte["date_prevue"] == nouvelle
    assert reporte["date_initiale"] == date_initiale
    assert reporte["motif_report"] == "Production non arrêtée"

    historique = c.get("/api/reports").json()
    ligne = next(r for r in historique if r["id"] == occ["id"])
    assert ligne["date_initiale"] == date_initiale
    assert ligne["reporte_par_nom"]

    # Un second report ne modifie toujours pas la date initiale
    encore = c.post(f"/api/planning/{occ['id']}/reporter", json={
        "nouvelle_date": (date.fromisoformat(nouvelle) + timedelta(days=3)).isoformat(),
        "motif": "Pièce non disponible"}).json()
    assert encore["date_initiale"] == date_initiale


# --------------------------------------------------------------------------- #
# §23 plan annuel, §31 écarts, §35 KPI
# --------------------------------------------------------------------------- #

def test_plan_annuel(contexte):
    c = contexte["client"]
    plan = c.get("/api/plan-annuel").json()
    assert plan["annee"] == date.today().year
    assert len(plan["mois"]) == 12
    machine = next(m for m in plan["machines"] if m["machine_id"] == contexte["machine_id"])
    assert len(machine["mois"]) == 12
    assert machine["total"] >= 1
    assert sum(c_["nb"] for c_ in machine["mois"]) == machine["total"]


def test_kpi_et_ecarts(contexte):
    c = contexte["client"]
    kpi = c.get("/api/kpi").json()
    for cle in ("preventif", "temps", "anomalies", "machines", "preventif_vs_correctif"):
        assert cle in kpi
    p = kpi["preventif"]
    assert p["prevues"] >= 1
    assert 0 <= p["taux_realisation"] <= 100
    assert 0 <= p["taux_retard"] <= 100

    ecarts = c.get("/api/ecarts-temps").json()
    assert "interventions" in ecarts and "par_gamme" in ecarts
    assert ecarts["total_prevu"] >= 0


def test_droits_intervenant_bureau_methodes(contexte):
    """Un intervenant ne prépare pas le travail : lecture des OT seulement."""
    from fastapi.testclient import TestClient

    from app.api.serveur import app

    contexte["client"].post("/api/utilisateurs", json={
        "nom": "Samir", "identifiant": "samir", "mot_de_passe": "test",
        "role": "intervenant"})
    with TestClient(app) as c:
        c.post("/api/connexion", json={"identifiant": "samir", "mot_de_passe": "test"})
        assert c.get("/api/ordres-travail").status_code == 200
        assert c.post("/api/arrets", json={"machine_id": 1,
                                           "date_arret": "2026-09-01"}).status_code == 403
        assert c.get("/api/kpi").status_code == 403
