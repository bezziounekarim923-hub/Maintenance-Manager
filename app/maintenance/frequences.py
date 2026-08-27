"""Normalisation et calcul des fréquences de maintenance.

Types gérés :
  - calendaire  : jours / mois (quotidien, hebdomadaire, mensuel, trimestriel, ...)
  - compteur    : heures, mètres, cycles, coupes, autre
  - conditionnelle : après anomalie, après panne, selon état, selon mesure
  - ponctuelle  : intervention manuelle / exceptionnelle
"""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from datetime import date, datetime, timedelta

TYPE_CALENDAIRE = "calendaire"
TYPE_COMPTEUR = "compteur"
TYPE_CONDITIONNELLE = "conditionnelle"
TYPE_PONCTUELLE = "ponctuelle"


@dataclass
class Frequence:
    type: str = TYPE_PONCTUELLE
    valeur: float | None = None
    unite: str | None = None          # jours|mois|heures|metres|cycles|coupes|autre
    condition: str | None = None
    texte: str = ""

    def libelle(self) -> str:
        if self.type == TYPE_CALENDAIRE and self.valeur:
            v = int(self.valeur)
            if self.unite == "jours":
                if v == 1:
                    return "Quotidien"
                if v == 7:
                    return "Hebdomadaire (7 jours)"
                return f"Tous les {v} jours"
            if self.unite == "mois":
                libelles = {1: "Mensuel", 3: "Trimestriel", 6: "Semestriel", 12: "Annuel"}
                return libelles.get(v, f"Tous les {v} mois")
        if self.type == TYPE_COMPTEUR and self.valeur:
            unites = {"heures": "h", "metres": "m", "cycles": "cycles", "coupes": "coupes"}
            return f"Tous les {int(self.valeur)} {unites.get(self.unite or '', self.unite or '')}"
        if self.type == TYPE_CONDITIONNELLE:
            return f"Conditionnelle ({self.condition or 'selon état'})"
        return self.texte.strip() or "Ponctuelle"


def _sans_accents(txt: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", txt) if unicodedata.category(c) != "Mn"
    ).lower()


MOTS_CALENDAIRE = {
    "quotidien": (1, "jours"), "quotidienne": (1, "jours"), "journalier": (1, "jours"),
    "journaliere": (1, "jours"), "chaque jour": (1, "jours"), "tous les jours": (1, "jours"),
    "hebdomadaire": (7, "jours"), "chaque semaine": (7, "jours"), "toutes les semaines": (7, "jours"),
    "bimensuel": (15, "jours"), "quinzaine": (15, "jours"),
    "mensuel": (1, "mois"), "mensuelle": (1, "mois"), "chaque mois": (1, "mois"),
    "trimestriel": (3, "mois"), "trimestrielle": (3, "mois"),
    "quadrimestriel": (4, "mois"),
    "semestriel": (6, "mois"), "semestrielle": (6, "mois"),
    "annuel": (12, "mois"), "annuelle": (12, "mois"), "chaque annee": (12, "mois"),
    "biennal": (24, "mois"),
}

UNITES_COMPTEUR = {
    "h": "heures", "heure": "heures", "heures": "heures", "hr": "heures",
    "heures de fonctionnement": "heures", "heures de service": "heures",
    "m": "metres", "metre": "metres", "metres": "metres", "ml": "metres",
    "km": "metres",
    "cycle": "cycles", "cycles": "cycles",
    "coupe": "coupes", "coupes": "coupes",
    "piece": "cycles", "pieces": "cycles",
}


def analyser_frequence(texte: str) -> Frequence:
    """Transforme un texte libre issu du manuel en fréquence structurée."""
    brut = (texte or "").strip()
    t = _sans_accents(brut)
    if not t:
        return Frequence(texte=brut)

    # Maintenance conditionnelle
    conditions = {
        "apres anomalie": "après anomalie",
        "apres panne": "après panne",
        "en cas de panne": "après panne",
        "si necessaire": "selon état",
        "selon besoin": "selon état",
        "au besoin": "selon état",
        "selon etat": "selon état",
        "selon usure": "selon état",
        "selon mesure": "selon mesure",
        "si anomalie": "après anomalie",
    }
    for cle, val in conditions.items():
        if cle in t:
            return Frequence(TYPE_CONDITIONNELLE, condition=val, texte=brut)

    # Compteur : "toutes les 1500 heures", "tous les 1 500 h", "chaque 20000 m"
    m = re.search(
        r"(?:tou(?:s|tes)\s+les|chaque|apres|toutes\s+les)?\s*"
        r"(\d[\d\s\u00a0.,]*)\s*"
        r"(heures de fonctionnement|heures de service|heures|heure|h\b|km\b|metres|metre|m\b|ml\b|"
        r"cycles|cycle|coupes|coupe|pieces|piece)",
        t,
    )
    if m:
        unite = UNITES_COMPTEUR.get(m.group(2).strip(), None)
        if unite:
            valeur = _nombre(m.group(1))
            if valeur:
                if m.group(2).strip() == "km":
                    valeur *= 1000
                return Frequence(TYPE_COMPTEUR, valeur, unite, texte=brut)

    # Calendaire numérique : "tous les 7 jours", "tous les 3 mois", "toutes les 2 semaines"
    m = re.search(r"(\d[\d\s\u00a0.,]*)\s*(jours?|semaines?|mois|ans?|annees?)", t)
    if m:
        valeur = _nombre(m.group(1))
        unite_txt = m.group(2)
        if valeur:
            if unite_txt.startswith("jour"):
                return Frequence(TYPE_CALENDAIRE, valeur, "jours", texte=brut)
            if unite_txt.startswith("semaine"):
                return Frequence(TYPE_CALENDAIRE, valeur * 7, "jours", texte=brut)
            if unite_txt == "mois":
                return Frequence(TYPE_CALENDAIRE, valeur, "mois", texte=brut)
            return Frequence(TYPE_CALENDAIRE, valeur * 12, "mois", texte=brut)

    # Mots-clés calendaires
    for mot, (valeur, unite) in MOTS_CALENDAIRE.items():
        if re.search(rf"\b{re.escape(mot)}\b", t):
            return Frequence(TYPE_CALENDAIRE, float(valeur), unite, texte=brut)

    if any(k in t for k in ("ponctuel", "exceptionnel", "a la demande", "urgence")):
        return Frequence(TYPE_PONCTUELLE, texte=brut)

    return Frequence(texte=brut)


def _nombre(txt: str) -> float | None:
    nettoye = txt.replace("\u00a0", "").replace(" ", "").replace(".", "").replace(",", ".")
    try:
        return float(nettoye)
    except ValueError:
        return None


def prochaine_date(freq: Frequence, depuis: date | None = None) -> date | None:
    """Calcule la prochaine date d'échéance pour une fréquence calendaire."""
    if freq.type != TYPE_CALENDAIRE or not freq.valeur:
        return None
    base = depuis or date.today()
    if freq.unite == "jours":
        return base + timedelta(days=int(freq.valeur))
    if freq.unite == "mois":
        return ajouter_mois(base, int(freq.valeur))
    return None


def ajouter_mois(d: date, mois: int) -> date:
    annee = d.year + (d.month - 1 + mois) // 12
    mois_final = (d.month - 1 + mois) % 12 + 1
    jour = min(d.day, _jours_dans_mois(annee, mois_final))
    return date(annee, mois_final, jour)


def _jours_dans_mois(annee: int, mois: int) -> int:
    import calendar
    return calendar.monthrange(annee, mois)[1]


def prochain_seuil_compteur(freq: Frequence, derniere_valeur: float | None,
                            valeur_actuelle: float) -> float | None:
    """Prochaine échéance compteur : dernière maintenance + intervalle."""
    if freq.type != TYPE_COMPTEUR or not freq.valeur:
        return None
    base = derniere_valeur if derniere_valeur is not None else valeur_actuelle
    return base + freq.valeur


def frequence_depuis_tache(tache: dict) -> Frequence:
    return Frequence(
        type=tache.get("frequence_type") or TYPE_PONCTUELLE,
        valeur=tache.get("frequence_valeur"),
        unite=tache.get("frequence_unite"),
        condition=tache.get("condition_declenchement"),
        texte=tache.get("frequence_texte") or "",
    )


def parse_date(valeur: str | None) -> date | None:
    if not valeur:
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%Y-%m-%d %H:%M:%S"):
        try:
            return datetime.strptime(valeur[:19], fmt).date()
        except ValueError:
            continue
    return None
