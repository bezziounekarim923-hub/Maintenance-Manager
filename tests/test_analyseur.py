from app.manuals.analyzer import (
    analyser_manuel, decouper_etapes, extraire_duree, extraire_mesures,
)


def test_analyse_du_manuel_exemple(manuel_exemple):
    resultat = analyser_manuel(manuel_exemple)
    assert resultat["methode"] == "fiches"
    assert resultat["nb_taches"] >= 8
    par_numero = {t["numero_fiche"]: t for t in resultat["taches"]}

    t47 = par_numero["47"]
    assert t47["nom"] == "Nettoyage des rouleaux de coupe"
    assert t47["frequence_type"] == "calendaire"
    assert t47["frequence_valeur"] == 7
    assert t47["duree_prevue"] == 15
    assert t47["page_source"] == 2
    assert any("rouleaux" in e.lower() for e in t47["etapes"])
    assert t47["consigne_securite"]

    assert par_numero["284"]["frequence_valeur"] == 30
    assert par_numero["293"]["frequence_unite"] == "mois"
    assert par_numero["3542"]["frequence_type"] == "compteur"
    assert par_numero["3542"]["frequence_valeur"] == 1500
    assert par_numero["4110"]["frequence_unite"] == "metres"
    assert par_numero["6002"]["condition_declenchement"] == "après anomalie"


def test_mesures_extraites_du_manuel(manuel_exemple):
    resultat = analyser_manuel(manuel_exemple)
    t = next(x for x in resultat["taches"] if x["numero_fiche"] == "4110")
    mesures = {m["nom"]: m for m in t["mesures"]}
    assert "Rugosité" in mesures
    assert mesures["Rugosité"]["mini"] == 10 and mesures["Rugosité"]["maxi"] == 12
    assert mesures["Rugosité"]["limite"] == 6
    assert mesures["Rugosité"]["unite"].lower() in ("µm", "um")


def test_duree_et_etapes():
    assert extraire_duree("Personnel / durée : 1 opérateur / 15 minutes") == 15
    assert extraire_duree("Durée : 2 heures") == 120
    etapes = decouper_etapes("1. Nettoyer les rouleaux\n2. Nettoyer les lames")
    assert etapes == ["Nettoyer les rouleaux", "Nettoyer les lames"]


def test_mesure_hors_liste_ignoree():
    mesures = extraire_mesures("Valeur limite acceptable : 6 µm")
    assert all("limite" not in m.nom.lower() for m in mesures)
