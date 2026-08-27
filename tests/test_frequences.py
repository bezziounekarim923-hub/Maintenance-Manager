from datetime import date

from app.maintenance.frequences import (
    Frequence, ajouter_mois, analyser_frequence, prochain_seuil_compteur, prochaine_date,
)


def test_frequence_calendaire_jours():
    f = analyser_frequence("7 jours")
    assert (f.type, f.valeur, f.unite) == ("calendaire", 7.0, "jours")
    assert f.libelle() == "Hebdomadaire (7 jours)"


def test_frequence_calendaire_mots():
    assert analyser_frequence("Hebdomadaire").valeur == 7
    assert analyser_frequence("mensuelle").unite == "mois"
    assert analyser_frequence("Trimestriel").valeur == 3
    assert analyser_frequence("annuel").valeur == 12


def test_frequence_mois_et_semaines():
    assert analyser_frequence("tous les 3 mois").valeur == 3
    f = analyser_frequence("toutes les 2 semaines")
    assert (f.valeur, f.unite) == (14.0, "jours")


def test_frequence_compteur():
    f = analyser_frequence("1 500 heures de fonctionnement")
    assert (f.type, f.valeur, f.unite) == ("compteur", 1500.0, "heures")
    assert analyser_frequence("20000 mètres").unite == "metres"
    assert analyser_frequence("toutes les 5000 coupes").unite == "coupes"


def test_frequence_conditionnelle():
    f = analyser_frequence("après anomalie")
    assert f.type == "conditionnelle" and f.condition == "après anomalie"


def test_prochaine_date():
    assert prochaine_date(Frequence("calendaire", 7, "jours"), date(2026, 8, 27)) == date(2026, 9, 3)
    assert prochaine_date(Frequence("calendaire", 3, "mois"), date(2026, 8, 27)) == date(2026, 11, 27)
    assert ajouter_mois(date(2026, 1, 31), 1) == date(2026, 2, 28)


def test_seuil_compteur():
    # Maintenance tous les 1500 h, dernière à 7500 h, compteur 8450 h -> 9000 h
    assert prochain_seuil_compteur(Frequence("compteur", 1500, "heures"), 7500, 8450) == 9000
