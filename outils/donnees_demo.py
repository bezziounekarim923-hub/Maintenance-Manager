"""Jeu de données de démonstration (facultatif).

    python -m outils.donnees_demo

Crée : utilisateurs, machines, compteurs, importe le manuel d'exemple, lance l'analyse,
valide les tâches, génère le planning, réalise une intervention et déclare une anomalie.
"""
from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from app.anomalies import service as anomalies_mod
from app.checklists import interventions as interventions_mod
from app.database import db
from app.database.securite import hacher_mot_de_passe
from app.maintenance import taches as taches_mod
from app.manuals import service as manuels_mod
from app.planning import planificateur
from outils.generer_manuel_exemple import generer


def utilisateur(nom: str, identifiant: str, role: str) -> int:
    existant = db.query_one("SELECT id FROM utilisateurs WHERE identifiant=?", (identifiant,))
    if existant:
        return existant["id"]
    return db.execute(
        "INSERT INTO utilisateurs (nom, identifiant, mot_de_passe, role) VALUES (?,?,?,?)",
        (nom, identifiant, hacher_mot_de_passe("1234"), role))


def main() -> None:
    db.init_db()
    if db.query_one("SELECT id FROM machines LIMIT 1"):
        print("Des données existent déjà — démonstration ignorée.")
        return

    responsable = utilisateur("Karim Bezzioune", "karim", "responsable")
    ahmed = utilisateur("Ahmed", "ahmed", "intervenant")
    sofia = utilisateur("Sofia", "sofia", "intervenant")

    machine_id = db.execute(
        "INSERT INTO machines (nom, reference, marque, modele, numero_serie, numero_interne,"
        " site, atelier, ligne_production, date_mise_en_service, etat)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        ("MASTER 400.0", "M400-01", "MasterTech", "400.0", "SN-2019-4471", "INT-014",
         "Usine 1", "Atelier découpe", "Ligne A", "2019-04-15", "en_service"))
    db.execute("INSERT INTO compteurs (machine_id, nom, unite, valeur_actuelle) VALUES (?,?,?,?)",
               (machine_id, "Heures de fonctionnement", "h", 8450))
    db.execute("INSERT INTO compteurs (machine_id, nom, unite, valeur_actuelle) VALUES (?,?,?,?)",
               (machine_id, "Mètres produits", "m", 18500))

    machine2 = db.execute(
        "INSERT INTO machines (nom, reference, marque, modele, site, atelier, etat)"
        " VALUES (?,?,?,?,?,?,?)",
        ("Presse hydraulique PH-200", "PH200", "HydroPress", "200T", "Usine 1",
         "Atelier presse", "maintenance"))
    db.execute("INSERT INTO compteurs (machine_id, nom, unite, valeur_actuelle) VALUES (?,?,?,?)",
               (machine2, "Cycles", "cycles", 125000))

    pdf = generer(Path("docs/exemples/manuel_master_400.pdf"))
    manuel = manuels_mod.importer_manuel(pdf, {
        "machine_id": machine_id, "nom": "Manuel de maintenance MASTER 400.0",
        "fabricant": "MasterTech", "version": "V1", "numero_document": "DOC-MM-400-FR",
        "date_document": "2019-03-01", "langue": "fr"}, responsable)
    analyse = manuels_mod.analyser(manuel["id"])
    ids = manuels_mod.enregistrer_propositions(
        manuel["id"], machine_id, analyse["taches"], responsable)
    print(f"{len(ids)} tâches extraites du manuel.")

    # Validation de toutes les tâches sauf une (pour montrer l'écran de validation)
    for tache_id in ids[:-1]:
        taches_mod.valider_tache(tache_id, responsable)
        planificateur.planifier_tache(tache_id, date.today() - timedelta(days=3))

    # Une intervention réalisée + une anomalie
    occurrences = planificateur.lister_planning()
    if occurrences:
        occ = occurrences[0]
        planificateur.affecter(occ["id"], ahmed, heure_prevue="09:00")
        intervention = interventions_mod.demarrer_intervention(occ["id"], ahmed)
        detail = interventions_mod.get_intervention(intervention)
        interventions_mod.cloturer_intervention(intervention, {
            "checklist": [{"id": c["id"], "etat": "realisee"} for c in detail["checklist"]],
            "observations": "Intervention réalisée sans difficulté.", "signature": "Ahmed",
            "valeur_compteur": 8460, "consigne_lue": True}, ahmed)
    for occ in occurrences[1:4]:
        planificateur.affecter(occ["id"], sofia if occ["id"] % 2 else ahmed)

    anomalies_mod.creer_anomalie({
        "machine_id": machine_id, "composant": "Rouleau de mesure",
        "description": "Encrassement anormal constaté lors du nettoyage hebdomadaire.",
        "gravite": "majeure", "action_corrective": "Nettoyage renforcé et contrôle sous 7 jours.",
        "responsable_id": responsable, "etat": "ouverte"}, ahmed)
    anomalies_mod.creer_anomalie({
        "machine_id": machine2, "composant": "Flexible hydraulique",
        "description": "Suintement d'huile au niveau du raccord.", "gravite": "critique",
        "action_corrective": "Remplacement du flexible.", "responsable_id": responsable,
        "etat": "en_cours"}, responsable)
    planificateur.creer_intervention_urgente(
        machine2, "Fuite hydraulique", "Localiser la fuite\nRemplacer le flexible\nContrôler la pression",
        ahmed, "critique", date.today().isoformat(), "urgente", responsable)

    print("Jeu de démonstration créé.")
    print("Comptes : admin/admin — karim/1234 (responsable) — ahmed/1234, sofia/1234 (intervenants)")


if __name__ == "__main__":
    main()
