"""Vocabulaire multilingue des manuels de maintenance.

Les manuels des constructeurs européens sont rarement en français : italien,
anglais, allemand, espagnol. L'analyseur doit reconnaître leurs périodicités,
leurs verbes d'entretien et leurs intitulés de section, sinon il ne détecte rien.

Ce module regroupe tout ce vocabulaire au même endroit pour qu'il soit facile
à compléter au fil des manuels rencontrés.
"""
from __future__ import annotations

import re
import unicodedata


def sans_accents(txt: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", txt or "")
        if unicodedata.category(c) != "Mn").lower()


# --------------------------------------------------------------------------- #
# Détection de la langue du manuel
# --------------------------------------------------------------------------- #

LANGUES = {
    "fr": ("français", ("le", "la", "les", "des", "pour", "avec", "est", "dans", "sur",
                        "maintenance", "entretien", "vérifier", "remplacer", "graissage",
                        "toutes", "tous", "chaque", "huile", "courroie", "sécurité")),
    "it": ("italien", ("il", "la", "le", "dei", "delle", "per", "con", "che", "non", "del",
                       "manutenzione", "verificare", "sostituire", "lubrificazione", "ogni",
                       "olio", "catena", "sicurezza", "controllo", "pulizia", "macchina")),
    "en": ("anglais", ("the", "and", "of", "to", "for", "with", "is", "are", "check",
                       "replace", "maintenance", "every", "hours", "oil", "chain",
                       "safety", "cleaning", "lubrication")),
    "de": ("allemand", ("der", "die", "das", "und", "für", "mit", "nicht", "ist", "wartung",
                        "prüfen", "ersetzen", "schmierung", "alle", "öl", "kette",
                        "sicherheit", "reinigung")),
    "es": ("espagnol", ("el", "la", "los", "las", "para", "con", "que", "del", "mantenimiento",
                        "comprobar", "sustituir", "lubricación", "cada", "aceite", "cadena",
                        "seguridad", "limpieza")),
}


def detecter_langue(texte: str) -> tuple[str, str]:
    """Retourne (code, libellé) de la langue dominante du manuel."""
    mots = re.findall(r"[a-zàâäçéèêëîïôöùûüßñ]{2,}", (texte or "").lower())
    if not mots:
        return ("fr", "indéterminée")
    frequence: dict[str, int] = {}
    for mot in mots:
        frequence[mot] = frequence.get(mot, 0) + 1
    scores = {code: sum(frequence.get(m, 0) for m in vocabulaire)
              for code, (_, vocabulaire) in LANGUES.items()}
    code = max(scores, key=lambda c: scores[c])
    if scores[code] == 0:
        return ("fr", "indéterminée")
    return (code, LANGUES[code][0])


# --------------------------------------------------------------------------- #
# Périodicités : « ogni 500 ore », « alle 2 Wochen », « cada 6 meses »…
# --------------------------------------------------------------------------- #

# Introducteurs d'intervalle dans les 5 langues
_INTRO = (r"tou(?:s|tes)\s+les|toutes\s+les|chaque|every|each|after\s+every|"
          r"ogni|dopo\s+ogni|alle|jede[nrs]?|nach\s+jeweils|cada")

# Unités : durée calendaire et compteurs
_UNITES = (
    # jours / semaines / mois / années
    # Attention : dans une alternation, la forme la plus longue doit venir en premier
    r"journees?|jours?|days?|day|giorni|giorno|tage|tag|dias?|"
    r"semaines?|weeks?|week|settimane|settimana|wochen|woche|semanas?|"
    r"mois|months?|month|mesi|meses|mese|monate|monat|mes\b|"
    r"annees?|années?|years?|year|anni|anno|jahre|jahr|anos?|años?|ans?\b|"
    # compteurs
    r"heures?\s+de\s+(?:fonctionnement|service|travail)|operating\s+hours|"
    r"ore\s+di\s+(?:funzionamento|lavoro|esercizio)|betriebsstunden|horas\s+de\s+servicio|"
    r"heures?|hours?|hour|stunden|stunde|horas?|hora|ore|ora|hrs?\b|h\b|"
    r"metres?|mètres?|meters?|meter|metri|metro|metros?|km\b|m\b|ml\b|"
    r"cycles?|cicli|ciclo|zyklen|ciclos?|coupes?|cuts?|pieces?|pièces?|pezzi|stuck|piezas?"
)

# Adverbes de périodicité (un seul mot)
_ADVERBES = (
    # français
    r"quotidien\w*|journali\w*|hebdomadaire\w*|bimensuel\w*|mensuel\w*|bimestriel\w*|"
    r"trimestriel\w*|quadrimestriel\w*|semestriel\w*|annuel\w*|biennal\w*|"
    # anglais
    r"daily|weekly|biweekly|fortnightly|monthly|bimonthly|quarterly|semi-?annual\w*|"
    r"half-?yearly|yearly|annually|"
    # italien
    r"giornalier\w*|giornalmente|quotidian\w*|settimanal\w*|settimanalmente|quindicinal\w*|"
    r"mensil\w*|mensilmente|bimestral\w*|trimestral\w*|quadrimestral\w*|semestral\w*|"
    r"annual\w*|annualmente|"
    # allemand
    r"taglich|täglich|wochentlich|wöchentlich|monatlich|vierteljahrlich|vierteljährlich|"
    r"halbjahrlich|halbjährlich|jahrlich|jährlich|"
    # espagnol
    r"diari\w*|diariamente|semanal\w*|quincenal\w*|mensual\w*|trimestral\w*|semestral\w*|"
    r"anual\w*|anualmente"
)

# Formules « une fois par mois », « una volta al mese », « once a year »…
_LOCUTIONS = (
    r"une\s+fois\s+par\s+(?:jour|semaine|mois|an|annee|année)|"
    r"una\s+volta\s+(?:al|alla|a)\s+(?:giorno|settimana|mese|anno)|"
    r"once\s+(?:a|per)\s+(?:day|week|month|year)|"
    r"einmal\s+(?:pro|im)\s+(?:tag|woche|monat|jahr)|"
    r"una\s+vez\s+(?:al|por)\s+(?:dia|día|semana|mes|ano|año)|"
    r"a\s+(?:inizio|fine)\s+turno|"
    r"prima\s+di\s+ogni\s+(?:turno|utilizzo|avviamento)|"
    r"avant\s+chaque\s+(?:poste|utilisation|demarrage|démarrage)|"
    r"before\s+each\s+(?:shift|use|start)"
)

# Nombres écrits en toutes lettres, fréquents dans les manuels italiens
NOMBRES_MOTS = {
    "un": 1, "une": 1, "uno": 1, "una": 1, "one": 1, "ein": 1, "eine": 1,
    "deux": 2, "due": 2, "two": 2, "zwei": 2, "dos": 2,
    "trois": 3, "tre": 3, "three": 3, "drei": 3, "tres": 3,
    "quatre": 4, "quattro": 4, "four": 4, "vier": 4, "cuatro": 4,
    "cinq": 5, "cinque": 5, "five": 5, "funf": 5, "cinco": 5,
    "six": 6, "sei": 6, "sechs": 6, "seis": 6,
    "sept": 7, "sette": 7, "seven": 7, "sieben": 7, "siete": 7,
    "huit": 8, "otto": 8, "eight": 8, "acht": 8, "ocho": 8,
    "neuf": 9, "nove": 9, "nine": 9, "neun": 9, "nueve": 9,
    "dix": 10, "dieci": 10, "ten": 10, "zehn": 10, "diez": 10,
    "douze": 12, "dodici": 12, "twelve": 12, "zwolf": 12, "doce": 12,
}

_NOMBRE = r"(?:\d[\d\s.,'\u00a0]*|" + "|".join(NOMBRES_MOTS) + r")"

RE_PERIODICITE = re.compile(
    r"((?:" + _INTRO + r")\s+" + _NOMBRE + r"\s*(?:" + _UNITES + r")"
    r"|(?:" + _INTRO + r")\s+(?:jour|semaine|mois|an|giorno|settimana|mese|anno|day|week|"
    r"month|year|tag|woche|monat|jahr|dia|semana|mes|ano)\b"
    r"|" + _LOCUTIONS +
    r"|\b(?:" + _ADVERBES + r")\b)",
    re.IGNORECASE,
)


def normaliser_nombres_en_lettres(texte: str) -> str:
    """« ogni due settimane » → « ogni 2 settimane » pour l'analyse de fréquence."""
    def remplacer(m: re.Match) -> str:
        return str(NOMBRES_MOTS.get(sans_accents(m.group(0)), m.group(0)))
    motif = r"\b(" + "|".join(NOMBRES_MOTS) + r")\b"
    return re.sub(motif, remplacer, texte or "", flags=re.IGNORECASE)


# --------------------------------------------------------------------------- #
# Types de maintenance
# --------------------------------------------------------------------------- #

TYPES_MAINTENANCE = [
    # Nettoyage
    ("nettoyage", "Nettoyage"), ("nettoyer", "Nettoyage"), ("cleaning", "Nettoyage"),
    ("clean ", "Nettoyage"), ("pulizia", "Nettoyage"), ("pulire", "Nettoyage"),
    ("reinigung", "Nettoyage"), ("limpieza", "Nettoyage"),
    # Lubrification / graissage
    ("graissage", "Graissage"), ("graisser", "Graissage"), ("greasing", "Graissage"),
    ("ingrassaggio", "Graissage"), ("ingrassare", "Graissage"), ("schmierung", "Graissage"),
    ("engrase", "Graissage"),
    ("lubrification", "Lubrification"), ("lubrifier", "Lubrification"),
    ("lubrication", "Lubrification"), ("lubricate", "Lubrification"),
    ("lubrificazione", "Lubrification"), ("lubrificare", "Lubrification"),
    ("lubricacion", "Lubrification"), ("olio", "Lubrification"),
    # Contrôle
    ("controle", "Contrôle"), ("controler", "Contrôle"), ("verification", "Contrôle"),
    ("verifier", "Contrôle"), ("inspection", "Contrôle"), ("check", "Contrôle"),
    ("controllo", "Contrôle"), ("controllare", "Contrôle"), ("verifica", "Contrôle"),
    ("verificare", "Contrôle"), ("ispezione", "Contrôle"), ("kontrolle", "Contrôle"),
    ("prufung", "Contrôle"), ("prufen", "Contrôle"), ("comprobacion", "Contrôle"),
    ("revision", "Contrôle"),
    # Remplacement
    ("remplacement", "Remplacement"), ("remplacer", "Remplacement"),
    ("changement", "Remplacement"), ("replacement", "Remplacement"),
    ("replace", "Remplacement"), ("sostituzione", "Remplacement"),
    ("sostituire", "Remplacement"), ("austausch", "Remplacement"),
    ("ersetzen", "Remplacement"), ("sustitucion", "Remplacement"),
    # Réglage
    ("reglage", "Réglage"), ("regler", "Réglage"), ("adjustment", "Réglage"),
    ("regolazione", "Réglage"), ("regolare", "Réglage"), ("einstellung", "Réglage"),
    ("ajuste", "Réglage"), ("tensionnement", "Réglage"), ("tensionamento", "Réglage"),
    ("tension", "Réglage"),
    # Étalonnage
    ("calibrage", "Étalonnage"), ("etalonnage", "Étalonnage"), ("calibration", "Étalonnage"),
    ("calibrazione", "Étalonnage"), ("kalibrierung", "Étalonnage"),
    # Serrage
    ("serrage", "Serrage"), ("serrer", "Serrage"), ("tightening", "Serrage"),
    ("serraggio", "Serrage"), ("anziehen", "Serrage"), ("apriete", "Serrage"),
    # Vidange / purge
    ("purge", "Vidange"), ("purger", "Vidange"), ("spurgo", "Vidange"),
    ("drain", "Vidange"), ("entleeren", "Vidange"), ("purga", "Vidange"),
    ("vidange", "Vidange"), ("oil change", "Vidange"), ("cambio olio", "Vidange"),
    ("olwechsel", "Vidange"), ("cambio de aceite", "Vidange"),
    # Test / mesure / sécurité
    ("test", "Test"), ("essai", "Test"), ("prova", "Test"), ("prueba", "Test"),
    ("mesure", "Mesure"), ("measurement", "Mesure"), ("misura", "Mesure"),
    ("messung", "Mesure"), ("medicion", "Mesure"),
    ("securite", "Sécurité"), ("safety", "Sécurité"), ("sicurezza", "Sécurité"),
    ("sicherheit", "Sécurité"), ("seguridad", "Sécurité"),
]


def deviner_type(texte: str, titre: str | None = None) -> str | None:
    """Type d'entretien : le mot le plus tôt dans l'intitulé prime sur le corps du texte.

    « Controllo del livello olio » doit donner Contrôle, pas Lubrification, même si le
    mot « olio » apparaît juste après.
    """
    for source in (titre, texte):
        if not source:
            continue
        n = sans_accents(source)
        trouve = [(n.index(cle), libelle) for cle, libelle in TYPES_MAINTENANCE if cle in n]
        if trouve:
            return min(trouve, key=lambda x: x[0])[1]
    return None


# --------------------------------------------------------------------------- #
# Titres de sections de maintenance
# --------------------------------------------------------------------------- #

MOTS_MAINTENANCE = (
    "maintenance", "entretien", "manutenzione", "wartung", "mantenimiento",
    "lubrification", "lubrificazione", "lubrication", "schmierung", "lubricacion",
    "graissage", "ingrassaggio", "greasing", "engrase",
    "nettoyage", "pulizia", "cleaning", "reinigung", "limpieza",
    "controle", "controllo", "check", "kontrolle", "comprobacion", "verifica",
    "remplacement", "sostituzione", "replacement", "austausch", "sustitucion",
    "reglage", "regolazione", "adjustment", "einstellung", "ajuste",
    "inspection", "ispezione", "revision", "serraggio", "serrage", "tightening",
)

# Un intitulé de procédure commence souvent par un verbe à l'infinitif
VERBES_PROCEDURE = (
    "verifier", "controler", "nettoyer", "graisser", "lubrifier", "remplacer", "changer",
    "regler", "serrer", "vidanger", "demonter", "monter", "inspecter", "mesurer",
    "verificare", "controllare", "pulire", "ingrassare", "lubrificare", "sostituire",
    "regolare", "serrare", "smontare", "montare", "misurare", "posizionare", "rimuovere",
    "check", "clean", "grease", "lubricate", "replace", "adjust", "tighten", "inspect",
    "purger", "vidanger", "graisser", "nettoyer", "changer", "resserrer", "purge",
    "prufen", "reinigen", "schmieren", "ersetzen", "einstellen",
    "comprobar", "limpiar", "engrasar", "sustituir", "ajustar", "apretar",
)


def est_titre_maintenance(ligne: str) -> bool:
    """Vrai si la ligne ressemble à un intitulé de section d'entretien."""
    l = (ligne or "").strip()
    if not (4 <= len(l) <= 120) or l.endswith((".", ";", ",")):
        return False
    n = sans_accents(l)
    if not any(mot in n for mot in MOTS_MAINTENANCE):
        return False
    # Une phrase complète n'est pas un titre
    return len(l.split()) <= 12


RE_LIGNE_ETAPE = re.compile(r"^\s*(?:\d{1,2}|[a-z])\s*[.)\-–]?\s+\S")


def est_ligne_etape(ligne: str) -> bool:
    """Vrai si la ligne est une étape numérotée d'une procédure (« 1 Posizionare… »)."""
    l = (ligne or "").strip()
    if not RE_LIGNE_ETAPE.match(l):
        return False
    reste = sans_accents(re.sub(r"^\s*(?:\d{1,2}|[a-z])\s*[.)\-–]?\s+", "", l))
    return bool(reste) and (reste.split()[0] in VERBES_PROCEDURE or len(l) > 40)


# --------------------------------------------------------------------------- #
# Manuels bilingues : « IT Manutenzione Nr. 289 FR Fiche de maintenance N° 289 »
# --------------------------------------------------------------------------- #

# Codes de langue utilisés comme marqueurs de colonne. Ils ne sont reconnus qu'en
# MAJUSCULES : « de » minuscule est une préposition française, pas de l'allemand.
MARQUEURS_LANGUE = {
    "IT": "it", "ITA": "it", "FR": "fr", "FRA": "fr", "EN": "en", "ENG": "en",
    "GB": "en", "UK": "en", "US": "en", "DE": "de", "DEU": "de", "GER": "de",
    "ES": "es", "ESP": "es", "PT": "pt", "NL": "nl",
}

RE_MARQUEUR = re.compile(
    r"(?:(?<=^)|(?<=[\s|(\[/]))(" + "|".join(sorted(MARQUEURS_LANGUE, key=len, reverse=True))
    + r")[\s:.\-–—)\]]+(?=\S)")


def codes_du_document(pages: list[str], minimum: int = 3) -> set[str]:
    """Repère les codes de langue réellement utilisés comme marqueurs de colonne.

    On ne se fie pas à une liste théorique : un code n'est retenu que s'il ouvre
    plusieurs lignes du document (ou s'il accompagne systématiquement un code déjà
    retenu sur la même ligne). « DE » dans « MANUEL DE MAINTENANCE » est ainsi ignoré.
    """
    debuts: dict[str, int] = {}
    milieux: dict[str, int] = {}
    for texte in pages:
        for ligne in (texte or "").splitlines():
            trouves = list(RE_MARQUEUR.finditer(ligne))
            for i, m in enumerate(trouves):
                cible = debuts if (i == 0 and m.start() == 0) else milieux
                cible[m.group(1)] = cible.get(m.group(1), 0) + 1
    retenus = {c for c, n in debuts.items() if n >= minimum}
    if retenus:
        retenus |= {c for c, n in milieux.items() if n >= minimum}
    return retenus


def separer_langues(ligne: str, codes: set[str] | None = None) -> list[tuple[str, str]]:
    """Découpe « IT Frequenza: ogni 6 mesi FR Fréquence : tous les 6 mois ».

    Retourne [("it", "Frequenza: ogni 6 mesi"), ("fr", "Fréquence : tous les 6 mois")].
    """
    marqueurs = [m for m in RE_MARQUEUR.finditer(ligne or "")
                 if codes is None or m.group(1) in codes]
    if not marqueurs:
        return []
    segments: list[tuple[str, str]] = []
    for i, m in enumerate(marqueurs):
        fin = marqueurs[i + 1].start() if i + 1 < len(marqueurs) else len(ligne)
        texte = ligne[m.end():fin].strip()
        if texte:
            segments.append((MARQUEURS_LANGUE[m.group(1)], texte))
    return segments


def est_bilingue(pages: list[str]) -> tuple[bool, list[str]]:
    """Détecte un manuel à plusieurs langues entrelacées et liste les langues présentes."""
    codes = codes_du_document(pages)
    langues_presentes = sorted({MARQUEURS_LANGUE[c] for c in codes})
    return (len(langues_presentes) >= 2, langues_presentes)


def extraire_langue(pages: list[str], preferee: str = "fr") -> list[str]:
    """Ne conserve que la langue voulue d'un manuel bilingue.

    Les manuels Fosber alignent l'italien et le français sur la même ligne :
    « IT Manutenzione Nr. 289 FR Fiche de maintenance N° 289 ». Sans ce filtrage,
    aucun en-tête de fiche n'est reconnu et les intitulés mélangent les deux langues.
    """
    codes = codes_du_document(pages)
    if not codes:
        return pages
    resultat: list[str] = []
    for texte in pages:
        lignes = (texte or "").splitlines()
        analysees = [(l, separer_langues(l, codes)) for l in lignes]
        gardees: list[str] = []
        for i, (ligne, segments) in enumerate(analysees):
            if not segments:
                # Ligne sans marqueur : le plus souvent la fin d'un intitulé replié
                # par la mise en page (« … de la chaîne de » / « transmission »).
                nue = ligne.strip()
                if (gardees and nue and nue[:1].islower() and len(nue) < 60
                        and not gardees[-1].rstrip().endswith((":", ".", ";"))):
                    gardees[-1] = f"{gardees[-1].rstrip()} {nue}"
                else:
                    gardees.append(ligne)
                continue
            choisi = [t for code, t in segments if code == preferee]
            if choisi:
                gardees.append(" ".join(choisi))
                continue
            # Ligne dans une autre langue : supprimée si la version préférée existe
            # juste à côté, conservée sinon (mieux vaut l'italien que rien).
            voisins = analysees[max(0, i - 3):i + 4]
            if any(code == preferee for _, segs in voisins for code, _ in segs):
                continue
            gardees.append(" ".join(t for _, t in segments))
        resultat.append("\n".join(gardees))
    return resultat
