"""Génération des documents PDF (checklists, planning, historique, rapports)."""
from __future__ import annotations

from datetime import date, datetime
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    KeepTogether, PageBreak, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
)

from app.config import EXPORTS_DIR, ensure_dirs
from app.database import db

BLEU = colors.HexColor("#1f4e79")
GRIS = colors.HexColor("#f0f2f5")

_styles = getSampleStyleSheet()
S_TITRE = ParagraphStyle("TitreMM", parent=_styles["Title"], fontSize=16, textColor=BLEU,
                         spaceAfter=6)
S_SOUS = ParagraphStyle("SousMM", parent=_styles["Normal"], fontSize=10,
                        textColor=colors.grey, alignment=TA_CENTER, spaceAfter=10)
S_H2 = ParagraphStyle("H2MM", parent=_styles["Heading2"], fontSize=12, textColor=BLEU,
                      spaceBefore=8, spaceAfter=4)
S_TXT = ParagraphStyle("TxtMM", parent=_styles["Normal"], fontSize=9, leading=12)
S_PETIT = ParagraphStyle("PetitMM", parent=_styles["Normal"], fontSize=8,
                         textColor=colors.grey)


def _document(nom_fichier: str, titre: str) -> tuple[SimpleDocTemplate, Path]:
    ensure_dirs()
    chemin = EXPORTS_DIR / nom_fichier
    doc = SimpleDocTemplate(
        str(chemin), pagesize=A4, title=titre, author="Maintenance Manager",
        leftMargin=15 * mm, rightMargin=15 * mm, topMargin=15 * mm, bottomMargin=15 * mm)
    return doc, chemin


def _entete(titre: str, sous_titre: str = "") -> list:
    elements = [Paragraph(titre, S_TITRE)]
    if sous_titre:
        elements.append(Paragraph(sous_titre, S_SOUS))
    elements.append(Paragraph(
        f"Maintenance Manager — édité le {datetime.now():%d/%m/%Y %H:%M}", S_PETIT))
    elements.append(Spacer(1, 6 * mm))
    return elements


def _tableau(donnees: list[list], largeurs: list[float] | None = None) -> Table:
    t = Table(donnees, colWidths=largeurs, repeatRows=1)
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), BLEU),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#c8ced6")),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GRIS]),
        ("LEFTPADDING", (0, 0), (-1, -1), 4),
        ("RIGHTPADDING", (0, 0), (-1, -1), 4),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return t


def _fr(iso: str | None) -> str:
    """Date ISO -> format français JJ/MM/AAAA."""
    if not iso:
        return ""
    try:
        return date.fromisoformat(str(iso)[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return str(iso)


def _p(texte, style=S_TXT) -> Paragraph:
    return Paragraph(str(texte if texte is not None else "").replace("\n", "<br/>"), style)


# --------------------------------------------------------------------------- #
# Checklists
# --------------------------------------------------------------------------- #


def elements_checklist(tache: dict, occurrence: dict | None = None) -> list:
    from app.checklists.interventions import generer_checklist
    from app.maintenance.frequences import Frequence

    freq = Frequence(tache.get("frequence_type"), tache.get("frequence_valeur"),
                     tache.get("frequence_unite"), tache.get("condition_declenchement"),
                     tache.get("frequence_texte") or "").libelle()
    elements = [Paragraph("FICHE DE MAINTENANCE", S_TITRE)]
    num = tache.get("numero_fiche") or tache.get("id")
    elements.append(Paragraph(f"Maintenance N° {num} — {tache.get('nom','')}", S_SOUS))

    infos = [
        ["Machine", tache.get("machine_nom") or "", "Type", tache.get("type_maintenance") or ""],
        ["Fréquence", freq, "Durée prévue",
         f"{tache.get('duree_prevue')} min" if tache.get("duree_prevue") else "—"],
        ["Date prévue", (occurrence or {}).get("date_prevue", "____/____/______"),
         "Intervenant", (occurrence or {}).get("intervenant_nom") or "________________"],
        ["État machine requis", tache.get("etat_machine_requis") or "selon manuel",
         "Personnel", tache.get("personnel") or "selon manuel"],
        ["Matériel", tache.get("materiel") or "selon manuel", "EPI",
         tache.get("epi") or "selon manuel"],
    ]
    elements.append(_tableau([[_p(c) for c in ligne] for ligne in infos],
                             [30 * mm, 60 * mm, 30 * mm, 60 * mm]))
    elements.append(Spacer(1, 4 * mm))

    if tache.get("consigne_securite"):
        elements.append(Paragraph("⚠ Consigne de sécurité", S_H2))
        elements.append(_p(tache["consigne_securite"]))
        elements.append(_p("☐ J'ai lu et compris la consigne de sécurité"))
        elements.append(Spacer(1, 3 * mm))

    elements.append(Paragraph("Checklist des opérations", S_H2))
    lignes = [["☐", "N°", "Opération", "Réalisée", "Anomalie", "Mesure / valeur"]]
    for c in generer_checklist(tache["id"]):
        mesure = ""
        if c.get("mesure_nom"):
            bornes = []
            if c.get("mesure_min") is not None:
                bornes.append(f"{c['mesure_min']:g}")
            if c.get("mesure_max") is not None:
                bornes.append(f"{c['mesure_max']:g}")
            mesure = (f"{c['mesure_nom']} : ______ {c.get('mesure_unite') or ''}"
                      f" (réf. {'–'.join(bornes)}"
                      + (f", limite {c['mesure_limite']:g}" if c.get("mesure_limite") else "") + ")")
        lignes.append(["☐", str(c["ordre"]), _p(c["description"]), "☐", "⚠ ☐", _p(mesure)])
    elements.append(_tableau(lignes, [8 * mm, 8 * mm, 92 * mm, 15 * mm, 15 * mm, 42 * mm]))
    elements.append(Spacer(1, 4 * mm))

    elements.append(_tableau([
        [_p("<b>Résultat</b>"), _p("⭕ Conforme &nbsp;&nbsp; ⭕ Non conforme &nbsp;&nbsp; "
                                  "⭕ Conforme avec observation")],
        [_p("<b>Heure début</b>"), _p("__________  <b>Heure fin</b> : __________  "
                                      "<b>Compteur machine</b> : __________")],
        [_p("<b>Observations</b>"), _p("<br/><br/>")],
        [_p("<b>Anomalies</b>"), _p("<br/><br/>")],
        [_p("<b>Signature intervenant</b>"), _p("<br/><br/>")],
    ], [40 * mm, 140 * mm]))
    source = []
    if tache.get("manuel_nom"):
        source.append(f"Source : {tache['manuel_nom']}")
    if tache.get("page_source"):
        source.append(f"page {tache['page_source']}")
    if tache.get("numero_fiche"):
        source.append(f"fiche N° {tache['numero_fiche']}")
    if source:
        elements.append(Spacer(1, 3 * mm))
        elements.append(Paragraph(" — ".join(source), S_PETIT))
    return elements


def exporter_checklist(tache_id: int, planning_id: int | None = None) -> Path:
    from app.maintenance.taches import get_tache

    tache = get_tache(tache_id)
    if not tache:
        raise ValueError("Tâche introuvable")
    occurrence = None
    if planning_id:
        occurrence = db.query_one(
            "SELECT p.*, u.nom AS intervenant_nom FROM planning p"
            " LEFT JOIN utilisateurs u ON u.id=p.intervenant_id WHERE p.id=?", (planning_id,))
    doc, chemin = _document(f"checklist_{tache_id}_{date.today():%Y%m%d}.pdf",
                            f"Checklist tâche {tache_id}")
    doc.build(elements_checklist(tache, occurrence))
    return chemin


def exporter_checklists_periode(debut: str, fin: str, machine_id: int | None = None) -> Path:
    """Impression groupée : toutes les maintenances prévues sur une période."""
    from app.maintenance.taches import get_tache
    from app.planning.planificateur import lister_planning

    occurrences = lister_planning(debut=debut, fin=fin, machine_id=machine_id)
    doc, chemin = _document(f"checklists_{debut}_{fin}.pdf", "Checklists")
    elements: list = []
    if not occurrences:
        elements = _entete("Aucune maintenance planifiée", f"Du {debut} au {fin}")
    for i, occ in enumerate(occurrences):
        tache = get_tache(occ["tache_id"])
        if not tache:
            continue
        if i:
            elements.append(PageBreak())
        elements += elements_checklist(tache, occ)
    doc.build(elements)
    return chemin


# --------------------------------------------------------------------------- #
# Planning / historique / rapports / anomalies / fiche machine
# --------------------------------------------------------------------------- #


def exporter_planning(debut: str, fin: str, machine_id: int | None = None) -> Path:
    from app.planning.planificateur import lister_planning

    occurrences = lister_planning(debut=debut, fin=fin, machine_id=machine_id)
    doc, chemin = _document(f"planning_{debut}_{fin}.pdf", "Planning de maintenance")
    elements = _entete("PLANNING DE MAINTENANCE", f"Du {debut} au {fin}")
    lignes = [["Date", "Heure", "N°", "Machine", "Tâche", "Intervenant", "Statut"]]
    for o in occurrences:
        lignes.append([o["date_prevue"], o["heure_prevue"] or "", o["numero_fiche"] or "",
                       _p(o["machine_nom"]), _p(o["tache_nom"]),
                       _p(o["intervenant_nom"] or "—"), o["statut"]])
    elements.append(_tableau(lignes, [20 * mm, 14 * mm, 12 * mm, 32 * mm, 55 * mm, 27 * mm, 20 * mm]))
    doc.build(elements)
    return chemin


def exporter_historique(machine_id: int | None = None, tache_id: int | None = None) -> Path:
    from app.checklists.interventions import historique

    lignes_h = historique(machine_id=machine_id, tache_id=tache_id, limite=1000)
    doc, chemin = _document(f"historique_{date.today():%Y%m%d}.pdf", "Historique")
    elements = _entete("HISTORIQUE DES INTERVENTIONS")
    icones = {"conforme": "OK", "non_conforme": "NON CONFORME",
              "conforme_observation": "OBSERVATION", "non_realisee": "NON RÉALISÉE"}
    data = [["Date", "N°", "Machine", "Tâche", "Intervenant", "Durée", "Résultat", "Observation"]]
    for h in lignes_h:
        data.append([h["date_intervention"], h["numero_fiche"] or "", _p(h["machine_nom"] or ""),
                     _p(h["tache_nom"] or ""), _p(h["intervenant_nom"] or ""),
                     f"{h['duree_reelle'] or 0} min", icones.get(h["resultat"] or "", "—"),
                     _p((h["observations"] or "")[:120])])
    elements.append(_tableau(data, [20 * mm, 10 * mm, 25 * mm, 35 * mm, 22 * mm, 14 * mm,
                                    22 * mm, 32 * mm]))
    doc.build(elements)
    return chemin


def exporter_anomalies(etat: str | None = None) -> Path:
    from app.anomalies.service import lister_anomalies

    anomalies = lister_anomalies(etat=etat)
    doc, chemin = _document(f"anomalies_{date.today():%Y%m%d}.pdf", "Anomalies")
    elements = _entete("RAPPORT DES ANOMALIES")
    data = [["Date", "Machine", "Composant", "Description", "Gravité", "État", "Action corrective"]]
    for a in anomalies:
        data.append([a["date_detection"][:10], _p(a["machine_nom"]), _p(a["composant"] or ""),
                     _p(a["description"]), a["gravite"], a["etat"],
                     _p(a["action_corrective"] or "")])
    elements.append(_tableau(data, [20 * mm, 25 * mm, 25 * mm, 45 * mm, 18 * mm, 18 * mm, 29 * mm]))
    doc.build(elements)
    return chemin


def exporter_rapport(debut: str | None = None, fin: str | None = None) -> Path:
    from app.reports.rapports import rapport_anomalies, rapport_maintenance, statistiques

    maint = rapport_maintenance(debut, fin)
    ano = rapport_anomalies(debut, fin)
    stats = statistiques(debut, fin)
    p = maint["periode"]
    doc, chemin = _document(f"rapport_{p['debut']}_{p['fin']}.pdf", "Rapport de maintenance")
    elements = _entete("RAPPORT DE MAINTENANCE", f"Période du {p['debut']} au {p['fin']}")

    elements.append(Paragraph("Synthèse maintenance", S_H2))
    elements.append(_tableau([
        ["Planifiées", "Réalisées", "Non réalisées", "En retard", "Reportées", "Taux de réalisation"],
        [maint["total_planifiees"], maint["realisees"], maint["non_realisees"],
         maint["en_retard"], maint["reportees"], f"{maint['taux_realisation']} %"]]))
    elements.append(Spacer(1, 4 * mm))

    elements.append(Paragraph("Anomalies", S_H2))
    elements.append(_tableau([
        ["Total", "Critiques", "Hautes", "Moyennes", "Faibles", "Ouvertes", "En cours",
         "Résolues"],
        [ano["total"], ano["critiques"], ano["hautes"], ano["moyennes"], ano["faibles"],
         ano["ouvertes"], ano["en_cours"], ano["resolues"]]]))
    elements.append(Spacer(1, 4 * mm))

    elements.append(Paragraph("Indicateurs", S_H2))
    elements.append(_tableau([
        ["Interventions", "Temps total", "Temps moyen", "Taux de retard"],
        [stats["nb_interventions"], f"{stats['temps_total_minutes']} min",
         f"{stats['temps_moyen_minutes']} min", f"{stats['taux_retard']} %"]]))
    elements.append(Spacer(1, 4 * mm))

    elements.append(Paragraph("Interventions par machine", S_H2))
    data = [["Machine", "Interventions", "Temps (min)"]]
    for m in stats["par_machine"]:
        data.append([_p(m["nom"]), m["n"], m["minutes"]])
    elements.append(_tableau(data, [90 * mm, 45 * mm, 45 * mm]))
    elements.append(Spacer(1, 4 * mm))

    elements.append(Paragraph("Interventions par intervenant", S_H2))
    data = [["Intervenant", "Interventions", "Temps total (min)", "Temps moyen (min)"]]
    for u in stats["par_intervenant"]:
        data.append([_p(u["nom"]), u["nb_interventions"], int(u["temps_total"]),
                     round(u["temps_moyen"], 1)])
    elements.append(_tableau(data, [70 * mm, 35 * mm, 40 * mm, 35 * mm]))
    doc.build(elements)
    return chemin


def exporter_fiche_machine(machine_id: int) -> Path:
    from app.reports.rapports import rapport_machine

    r = rapport_machine(machine_id)
    m = r["machine"]
    doc, chemin = _document(f"machine_{machine_id}_{date.today():%Y%m%d}.pdf", "Fiche machine")
    elements = _entete("FICHE MACHINE", m["nom"])
    infos = [["Référence", m["reference"] or "", "Marque", m["marque"] or ""],
             ["Modèle", m["modele"] or "", "N° de série", m["numero_serie"] or ""],
             ["N° interne", m["numero_interne"] or "", "État", m["etat"]],
             ["Site", m["site"] or "", "Atelier", m["atelier"] or ""],
             ["Ligne", m["ligne_production"] or "", "Mise en service",
              m["date_mise_en_service"] or ""]]
    elements.append(_tableau([[_p(c) for c in l] for l in infos],
                             [30 * mm, 60 * mm, 30 * mm, 60 * mm]))
    elements.append(Spacer(1, 4 * mm))

    if r["compteurs"]:
        elements.append(Paragraph("Compteurs", S_H2))
        data = [["Compteur", "Unité", "Valeur actuelle", "Mise à jour"]]
        for c in r["compteurs"]:
            data.append([_p(c["nom"]), c["unite"], f"{c['valeur_actuelle']:g}", c["date_maj"][:16]])
        elements.append(_tableau(data, [70 * mm, 25 * mm, 40 * mm, 45 * mm]))
        elements.append(Spacer(1, 4 * mm))

    elements.append(Paragraph(f"Historique des interventions ({r['nb_interventions']})", S_H2))
    data = [["Date", "N°", "Tâche", "Intervenant", "Résultat", "Observations"]]
    for i in r["interventions"][:200]:
        data.append([i["date_intervention"], i["numero_fiche"] or "", _p(i["tache_nom"] or ""),
                     _p(i["intervenant_nom"] or ""), i["resultat"] or "—",
                     _p((i["observations"] or "")[:100])])
    elements.append(_tableau(data, [20 * mm, 10 * mm, 50 * mm, 28 * mm, 28 * mm, 44 * mm]))
    doc.build(elements)
    return chemin


def exporter_intervention(intervention_id: int) -> Path:
    from app.checklists.interventions import get_intervention

    i = get_intervention(intervention_id)
    if not i:
        raise ValueError("Intervention introuvable")
    doc, chemin = _document(f"intervention_{intervention_id}.pdf", "Rapport d'intervention")
    elements = _entete("RAPPORT D'INTERVENTION",
                       f"{i['machine_nom']} — {i['tache_nom'] or ''}")
    elements.append(_tableau([[_p(x) for x in ligne] for ligne in [
        ["Date", i["date_intervention"], "Intervenant", i["intervenant_nom"] or ""],
        ["Heure début", i["heure_debut"] or "", "Heure fin", i["heure_fin"] or ""],
        ["Durée réelle", f"{i['duree_reelle'] or 0} min", "Compteur",
         f"{i['valeur_compteur']:g}" if i["valeur_compteur"] else "—"],
        ["Résultat", i["resultat"] or "", "Validée responsable",
         "Oui" if i["valide_responsable"] else "Non"]]], [30 * mm, 60 * mm, 30 * mm, 60 * mm]))
    elements.append(Spacer(1, 4 * mm))
    elements.append(Paragraph("Checklist", S_H2))
    etats = {"realisee": "Réalisée", "non_realisee": "Non réalisée", "anomalie": "Anomalie"}
    data = [["N°", "Opération", "État", "Mesure", "Commentaire"]]
    for c in i["checklist"]:
        mesure = (f"{c['valeur_mesuree']:g} {c.get('mesure_unite') or ''}"
                  f" ({c['resultat_mesure']})" if c["valeur_mesuree"] is not None else "")
        data.append([c["ordre"], _p(c["description"]), etats.get(c["etat"], c["etat"]),
                     _p(mesure), _p(c["commentaire"] or "")])
    elements.append(_tableau(data, [10 * mm, 80 * mm, 25 * mm, 30 * mm, 35 * mm]))
    if i["observations"]:
        elements.append(Paragraph("Observations", S_H2))
        elements.append(_p(i["observations"]))
    if i["anomalies"]:
        elements.append(Paragraph("Anomalies déclarées", S_H2))
        data = [["Composant", "Description", "Gravité", "État"]]
        for a in i["anomalies"]:
            data.append([_p(a["composant"] or ""), _p(a["description"]), a["gravite"], a["etat"]])
        elements.append(_tableau(data, [35 * mm, 90 * mm, 25 * mm, 30 * mm]))
    elements.append(Spacer(1, 8 * mm))
    elements.append(KeepTogether(_p("Signature intervenant : ______________________ &nbsp;&nbsp;"
                                    " Signature responsable : ______________________")))
    doc.build(elements)
    return chemin


# --------------------------------------------------------------------------- #
# Ordre de travail (§24)
# --------------------------------------------------------------------------- #


def ordre_travail_pdf(ot: dict) -> Path:
    """Ordre de travail imprimable : en-tête, travaux regroupés, checklists jointes."""
    from app.maintenance.taches import get_tache

    doc, chemin = _document(f"ordre_travail_{ot['numero']}.pdf", ot["numero"])
    elements = _entete(f"ORDRE DE TRAVAIL {ot['numero']}",
                       f"{ot.get('machine_code') or ''} {ot['machine_nom']}".strip())

    criticites = {"critique": "CRITIQUE", "haute": "Haute",
                  "moyenne": "Moyenne", "faible": "Faible"}
    entete = [
        ["Machine", f"{ot.get('machine_code') or ''} {ot['machine_nom']}".strip(),
         "Date", _fr(ot["date_prevue"])],
        ["Criticité machine", criticites.get(ot.get("criticite"), ot.get("criticite") or ""),
         "Horaire", f"{ot.get('heure_debut') or ''} – {ot.get('heure_fin') or ''}"],
        ["Responsable", ot.get("responsable_nom") or "à désigner",
         "Priorité", (ot.get("priorite") or "normale").capitalize()],
        ["Arrêt machine", ot.get("arret_libelle") or "—",
         "Durée estimée", ot.get("duree_totale_texte") or ""],
    ]
    elements.append(_tableau([[_p(f"<b>{c}</b>") if i % 2 == 0 else _p(c)
                               for i, c in enumerate(ligne)] for ligne in entete],
                             [32 * mm, 58 * mm, 30 * mm, 60 * mm]))
    elements.append(Spacer(1, 5 * mm))

    if ot.get("types_travaux"):
        elements.append(Paragraph("Nature des travaux : " + ", ".join(ot["types_travaux"]),
                                  S_TXT))
        elements.append(Spacer(1, 3 * mm))

    elements.append(Paragraph("Travaux à réaliser", S_H2))
    lignes = [[_p("<b>Gamme</b>"), _p("<b>Opération</b>"), _p("<b>Type</b>"),
               _p("<b>Durée</b>"), _p("<b>État machine requis</b>"), _p("<b>Intervenant</b>")]]
    for l in ot.get("lignes", []):
        lignes.append([_p(l.get("code_gamme") or ""), _p(l["nom"]),
                       _p(l.get("type_maintenance") or ""), _p(l.get("duree_texte") or ""),
                       _p(l.get("etat_machine_requis") or ""), _p(l.get("intervenant_nom") or "")])
    lignes.append([_p(""), _p("<b>TOTAL</b>"), _p(""), _p(f"<b>{ot['duree_totale_texte']}</b>"),
                   _p(""), _p("")])
    elements.append(_tableau(lignes, [20 * mm, 58 * mm, 22 * mm, 18 * mm, 32 * mm, 30 * mm]))
    elements.append(Spacer(1, 5 * mm))

    securites = [l for l in ot.get("lignes", []) if l.get("consigne_securite") or l.get("epi")]
    if securites:
        elements.append(Paragraph("Consignes de sécurité et EPI", S_H2))
        for l in securites:
            texte = f"<b>{l.get('code_gamme') or ''}</b> — "
            if l.get("epi"):
                texte += f"EPI : {l['epi']}. "
            if l.get("consigne_securite"):
                texte += l["consigne_securite"]
            elements.append(_p(texte))
        elements.append(Spacer(1, 4 * mm))

    elements.append(_tableau(
        [[_p("<b>Visa préparateur</b>"), _p("<b>Visa intervenant</b>"),
          _p("<b>Visa responsable</b>")], [_p("<br/><br/>"), _p("<br/><br/>"), _p("<br/><br/>")]],
        [60 * mm, 60 * mm, 60 * mm]))

    # Checklists détaillées de chaque gamme
    for l in ot.get("lignes", []):
        tache = get_tache(l["tache_id"])
        if not tache:
            continue
        elements.append(PageBreak())
        elements.extend(elements_checklist(tache, {
            "date_prevue": ot["date_prevue"], "heure_prevue": ot.get("heure_debut"),
            "intervenant_nom": l.get("intervenant_nom") or ot.get("responsable_nom"),
            "numero_ot": ot["numero"]}))

    doc.build(elements)
    return chemin
