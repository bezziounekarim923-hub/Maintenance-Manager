"""Analyse automatique des manuels de maintenance (PDF).

Pipeline :
    PDF -> extraction du texte page par page -> détection des fiches de maintenance
        -> extraction des champs -> normalisation -> propositions de tâches
           (validation humaine obligatoire avant publication)

L'analyseur ne "publie" jamais une tâche : il produit des *propositions* avec
la page source, afin que le responsable puisse vérifier dans le manuel.
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

from app.maintenance.frequences import Frequence, analyser_frequence
from app.manuals import langues

# --------------------------------------------------------------------------- #
# Modèles
# --------------------------------------------------------------------------- #


@dataclass
class Mesure:
    nom: str
    unite: str | None = None
    mini: float | None = None
    maxi: float | None = None
    limite: float | None = None
    limite_type: str = "min"   # "min" : la valeur doit rester >= limite ; "max" : <= limite


@dataclass
class TacheProposee:
    numero_fiche: str | None
    nom: str
    type_maintenance: str | None = None
    frequence: Frequence = field(default_factory=Frequence)
    duree_prevue: int | None = None          # minutes
    etat_machine_requis: str | None = None
    materiel: str | None = None
    epi: str | None = None
    personnel: str | None = None
    instructions: str = ""
    consigne_securite: str | None = None
    page_source: int | None = None
    etapes: list[str] = field(default_factory=list)
    mesures: list[Mesure] = field(default_factory=list)
    confiance: float = 0.5
    avertissement: str | None = None

    def to_dict(self) -> dict:
        return {
            "numero_fiche": self.numero_fiche,
            "nom": self.nom,
            "type_maintenance": self.type_maintenance,
            "frequence_type": self.frequence.type,
            "frequence_valeur": self.frequence.valeur,
            "frequence_unite": self.frequence.unite,
            "frequence_texte": self.frequence.texte,
            "frequence_libelle": self.frequence.libelle(),
            "condition_declenchement": self.frequence.condition,
            "duree_prevue": self.duree_prevue,
            "etat_machine_requis": self.etat_machine_requis,
            "materiel": self.materiel,
            "epi": self.epi,
            "personnel": self.personnel,
            "instructions": self.instructions,
            "consigne_securite": self.consigne_securite,
            "page_source": self.page_source,
            "etapes": self.etapes,
            "mesures": [m.__dict__ for m in self.mesures],
            "confiance": round(self.confiance, 2),
            "avertissement": self.avertissement,
        }


# --------------------------------------------------------------------------- #
# Extraction du texte
# --------------------------------------------------------------------------- #


def extraire_pdf(chemin: str | Path) -> dict:
    """Extrait le texte ET les tableaux de chaque page du PDF.

    Retourne {"pages": [texte_page1, ...], "tableaux": [[table_page1, ...], ...]}
    où chaque table est une liste de lignes, chaque ligne une liste de cellules.
    """
    import pdfplumber

    pages: list[str] = []
    tableaux: list[list] = []
    with pdfplumber.open(str(chemin)) as pdf:
        for page in pdf.pages:
            try:
                texte = page.extract_text() or ""
            except Exception:
                texte = ""
            tables_page = []
            try:
                for table in (page.extract_tables() or []):
                    lignes = [[(c or "").replace("\n", " ").strip() for c in ligne]
                              for ligne in table if any(c for c in ligne)]
                    if len(lignes) >= 2:
                        tables_page.append(lignes)
            except Exception:
                pass
            if not texte.strip() and tables_page:
                texte = "\n".join(" | ".join(cellules) for t in tables_page for cellules in t)
            elif tables_page:
                # Les couples « étiquette | valeur » des tableaux complètent le texte brut
                ajouts = [" | ".join(c for c in ligne if c)
                          for t in tables_page for ligne in t if 2 <= len(ligne) <= 3]
                if ajouts:
                    texte = texte + "\n" + "\n".join(ajouts)
            pages.append(texte)
            tableaux.append(tables_page)
    return {"pages": pages, "tableaux": tableaux}


def extraire_texte_pdf(chemin: str | Path) -> list[str]:
    """Texte de chaque page (index 0 = page 1)."""
    return extraire_pdf(chemin)["pages"]


RE_NUM_PAGE = re.compile(
    r"^\s*(page\s*)?\d{1,4}\s*(/|sur|of|von|di)?\s*\d{0,4}\s*$", re.IGNORECASE)


def nettoyer_pages(pages: list[str]) -> list[str]:
    """Supprime les en-têtes/pieds de page répétés, la numérotation et les césures.

    Indispensable sur les manuels réels : sans cela, les lignes d'en-tête polluent
    les fiches et faussent la détection des champs.
    """
    if not pages:
        return pages
    def _gabarit(ligne: str) -> str:
        """Ligne « masquée » : les nombres deviennent #, ce qui rend comparables
        « Page 2/12 » et « Page 7/12 »."""
        return re.sub(r"\d+", "#", ligne.strip()).lower()

    compteur: dict[str, int] = {}
    gabarits_de_fiche: set[str] = set()
    for texte in pages:
        lignes = [l.strip() for l in (texte or "").splitlines() if l.strip()]
        for l in set(lignes[:3] + lignes[-3:]):
            if 3 <= len(l) <= 120:
                cle = _gabarit(l)
                compteur[cle] = compteur.get(cle, 0) + 1
                # Un en-tête de fiche revient à chaque page : ce n'est pas un en-tête
                # de document. Le test doit porter sur la ligne réelle, pas sur le
                # gabarit, dont les numéros ont été masqués.
                if _est_entete_de_fiche(l):
                    gabarits_de_fiche.add(cle)
    seuil = max(2, int(len(pages) * 0.5))
    repetees = {l for l, n in compteur.items()
                if n >= seuil and l not in gabarits_de_fiche}

    nettoyees: list[str] = []
    for texte in pages:
        lignes = []
        for ligne in (texte or "").splitlines():
            depouillee = ligne.strip()
            if not depouillee:
                lignes.append("")
                continue
            if _gabarit(depouillee) in repetees or RE_NUM_PAGE.match(depouillee):
                continue
            # Les puces sont souvent extraites sous forme « (cid:127) » ou « ● »
            ligne = re.sub(r"\(cid:\d+\)", "•", ligne)
            lignes.append(ligne.rstrip())
        # Recollage des mots coupés en fin de ligne (« net-\ntoyage »)
        fusionnees: list[str] = []
        for ligne in lignes:
            if fusionnees and fusionnees[-1].endswith("-") and ligne[:1].islower():
                fusionnees[-1] = fusionnees[-1][:-1] + ligne.lstrip()
            else:
                fusionnees.append(ligne)
        nettoyees.append("\n".join(fusionnees))
    return nettoyees


def nb_pages_pdf(chemin: str | Path) -> int:
    import pdfplumber

    with pdfplumber.open(str(chemin)) as pdf:
        return len(pdf.pages)


# --------------------------------------------------------------------------- #
# Détection des fiches
# --------------------------------------------------------------------------- #

# Un préfixe de langue peut subsister sur les manuels multilingues : « IT Manutenzione Nr. 12 »
PREFIXE_LANGUE = r"(?:[\s|(\[]*(?:IT|ITA|FR|FRA|EN|ENG|GB|UK|US|DE|DEU|ES|ESP|PT|NL)[\s:.\-–—)\]]+)?"

RE_FICHE = re.compile(
    r"^\s*" + PREFIXE_LANGUE + r"(?:fiche\s+(?:de\s+)?)?"
    r"(?:maintenance|entretien|operation|op\.|intervention|tache|task|job|service|"
    r"manutenzione|wartung|mantenimiento)\s*"
    r"(?:n[°ºo]?\.?\s*|nr\.?\s*|num(?:ero|ber)?\s*\.?\s*|#\s*)?"
    r"(\d{1,5})\b[\s:.\-–—]*(.*)$",
    re.IGNORECASE,
)
RE_FICHE_COURT = re.compile(
    r"^\s*" + PREFIXE_LANGUE + r"n[°ºo]\.?\s*(\d{1,5})\b[\s:.\-–—]*(.*)$", re.IGNORECASE)
RE_FICHE_MOT = re.compile(
    r"^\s*" + PREFIXE_LANGUE + r"(?:fiche|sheet|scheda|karte|ficha)\s*"
    r"(?:n[°ºo]?\s*|#\s*)?(\d{1,5})\b[\s:.\-–—]*(.*)$", re.IGNORECASE)

ETIQUETTES = {
    # français + anglais + italien + allemand + espagnol (manuels multilingues fréquents)
    "frequence": ("frequence", "periodicite", "intervalle", "frequency", "periodicity",
                  "interval", "frequenza", "periodicita", "haufigkeit", "intervall",
                  "frecuencia", "periodicidad"),
    "type_maintenance": ("type de maintenance", "type d'intervention", "type", "nature",
                         "maintenance type", "tipo di manutenzione", "tipo", "art der wartung",
                         "tipo de mantenimiento"),
    "etat_machine_requis": ("etat de la machine", "etat machine", "condition machine",
                            "conditions de la machine", "etat", "machine state",
                            "machine condition", "stato macchina", "maschinenzustand",
                            "estado de la maquina"),
    "materiel": ("equipement et materiel", "equipement", "materiel", "outillage",
                 "outils", "materiels necessaires", "moyens", "equipment", "tools",
                 "equipment and materials", "attrezzatura", "utensili", "werkzeug",
                 "ausrustung", "herramientas", "equipo"),
    "epi": ("epi", "equipement de protection", "protection individuelle", "ppe",
            "personal protective equipment", "dpi", "psa", "epp"),
    "personnel": ("personnel / duree", "personnel/duree", "personnel", "operateur",
                  "intervenant", "main d'oeuvre", "staff", "personnel / time", "manpower",
                  "personale", "personal"),
    "duree": ("duree", "temps", "temps estime", "duree estimee", "duree prevue",
              "duration", "time", "estimated time", "durata", "tempo", "dauer", "duracion"),
    "instructions": ("instructions", "procedure", "mode operatoire", "operations",
                     "description", "deroulement", "methode", "instruction / procedure",
                     "instructions / procedure", "procedures", "work instructions",
                     "istruzioni", "procedura", "anweisungen", "arbeitsschritte",
                     "instrucciones", "procedimiento"),
    "securite": ("securite", "consigne de securite", "consignes de securite",
                 "avertissement", "attention", "danger", "precautions", "safety",
                 "safety instructions", "warning", "sicurezza", "avvertenza",
                 "sicherheit", "warnung", "seguridad", "advertencia"),
}

# Français, italien, anglais, allemand, espagnol (voir app/manuals/langues.py)
TYPES_MAINTENANCE = langues.TYPES_MAINTENANCE


def _norm(txt: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", txt) if unicodedata.category(c) != "Mn"
    ).lower().strip()


def _etiquette_de(ligne: str) -> tuple[str, str] | None:
    """Si la ligne commence par une étiquette connue, retourne (champ, valeur)."""
    if ":" in ligne:
        gauche, droite = ligne.split(":", 1)
    elif "|" in ligne:
        gauche, droite = ligne.split("|", 1)
    else:
        return None
    if len(gauche) > 60:
        return None
    cle = _norm(gauche).strip(" -–—*•\t")
    cle = re.sub(r"^(?:it|ita|fr|fra|en|eng|gb|uk|us|de|deu|es|esp|pt|nl)\s+", "", cle)
    for champ, variantes in ETIQUETTES.items():
        for v in variantes:
            if cle == v or cle.startswith(v):
                return champ, droite.strip()
    return None


def decouper_fiches(pages: list[str]) -> list[dict]:
    """Découpe le manuel en blocs de fiches de maintenance numérotées."""
    fiches: list[dict] = []
    courante: dict | None = None
    for num_page, texte in enumerate(pages, start=1):
        for ligne in (texte or "").splitlines():
            entete = (RE_FICHE.match(ligne) or RE_FICHE_MOT.match(ligne)
                      or RE_FICHE_COURT.match(ligne))
            if entete and _entete_plausible(ligne):
                if courante:
                    fiches.append(courante)
                courante = {
                    "numero": entete.group(1),
                    "titre": (entete.group(2) or "").strip(" :.-–—"),
                    "page": num_page,
                    "lignes": [],
                }
                continue
            if courante is not None:
                courante["lignes"].append(ligne)
                if len(courante["lignes"]) > 400:  # sécurité
                    fiches.append(courante)
                    courante = None
    if courante:
        fiches.append(courante)
    return fiches


def _est_entete_de_fiche(ligne: str) -> bool:
    """Vrai si la ligne ouvre une fiche de maintenance numérotée."""
    return bool((RE_FICHE.match(ligne) or RE_FICHE_MOT.match(ligne)
                 or RE_FICHE_COURT.match(ligne)) and _entete_plausible(ligne))


def _entete_plausible(ligne: str) -> bool:
    """Évite de confondre une référence au fil du texte avec un vrai en-tête."""
    l = ligne.strip()
    if len(l) > 120:
        return False
    n = _norm(l)
    if n.startswith(("voir ", "cf ", "cf. ", "selon ")):
        return False
    return True


def _valeur_multi_lignes(lignes: list[str], depart: int) -> tuple[str, int]:
    """Récupère une valeur pouvant s'étendre sur plusieurs lignes."""
    morceaux: list[str] = []
    i = depart
    while i < len(lignes):
        ligne = lignes[i]
        if not ligne.strip():
            if morceaux:
                break
            i += 1
            continue
        if _etiquette_de(ligne):
            break
        morceaux.append(ligne.strip())
        i += 1
    return "\n".join(morceaux), i


RE_DUREE = re.compile(
    r"(\d+(?:[.,]\d+)?)\s*(minutes?|min\b|mn\b|heures?|h\b|hrs?\b)", re.IGNORECASE
)


def extraire_duree(texte: str) -> int | None:
    total = None
    for valeur, unite in RE_DUREE.findall(texte or ""):
        v = float(valeur.replace(",", "."))
        u = _norm(unite)
        minutes = int(v * 60) if u.startswith("h") else int(v)
        total = minutes if total is None else total
        break
    return total


UNITES_MESURE = (r"µm|um|mm|cm|m\b|bar|kpa|mpa|psi|°c|c°|kg|g\b|n\.?m|nm|dan|%|v\b|a\b|"
                 r"hz|kw|w\b|l/min|l\b|tr/min|rpm|ml|db")

RE_MESURE = re.compile(
    r"([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ \-'\.]{2,40}?)\s*(?:de reference|de référence|nominale?|admissible)?\s*"
    r"[:=]?\s*(?:entre\s+)?"
    r"(\d+(?:[.,]\d+)?)\s*(?:[-–—à]|\.\.\.?|et)?\s*(\d+(?:[.,]\d+)?)?\s*"
    r"(" + UNITES_MESURE + r")",
    re.IGNORECASE,
)
RE_LIMITE = re.compile(
    r"(?:valeur\s+|seuil\s+|cote\s+|acceptable\s+|wear\s+|service\s+)?limit[e]?"
    r"(?:\s+(?:acceptable|admissible|d'usure|mini\w*|maxi\w*|value))?"
    r"\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*(" + UNITES_MESURE + r")?",
    re.IGNORECASE,
)
RE_LIMITE_MAXI = re.compile(
    r"(?:maxi\w*|au maximum|ne pas depasser|ne pas dépasser|max\.?|jusqu'a|jusqu'à|<=?|inferieur|inférieur)"
    r"\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*(" + UNITES_MESURE + r")",
    re.IGNORECASE,
)
RE_LIMITE_MINI = re.compile(
    r"(?:mini\w*|au minimum|min\.?|>=?|superieur|supérieur|au moins)"
    r"\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*(" + UNITES_MESURE + r")",
    re.IGNORECASE,
)

# Mots qui ne désignent jamais une grandeur mesurée
MOTS_NON_MESURE_EXACTS = {
    "reference", "valeur", "limite", "limit", "code", "page", "type", "version", "modele",
    "numero", "fiche", "note", "item", "total",
}
MOTS_NON_MESURE_PREFIXES = (
    "limite", "acceptable limit", "wear limit", "valeur limite", "duree", "frequence",
    "periodicite", "tolerance maxi", "page ", "figure", "photo", "article", "chapitre",
    "maintenance", "operation", "tous les", "toutes les", "chaque", "apres", "environ",
    "maxi", "mini", "max ", "min ", "ne pas", "au maximum", "au minimum", "jusqu", "seuil",
    "inferieur", "superieur", "au moins", "soit", "every", "each",
)


# Grandeurs physiques usuelles : si le nom détecté en contient une, on ne garde
# que la fin du libellé à partir de cette grandeur (« serrer au couple » -> « couple »).
GRANDEURS = (
    "pression", "temperature", "couple", "rugosite", "jeu", "tension", "debit", "epaisseur",
    "niveau", "vitesse", "intensite", "resistance", "bruit", "vibration", "longueur",
    "diametre", "force", "puissance", "poids", "masse", "hauteur", "largeur", "angle",
    "usure", "course", "serrage", "concentration", "ph", "humidite", "roughness",
    "pressure", "torque", "clearance", "thickness", "speed", "flow", "voltage", "current",
    "temperature", "level", "noise", "play",
)


def _affiner_nom_mesure(nom: str) -> str:
    """Réduit le libellé d'une mesure à la grandeur mesurée."""
    nom = re.split(r"[.;:•]", nom)[-1].strip()
    mots = nom.split()
    normalises = [_norm(m) for m in mots]
    for i, mot in enumerate(normalises):
        if any(mot.startswith(g) for g in GRANDEURS):
            nom = " ".join(mots[i:])
            break
    else:
        nom = " ".join(mots[-4:])
    return nom.strip(" -'\"")


def _nombre_mesure(txt: str) -> float:
    return float(txt.replace(",", "."))


def extraire_mesures(texte: str) -> list[Mesure]:
    """Détecte les mesures et leurs seuils. Les seuils ne sont jamais inventés :
    ils proviennent uniquement du texte du manuel."""
    contenu = texte or ""
    limite, limite_type = None, "min"
    m = RE_LIMITE_MAXI.search(contenu)
    if m:
        limite, limite_type = _nombre_mesure(m.group(1)), "max"
    else:
        m = RE_LIMITE_MINI.search(contenu)
        if m:
            limite, limite_type = _nombre_mesure(m.group(1)), "min"
    m = RE_LIMITE.search(contenu)
    if m and limite is None:
        limite = _nombre_mesure(m.group(1))
        contexte = _norm(contenu[max(0, m.start() - 40):m.end() + 20])
        limite_type = "max" if any(x in contexte for x in ("maxi", "ne pas depasser",
                                                           "au maximum")) else "min"

    mesures: list[Mesure] = []
    for nom, v1, v2, unite in RE_MESURE.findall(contenu):
        nom_propre = re.sub(r"\s+", " ", nom.strip(" -•*\t.")).strip()
        nom_propre = _affiner_nom_mesure(nom_propre)
        cle = _norm(nom_propre)
        if (cle in MOTS_NON_MESURE_EXACTS
                or any(cle.startswith(mot) for mot in MOTS_NON_MESURE_PREFIXES)
                or len(nom_propre) < 3):
            continue
        if cle.split()[-1] in ("de", "du", "des", "la", "le", "les", "a", "en", "et"):
            nom_propre = " ".join(nom_propre.split()[:-1])
            if len(nom_propre) < 3:
                continue
        v_a = _nombre_mesure(v1)
        v_b = _nombre_mesure(v2) if v2 else None
        mini, maxi = (v_a, v_b) if v_b is not None else (v_a, None)
        mesures.append(Mesure(nom=nom_propre[0].upper() + nom_propre[1:], unite=unite,
                              mini=mini, maxi=maxi, limite=limite, limite_type=limite_type))
    # dédoublonnage par nom
    vues, uniques = set(), []
    for mesure in mesures:
        cle = _norm(mesure.nom)
        if cle in vues:
            continue
        vues.add(cle)
        uniques.append(mesure)
    return uniques[:5]


RE_ETAPE = re.compile(r"^\s*(?:[-•*▪‣]|\d{1,2}[.)°]|[a-h][.)])\s+(.{3,})$")


RE_ENUM_INLINE = re.compile(
    r"(?<=[^\n])\s+(\d{1,2})[.)]\s+(?=[A-ZÀ-ÿ«\"])"
)


def _eclater_enumerations(texte: str) -> str:
    """Place chaque « 1. … 2. … » d'une même ligne sur sa propre ligne.

    Les plans de maintenance en tableau écrivent souvent toute la procédure dans
    une cellule : « 1. Consigner la machine 2. Nettoyer les rouleaux ».
    """
    return RE_ENUM_INLINE.sub(lambda m: "\n" + m.group(1) + ". ", texte)


def decouper_etapes(instructions: str) -> list[str]:
    """Transforme une procédure en étapes de checklist."""
    etapes: list[str] = []
    for ligne in _eclater_enumerations(instructions or "").splitlines():
        ligne = ligne.strip()
        if not ligne:
            continue
        m = RE_ETAPE.match(ligne)
        if m:
            etapes.append(m.group(1).strip(" .;"))
        elif etapes and ligne[0].islower() and len(ligne) < 90:
            etapes[-1] = f"{etapes[-1]} {ligne}".strip()
        else:
            etapes.append(ligne.strip(" .;"))
    if len(etapes) <= 1 and instructions:
        # Découpage par phrases / points-virgules
        brut = re.split(r"[;.\n]\s*", instructions)
        etapes = [p.strip() for p in brut if len(p.strip()) > 4]
    # nettoyage
    resultat: list[str] = []
    for e in etapes:
        e = re.sub(r"\s+", " ", e).strip()
        e = re.sub(r"[\s.;:-]+\d{1,2}[.)]?$", "", e).strip()
        if 3 < len(e) <= 300 and e.lower() not in (x.lower() for x in resultat):
            resultat.append(e[0].upper() + e[1:])
    return resultat[:30]


def deviner_type(texte: str, titre: str | None = None) -> str | None:
    return langues.deviner_type(texte, titre)


def analyser_fiche(fiche: dict) -> TacheProposee | None:
    lignes: list[str] = fiche["lignes"]
    champs: dict[str, str] = {}
    autres: list[str] = []
    i = 0
    while i < len(lignes):
        ligne = lignes[i]
        et = _etiquette_de(ligne)
        if et:
            champ, valeur = et
            suite, i = _valeur_multi_lignes(lignes, i + 1)
            complet = "\n".join(x for x in (valeur, suite) if x).strip()
            champs[champ] = (champs.get(champ, "") + "\n" + complet).strip()
            continue
        if ligne.strip():
            autres.append(ligne.strip())
        i += 1

    titre = fiche["titre"] or ""
    if not titre:
        for ligne in autres[:3]:
            if 4 <= len(ligne) <= 120:
                titre = ligne
                break
    if not titre:
        titre = f"Maintenance N° {fiche['numero']}"

    instructions = champs.get("instructions", "")
    if not instructions:
        instructions = "\n".join(autres)

    freq_txt = champs.get("frequence", "")
    frequence = analyser_frequence(freq_txt)
    if frequence.type == "ponctuelle" and not freq_txt:
        # Recherche d'une fréquence au fil du texte de la fiche
        bloc = "\n".join(lignes)
        candidat = _chercher_frequence_texte(bloc)
        if candidat:
            frequence = candidat

    duree = extraire_duree(champs.get("duree", "") or champs.get("personnel", ""))
    if duree is None:
        duree = extraire_duree("\n".join(lignes[:20]))

    proposee = TacheProposee(
        numero_fiche=fiche["numero"],
        nom=re.sub(r"\s+", " ", titre).strip(),
        type_maintenance=champs.get("type_maintenance") or deviner_type(titre + " " + instructions),
        frequence=frequence,
        duree_prevue=duree,
        etat_machine_requis=champs.get("etat_machine_requis"),
        materiel=champs.get("materiel"),
        epi=champs.get("epi"),
        personnel=champs.get("personnel"),
        instructions=instructions.strip(),
        consigne_securite=champs.get("securite"),
        page_source=fiche["page"],
        etapes=decouper_etapes(instructions),
        mesures=extraire_mesures("\n".join(lignes)),
    )
    proposee.confiance = _confiance(proposee, champs)
    if not proposee.instructions and not proposee.frequence.valeur and len(proposee.nom) < 5:
        return None
    return proposee


# Périodicités en français, italien, anglais, allemand et espagnol
RE_FREQ_LIBRE = langues.RE_PERIODICITE


def _chercher_frequence_texte(bloc: str) -> Frequence | None:
    return _frequence_du_bloc(bloc)[0]


def _frequence_du_bloc(bloc: str) -> tuple[Frequence | None, str]:
    """Cherche une périodicité dans un texte libre, quelle que soit la langue.

    Retourne la fréquence et l'extrait du manuel qui l'a produite (traçabilité §10).
    """
    m = RE_FREQ_LIBRE.search(bloc or "")
    if not m:
        return None, ""
    extrait = m.group(1)
    f = analyser_frequence(langues.normaliser_nombres_en_lettres(extrait))
    if not (f.valeur or f.condition):
        return None, extrait
    return f, extrait


# Bornes de vraisemblance : au-delà, la périodicité est probablement mal lue
LIMITES_FREQUENCE = {"jours": 366, "mois": 60, "heures": 50000, "metres": 10_000_000,
                     "cycles": 10_000_000, "coupes": 10_000_000}


def _frequence_douteuse(f: Frequence) -> str | None:
    """Message d'alerte si la périodicité extraite paraît invraisemblable (§9, §48)."""
    if not f or not f.valeur:
        return None
    limite = LIMITES_FREQUENCE.get(f.unite or "")
    if limite and f.valeur > limite:
        return (f"Périodicité inhabituelle lue dans le manuel ({f.libelle()}) :"
                " à vérifier sur la page source avant validation.")
    return None


def _confiance(t: TacheProposee, champs: dict) -> float:
    score = 0.3
    if t.numero_fiche:
        score += 0.15
    if champs.get("frequence"):
        score += 0.2
    elif t.frequence.valeur:
        score += 0.1
    if t.instructions:
        score += 0.15
    if t.etapes:
        score += 0.1
    if t.duree_prevue:
        score += 0.05
    if t.materiel or t.epi:
        score += 0.05
    return min(score, 0.99)


# --------------------------------------------------------------------------- #
# Mode de secours : détection par paragraphes contenant une fréquence
# --------------------------------------------------------------------------- #


def analyser_paragraphes(pages: list[str]) -> list[TacheProposee]:
    """Manuels rédigés en texte suivi : on repère les paragraphes qui portent une
    périodicité et on leur donne pour titre le dernier intitulé de section rencontré.

    Sans cela, le titre proposé serait la première ligne du paragraphe, c'est-à-dire
    souvent la première étape de la procédure (« 1 Positionner la chaîne… »).
    """
    propositions: list[TacheProposee] = []
    for num_page, texte in enumerate(pages, start=1):
        section = ""              # dernier titre de section vu sur la page
        section_page = num_page
        for bloc in re.split(r"\n\s*\n", texte or ""):
            bloc = bloc.strip()
            if not bloc:
                continue
            lignes = [l.strip() for l in bloc.splitlines() if l.strip()]
            # Un bloc court qui ressemble à un titre devient la section courante
            if len(lignes) <= 2 and langues.est_titre_maintenance(lignes[0]):
                section, section_page = lignes[0], num_page
                continue
            if len(bloc) < 25 or len(bloc) > 4000:
                continue
            frequence, extrait = _frequence_du_bloc(bloc)
            if not frequence:
                continue
            titre, instructions = _titre_et_corps(lignes, section)
            if not titre:
                continue
            proposee = TacheProposee(
                numero_fiche=None,
                nom=titre,
                type_maintenance=deviner_type(bloc, titre),
                frequence=frequence,
                duree_prevue=extraire_duree(bloc),
                instructions=instructions,
                page_source=num_page if not section else min(num_page, section_page) or num_page,
                etapes=decouper_etapes(instructions),
                mesures=extraire_mesures(bloc),
            )
            proposee.avertissement = _frequence_douteuse(frequence)
            proposee.confiance = _confiance_paragraphe(proposee, bool(section), extrait)
            propositions.append(proposee)
    return _fusionner_par_section(propositions)


RE_NUMERO_ETAPE = re.compile(r"^\s*(?:\d{1,2}|[a-z])\s*[.)\-–]\s+")


def _titre_et_corps(lignes: list[str], section: str) -> tuple[str, str]:
    """Choisit l'intitulé le plus précis pour la tâche et renvoie le corps de la procédure.

    Sur une page réelle, l'en-tête de chapitre (« 7. MANUTENZIONE PREVENTIVA ») précède
    l'intitulé de l'opération (« Lubrificazione della catena di trasmissione ») : c'est ce
    dernier, le plus proche du texte, qu'il faut retenir.
    """
    corps = "\n".join(lignes)
    # On ne cherche un titre que dans l'en-tête du bloc, avant la première étape
    limite = next((i for i, l in enumerate(lignes) if langues.est_ligne_etape(l)), len(lignes))
    entete = lignes[:max(1, min(limite, 6))]

    candidats = [i for i, l in enumerate(entete) if langues.est_titre_maintenance(l)]
    if candidats:
        i = candidats[-1]          # le plus spécifique = le dernier avant le texte
        return _nettoyer_titre(entete[i]), "\n".join(lignes[i + 1:]) or corps
    if section:
        return _nettoyer_titre(section), corps
    premiere = lignes[0]
    if langues.est_ligne_etape(premiere) or len(premiere) > 90:
        return "", ""
    return _nettoyer_titre(premiere), "\n".join(lignes[1:]) or corps


def _nettoyer_titre(ligne: str) -> str:
    titre = RE_NUMERO_ETAPE.sub("", re.sub(r"\s+", " ", ligne or "").strip())
    titre = titre.strip(" .:;-–—•*")
    return titre[:150]


def _confiance_paragraphe(t: TacheProposee, avec_section: bool, extrait: str) -> float:
    score = 0.30
    if avec_section or langues.est_titre_maintenance(t.nom):
        score += 0.15
    if t.type_maintenance:
        score += 0.10
    if len(t.etapes) >= 2:
        score += 0.10
    if t.duree_prevue:
        score += 0.05
    if t.mesures:
        score += 0.05
    if t.frequence.valeur and not t.avertissement:
        score += 0.10
    if t.avertissement:
        score -= 0.10
    return max(0.15, min(score, 0.9))


def _fusionner_par_section(propositions: list[TacheProposee]) -> list[TacheProposee]:
    """Un même entretien décrit sur plusieurs paragraphes ne doit produire qu'une tâche."""
    fusionnees: dict[tuple, TacheProposee] = {}
    for p in propositions:
        cle = (_norm(p.nom)[:80], p.frequence.type, p.frequence.valeur, p.frequence.unite)
        existante = fusionnees.get(cle)
        if existante is None:
            fusionnees[cle] = p
            continue
        # On conserve la description la plus complète et la première page source
        if len(p.instructions) > len(existante.instructions):
            existante.instructions = p.instructions
            existante.etapes = p.etapes
        existante.page_source = min(existante.page_source or 1, p.page_source or 1)
        existante.mesures = existante.mesures or p.mesures
        existante.duree_prevue = existante.duree_prevue or p.duree_prevue
        existante.confiance = max(existante.confiance, p.confiance)
    return list(fusionnees.values())


# Mode « plan de maintenance » : tableau récapitulatif des opérations
# --------------------------------------------------------------------------- #

COLONNES = {
    "numero": ("n", "n°", "no", "num", "numero", "code", "ref", "reference", "id", "item",
               "fiche", "task no", "n° fiche", "n° maintenance", "n° op"),
    "nom": ("operation", "operations", "designation", "libelle", "intitule", "tache", "taches",
            "description", "travaux", "activite", "intervention", "maintenance", "task",
            "activity", "work", "descrizione", "beschreibung", "descripcion"),
    "frequence": ("frequence", "periodicite", "periode", "intervalle", "echeance", "frequency",
                  "interval", "period", "frequenza", "haufigkeit", "frecuencia"),
    "type": ("type", "nature", "categorie", "art"),
    "duree": ("duree", "temps", "duration", "time", "durata", "dauer", "duracion"),
    "personnel": ("personnel", "intervenant", "executant", "qui", "staff", "operateur"),
    "materiel": ("materiel", "outillage", "outils", "equipement", "tools", "equipment"),
    "etat": ("etat machine", "etat de la machine", "etat", "machine state", "condition"),
    "epi": ("epi", "ppe", "protection"),
    "instructions": ("instructions", "procedure", "mode operatoire", "methode", "observations",
                     "commentaire", "remarques", "details"),
}


def _identifier_colonnes(entete: list[str]) -> dict[int, str]:
    """Associe chaque colonne d'un tableau à un champ connu."""
    correspondances: dict[int, str] = {}
    for i, cellule in enumerate(entete):
        cle = _norm(cellule).strip(" .:*#")
        if not cle:
            continue
        for champ, variantes in COLONNES.items():
            if champ in correspondances.values():
                continue
            if cle in variantes or any(cle.startswith(v) and len(v) > 3 for v in variantes):
                correspondances[i] = champ
                break
    return correspondances


def analyser_tableaux(tableaux_par_page: list[list]) -> list[TacheProposee]:
    """Extrait les tâches d'un tableau « plan de maintenance » (cas très fréquent)."""
    propositions: list[TacheProposee] = []
    for num_page, tables in enumerate(tableaux_par_page or [], start=1):
        for table in tables:
            if len(table) < 2:
                continue
            colonnes = _identifier_colonnes(table[0])
            champs = set(colonnes.values())
            if "frequence" not in champs or not {"nom", "instructions"} & champs:
                continue
            for ligne in table[1:]:
                valeurs = {colonnes[i]: (ligne[i] or "").strip()
                           for i in colonnes if i < len(ligne)}
                nom = valeurs.get("nom") or valeurs.get("instructions") or ""
                freq_txt = valeurs.get("frequence", "")
                if len(nom.strip()) < 3 or not freq_txt.strip():
                    continue
                if _norm(nom) in ("operation", "designation", "tache", "description"):
                    continue  # ligne d'en-tête répétée
                frequence = analyser_frequence(freq_txt)
                instructions = valeurs.get("instructions", "")
                etapes = decouper_etapes(instructions) if instructions else []
                if not etapes:
                    etapes = decouper_etapes(nom)
                numero = (valeurs.get("numero") or "").strip(" .#") or None
                proposee = TacheProposee(
                    numero_fiche=numero if numero and any(c.isdigit() for c in numero) else None,
                    nom=re.sub(r"\s+", " ", nom).strip()[:200],
                    type_maintenance=valeurs.get("type") or deviner_type(nom + " " + instructions),
                    frequence=frequence,
                    duree_prevue=extraire_duree(valeurs.get("duree", "")),
                    etat_machine_requis=valeurs.get("etat") or None,
                    materiel=valeurs.get("materiel") or None,
                    epi=valeurs.get("epi") or None,
                    personnel=valeurs.get("personnel") or None,
                    instructions=instructions or nom,
                    page_source=num_page,
                    etapes=etapes,
                    mesures=extraire_mesures(f"{nom} {instructions}"),
                )
                proposee.confiance = 0.55 + (0.15 if frequence.valeur else 0) \
                    + (0.1 if numero else 0) + (0.1 if instructions else 0)
                propositions.append(proposee)
    return propositions


# --------------------------------------------------------------------------- #
# Mode « rubriques périodiques » : un titre de périodicité suivi d'une liste
#   ENTRETIEN JOURNALIER
#     • Vérifier le niveau d'huile hydraulique
#     • Contrôler l'absence de fuite
# C'est la mise en page la plus fréquente des manuels constructeurs.
# --------------------------------------------------------------------------- #

RE_PUCE = re.compile(r"^\s*[•▪‣◦·*\-–—o]\s+|^\s*\d{1,2}\s*[.)]\s+")
MOTS_RUBRIQUE = ("entretien", "maintenance", "operations", "operation", "controles",
                 "controle", "verifications", "interventions", "travaux", "graissage",
                 "manutenzione", "wartung", "mantenimiento", "service", "inspection",
                 "de fonctionnement", "de service", "de travail", "machine", "periodicite",
                 "frequence")


def _entete_periodique(ligne: str) -> Frequence | None:
    """Vrai si la ligne EST un titre de périodicité (« TOUTES LES 500 HEURES »).

    Une phrase du texte courant qui contient une périodicité n'en est pas un :
    seul un intitulé, sans autre contenu que la périodicité, est retenu.
    """
    brut = (ligne or "").strip()
    if brut.endswith((".", ";", ",")) or _etiquette_de(brut):
        return None                       # phrase, ou champ « Périodicité : … » d'une fiche
    l = brut.strip(" .:—–-")
    if not (3 <= len(l) <= 90):
        return None
    m = RE_FREQ_LIBRE.search(l)
    if not m:
        return None
    # Ce qui reste une fois la périodicité retirée doit être un simple habillage
    reste = re.sub(r"[^a-z ]", " ", _norm(l.replace(m.group(1), " ")))
    inconnus = [x for x in reste.split() if len(x) > 2 and x not in MOTS_RUBRIQUE]
    if len(inconnus) > 1:
        return None
    f = analyser_frequence(langues.normaliser_nombres_en_lettres(l))
    return f if (f.valeur or f.condition) else None


def _est_operation(ligne: str) -> bool:
    """Ligne d'une liste d'opérations d'entretien."""
    l = (ligne or "").strip()
    if not (5 <= len(l) <= 200):
        return False
    if _etiquette_de(l):
        return False                      # « Type de maintenance : … » est un champ, pas une tâche
    if RE_PUCE.match(l):
        return True
    n = _norm(RE_PUCE.sub("", l))
    premier = n.split()[0] if n.split() else ""
    return premier in langues.VERBES_PROCEDURE or bool(langues.deviner_type(n.split(" de ")[0]))


def analyser_rubriques(pages: list[str]) -> list[TacheProposee]:
    propositions: list[TacheProposee] = []
    for num_page, texte in enumerate(pages, start=1):
        lignes = [l.rstrip() for l in (texte or "").splitlines()]
        i = 0
        while i < len(lignes):
            frequence = _entete_periodique(lignes[i])
            if not frequence:
                i += 1
                continue
            titre_rubrique = lignes[i].strip(" .:—–-")
            operations: list[str] = []
            j = i + 1
            vides = 0
            while j < len(lignes) and len(operations) < 40:
                ligne = lignes[j].strip()
                if not ligne:
                    vides += 1
                    if vides >= 3 and operations:
                        break
                    j += 1
                    continue
                if _entete_periodique(ligne):
                    break
                if _est_operation(ligne):
                    operations.append(RE_PUCE.sub("", ligne).strip(" .;:"))
                    vides = 0
                    hors_liste = 0
                elif operations and ligne[:1].islower() and len(ligne) < 90:
                    operations[-1] = f"{operations[-1]} {ligne}".strip()   # ligne repliée
                else:
                    hors_liste = locals().get("hors_liste", 0) + 1
                    if operations or hors_liste >= 2:
                        break
                j += 1
            if len(operations) < 2:
                i = max(j, i + 1)         # une rubrique isolée est presque toujours un faux positif
                continue
            for op in operations:
                nom = re.sub(r"\s+", " ", op).strip()
                if len(nom) < 5:
                    continue
                proposee = TacheProposee(
                    numero_fiche=None,
                    nom=nom[:200],
                    type_maintenance=deviner_type(nom, nom),
                    frequence=frequence,
                    duree_prevue=extraire_duree(nom),
                    instructions=nom,
                    page_source=num_page,
                    etapes=[],
                    mesures=extraire_mesures(nom),
                    confiance=0.7,
                )
                proposee.avertissement = _frequence_douteuse(frequence)
                proposee.instructions = f"{titre_rubrique} — {nom}"
                propositions.append(proposee)
            i = j
    return propositions


# --------------------------------------------------------------------------- #
# Mode « grille de périodicités » : une colonne par périodicité, croix dans les cases
#   Opération                        | J | H | M | T | A
#   Graissage des roulements         |   | X |   |   |
# --------------------------------------------------------------------------- #

MARQUES = {"x", "xx", "*", "o", "●", "•", "✓", "v", "1", "√", "◆", "■"}

# Codes de périodicité utilisés dans les grilles françaises
CODES_PERIODICITE = {
    "j": (1, "jours"), "q": (1, "jours"), "d": (1, "jours"),
    "h": (7, "jours"), "hb": (7, "jours"), "w": (7, "jours"),
    "s": (7, "jours"), "sem": (7, "jours"),
    "b": (15, "jours"), "qz": (15, "jours"),
    "m": (1, "mois"), "me": (1, "mois"),
    "t": (3, "mois"), "tr": (3, "mois"), "q3": (3, "mois"),
    "se": (6, "mois"), "sm": (6, "mois"), "6m": (6, "mois"),
    "a": (12, "mois"), "an": (12, "mois"), "y": (12, "mois"),
    "2a": (24, "mois"),
}

RE_LEGENDE = re.compile(
    r"\b([A-Za-z0-9]{1,3})\s*[=:]\s*([A-Za-zéèêëàâîïôöùûü/ ]{4,30})", re.IGNORECASE)


def _legende_periodicites(pages: list[str]) -> dict[str, Frequence]:
    """Lit la légende du plan (« J = journalier, H = hebdomadaire… »).

    Le manuel dit lui-même ce que signifient ses codes : c'est plus fiable
    que n'importe quelle convention supposée.
    """
    legende: dict[str, Frequence] = {}
    for texte in pages[:20]:
        for code, libelle in RE_LEGENDE.findall(texte or ""):
            f = analyser_frequence(langues.normaliser_nombres_en_lettres(libelle))
            if f.valeur:
                legende[_norm(code)] = f
    return legende


def _frequence_de_colonne(entete: str, legende: dict[str, Frequence]) -> Frequence | None:
    """Interprète l'en-tête d'une colonne de périodicité."""
    cle = _norm(entete).strip(" .:*#()")
    if not cle:
        return None
    if cle in legende:
        return legende[cle]
    f = analyser_frequence(langues.normaliser_nombres_en_lettres(entete))
    if f.valeur:
        return f
    if cle in CODES_PERIODICITE:
        valeur, unite = CODES_PERIODICITE[cle]
        return Frequence(("calendaire"), float(valeur), unite, texte=entete)
    return None


def analyser_grille(tableaux_par_page: list[list], pages: list[str]) -> list[TacheProposee]:
    legende = _legende_periodicites(pages)
    propositions: list[TacheProposee] = []
    for num_page, tables in enumerate(tableaux_par_page or [], start=1):
        for table in tables:
            if len(table) < 2 or len(table[0]) < 3:
                continue
            entete = table[0]
            colonnes_freq = {}
            for i, cellule in enumerate(entete[1:], start=1):
                f = _frequence_de_colonne(cellule, legende)
                if f:
                    colonnes_freq[i] = f
            if len(colonnes_freq) < 2:
                continue          # ce n'est pas une grille de périodicités
            # Colonne du libellé : la première qui n'est pas une périodicité
            col_nom = next((i for i in range(len(entete)) if i not in colonnes_freq), 0)
            for ligne in table[1:]:
                if col_nom >= len(ligne):
                    continue
                nom = re.sub(r"\s+", " ", (ligne[col_nom] or "")).strip(" .;:")
                if len(nom) < 5 or _norm(nom) in ("operation", "operations", "designation",
                                                  "tache", "taches", "description"):
                    continue
                for i, frequence in colonnes_freq.items():
                    if i >= len(ligne):
                        continue
                    valeur = _norm((ligne[i] or "")).strip(" .")
                    if valeur not in MARQUES:
                        continue
                    proposee = TacheProposee(
                        numero_fiche=None,
                        nom=nom[:200],
                        type_maintenance=deviner_type(nom, nom),
                        frequence=frequence,
                        duree_prevue=None,
                        instructions=f"{nom} — périodicité « {entete[i]} » du plan d'entretien",
                        page_source=num_page,
                        etapes=[],
                        mesures=extraire_mesures(nom),
                        confiance=0.7,
                    )
                    proposee.avertissement = _frequence_douteuse(frequence)
                    propositions.append(proposee)
    return propositions


def analyser_manuel(chemin: str | Path, langue_preferee: str = "fr") -> dict:
    """Analyse complète d'un manuel PDF : retourne les propositions de tâches."""
    extrait = extraire_pdf(chemin)
    return analyser_pages(extrait["pages"], extrait["tableaux"], langue_preferee)


def analyser_pages(pages: list[str], tableaux: list[list] | None = None,
                   langue_preferee: str = "fr") -> dict:
    """Analyse le contenu d'un manuel (texte des pages + tableaux éventuels).

    Trois stratégies sont essayées et la plus productive est retenue :
      1. fiches de maintenance numérotées ;
      2. tableau « plan de maintenance » (N° / opération / périodicité / durée) ;
      3. paragraphes contenant une périodicité.
    """
    pages = nettoyer_pages(pages)

    # Manuel multilingue : on ne garde qu'une langue, sinon aucun en-tête n'est
    # reconnu et les intitulés proposés mélangent les deux versions (§8).
    bilingue, langues_presentes = langues.est_bilingue(pages)
    if bilingue:
        retenue = langue_preferee if langue_preferee in langues_presentes else langues_presentes[0]
        pages = langues.extraire_langue(pages, retenue)
    else:
        retenue = None

    diagnostic = _diagnostic(pages)
    diagnostic["bilingue"] = bilingue
    diagnostic["langues_presentes"] = langues_presentes
    diagnostic["langue_retenue"] = retenue

    fiches = decouper_fiches(pages)
    candidats = [
        ("fiches", [p for p in (analyser_fiche(f) for f in fiches) if p]),
        ("tableau", analyser_tableaux(tableaux or [])),
        ("grille", analyser_grille(tableaux or [], pages)),
        ("rubriques", analyser_rubriques(pages)),
        ("paragraphes", analyser_paragraphes(pages)),
    ]
    candidats.sort(key=lambda c: (-_score(c[1]), -len(c[1])))

    # Un manuel réel mélange souvent les mises en page (un plan en grille ET des
    # fiches détaillées) : on part de la meilleure stratégie puis on complète avec
    # ce que les autres ont trouvé en plus, sans jamais dupliquer une opération.
    STRUCTUREES = ("fiches", "tableau", "grille", "rubriques")
    structurees_trouvees = sum(len(t) for nom, t in candidats if nom in STRUCTUREES)

    propositions: list[TacheProposee] = []
    methodes_retenues: list[str] = []
    for nom_methode, trouvees in candidats:
        # La lecture au fil du texte est un filet de sécurité : elle n'est utilisée
        # que si aucune mise en page structurée n'a été reconnue, sinon elle ajoute du bruit.
        if nom_methode == "paragraphes" and structurees_trouvees >= 2:
            continue
        avant = len(propositions)
        propositions = _completer(propositions, trouvees)
        if len(propositions) > avant:
            methodes_retenues.append(nom_methode)
    methode = methodes_retenues[0] if methodes_retenues else "aucune"

    propositions = _dedoublonner(propositions)
    for p in propositions:
        p.avertissement = p.avertissement or _frequence_douteuse(p.frequence)
    propositions.sort(key=lambda p: (-p.confiance, p.page_source or 0))

    diagnostic["nb_fiches_detectees"] = len(fiches)
    diagnostic["methodes"] = methodes_retenues
    diagnostic["par_methode"] = {nom: len(liste) for nom, liste in candidats}
    diagnostic["message"] = diagnostic["message"] or _conseil(propositions, diagnostic)
    return {
        "nb_pages": len(pages),
        "methode": methode,
        "methodes": methodes_retenues,
        "langue": diagnostic["langue"],
        "nb_taches": len(propositions),
        "nb_a_verifier": sum(1 for p in propositions if p.avertissement),
        "taches": [p.to_dict() for p in propositions],
        "diagnostic": diagnostic,
    }


def _conseil(propositions: list[TacheProposee], diagnostic: dict) -> str:
    """Explique à l'agent des méthodes pourquoi la moisson est maigre (§54)."""
    if len(propositions) >= 5:
        return ""
    langue = diagnostic.get("langue_code", "fr")
    debut = (f"Peu de tâches ont été détectées sur {diagnostic['nb_pages_texte']} page(s) "
             f"de texte")
    if langue != "fr":
        debut += f", dans un manuel rédigé en {diagnostic['langue']}"
    return (debut + ". Vérifiez que le manuel contient bien un plan d'entretien avec des "
            "périodicités (« toutes les 500 heures », « ogni 6 mesi »…). Les chapitres "
            "purement descriptifs n'en contiennent pas : dans ce cas, créez les gammes "
            "à la main à partir du chapitre « maintenance » du manuel.")


def _completer(retenues: list[TacheProposee],
               nouvelles: list[TacheProposee]) -> list[TacheProposee]:
    """Ajoute les opérations qu'une autre stratégie a vues en plus, sans doublon."""
    connues = {_cle_tache(p) for p in retenues}
    resultat = list(retenues)
    for p in nouvelles:
        cle = _cle_tache(p)
        if cle in connues:
            continue
        connues.add(cle)
        resultat.append(p)
    return resultat


def _cle_tache(p: TacheProposee) -> str:
    """Identité d'une opération : son intitulé, indépendamment de la mise en page.

    Les croix des grilles (« … de broche X ») et la ponctuation sont ignorées.
    """
    mots = [m for m in re.sub(r"[^a-z0-9]+", " ", _norm(p.nom)).split() if len(m) > 1]
    return " ".join(mots)[:70]


def _score(propositions: list[TacheProposee]) -> float:
    """Qualité globale d'un jeu de propositions (nombre pondéré par la confiance)."""
    if not propositions:
        return 0.0
    avec_frequence = sum(1 for p in propositions if p.frequence.valeur or p.frequence.condition)
    confiance = sum(p.confiance for p in propositions) / len(propositions)
    return avec_frequence * (0.5 + confiance)


def _diagnostic(pages: list[str]) -> dict:
    """Informations d'aide au diagnostic lorsqu'aucune tâche n'est détectée."""
    caracteres = sum(len(p or "") for p in pages)
    pages_vides = sum(1 for p in pages if len((p or "").strip()) < 20)
    echantillon = "\n".join((p or "")[:1500] for p in pages[:40])
    code_langue, libelle_langue = langues.detecter_langue(echantillon)
    scanne = len(pages) > 0 and caracteres < 200 * max(1, len(pages)) and pages_vides >= len(pages) / 2
    if scanne:
        message = ("Le PDF ne contient presque pas de texte : il s'agit probablement d'un manuel "
                   "scanné (images). Une reconnaissance de caractères (OCR) est nécessaire, ou "
                   "les tâches doivent être saisies manuellement.")
    else:
        message = ""
    return {
        "caracteres_extraits": caracteres,
        "pages_sans_texte": pages_vides,
        "nb_pages_texte": len(pages) - pages_vides,
        "nb_pages": len(pages),
        "langue": libelle_langue,
        "langue_code": code_langue,
        "pdf_scanne": bool(scanne),
        "message": message,
    }


def _dedoublonner(propositions: list[TacheProposee]) -> list[TacheProposee]:
    vues: dict[tuple, TacheProposee] = {}
    for p in propositions:
        cle = (p.numero_fiche, _norm(p.nom)[:60])
        existante = vues.get(cle)
        if existante is None or p.confiance > existante.confiance:
            vues[cle] = p
    return list(vues.values())
