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
        }


# --------------------------------------------------------------------------- #
# Extraction du texte
# --------------------------------------------------------------------------- #


def extraire_texte_pdf(chemin: str | Path) -> list[str]:
    """Retourne le texte de chaque page du PDF (index 0 = page 1)."""
    import pdfplumber

    pages: list[str] = []
    with pdfplumber.open(str(chemin)) as pdf:
        for page in pdf.pages:
            try:
                texte = page.extract_text() or ""
            except Exception:
                texte = ""
            if not texte.strip():
                # Tableaux éventuels
                try:
                    tables = page.extract_tables() or []
                    texte = "\n".join(
                        " | ".join(c or "" for c in ligne)
                        for table in tables for ligne in table
                    )
                except Exception:
                    texte = ""
            pages.append(texte)
    return pages


def nb_pages_pdf(chemin: str | Path) -> int:
    import pdfplumber

    with pdfplumber.open(str(chemin)) as pdf:
        return len(pdf.pages)


# --------------------------------------------------------------------------- #
# Détection des fiches
# --------------------------------------------------------------------------- #

RE_FICHE = re.compile(
    r"^\s*(?:fiche\s+(?:de\s+)?)?"
    r"(?:maintenance|entretien|operation|op\.|intervention|tache|task|job|service|"
    r"manutenzione|wartung|mantenimiento)\s*"
    r"(?:n[°ºo]?\s*|num(?:ero)?\s*\.?\s*|#\s*)?"
    r"(\d{1,5})\b[\s:.\-–—]*(.*)$",
    re.IGNORECASE,
)
RE_FICHE_COURT = re.compile(r"^\s*n[°ºo]\s*(\d{1,5})\b[\s:.\-–—]*(.*)$", re.IGNORECASE)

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

TYPES_MAINTENANCE = [
    ("nettoyage", "Nettoyage"), ("nettoyer", "Nettoyage"),
    ("graissage", "Graissage"), ("lubrification", "Lubrification"),
    ("controle", "Contrôle"), ("verification", "Contrôle"), ("inspection", "Contrôle"),
    ("remplacement", "Remplacement"), ("changement", "Remplacement"),
    ("reglage", "Réglage"), ("calibrage", "Étalonnage"), ("etalonnage", "Étalonnage"),
    ("serrage", "Serrage"), ("vidange", "Vidange"), ("test", "Test"),
    ("mesure", "Mesure"), ("securite", "Sécurité"), ("signalisation", "Contrôle"),
]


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
            entete = RE_FICHE.match(ligne) or RE_FICHE_COURT.match(ligne)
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


RE_MESURE = re.compile(
    r"([A-Za-zÀ-ÿ][A-Za-zÀ-ÿ \-']{2,40}?)\s*(?:de reference|de référence)?\s*[:=]?\s*"
    r"(\d+(?:[.,]\d+)?)\s*(?:[-–à]\s*(\d+(?:[.,]\d+)?))?\s*"
    r"(µm|um|mm|cm|m\b|bar|°c|c°|kg|n\.?m|nm|%|v\b|a\b|hz|l\b)",
    re.IGNORECASE,
)
RE_LIMITE = re.compile(
    r"(?:valeur\s+)?limite(?:\s+acceptable)?\s*[:=]?\s*(\d+(?:[.,]\d+)?)\s*"
    r"(µm|um|mm|cm|bar|°c|kg|nm|%|v|a|hz|l)?",
    re.IGNORECASE,
)


def extraire_mesures(texte: str) -> list[Mesure]:
    mesures: list[Mesure] = []
    limite = None
    m = RE_LIMITE.search(texte or "")
    if m:
        limite = float(m.group(1).replace(",", "."))
    for nom, v1, v2, unite in RE_MESURE.findall(texte or ""):
        nom_propre = nom.strip(" -•*\t").strip()
        cle = _norm(nom_propre)
        if cle.startswith(("limite", "valeur limite", "valeur", "duree", "frequence",
                           "periodicite", "tolerance maxi")):
            continue
        if len(nom_propre) < 3:
            continue
        mini = float(v1.replace(",", "."))
        maxi = float(v2.replace(",", ".")) if v2 else None
        mesures.append(
            Mesure(nom=nom_propre.capitalize(), unite=unite, mini=mini, maxi=maxi, limite=limite)
        )
    return mesures[:5]


RE_ETAPE = re.compile(r"^\s*(?:[-•*▪‣]|\d{1,2}[.)°]|[a-h][.)])\s+(.{3,})$")


def decouper_etapes(instructions: str) -> list[str]:
    """Transforme une procédure en étapes de checklist."""
    etapes: list[str] = []
    for ligne in (instructions or "").splitlines():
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
        if 3 < len(e) <= 300 and e.lower() not in (x.lower() for x in resultat):
            resultat.append(e[0].upper() + e[1:])
    return resultat[:30]


def deviner_type(texte: str) -> str | None:
    n = _norm(texte)
    for cle, libelle in TYPES_MAINTENANCE:
        if cle in n:
            return libelle
    return None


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


RE_FREQ_LIBRE = re.compile(
    r"((?:tou(?:s|tes)\s+les|every|each|alle|cada|ogni)\s+\d[\d\s]*\s*"
    r"(?:jours?|days?|semaines?|weeks?|mois|months?|ans?|annees?|years?|heures?|hours?|h\b|"
    r"metres?|meters?|m\b|cycles?|coupes?|cuts?)"
    r"|chaque\s+(?:jour|semaine|mois|annee|année)"
    r"|quotidien\w*|hebdomadaire|mensuel\w*|trimestriel\w*|semestriel\w*|annuel\w*"
    r"|daily|weekly|monthly|quarterly|semi-annual|half-yearly|yearly|annually"
    r"|taglich|wochentlich|monatlich|jahrlich|giornaliero|settimanale|mensile|annuale)",
    re.IGNORECASE,
)


def _chercher_frequence_texte(bloc: str) -> Frequence | None:
    m = RE_FREQ_LIBRE.search(bloc or "")
    if not m:
        return None
    f = analyser_frequence(m.group(1))
    return f if f.valeur or f.condition else None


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
    propositions: list[TacheProposee] = []
    for num_page, texte in enumerate(pages, start=1):
        for bloc in re.split(r"\n\s*\n", texte or ""):
            bloc = bloc.strip()
            if len(bloc) < 25 or len(bloc) > 3000:
                continue
            m = RE_FREQ_LIBRE.search(bloc)
            if not m:
                continue
            frequence = analyser_frequence(m.group(1))
            if not (frequence.valeur or frequence.condition):
                continue
            lignes = [l.strip() for l in bloc.splitlines() if l.strip()]
            titre = lignes[0][:120]
            instructions = "\n".join(lignes[1:]) or bloc
            proposee = TacheProposee(
                numero_fiche=None,
                nom=re.sub(r"\s+", " ", titre),
                type_maintenance=deviner_type(bloc),
                frequence=frequence,
                duree_prevue=extraire_duree(bloc),
                instructions=instructions,
                page_source=num_page,
                etapes=decouper_etapes(instructions),
                mesures=extraire_mesures(bloc),
                confiance=0.4,
            )
            propositions.append(proposee)
    return propositions


def analyser_manuel(chemin: str | Path) -> dict:
    """Analyse complète d'un manuel PDF : retourne les propositions de tâches."""
    pages = extraire_texte_pdf(chemin)
    return analyser_pages(pages)


def analyser_pages(pages: list[str]) -> dict:
    diagnostic = _diagnostic(pages)
    fiches = decouper_fiches(pages)
    propositions = [p for p in (analyser_fiche(f) for f in fiches) if p]
    methode = "fiches"
    if len(propositions) < 2:
        secours = analyser_paragraphes(pages)
        if len(secours) > len(propositions):
            propositions = secours
            methode = "paragraphes"
    propositions = _dedoublonner(propositions)
    diagnostic["nb_fiches_detectees"] = len(fiches)
    return {
        "nb_pages": len(pages),
        "methode": methode,
        "nb_taches": len(propositions),
        "taches": [p.to_dict() for p in propositions],
        "diagnostic": diagnostic,
    }


def _diagnostic(pages: list[str]) -> dict:
    """Informations d'aide au diagnostic lorsqu'aucune tâche n'est détectée."""
    caracteres = sum(len(p or "") for p in pages)
    pages_vides = sum(1 for p in pages if len((p or "").strip()) < 20)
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
