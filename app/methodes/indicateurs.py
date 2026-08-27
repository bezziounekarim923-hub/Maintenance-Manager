"""Indicateurs du bureau des méthodes : KPI, écarts de temps, plan annuel (§23, §31, §35).

Ces indicateurs alimentent le pilotage et l'amélioration du plan de maintenance :
on compare systématiquement ce qui était **prévu** et ce qui a été **réalisé**.
"""
from __future__ import annotations

from datetime import date, timedelta

from app.database import db
from app.methodes.bureau import duree_retenue, duree_texte

MOIS_COURTS = ["Jan", "Fév", "Mar", "Avr", "Mai", "Juin",
               "Juil", "Aoû", "Sep", "Oct", "Nov", "Déc"]


def _periode(debut: str | None, fin: str | None) -> tuple[str, str]:
    fin = fin or date.today().isoformat()
    debut = debut or (date.fromisoformat(fin) - timedelta(days=90)).isoformat()
    return debut, fin


# --------------------------------------------------------------------------- #
# §31 Écart temps prévu / temps réel
# --------------------------------------------------------------------------- #

def ecarts_temps(debut: str | None = None, fin: str | None = None,
                 machine_id: int | None = None) -> dict:
    """Compare le temps prévu (gamme) et le temps réel (intervention)."""
    debut, fin = _periode(debut, fin)
    sql = ("SELECT i.id, i.date_intervention, i.duree_reelle, t.id AS tache_id, t.code_gamme,"
           " t.nom AS tache_nom, t.duree_prevue, t.duree_interne, m.nom AS machine_nom,"
           " u.nom AS intervenant_nom"
           " FROM interventions i JOIN taches t ON t.id = i.tache_id"
           " JOIN machines m ON m.id = i.machine_id"
           " LEFT JOIN utilisateurs u ON u.id = i.intervenant_id"
           " WHERE i.date_intervention BETWEEN ? AND ? AND i.duree_reelle IS NOT NULL")
    params: list = [debut, fin]
    if machine_id:
        sql += " AND i.machine_id = ?"
        params.append(machine_id)
    lignes = db.query(sql + " ORDER BY i.date_intervention DESC", params)

    for l in lignes:
        prevu = duree_retenue(l)
        reel = int(l["duree_reelle"] or 0)
        l["duree_prevue_retenue"] = prevu
        l["ecart"] = reel - prevu
        l["ecart_texte"] = ("—" if not prevu else
                            f"{'+' if l['ecart'] >= 0 else '−'}{abs(l['ecart'])} min")
        l["ecart_pourcent"] = round((reel - prevu) / prevu * 100) if prevu else None
        l["duree_prevue_texte"] = duree_texte(prevu)
        l["duree_reelle_texte"] = duree_texte(reel)

    # Synthèse par gamme : permet de décider d'ajuster le temps standard
    par_gamme: dict[int, dict] = {}
    for l in lignes:
        if not l["duree_prevue_retenue"]:
            continue
        g = par_gamme.setdefault(l["tache_id"], {
            "tache_id": l["tache_id"], "code_gamme": l["code_gamme"], "nom": l["tache_nom"],
            "machine_nom": l["machine_nom"], "duree_prevue": l["duree_prevue_retenue"],
            "nb": 0, "total_reel": 0})
        g["nb"] += 1
        g["total_reel"] += int(l["duree_reelle"] or 0)
    synthese = []
    for g in par_gamme.values():
        moyenne = round(g["total_reel"] / g["nb"])
        ecart = moyenne - g["duree_prevue"]
        synthese.append({**g, "moyenne_reelle": moyenne, "ecart_moyen": ecart,
                         "ecart_pourcent": round(ecart / g["duree_prevue"] * 100),
                         "duree_prevue_texte": duree_texte(g["duree_prevue"]),
                         "moyenne_reelle_texte": duree_texte(moyenne),
                         "recommandation": (
                             f"Ajuster le temps standard à {moyenne} min"
                             if abs(ecart) >= max(5, g["duree_prevue"] * 0.25) else "")})
    synthese.sort(key=lambda g: -abs(g["ecart_moyen"]))

    total_prevu = sum(l["duree_prevue_retenue"] for l in lignes)
    total_reel = sum(int(l["duree_reelle"] or 0) for l in lignes)
    return {
        "debut": debut, "fin": fin, "interventions": lignes, "par_gamme": synthese,
        "total_prevu": total_prevu, "total_reel": total_reel,
        "total_prevu_texte": duree_texte(total_prevu),
        "total_reel_texte": duree_texte(total_reel),
        "ecart_total": total_reel - total_prevu,
        "ecart_pourcent": round((total_reel - total_prevu) / total_prevu * 100)
        if total_prevu else 0,
    }


# --------------------------------------------------------------------------- #
# §35 KPI
# --------------------------------------------------------------------------- #

def kpi(debut: str | None = None, fin: str | None = None) -> dict:
    # Par défaut : 90 jours écoulés + 30 jours à venir, pour voir à la fois
    # ce qui a été réalisé et ce qui est déjà prévu.
    fin = fin or (date.today() + timedelta(days=30)).isoformat()
    debut = debut or (date.today() - timedelta(days=90)).isoformat()
    aujourdhui = date.today().isoformat()

    def n(sql: str, params: tuple = ()) -> int:
        r = db.query_one(sql, params)
        return int(r["n"]) if r and r["n"] is not None else 0

    prevues = n("SELECT COUNT(*) AS n FROM planning WHERE date_prevue BETWEEN ? AND ?",
                (debut, fin))
    realisees = n("SELECT COUNT(*) AS n FROM planning WHERE date_prevue BETWEEN ? AND ?"
                  " AND statut = 'realisee'", (debut, fin))
    non_realisees = n("SELECT COUNT(*) AS n FROM planning WHERE date_prevue BETWEEN ? AND ?"
                      " AND statut = 'non_realisee'", (debut, fin))
    reportees = n("SELECT COUNT(*) AS n FROM planning WHERE motif_report IS NOT NULL"
                  " AND date_report IS NOT NULL AND date(date_report) BETWEEN ? AND ?",
                  (debut, fin))
    en_retard = n("SELECT COUNT(*) AS n FROM planning WHERE statut = 'planifiee'"
                  " AND date_prevue < ?", (aujourdhui,))
    a_planifier = n("SELECT COUNT(*) AS n FROM taches t WHERE t.statut = 'validee' AND NOT EXISTS"
                    " (SELECT 1 FROM planning p WHERE p.tache_id = t.id"
                    "  AND p.statut IN ('planifiee','en_cours'))")

    temps = ecarts_temps(debut, fin)
    anomalies = {
        "total": n("SELECT COUNT(*) AS n FROM anomalies WHERE date(date_detection)"
                   " BETWEEN ? AND ?", (debut, fin)),
        "critiques": n("SELECT COUNT(*) AS n FROM anomalies WHERE gravite = 'critique'"
                       " AND etat NOT IN ('resolue','cloturee')"),
        "ouvertes": n("SELECT COUNT(*) AS n FROM anomalies WHERE etat = 'ouverte'"),
        "en_cours": n("SELECT COUNT(*) AS n FROM anomalies WHERE etat IN ('en_cours','en_attente')"),
        "resolues": n("SELECT COUNT(*) AS n FROM anomalies WHERE etat IN ('resolue','cloturee')"
                      " AND date(date_resolution) BETWEEN ? AND ?", (debut, fin)),
    }
    machines = db.query(
        "SELECT m.id, m.code, m.nom, m.criticite,"
        " (SELECT COUNT(*) FROM interventions i WHERE i.machine_id = m.id"
        "   AND i.date_intervention BETWEEN ? AND ?) AS nb_interventions,"
        " (SELECT COUNT(*) FROM pannes p WHERE p.machine_id = m.id"
        "   AND date(p.date_declaration) BETWEEN ? AND ?) AS nb_pannes,"
        " (SELECT COALESCE(SUM(p.arret_production),0) FROM pannes p WHERE p.machine_id = m.id"
        "   AND date(p.date_declaration) BETWEEN ? AND ?) AS temps_arret"
        " FROM machines m ORDER BY m.nom", (debut, fin, debut, fin, debut, fin))
    for m in machines:
        m["temps_arret_texte"] = duree_texte(m["temps_arret"])

    preventif = n("SELECT COUNT(*) AS n FROM interventions i JOIN taches t ON t.id = i.tache_id"
                  " WHERE t.categorie = 'preventive' AND i.date_intervention BETWEEN ? AND ?",
                  (debut, fin))
    correctif = n("SELECT COUNT(*) AS n FROM pannes WHERE date(date_declaration)"
                  " BETWEEN ? AND ?", (debut, fin))

    return {
        "debut": debut, "fin": fin,
        "preventif": {
            "prevues": prevues, "realisees": realisees, "non_realisees": non_realisees,
            "reportees": reportees, "en_retard": en_retard, "a_planifier": a_planifier,
            "taux_realisation": round(realisees / prevues * 100) if prevues else 0,
            "taux_retard": round(en_retard / prevues * 100) if prevues else 0,
        },
        "temps": {
            "prevu": temps["total_prevu"], "reel": temps["total_reel"],
            "prevu_texte": temps["total_prevu_texte"], "reel_texte": temps["total_reel_texte"],
            "ecart": temps["ecart_total"], "ecart_pourcent": temps["ecart_pourcent"],
            "gammes_a_revoir": [g for g in temps["par_gamme"] if g["recommandation"]][:10],
        },
        "anomalies": anomalies,
        "machines": machines,
        "preventif_vs_correctif": {
            "preventif": preventif, "correctif": correctif,
            "part_preventif": round(preventif / (preventif + correctif) * 100)
            if (preventif + correctif) else 0,
        },
    }


# --------------------------------------------------------------------------- #
# §23 Plan annuel
# --------------------------------------------------------------------------- #

def plan_annuel(annee: int | None = None, machine_id: int | None = None) -> dict:
    """Répartition mensuelle des interventions planifiées et réalisées."""
    annee = annee or date.today().year
    debut, fin = f"{annee}-01-01", f"{annee}-12-31"

    sql = ("SELECT p.machine_id, p.date_prevue, p.statut, t.duree_prevue, t.duree_interne,"
           " m.nom AS machine_nom, m.code AS machine_code, m.criticite"
           " FROM planning p JOIN taches t ON t.id = p.tache_id"
           " JOIN machines m ON m.id = p.machine_id"
           " WHERE p.date_prevue BETWEEN ? AND ?")
    params: list = [debut, fin]
    if machine_id:
        sql += " AND p.machine_id = ?"
        params.append(machine_id)
    lignes = db.query(sql, params)

    machines: dict[int, dict] = {}
    for l in lignes:
        m = machines.setdefault(l["machine_id"], {
            "machine_id": l["machine_id"], "machine_nom": l["machine_nom"],
            "machine_code": l["machine_code"], "criticite": l["criticite"],
            "mois": [{"mois": i + 1, "libelle": MOIS_COURTS[i], "nb": 0, "minutes": 0,
                      "realisees": 0} for i in range(12)]})
        index = int(l["date_prevue"][5:7]) - 1
        case = m["mois"][index]
        case["nb"] += 1
        case["minutes"] += duree_retenue(l)
        if l["statut"] == "realisee":
            case["realisees"] += 1

    resultat = sorted(machines.values(), key=lambda m: m["machine_nom"])
    for m in resultat:
        m["total"] = sum(c["nb"] for c in m["mois"])
        m["total_minutes"] = sum(c["minutes"] for c in m["mois"])
        m["total_texte"] = duree_texte(m["total_minutes"])
        for c in m["mois"]:
            c["texte"] = duree_texte(c["minutes"])
            c["intensite"] = (0 if c["nb"] == 0 else 1 if c["nb"] <= 2
                              else 2 if c["nb"] <= 5 else 3)

    charge_mensuelle = [{"mois": i + 1, "libelle": MOIS_COURTS[i],
                         "nb": sum(m["mois"][i]["nb"] for m in resultat),
                         "minutes": sum(m["mois"][i]["minutes"] for m in resultat)}
                        for i in range(12)]
    for c in charge_mensuelle:
        c["texte"] = duree_texte(c["minutes"])
    moyenne = (sum(c["minutes"] for c in charge_mensuelle) / 12) if resultat else 0
    for c in charge_mensuelle:
        c["surcharge"] = bool(moyenne and c["minutes"] > moyenne * 1.5)

    return {"annee": annee, "machines": resultat, "charge_mensuelle": charge_mensuelle,
            "mois": MOIS_COURTS}
