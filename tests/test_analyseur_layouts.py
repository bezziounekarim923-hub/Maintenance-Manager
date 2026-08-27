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


# --------------------------------------------------------------------------- #
# Manuel constructeur en italien, rédigé en texte suivi (§8, §10)
# --------------------------------------------------------------------------- #


def test_manuel_italien_texte_suivi(tmp_path, monkeypatch):
    """Un manuel italien narratif doit produire des gammes exploitables.

    Cas réel rencontré : 222 pages en italien ne donnaient qu'une seule proposition,
    intitulée avec la première étape de la procédure et une périodicité fantaisiste.
    """
    from app.manuals import analyzer
    from outils import generer_manuels_test as g

    monkeypatch.setattr(g, "DOSSIER", tmp_path)
    resultat = analyzer.analyser_manuel(g.manuel_italien())

    assert resultat["langue"] == "italien"
    assert resultat["nb_taches"] == 6
    par_nom = {t["nom"]: t for t in resultat["taches"]}

    # Le titre est l'intitulé de l'opération, jamais la première étape numérotée
    assert not any(t["nom"].startswith(("1 ", "2 ")) for t in resultat["taches"])
    assert "Lubrificazione della catena di trasmissione" in par_nom
    assert "MANUTENZIONE PREVENTIVA" not in par_nom  # en-tête de chapitre trop générique

    # Périodicités italiennes : « ogni 500 ore », « ogni 6 mesi », « settimanalmente »
    catena = par_nom["Lubrificazione della catena di trasmissione"]
    assert catena["frequence_type"] == "compteur"
    assert catena["frequence_valeur"] == 500 and catena["frequence_unite"] == "heures"
    assert catena["type_maintenance"] == "Lubrification"
    assert catena["page_source"] == 3
    assert len(catena["etapes"]) >= 5

    filtri = par_nom["Pulizia dei filtri dell'impianto pneumatico"]
    assert filtri["frequence_unite"] == "jours" and filtri["frequence_valeur"] == 7
    assert filtri["type_maintenance"] == "Nettoyage"

    riduttore = par_nom["Controllo del livello olio del riduttore"]
    assert riduttore["frequence_unite"] == "mois" and riduttore["frequence_valeur"] == 6
    # « Controllo » prime sur « olio » : le type ne doit pas être Lubrification
    assert riduttore["type_maintenance"] == "Contrôle"

    assert par_nom["Sostituzione delle cinghie trapezoidali"]["type_maintenance"] == "Remplacement"
    assert par_nom["Ingrassaggio dei cuscinetti dell'albero principale"][
        "type_maintenance"] == "Graissage"

    # Aucune proposition n'est publiée d'office
    assert all(0 < t["confiance"] <= 1 for t in resultat["taches"])


def test_frequence_invraisemblable_signalee():
    """Une périodicité aberrante est proposée mais signalée à l'agent des méthodes (§9)."""
    from app.manuals import analyzer

    pages = ["Lubrificazione della catena\nLa lubrificazione va eseguita ogni 96 mesi.\n"
             "1 Pulire la catena.\n2 Applicare il grasso."]
    resultat = analyzer.analyser_pages(pages)
    assert resultat["nb_taches"] == 1
    tache = resultat["taches"][0]
    assert tache["frequence_valeur"] == 96
    assert tache["avertissement"] and "vérifier" in tache["avertissement"]
    assert resultat["nb_a_verifier"] == 1


def test_periodicites_multilingues():
    """Les cinq langues des manuels européens doivent être comprises."""
    from app.maintenance.frequences import analyser_frequence
    from app.manuals.langues import RE_PERIODICITE, normaliser_nombres_en_lettres

    cas = {
        "La lubrificazione va eseguita ogni 500 ore di funzionamento": ("compteur", 500, "heures"),
        "Sostituire il filtro ogni 6 mesi": ("calendaire", 6, "mois"),
        "Controllo da effettuare settimanalmente": ("calendaire", 7, "jours"),
        "Ingrassaggio ogni due settimane": ("calendaire", 14, "jours"),
        "Alle 2 Wochen reinigen": ("calendaire", 14, "jours"),
        "Cada 6 meses sustituir el aceite": ("calendaire", 6, "mois"),
        "Check every 500 operating hours": ("compteur", 500, "heures"),
        "Nettoyage tous les 3 mois": ("calendaire", 3, "mois"),
    }
    for texte, (type_attendu, valeur, unite) in cas.items():
        trouve = RE_PERIODICITE.search(texte)
        assert trouve, f"périodicité non détectée : {texte}"
        f = analyser_frequence(normaliser_nombres_en_lettres(trouve.group(1)))
        assert (f.type, f.valeur, f.unite) == (type_attendu, valeur, unite), texte


def test_detection_de_langue():
    from app.manuals.langues import detecter_langue

    assert detecter_langue("La manutenzione della macchina ogni 500 ore")[1] == "italien"
    assert detecter_langue("The maintenance of the machine every 500 hours")[1] == "anglais"
    assert detecter_langue("La maintenance de la machine toutes les 500 heures")[1] == "français"


def test_correction_manuelle_de_la_frequence(client, tmp_path, monkeypatch):
    """L'agent des méthodes corrige une périodicité mal lue avant enregistrement (§9)."""
    from outils import generer_manuels_test as g

    monkeypatch.setattr(g, "DOSSIER", tmp_path)
    chemin = g.manuel_italien()
    machine_id = client.post("/api/machines", json={"nom": "TERMINAL 220"}).json()["id"]
    with open(chemin, "rb") as f:
        manuel_id = client.post("/api/manuels",
                                files={"fichier": ("manuale.pdf", f, "application/pdf")},
                                data={"machine_id": str(machine_id),
                                      "nom": "Manuale", "version": "V1"}).json()["id"]
    analyse = client.post(f"/api/manuels/{manuel_id}/analyser").json()
    tache = dict(analyse["taches"][0])
    tache["frequence_saisie"] = "tous les 3 mois"

    r = client.post(f"/api/manuels/{manuel_id}/taches",
                    json={"machine_id": machine_id, "taches": [tache]})
    enregistree = client.get(f"/api/taches/{r.json()['ids'][0]}").json()
    assert enregistree["frequence_type"] == "calendaire"
    assert enregistree["frequence_valeur"] == 3
    assert enregistree["frequence_unite"] == "mois"
    assert enregistree["frequence_texte"] == "tous les 3 mois"


# --------------------------------------------------------------------------- #
# Mises en page françaises courantes (§8)
# --------------------------------------------------------------------------- #


def test_rubriques_periodiques_francaises(tmp_path, monkeypatch):
    """« ENTRETIEN JOURNALIER » suivi d'une liste : chaque ligne est une opération.

    Cas réel : ces manuels ne donnaient qu'une seule proposition car l'analyseur
    cherchait une périodicité DANS le paragraphe, jamais dans son titre.
    """
    from app.manuals import analyzer
    from outils import generer_manuels_test as g

    monkeypatch.setattr(g, "DOSSIER", tmp_path)
    r = analyzer.analyser_manuel(g.manuel_rubriques_fr())

    assert r["methode"] == "rubriques"
    assert r["nb_taches"] == 15
    par_nom = {t["nom"]: t for t in r["taches"]}

    quotidiennes = [t for t in r["taches"] if t["frequence_valeur"] == 1
                    and t["frequence_unite"] == "jours"]
    assert len(quotidiennes) == 4
    assert par_nom["Graisser les glissières du chariot"]["frequence_valeur"] == 7
    assert par_nom["Graisser les glissières du chariot"]["type_maintenance"] == "Graissage"

    filtre = par_nom["Remplacer le filtre à huile hydraulique"]
    assert (filtre["frequence_type"], filtre["frequence_valeur"],
            filtre["frequence_unite"]) == ("compteur", 500, "heures")
    assert par_nom["Vidanger le réducteur principal"]["frequence_valeur"] == 6
    assert par_nom["Remplacer les courroies trapézoïdales"]["frequence_valeur"] == 12

    # Le chapitre descriptif ne doit produire aucune tâche
    assert not any("DESCRIPTION" in t["nom"].upper() for t in r["taches"])


def test_grille_de_periodicites_avec_croix(tmp_path, monkeypatch):
    """Plan d'entretien en grille : une colonne par périodicité, croix dans les cases."""
    from app.manuals import analyzer
    from outils import generer_manuels_test as g

    monkeypatch.setattr(g, "DOSSIER", tmp_path)
    r = analyzer.analyser_manuel(g.manuel_grille_fr())

    assert r["methode"] == "grille"
    assert r["nb_taches"] == 8
    par_nom = {t["nom"]: t for t in r["taches"]}

    # La légende du manuel (« J = journalier, H = hebdomadaire… ») fait foi
    assert par_nom["Contrôle visuel général de la machine"]["frequence_valeur"] == 1
    assert par_nom["Contrôle visuel général de la machine"]["frequence_unite"] == "jours"
    assert par_nom["Nettoyage des filtres d'aspiration"]["frequence_valeur"] == 7
    assert par_nom["Contrôle du niveau d'huile de la centrale"]["frequence_unite"] == "mois"
    assert par_nom["Contrôle du niveau d'huile de la centrale"]["frequence_valeur"] == 1
    assert par_nom["Remplacement du filtre à air"]["frequence_valeur"] == 3
    assert par_nom["Vidange de la centrale hydraulique"]["frequence_valeur"] == 12

    # Les croix ne doivent pas polluer les intitulés
    assert not any(t["nom"].rstrip().endswith(("X", "x")) for t in r["taches"])


def test_legende_de_periodicites():
    from app.manuals.analyzer import _legende_periodicites

    legende = _legende_periodicites(["Périodicités : J = journalier, H = hebdomadaire, "
                                     "M = mensuel, S = semestriel, A = annuel"])
    assert legende["j"].valeur == 1 and legende["j"].unite == "jours"
    assert legende["h"].valeur == 7
    assert legende["s"].valeur == 6 and legende["s"].unite == "mois"
    assert legende["a"].valeur == 12


def test_titre_de_rubrique_vs_phrase():
    """Une phrase du texte courant ne doit pas être prise pour un titre de rubrique."""
    from app.manuals.analyzer import _entete_periodique

    assert _entete_periodique("ENTRETIEN JOURNALIER") is not None
    assert _entete_periodique("TOUTES LES 500 HEURES DE FONCTIONNEMENT") is not None
    assert _entete_periodique("Annuellement") is not None
    assert _entete_periodique("La lubrification doit être effectuée toutes les 500 heures.") is None
    assert _entete_periodique("Fréquence : hebdomadaire") is None   # champ d'une fiche


# --------------------------------------------------------------------------- #
# Manuel bilingue IT/FR (cas Fosber) — §8
# --------------------------------------------------------------------------- #


def test_manuel_bilingue_italien_francais(tmp_path, monkeypatch):
    """« IT Manutenzione Nr. 289 FR Fiche de maintenance N° 289 ».

    Cas réel : le préfixe de langue empêchait toute détection de fiche (0 sur 181),
    et le nettoyage des en-têtes répétés supprimait en plus la ligne de titre.
    """
    from app.manuals import analyzer
    from outils import generer_manuels_test as g

    monkeypatch.setattr(g, "DOSSIER", tmp_path)
    chemin = g.manuel_bilingue()
    r = analyzer.analyser_manuel(chemin)

    assert r["diagnostic"]["bilingue"] is True
    assert set(r["diagnostic"]["langues_presentes"]) == {"fr", "it"}
    assert r["diagnostic"]["langue_retenue"] == "fr"
    assert r["methode"] == "fiches"
    assert r["diagnostic"]["nb_fiches_detectees"] == 4
    assert r["nb_taches"] == 4

    par_numero = {t["numero_fiche"]: t for t in r["taches"]}
    assert set(par_numero) == {"289", "290", "291", "292"}

    fiche = par_numero["289"]
    # Intitulé en français, recollé malgré le repli de ligne, sans mot italien
    assert fiche["nom"] == "Lubrification de la chaîne de transmission"
    assert "Lubrificazione" not in str(fiche)
    assert (fiche["frequence_type"], fiche["frequence_valeur"],
            fiche["frequence_unite"]) == ("compteur", 500, "heures")
    assert fiche["type_maintenance"] == "Lubrification"
    assert fiche["epi"] == "Gants, lunettes"
    assert fiche["etat_machine_requis"] == "Machine à l'arrêt et consignée"
    assert fiche["duree_prevue"] == 30
    assert len(fiche["etapes"]) == 4
    assert fiche["etapes"][0] == "Arrêter la machine"
    assert fiche["confiance"] >= 0.9

    assert par_numero["291"]["frequence_valeur"] == 7      # settimanalmente / hebdomadaire
    assert par_numero["292"]["type_maintenance"] == "Remplacement"


def test_manuel_bilingue_version_italienne(tmp_path, monkeypatch):
    """L'agent des méthodes peut exploiter l'autre version du manuel."""
    from app.manuals import analyzer
    from outils import generer_manuels_test as g

    monkeypatch.setattr(g, "DOSSIER", tmp_path)
    r = analyzer.analyser_manuel(g.manuel_bilingue(), langue_preferee="it")

    assert r["diagnostic"]["langue_retenue"] == "it"
    assert r["nb_taches"] == 4
    noms = [t["nom"] for t in r["taches"]]
    assert any("Lubrificazione" in n for n in noms)
    assert not any("Lubrification de la" in n for n in noms)


def test_separation_des_langues_sur_une_ligne():
    from app.manuals.langues import codes_du_document, est_bilingue, separer_langues

    ligne = "IT Frequenza: ogni 6 mesi FR Fréquence : tous les 6 mois"
    assert separer_langues(ligne, {"IT", "FR"}) == [
        ("it", "Frequenza: ogni 6 mesi"), ("fr", "Fréquence : tous les 6 mois")]

    # « de » minuscule est une préposition française, pas un marqueur de langue
    assert separer_langues("Fiche de maintenance N° 289") == []
    pages_fr = ["MANUEL DE MAINTENANCE\nFiche de maintenance N° 12\nEntretien de la machine"]
    assert codes_du_document(pages_fr) == set()
    assert est_bilingue(pages_fr)[0] is False


def test_entete_de_fiche_avec_prefixe_de_langue():
    from app.manuals.analyzer import RE_FICHE, _est_entete_de_fiche

    assert _est_entete_de_fiche("IT Manutenzione Nr. 289")
    assert _est_entete_de_fiche("FR Fiche de maintenance N° 289")
    assert RE_FICHE.match("IT Manutenzione Nr. 289").group(1) == "289"
    assert _est_entete_de_fiche("Maintenance N° 47 — Graissage")


def test_entete_de_fiche_non_supprime_par_le_nettoyage():
    """L'en-tête de fiche revient à chaque page : il ne doit pas être pris pour
    un en-tête de document et supprimé (bug à l'origine des 0 fiche sur 181)."""
    from app.manuals.analyzer import nettoyer_pages

    pages = [f"USINE — Manuel MASTER\nIT Manutenzione Nr. {n} FR Fiche de maintenance N° {n}\n"
             f"IT Frequenza: ogni 6 mesi FR Fréquence : tous les 6 mois\nPage {i + 1}/4"
             for i, n in enumerate((10, 11, 12, 13))]
    nettoyees = nettoyer_pages(pages)

    assert all("Manuel MASTER" not in p for p in nettoyees)      # en-tête réellement répété
    assert sum("Fiche de maintenance N°" in p for p in nettoyees) == 4
