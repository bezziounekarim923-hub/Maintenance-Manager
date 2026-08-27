"""Génère des manuels PDF de test reproduisant des mises en page réelles.

    python -m outils.generer_manuels_test

Quatre cas représentatifs des manuels industriels réels :
  1. plan_maintenance_tableau.pdf : tableau récapitulatif (N° / opération / périodicité / durée)
     avec en-tête et pied de page répétés sur chaque page ;
  2. manuel_fiches_bruit.pdf       : fiches détaillées + en-têtes/pieds de page + césures ;
  3. manuel_anglais.pdf            : manuel en anglais (weekly, every 500 operating hours…) ;
  4. manuel_scanne.pdf             : PDF sans texte (manuel scanné) pour tester le diagnostic.
"""
from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

DOSSIER = Path("docs/exemples")

_styles = getSampleStyleSheet()
NORMAL = ParagraphStyle("n", parent=_styles["Normal"], fontSize=9, leading=12)
PETIT = ParagraphStyle("p", parent=_styles["Normal"], fontSize=7.5, textColor=colors.grey)
H1 = ParagraphStyle("h1", parent=_styles["Heading1"], fontSize=13)
TITRE = ParagraphStyle("t", parent=_styles["Title"], fontSize=17)


def _entete_pied(canvas, doc):
    """En-tête et pied de page répétés — bruit typique des manuels réels."""
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(colors.grey)
    canvas.drawString(20 * mm, 287 * mm, "INDUSTRIE MASTER — Manuel de maintenance MASTER 400.0")
    canvas.drawRightString(190 * mm, 287 * mm, "Réf. DOC-MM-400-FR — Rév. B")
    canvas.drawString(20 * mm, 10 * mm, "Document confidentiel - reproduction interdite")
    canvas.drawRightString(190 * mm, 10 * mm, f"Page {doc.page}/12")
    canvas.restoreState()


def _document(nom: str, titre: str) -> tuple[SimpleDocTemplate, Path]:
    DOSSIER.mkdir(parents=True, exist_ok=True)
    chemin = DOSSIER / nom
    doc = SimpleDocTemplate(str(chemin), pagesize=A4, title=titre,
                            leftMargin=18 * mm, rightMargin=18 * mm,
                            topMargin=22 * mm, bottomMargin=18 * mm)
    return doc, chemin


# --------------------------------------------------------------------------- #
# 1. Plan de maintenance sous forme de tableau
# --------------------------------------------------------------------------- #

LIGNES_PLAN = [
    ["N°", "Opération", "Périodicité", "Durée", "Type", "Personnel", "Instructions"],
    ["10", "Nettoyage des rouleaux de coupe", "7 jours", "15 min", "Nettoyage", "1 opérateur",
     "1. Consigner la machine 2. Nettoyer les rouleaux au chiffon sec 3. Souffler les lames"],
    ["20", "Contrôle du niveau d'huile hydraulique", "7 jours", "5 min", "Contrôle", "1 opérateur",
     "Vérifier le niveau entre les repères mini et maxi du réservoir"],
    ["30", "Nettoyage du panneau de commande", "30 jours", "10 min", "Nettoyage", "1 opérateur",
     "1. Couper l'alimentation 2. Nettoyer l'écran 3. Tester les boutons"],
    ["40", "Graissage des glissières", "500 heures", "45 min", "Graissage", "1 technicien",
     "1. Nettoyer les graisseurs 2. Injecter la graisse EP2 3. Essuyer les excédents"],
    ["50", "Contrôle des signalisations de sécurité", "3 mois", "30 min", "Contrôle",
     "1 technicien",
     "1. Vérifier les pictogrammes 2. Tester les arrêts d'urgence 3. Contrôler les barrières"],
    ["60", "Remplacement du filtre hydraulique", "1500 heures", "60 min", "Remplacement",
     "1 technicien",
     "1. Dépressuriser le circuit 2. Déposer le filtre usagé 3. Monter le filtre neuf "
     "4. Contrôler l'absence de fuite"],
    ["70", "Contrôle de la rugosité des rouleaux", "20000 mètres", "20 min", "Mesure",
     "1 technicien",
     "Mesurer la rugosité en 3 points. Rugosité de référence : 10-12 µm. "
     "Valeur limite acceptable : 6 µm"],
    ["80", "Contrôle général annuel", "12 mois", "4 heures", "Contrôle", "2 techniciens",
     "1. Contrôler les sécurités 2. Vérifier les serrages 3. Contrôler l'installation électrique"],
    ["90", "Vérification après anomalie de coupe", "après anomalie", "30 min", "Contrôle",
     "1 technicien",
     "1. Identifier l'anomalie 2. Contrôler l'alignement des lames 3. Réaliser une coupe d'essai"],
    ["100", "Remplacement des lames", "50000 coupes", "90 min", "Remplacement", "2 techniciens",
     "1. Consigner la machine 2. Déposer les lames 3. Monter les lames neuves "
     "4. Régler le jeu : 0,2 à 0,5 mm, maxi 0,8 mm"],
]


def plan_tableau() -> Path:
    doc, chemin = _document("plan_maintenance_tableau.pdf", "Plan de maintenance MASTER 400.0")
    el = [Paragraph("PLAN DE MAINTENANCE PRÉVENTIVE", TITRE),
          Paragraph("Machine MASTER 400.0 — Atelier découpe", NORMAL), Spacer(1, 6 * mm),
          Paragraph("Le tableau ci-dessous récapitule les opérations de maintenance préventive "
                    "à réaliser, avec leur périodicité (calendaire ou compteur machine).", NORMAL),
          Spacer(1, 5 * mm)]
    donnees = [[Paragraph(f"<b>{c}</b>" if i == 0 else c, NORMAL) for c in ligne]
               for i, ligne in enumerate(LIGNES_PLAN)]
    table = Table(donnees, colWidths=[10 * mm, 38 * mm, 20 * mm, 14 * mm, 20 * mm, 20 * mm,
                                      52 * mm], repeatRows=1)
    table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dfe6ee")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    el.append(table)
    doc.build(el, onFirstPage=_entete_pied, onLaterPages=_entete_pied)
    return chemin


# --------------------------------------------------------------------------- #
# 2. Fiches détaillées avec bruit d'en-tête / pied de page et césures
# --------------------------------------------------------------------------- #

FICHES_BRUIT = [
    {
        "numero": 47, "titre": "Nettoyage des rouleaux de coupe", "frequence": "Tous les 7 jours",
        "type": "Nettoyage", "etat": "Machine consignée",
        "materiel": "chiffon sec, air comprimé", "epi": "gants, lunettes",
        "personnel": "1 opérateur / 15 minutes",
        "securite": "Ne jamais intervenir machine en mouvement.",
        "instructions": ["Vérifier les conditions de sécurité",
                         "Ouvrir la structure conformément au manuel",
                         "Nettoyer les rouleaux à l'aide d'un chiffon sec",
                         "Nettoyer les lames à l'air comprimé",
                         "Refermer et effectuer le contrôle final"],
    },
    {
        "numero": 284, "titre": "Nettoyage du panneau de commande",
        "frequence": "Tous les 30 jours", "type": "Nettoyage", "etat": "Machine hors tension",
        "materiel": "chiffon microfibre", "epi": "gants",
        "personnel": "1 opérateur / 10 minutes",
        "instructions": ["Couper l'alimentation du pupitre",
                         "Nettoyer l'écran avec un chiffon microfibre",
                         "Contrôler le bon fonctionnement des boutons"],
    },
    {
        "numero": 293, "titre": "Contrôle des signalisations", "frequence": "Tous les 3 mois",
        "type": "Contrôle", "etat": "Mode maintenance", "materiel": "aucun",
        "epi": "gants, chaussures de sécurité", "personnel": "1 technicien / 30 minutes",
        "securite": "Test des arrêts d'urgence zone dégagée.",
        "instructions": ["Vérifier l'état des pictogrammes",
                         "Tester les arrêts d'urgence",
                         "Contrôler les barrières immatérielles"],
    },
    {
        "numero": 3542, "titre": "Remplacement du filtre hydraulique",
        "frequence": "Toutes les 1500 heures de fonctionnement", "type": "Remplacement",
        "etat": "Circuit dépressurisé", "materiel": "filtre HF-220, clé à filtre",
        "epi": "gants, lunettes", "personnel": "1 technicien / 60 minutes",
        "securite": "Dépressuriser le circuit hydraulique avant intervention.",
        "instructions": ["Dépressuriser le circuit hydraulique",
                         "Déposer le filtre usagé",
                         "Monter le filtre neuf et serrer au couple prescrit : 45 N.m",
                         "Contrôler l'absence de fuite"],
    },
    {
        "numero": 4110, "titre": "Contrôle de la rugosité des rouleaux",
        "frequence": "Tous les 20000 mètres produits", "type": "Mesure",
        "etat": "Machine à l'arrêt", "materiel": "rugosimètre étalonné", "epi": "gants",
        "personnel": "1 technicien / 20 minutes",
        "instructions": ["Nettoyer la surface du rouleau",
                         "Mesurer la rugosité en trois points",
                         "Rugosité de référence : 10-12 µm",
                         "Valeur limite acceptable : 6 µm",
                         "Remplacer le rouleau si la valeur est inférieure à la limite"],
    },
    {
        "numero": 5001, "titre": "Contrôle général annuel", "frequence": "Tous les 12 mois",
        "type": "Contrôle", "etat": "Arrêt planifié", "materiel": "outillage standard",
        "epi": "EPI complet", "personnel": "2 techniciens / 4 heures",
        "instructions": ["Contrôler l'ensemble des sécurités machine",
                         "Vérifier les serrages mécaniques",
                         "Contrôler l'installation électrique",
                         "Mettre à jour le registre de maintenance"],
    },
]


def fiches_avec_bruit() -> Path:
    doc, chemin = _document("manuel_fiches_bruit.pdf", "Manuel de maintenance (fiches)")
    el = [Paragraph("MANUEL DE MAINTENANCE — SECTION 4", TITRE),
          Paragraph("Fiches d'intervention préventive", NORMAL), PageBreak()]
    for f in FICHES_BRUIT:
        el.append(Paragraph(f"Maintenance N° {f['numero']} — {f['titre']}", H1))
        el.append(Paragraph(f"Fréquence : {f['frequence']}", NORMAL))
        el.append(Paragraph(f"Type de maintenance : {f['type']}", NORMAL))
        el.append(Paragraph(f"État de la machine : {f['etat']}", NORMAL))
        el.append(Paragraph(f"Équipement et matériel : {f['materiel']}", NORMAL))
        el.append(Paragraph(f"EPI : {f['epi']}", NORMAL))
        el.append(Paragraph(f"Personnel / durée : {f['personnel']}", NORMAL))
        if f.get("securite"):
            el.append(Paragraph(f"Consigne de sécurité : {f['securite']}", NORMAL))
        el.append(Paragraph("Instructions / procédure :", NORMAL))
        for i, etape in enumerate(f["instructions"], start=1):
            el.append(Paragraph(f"{i}. {etape}", NORMAL))
        el.append(Paragraph("Note : se reporter au chapitre 2 pour les consignes générales.",
                            PETIT))
        el.append(PageBreak())
    doc.build(el, onFirstPage=_entete_pied, onLaterPages=_entete_pied)
    return chemin


# --------------------------------------------------------------------------- #
# 3. Manuel en anglais
# --------------------------------------------------------------------------- #

FICHES_EN = [
    {"numero": 12, "titre": "Cleaning of cutting rollers", "frequence": "Weekly",
     "type": "Cleaning", "etat": "Machine stopped and locked out",
     "materiel": "dry cloth, compressed air", "epi": "gloves, safety glasses",
     "personnel": "1 operator / 15 minutes",
     "instructions": ["Check safety conditions", "Open the guard", "Clean the rollers",
                      "Blow the blades with compressed air", "Perform final check"]},
    {"numero": 34, "titre": "Hydraulic filter replacement", "frequence": "Every 1500 hours",
     "type": "Replacement", "etat": "Hydraulic circuit depressurised",
     "materiel": "filter HF-220, filter wrench", "epi": "gloves, safety glasses",
     "personnel": "1 technician / 60 minutes",
     "instructions": ["Depressurise the hydraulic circuit", "Remove the used filter",
                      "Fit the new filter", "Check for leaks"]},
    {"numero": 56, "titre": "Roller roughness check", "frequence": "Every 20000 meters",
     "type": "Measurement", "etat": "Machine stopped", "materiel": "roughness tester",
     "epi": "gloves", "personnel": "1 technician / 20 minutes",
     "instructions": ["Clean the roller surface", "Measure roughness at three points",
                      "Reference roughness: 10-12 µm", "Acceptable limit: 6 µm"]},
    {"numero": 78, "titre": "Annual general inspection", "frequence": "Yearly",
     "type": "Inspection", "etat": "Planned shutdown", "materiel": "standard tools",
     "epi": "full PPE", "personnel": "2 technicians / 4 hours",
     "instructions": ["Check all machine safety devices", "Check mechanical tightening",
                      "Check the electrical installation"]},
]


def manuel_anglais() -> Path:
    doc, chemin = _document("manuel_anglais.pdf", "Maintenance manual (EN)")
    el = [Paragraph("MAINTENANCE MANUAL", TITRE),
          Paragraph("MASTER 400.0 cutting machine — preventive maintenance sheets", NORMAL),
          PageBreak()]
    for f in FICHES_EN:
        el.append(Paragraph(f"Maintenance No. {f['numero']} — {f['titre']}", H1))
        el.append(Paragraph(f"Frequency: {f['frequence']}", NORMAL))
        el.append(Paragraph(f"Maintenance type: {f['type']}", NORMAL))
        el.append(Paragraph(f"Machine state: {f['etat']}", NORMAL))
        el.append(Paragraph(f"Equipment and materials: {f['materiel']}", NORMAL))
        el.append(Paragraph(f"PPE: {f['epi']}", NORMAL))
        el.append(Paragraph(f"Staff: {f['personnel']}", NORMAL))
        el.append(Paragraph("Instructions:", NORMAL))
        for i, etape in enumerate(f["instructions"], start=1):
            el.append(Paragraph(f"{i}. {etape}", NORMAL))
        el.append(PageBreak())
    doc.build(el)
    return chemin


# --------------------------------------------------------------------------- #
# 4. Manuel « scanné » (aucun texte extractible)
# --------------------------------------------------------------------------- #

def manuel_scanne() -> Path:
    from reportlab.pdfgen import canvas as pdfcanvas

    DOSSIER.mkdir(parents=True, exist_ok=True)
    chemin = DOSSIER / "manuel_scanne.pdf"
    c = pdfcanvas.Canvas(str(chemin), pagesize=A4)
    for page in range(3):
        c.setFillColorRGB(0.85, 0.85, 0.85)
        c.rect(30 * mm, 60 * mm, 150 * mm, 180 * mm, fill=1, stroke=0)
        c.setFillColorRGB(0.6, 0.6, 0.6)
        for i in range(18):
            c.rect(40 * mm, (220 - i * 9) * mm, (60 + (i * 7) % 90) * mm, 3 * mm,
                   fill=1, stroke=0)
        c.showPage()
    c.save()
    return chemin


# --------------------------------------------------------------------------- #
# 5. Manuel italien en texte suivi (cas des manuels constructeurs réels)
# --------------------------------------------------------------------------- #

SEZIONI_IT = [
    ("Lubrificazione della catena di trasmissione",
     "La lubrificazione della catena deve essere eseguita ogni 500 ore di funzionamento, "
     "oppure ogni due settimane in caso di lavoro su tre turni.",
     ["Posizionare nel tratto dritto della catena, quello inferiore, il tenditore.",
      "Arrestare la macchina e attivare il sezionatore generale.",
      "Pulire la catena con un panno asciutto.",
      "Applicare il grasso NLGI 2 su tutta la lunghezza della catena.",
      "Verificare la tensione: freccia massima 12 mm."]),
    ("Controllo del livello olio del riduttore",
     "Il controllo del livello dell'olio va effettuato ogni 6 mesi. "
     "La sostituzione completa dell'olio è prevista ogni 8000 ore.",
     ["Attendere il raffreddamento del riduttore.",
      "Svitare il tappo di livello posto sul fianco del carter.",
      "Verificare che il livello sia compreso tra 18 e 22 mm dal bordo.",
      "Rabboccare con olio ISO VG 220 se necessario."]),
    ("Pulizia dei filtri dell'impianto pneumatico",
     "La pulizia dei filtri deve essere effettuata settimanalmente.",
     ["Scaricare la pressione residua dell'impianto.",
      "Smontare la cartuccia filtrante.",
      "Soffiare con aria compressa a 6 bar massimo.",
      "Rimontare la cartuccia e verificare l'assenza di perdite."]),
    ("Verifica dei dispositivi di sicurezza",
     "La verifica dei dispositivi di sicurezza è mensile e deve essere registrata.",
     ["Provare l'arresto di emergenza su ogni postazione.",
      "Controllare il funzionamento delle barriere fotoelettriche.",
      "Verificare il tempo di arresto: massimo 0,5 s.",
      "Registrare l'esito sul registro di manutenzione."]),
    ("Sostituzione delle cinghie trapezoidali",
     "Le cinghie vanno sostituite ogni 12 mesi oppure ogni 4000 ore di lavoro.",
     ["Allentare il tenditore del motore.",
      "Rimuovere le cinghie usurate.",
      "Montare le cinghie nuove e ritensionare a 55 Hz.",
      "Verificare l'allineamento delle pulegge."]),
    ("Ingrassaggio dei cuscinetti dell'albero principale",
     "L'ingrassaggio dei cuscinetti va eseguito ogni 250 ore di esercizio.",
     ["Individuare i tre ingrassatori sull'albero principale.",
      "Iniettare 3 colpi di grasso per ogni ingrassatore.",
      "Pulire il grasso in eccesso.",
      "Far girare l'albero a bassa velocità per due minuti."]),
]

DESCRIZIONE = (
    "Il presente capitolo descrive le caratteristiche costruttive della macchina, "
    "i materiali impiegati e le dimensioni di ingombro. Nessun intervento di "
    "manutenzione è richiesto per le parti descritte in questa sezione."
)


def manuel_italien() -> Path:
    """Manuel narratif en italien : titres de sezione + testo + procedure numerate."""
    doc, chemin = _document("manuale_italiano.pdf", "Manuale di manutenzione (IT)")
    el = [Paragraph("MANUALE DI USO E MANUTENZIONE", TITRE),
          Paragraph("Linea di taglio TERMINAL 220 — istruzioni originali", NORMAL),
          PageBreak(),
          Paragraph("2. DESCRIZIONE DELLA MACCHINA", H1),
          Paragraph(DESCRIZIONE, NORMAL),
          Paragraph(DESCRIZIONE, NORMAL),
          PageBreak(),
          Paragraph("7. MANUTENZIONE PREVENTIVA", H1)]
    for titolo, testo, passi in SEZIONI_IT:
        el.append(Spacer(1, 6 * mm))
        el.append(Paragraph(titolo, H1))
        el.append(Spacer(1, 2 * mm))
        el.append(Paragraph(testo, NORMAL))
        el.append(Spacer(1, 2 * mm))
        for i, passo in enumerate(passi, start=1):
            el.append(Paragraph(f"{i} {passo}", NORMAL))
        el.append(PageBreak())
    doc.build(el)
    return chemin


# --------------------------------------------------------------------------- #
# 6. Manuel français « périodicité en titre + liste d'opérations »
#    (mise en page la plus fréquente des manuels constructeurs français)
# --------------------------------------------------------------------------- #

RUBRIQUES_FR = [
    ("ENTRETIEN JOURNALIER", [
        "Vérifier le niveau d'huile hydraulique",
        "Contrôler l'absence de fuite sur les flexibles",
        "Nettoyer les cellules photoélectriques",
        "Vérifier le fonctionnement des arrêts d'urgence",
    ]),
    ("ENTRETIEN HEBDOMADAIRE", [
        "Graisser les glissières du chariot",
        "Contrôler la tension de la courroie d'entraînement",
        "Purger le réservoir d'air comprimé",
    ]),
    ("TOUTES LES 500 HEURES DE FONCTIONNEMENT", [
        "Remplacer le filtre à huile hydraulique",
        "Contrôler l'usure des patins de guidage",
        "Vérifier le serrage des boulons d'ancrage (couple 120 Nm)",
    ]),
    ("TOUS LES 6 MOIS", [
        "Vidanger le réducteur principal",
        "Contrôler l'isolement du moteur principal",
        "Vérifier l'étalonnage du capteur de position",
    ]),
    ("ANNUELLEMENT", [
        "Remplacer les courroies trapézoïdales",
        "Contrôler la géométrie du bâti",
    ]),
]


def manuel_rubriques_fr() -> Path:
    """Chapitre d'entretien où la périodicité est un titre suivi d'une liste."""
    doc, chemin = _document("manuel_rubriques_fr.pdf", "Manuel d'entretien TR4")
    el = [Paragraph("MANUEL DE MAINTENANCE — TR4", TITRE),
          Paragraph("Machine de tréfilage TR4 — notice d'entretien", NORMAL),
          PageBreak(),
          Paragraph("4. DESCRIPTION GÉNÉRALE", H1),
          Paragraph("Ce chapitre présente les caractéristiques de la machine, "
                    "ses dimensions et ses raccordements. Aucune opération d'entretien "
                    "n'y est décrite.", NORMAL),
          PageBreak(),
          Paragraph("8. PROGRAMME D'ENTRETIEN PRÉVENTIF", H1)]
    for titre, operations in RUBRIQUES_FR:
        el.append(Spacer(1, 5 * mm))
        el.append(Paragraph(titre, H1))
        for op in operations:
            el.append(Paragraph(f"• {op}", NORMAL))
    doc.build(el)
    return chemin


# --------------------------------------------------------------------------- #
# 7. Manuel français « grille de périodicités » (colonnes J / H / M / S / A)
# --------------------------------------------------------------------------- #

GRILLE_FR = [
    ("Contrôle visuel général de la machine", "X", "", "", "", ""),
    ("Nettoyage des filtres d'aspiration", "", "X", "", "", ""),
    ("Graissage des roulements de broche", "", "X", "", "", ""),
    ("Contrôle du niveau d'huile de la centrale", "", "", "X", "", ""),
    ("Remplacement du filtre à air", "", "", "", "X", ""),
    ("Vidange de la centrale hydraulique", "", "", "", "", "X"),
    ("Contrôle de l'usure des mâchoires de serrage", "", "", "X", "", ""),
    ("Vérification des sécurités et des capots", "", "", "", "X", ""),
]


def manuel_grille_fr() -> Path:
    """Plan d'entretien en grille : une colonne par périodicité, croix dans les cases."""
    doc, chemin = _document("manuel_grille_fr.pdf", "Plan d'entretien MASTER")
    el = [Paragraph("PLAN D'ENTRETIEN PRÉVENTIF", TITRE),
          Paragraph("Machine MASTER — périodicités : J = journalier, H = hebdomadaire, "
                    "M = mensuel, T = trimestriel, A = annuel", NORMAL),
          Spacer(1, 6 * mm)]
    donnees = [["Opération", "J", "H", "M", "T", "A"]] + [list(l) for l in GRILLE_FR]
    tableau = Table(donnees, colWidths=[95 * mm] + [15 * mm] * 5, repeatRows=1)
    tableau.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (-1, 0), colors.Color(0.85, 0.88, 0.92)),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("ALIGN", (1, 0), (-1, -1), "CENTER"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
    ]))
    el.append(tableau)
    doc.build(el)
    return chemin


# --------------------------------------------------------------------------- #
# 8. Manuel bilingue IT/FR (mise en page Fosber : chaque ligne porte les deux langues)
# --------------------------------------------------------------------------- #

FICHES_BILINGUES = [
    {"numero": 289,
     "it": "Lubrificazione della catena di trasmissione",
     "fr": "Lubrification de la chaîne de transmission",
     "freq_it": "ogni 500 ore di funzionamento", "freq_fr": "toutes les 500 heures",
     "type_it": "Lubrificazione", "type_fr": "Lubrification",
     "etat_it": "Macchina ferma e sezionata", "etat_fr": "Machine à l'arrêt et consignée",
     "epi_it": "Guanti, occhiali", "epi_fr": "Gants, lunettes",
     "duree_it": "1 operatore / 30 min", "duree_fr": "1 opérateur / 30 min",
     "etapes": [("Arrestare la macchina", "Arrêter la machine"),
                ("Pulire la catena con un panno", "Nettoyer la chaîne avec un chiffon"),
                ("Applicare il grasso NLGI 2", "Appliquer la graisse NLGI 2"),
                ("Verificare la tensione: freccia max 12 mm",
                 "Contrôler la tension : flèche maxi 12 mm")]},
    {"numero": 290,
     "it": "Controllo del livello olio del riduttore",
     "fr": "Contrôle du niveau d'huile du réducteur",
     "freq_it": "ogni 6 mesi", "freq_fr": "tous les 6 mois",
     "type_it": "Controllo", "type_fr": "Contrôle",
     "etat_it": "Macchina ferma", "etat_fr": "Machine à l'arrêt",
     "epi_it": "Guanti", "epi_fr": "Gants",
     "duree_it": "1 operatore / 20 min", "duree_fr": "1 opérateur / 20 min",
     "etapes": [("Attendere il raffreddamento", "Attendre le refroidissement"),
                ("Svitare il tappo di livello", "Dévisser le bouchon de niveau"),
                ("Verificare il livello tra 18 e 22 mm",
                 "Contrôler le niveau entre 18 et 22 mm"),
                ("Rabboccare con olio ISO VG 220", "Compléter avec de l'huile ISO VG 220")]},
    {"numero": 291,
     "it": "Pulizia dei filtri dell'impianto pneumatico",
     "fr": "Nettoyage des filtres du circuit pneumatique",
     "freq_it": "settimanalmente", "freq_fr": "hebdomadaire",
     "type_it": "Pulizia", "type_fr": "Nettoyage",
     "etat_it": "Impianto depressurizzato", "etat_fr": "Circuit dépressurisé",
     "epi_it": "Occhiali, guanti", "epi_fr": "Lunettes, gants",
     "duree_it": "1 operatore / 15 min", "duree_fr": "1 opérateur / 15 min",
     "etapes": [("Scaricare la pressione residua", "Purger la pression résiduelle"),
                ("Smontare la cartuccia filtrante", "Démonter la cartouche filtrante"),
                ("Soffiare con aria compressa a 6 bar",
                 "Souffler à l'air comprimé à 6 bar maxi"),
                ("Rimontare e verificare le perdite",
                 "Remonter et contrôler l'absence de fuite")]},
    {"numero": 292,
     "it": "Sostituzione delle cinghie trapezoidali",
     "fr": "Remplacement des courroies trapézoïdales",
     "freq_it": "ogni 12 mesi", "freq_fr": "tous les 12 mois",
     "type_it": "Sostituzione", "type_fr": "Remplacement",
     "etat_it": "Macchina consegnata", "etat_fr": "Machine consignée",
     "epi_it": "Guanti", "epi_fr": "Gants",
     "duree_it": "2 operatori / 90 min", "duree_fr": "2 opérateurs / 90 min",
     "etapes": [("Allentare il tenditore", "Desserrer le tendeur"),
                ("Rimuovere le cinghie usurate", "Déposer les courroies usées"),
                ("Montare le cinghie nuove", "Monter les courroies neuves"),
                ("Ritensionare a 55 Hz", "Retendre à 55 Hz")]},
]


def manuel_bilingue() -> Path:
    """Fiches numérotées dont chaque ligne porte l'italien puis le français.

    C'est la mise en page des manuels Fosber : « IT Manutenzione Nr. 289
    FR Fiche de maintenance N° 289 ». Le préfixe de langue empêchait toute
    détection des fiches.
    """
    doc, chemin = _document("manuel_bilingue_itfr.pdf", "Manuale / Manuel bilingue")
    el = [Paragraph("IT MANUALE DI MANUTENZIONE FR MANUEL DE MAINTENANCE", TITRE),
          Paragraph("IT Linea ondulatore FR Ligne onduleuse", NORMAL),
          PageBreak()]
    for f in FICHES_BILINGUES:
        el.append(Paragraph(
            f"IT Manutenzione Nr. {f['numero']} FR Fiche de maintenance N° {f['numero']}", H1))
        el.append(Paragraph(f"IT {f['it']} FR {f['fr']}", H1))
        el.append(Paragraph(f"IT Frequenza: {f['freq_it']} FR Fréquence : {f['freq_fr']}", NORMAL))
        el.append(Paragraph(
            f"IT Tipo di manutenzione: {f['type_it']} FR Type de maintenance : {f['type_fr']}",
            NORMAL))
        el.append(Paragraph(f"IT Stato macchina: {f['etat_it']} FR État de la machine : "
                            f"{f['etat_fr']}", NORMAL))
        el.append(Paragraph(f"IT DPI: {f['epi_it']} FR EPI : {f['epi_fr']}", NORMAL))
        el.append(Paragraph(f"IT Personale: {f['duree_it']} FR Personnel / durée : "
                            f"{f['duree_fr']}", NORMAL))
        el.append(Paragraph("IT Istruzioni: FR Instructions :", NORMAL))
        for i, (it, fr) in enumerate(f["etapes"], start=1):
            el.append(Paragraph(f"IT {i} {it} FR {i}. {fr}", NORMAL))
        el.append(PageBreak())
    doc.build(el)
    return chemin


def generer_tous() -> dict[str, Path]:
    resultats = {
        "plan_tableau": plan_tableau(),
        "fiches_bruit": fiches_avec_bruit(),
        "anglais": manuel_anglais(),
        "scanne": manuel_scanne(),
        "italien": manuel_italien(),
        "rubriques_fr": manuel_rubriques_fr(),
        "grille_fr": manuel_grille_fr(),
        "bilingue": manuel_bilingue(),
    }
    return resultats


if __name__ == "__main__":
    for nom, chemin in generer_tous().items():
        print(f"{nom:14s} → {chemin}")
