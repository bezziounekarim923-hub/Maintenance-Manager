"""Analyse de manuels aux mises en page variées (fiches, tableau, anglais, scanné).

Ces tests garantissent que l'analyseur reste robuste face aux manuels réels :
en-têtes/pieds de page répétés, procédures écrites dans une cellule de tableau,
manuels en anglais, PDF scannés sans couche texte.
"""
import pytest

from app.manuals.analyzer import (
    analyser_manuel, decouper_etapes, extraire_mesures, nettoyer_pages,
)


@pytest.fixture(scope="module")
def manuels(tmp_path_factory, monkeypatch_module=None):
    """Génère les quatre manuels de test dans un dossier temporaire."""
    import os
    from outils import generer_manuels_test as g

    dossier = tmp_path_factory.mktemp("manuels")
    ancien = g.DOSSIER
    g.DOSSIER = dossier
    try:
        chemins = g.generer_tous()
    finally:
        g.DOSSIER = ancien
    assert all(os.path.exists(c) for c in chemins.values())
    return chemins


# --------------------------------------------------------------------------- #
# 1. Plan de maintenance en tableau
# --------------------------------------------------------------------------- #

def test_plan_en_tableau(manuels):
    r = analyser_manuel(str(manuels["plan_tableau"]))
    assert r["methode"] == "tableau"
    assert r["nb_taches"] == 10
    par_numero = {t["numero_fiche"]: t for t in r["taches"]}
    assert set(par_numero) == {"10", "20", "30", "40", "50", "60", "70", "80", "90", "100"}

    # Fréquences : calendaire, compteur et conditionnelle
    attendu = {
        "10": ("calendaire", 7, "jours"),
        "30": ("calendaire", 30, "jours"),
        "40": ("compteur", 500, "heures"),
        "50": ("calendaire", 3, "mois"),
        "60": ("compteur", 1500, "heures"),
        "70": ("compteur", 20000, "metres"),
        "80": ("calendaire", 12, "mois"),
        "100": ("compteur", 50000, "coupes"),
    }
    for numero, (type_, valeur, unite) in attendu.items():
        tache = par_numero[numero]
        assert tache["frequence_type"] == type_, numero
        assert tache["frequence_valeur"] == valeur, numero
        assert tache["frequence_unite"] == unite, numero
    assert par_numero["90"]["frequence_type"] == "conditionnelle"

    # Durées et procédures
    assert par_numero["60"]["duree_prevue"] == 60
    assert par_numero["80"]["duree_prevue"] == 240      # « 4 heures »
    assert par_numero["10"]["etapes"] == [
        "Consigner la machine",
        "Nettoyer les rouleaux au chiffon sec",
        "Souffler les lames",
    ]
    # Aucun numéro d'étape résiduel en fin de libellé
    for tache in r["taches"]:
        for etape in tache["etapes"]:
            assert not etape.rstrip().endswith((" 2", " 3", " 4")), etape


def test_tableau_mesures_et_seuils(manuels):
    r = analyser_manuel(str(manuels["plan_tableau"]))
    par_numero = {t["numero_fiche"]: t for t in r["taches"]}

    rugosite = par_numero["70"]["mesures"][0]
    assert rugosite["nom"] == "Rugosité"
    assert (rugosite["unite"], rugosite["mini"], rugosite["maxi"]) == ("µm", 10.0, 12.0)
    assert rugosite["limite"] == 6.0 and rugosite["limite_type"] == "min"

    jeu = par_numero["100"]["mesures"][0]
    assert jeu["nom"] == "Jeu" and jeu["unite"] == "mm"
    assert (jeu["mini"], jeu["maxi"]) == (0.2, 0.5)
    assert jeu["limite"] == 0.8 and jeu["limite_type"] == "max"


# --------------------------------------------------------------------------- #
# 2. Fiches détaillées avec en-têtes / pieds de page répétés
# --------------------------------------------------------------------------- #

def test_fiches_avec_entetes_repetes(manuels):
    r = analyser_manuel(str(manuels["fiches_bruit"]))
    assert r["methode"] == "fiches"
    assert r["nb_taches"] == 6
    numeros = [t["numero_fiche"] for t in r["taches"]]
    assert numeros == ["47", "284", "293", "3542", "4110", "5001"]

    for tache in r["taches"]:
        assert tache["page_source"] and tache["page_source"] >= 2
        assert tache["etapes"], tache["nom"]
        texte = " ".join(tache["etapes"]).lower()
        # Les en-têtes / pieds de page ne doivent jamais devenir des étapes
        assert "confidentiel" not in texte
        assert "reproduction interdite" not in texte
        assert "industrie master" not in texte
        assert "rév. b" not in texte

    fiche = next(t for t in r["taches"] if t["numero_fiche"] == "3542")
    assert fiche["frequence_type"] == "compteur"
    assert (fiche["frequence_valeur"], fiche["frequence_unite"]) == (1500, "heures")
    assert fiche["epi"] and "gants" in fiche["epi"].lower()
    assert fiche["materiel"] and "hf-220" in fiche["materiel"].lower()
    assert fiche["etat_machine_requis"]
    assert fiche["consigne_securite"]
    couple = fiche["mesures"][0]
    assert couple["nom"].lower().startswith("couple") and couple["unite"] == "N.m"
    assert couple["mini"] == 45.0


# --------------------------------------------------------------------------- #
# 3. Manuel en anglais
# --------------------------------------------------------------------------- #

def test_manuel_anglais(manuels):
    r = analyser_manuel(str(manuels["anglais"]))
    assert r["methode"] == "fiches"
    assert r["nb_taches"] == 4
    par_numero = {t["numero_fiche"]: t for t in r["taches"]}

    assert par_numero["12"]["frequence_type"] == "calendaire"
    assert par_numero["12"]["frequence_valeur"] == 7
    assert par_numero["34"]["frequence_unite"] == "heures"
    assert par_numero["34"]["frequence_valeur"] == 1500
    assert par_numero["56"]["frequence_unite"] == "metres"
    assert par_numero["56"]["frequence_valeur"] == 20000
    assert par_numero["78"]["frequence_valeur"] == 12
    assert par_numero["78"]["frequence_unite"] == "mois"

    assert par_numero["12"]["epi"] and "gloves" in par_numero["12"]["epi"]
    assert len(par_numero["12"]["etapes"]) == 5
    mesure = par_numero["56"]["mesures"][0]
    assert mesure["mini"] == 10.0 and mesure["maxi"] == 12.0
    assert mesure["limite"] == 6.0 and mesure["limite_type"] == "min"


# --------------------------------------------------------------------------- #
# 4. Manuel scanné : diagnostic explicite, aucune tâche inventée
# --------------------------------------------------------------------------- #

def test_manuel_scanne(manuels):
    r = analyser_manuel(str(manuels["scanne"]))
    assert r["nb_taches"] == 0
    assert r["methode"] == "aucune"
    diagnostic = r["diagnostic"]
    assert diagnostic["pdf_scanne"] is True
    assert diagnostic["pages_sans_texte"] == 3
    assert "OCR" in diagnostic["message"]


# --------------------------------------------------------------------------- #
# 5. Briques unitaires
# --------------------------------------------------------------------------- #

def test_nettoyage_entetes_et_cesures():
    pages = [
        "INDUSTRIE MASTER - Manuel\nMaintenance N° 47 - Net-\ntoyage des rouleaux\nPage 1/3",
        "INDUSTRIE MASTER - Manuel\nMaintenance N° 48 - Graissage\nPage 2/3",
        "INDUSTRIE MASTER - Manuel\nMaintenance N° 49 - Contrôle\nPage 3/3",
    ]
    nettoyees = nettoyer_pages(pages)
    joint = "\n".join(nettoyees)
    assert "INDUSTRIE MASTER" not in joint
    assert "Page 1/3" not in joint and "Page 3/3" not in joint
    assert "Nettoyage des rouleaux" in joint      # césure recollée
    assert "Maintenance N° 49" in joint


def test_decoupage_enumerations_en_ligne():
    etapes = decouper_etapes(
        "1. Consigner la machine 2. Nettoyer les rouleaux au chiffon sec 3. Souffler les lames")
    assert etapes == ["Consigner la machine", "Nettoyer les rouleaux au chiffon sec",
                      "Souffler les lames"]
    # une consigne contenant un nombre n'est pas coupée
    assert decouper_etapes("Régler le jeu à 0,5 mm puis contrôler") == [
        "Régler le jeu à 0,5 mm puis contrôler"]


@pytest.mark.parametrize("texte,attendu", [
    ("Rugosité de référence : 10-12 µm. Valeur limite acceptable : 6 µm.",
     ("Rugosité", "µm", 10.0, 12.0, 6.0, "min")),
    ("Pression de service 6 bar, ne pas dépasser 8 bar",
     ("Pression de service", "bar", 6.0, None, 8.0, "max")),
    ("Jeu entre 0,2 et 0,5 mm, maxi 0,8 mm",
     ("Jeu", "mm", 0.2, 0.5, 0.8, "max")),
    ("Serrer au couple prescrit : 45 N.m",
     ("Couple prescrit", "N.m", 45.0, None, None, "min")),
    ("Reference roughness: 10-12 µm. Acceptable limit: 6 µm",
     ("Roughness", "µm", 10.0, 12.0, 6.0, "min")),
])
def test_extraction_mesures(texte, attendu):
    mesures = extraire_mesures(texte)
    assert mesures, texte
    m = mesures[0]
    assert (m.nom, m.unite, m.mini, m.maxi, m.limite, m.limite_type) == attendu


def test_aucun_seuil_invente():
    """Sans valeur dans le manuel, aucun seuil ne doit apparaître."""
    mesures = extraire_mesures("Contrôler visuellement l'état des lames de coupe")
    assert mesures == []
