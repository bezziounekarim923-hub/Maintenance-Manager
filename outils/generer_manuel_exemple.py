"""Génère un manuel de maintenance PDF d'exemple (machine MASTER 400.0).

Ce document sert à tester la chaîne complète : import -> analyse -> extraction ->
validation -> planning -> checklist -> intervention -> historique.

    python -m outils.generer_manuel_exemple [chemin_de_sortie.pdf]
"""
from __future__ import annotations

import sys
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import PageBreak, Paragraph, SimpleDocTemplate, Spacer

FICHES = [
    {
        "numero": 47, "titre": "Nettoyage des rouleaux de coupe",
        "frequence": "7 jours", "type": "Nettoyage",
        "etat": "Machine à l'arrêt, énergie coupée et consignée",
        "materiel": "chiffon sec, air comprimé",
        "epi": "gants de protection, lunettes de sécurité",
        "personnel": "1 opérateur / 15 minutes",
        "duree": "15 minutes",
        "securite": "Ne jamais intervenir machine en mouvement. Consigner l'alimentation "
                    "électrique avant ouverture de la structure.",
        "instructions": [
            "Vérifier les conditions de sécurité",
            "Ouvrir la structure conformément au manuel",
            "Nettoyer les rouleaux à l'aide d'un chiffon sec",
            "Nettoyer les lames à l'air comprimé",
            "Refermer la structure et effectuer le contrôle final",
        ],
    },
    {
        "numero": 284, "titre": "Nettoyage du panneau de commande",
        "frequence": "30 jours", "type": "Nettoyage",
        "etat": "Machine hors tension",
        "materiel": "chiffon microfibre, produit non abrasif",
        "epi": "gants",
        "personnel": "1 opérateur / 10 minutes",
        "duree": "10 minutes",
        "instructions": [
            "Couper l'alimentation du pupitre",
            "Nettoyer l'écran avec un chiffon microfibre",
            "Contrôler le bon fonctionnement des boutons",
        ],
    },
    {
        "numero": 293, "titre": "Contrôle des signalisations de sécurité",
        "frequence": "3 mois", "type": "Contrôle",
        "etat": "Machine en service, mode maintenance",
        "materiel": "aucun",
        "epi": "gants, chaussures de sécurité",
        "personnel": "1 technicien / 30 minutes",
        "duree": "30 minutes",
        "securite": "Le test des arrêts d'urgence doit être réalisé zone dégagée.",
        "instructions": [
            "Vérifier l'état des pictogrammes de sécurité",
            "Tester les arrêts d'urgence",
            "Contrôler le fonctionnement des barrières immatérielles",
            "Consigner les résultats dans le registre",
        ],
    },
    {
        "numero": 1204, "titre": "Graissage des glissières principales",
        "frequence": "500 heures de fonctionnement", "type": "Graissage",
        "etat": "Machine à l'arrêt",
        "materiel": "pompe à graisse, graisse EP2",
        "epi": "gants",
        "personnel": "1 technicien / 45 minutes",
        "duree": "45 minutes",
        "instructions": [
            "Nettoyer les graisseurs",
            "Injecter la graisse EP2 sur chaque point de graissage",
            "Essuyer les excédents de graisse",
            "Contrôler l'absence de jeu anormal",
        ],
    },
    {
        "numero": 3542, "titre": "Remplacement du filtre hydraulique",
        "frequence": "1500 heures", "type": "Remplacement",
        "etat": "Machine à l'arrêt, circuit hydraulique dépressurisé",
        "materiel": "filtre hydraulique réf. HF-220, clé à filtre, bac de récupération",
        "epi": "gants résistants aux hydrocarbures, lunettes",
        "personnel": "1 technicien / 60 minutes",
        "duree": "60 minutes",
        "securite": "Dépressuriser le circuit hydraulique avant toute intervention.",
        "instructions": [
            "Dépressuriser le circuit hydraulique",
            "Placer le bac de récupération sous le filtre",
            "Déposer le filtre usagé",
            "Monter le filtre neuf et serrer au couple prescrit",
            "Remettre le circuit en pression et contrôler l'absence de fuite",
        ],
    },
    {
        "numero": 4110, "titre": "Contrôle de la rugosité des rouleaux",
        "frequence": "20000 mètres", "type": "Mesure",
        "etat": "Machine à l'arrêt",
        "materiel": "rugosimètre étalonné",
        "epi": "gants",
        "personnel": "1 technicien / 20 minutes",
        "duree": "20 minutes",
        "instructions": [
            "Nettoyer la surface du rouleau",
            "Mesurer la rugosité en trois points",
            "Rugosité de référence : 10-12 µm",
            "Valeur limite acceptable : 6 µm",
            "Remplacer le rouleau si la valeur est inférieure à la limite",
        ],
    },
    {
        "numero": 5001, "titre": "Contrôle général annuel de la machine",
        "frequence": "12 mois", "type": "Contrôle",
        "etat": "Arrêt planifié",
        "materiel": "outillage standard, appareil de mesure électrique",
        "epi": "EPI complet",
        "personnel": "2 techniciens / 4 heures",
        "duree": "4 heures",
        "instructions": [
            "Contrôler l'ensemble des sécurités machine",
            "Vérifier les serrages mécaniques",
            "Contrôler l'installation électrique",
            "Mettre à jour le registre de maintenance",
        ],
    },
    {
        "numero": 6002, "titre": "Contrôle après anomalie de coupe",
        "frequence": "après anomalie", "type": "Contrôle",
        "etat": "Machine à l'arrêt",
        "materiel": "jeu de cales, comparateur",
        "epi": "gants",
        "personnel": "1 technicien / 30 minutes",
        "duree": "30 minutes",
        "instructions": [
            "Identifier la nature de l'anomalie",
            "Contrôler l'alignement des lames",
            "Corriger le réglage si nécessaire",
            "Réaliser une coupe d'essai",
        ],
    },
]


def generer(chemin: str | Path = "docs/exemples/manuel_master_400.pdf") -> Path:
    cible = Path(chemin)
    cible.parent.mkdir(parents=True, exist_ok=True)
    styles = getSampleStyleSheet()
    normal = ParagraphStyle("n", parent=styles["Normal"], fontSize=10, leading=14)
    titre = ParagraphStyle("t", parent=styles["Title"], fontSize=18)
    h1 = ParagraphStyle("h1", parent=styles["Heading1"], fontSize=14)

    doc = SimpleDocTemplate(str(cible), pagesize=A4, title="Manuel de maintenance MASTER 400.0",
                            leftMargin=20 * mm, rightMargin=20 * mm,
                            topMargin=20 * mm, bottomMargin=20 * mm)
    el = [Paragraph("MANUEL DE MAINTENANCE", titre),
          Paragraph("Machine MASTER 400.0 — Document n° DOC-MM-400-FR — Version 1.0", normal),
          Spacer(1, 8 * mm),
          Paragraph("Le présent manuel décrit les opérations de maintenance préventive de la "
                    "machine MASTER 400.0. Les opérations sont réparties selon des périodicités "
                    "calendaires (7 jours, 30 jours, 3 mois, 12 mois) et selon des compteurs "
                    "machine (heures de fonctionnement, mètres produits).", normal),
          PageBreak()]

    for f in FICHES:
        el.append(Paragraph(f"Maintenance N° {f['numero']} — {f['titre']}", h1))
        el.append(Paragraph(f"Fréquence : {f['frequence']}", normal))
        el.append(Paragraph(f"Type de maintenance : {f['type']}", normal))
        el.append(Paragraph(f"État de la machine : {f['etat']}", normal))
        el.append(Paragraph(f"Équipement et matériel : {f['materiel']}", normal))
        el.append(Paragraph(f"EPI : {f['epi']}", normal))
        el.append(Paragraph(f"Personnel / durée : {f['personnel']}", normal))
        el.append(Paragraph(f"Durée : {f['duree']}", normal))
        if f.get("securite"):
            el.append(Paragraph(f"Consigne de sécurité : {f['securite']}", normal))
        el.append(Paragraph("Instructions / procédure :", normal))
        for i, etape in enumerate(f["instructions"], start=1):
            el.append(Paragraph(f"{i}. {etape}", normal))
        el.append(PageBreak())
    doc.build(el)
    return cible


if __name__ == "__main__":
    sortie = generer(sys.argv[1] if len(sys.argv) > 1 else "docs/exemples/manuel_master_400.pdf")
    print(f"Manuel d'exemple généré : {sortie}")
