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


def generer_tous() -> dict[str, Path]:
    resultats = {
        "plan_tableau": plan_tableau(),
        "fiches_bruit": fiches_avec_bruit(),
        "anglais": manuel_anglais(),
        "scanne": manuel_scanne(),
    }
    return resultats


if __name__ == "__main__":
    for nom, chemin in generer_tous().items():
        print(f"{nom:14s} → {chemin}")
