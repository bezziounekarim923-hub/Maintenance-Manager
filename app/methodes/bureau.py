"""Bureau des méthodes : arrêts machine, ordres de travail, charge, compétences.

Ce module porte les fonctions de *préparation* de la maintenance, distinctes de
l'exécution terrain :

  * §18 planification par arrêt machine (quelles gammes tiennent dans la fenêtre) ;
  * §19/§24 regroupement des gammes en ordres de travail ;
  * §20 charge de travail des intervenants ;
  * §21 compétences et proposition d'intervenants compatibles ;
  * §27 report d'une intervention en conservant la date initiale.
"""
from __future__ import annotations

from datetime import date, datetime, timedelta

from app.database import db

COMPETENCES = ("mecanique", "electrique", "hydraulique", "pneumatique",
               "automatisme", "instrumentation", "autre")

CRITICITES = {"critique": 4, "haute": 3, "moyenne": 2, "faible": 1}
PRIORITES = {"critique": 4, "haute": 3, "normale": 2, "basse": 1}

# Charge journalière de référence d'un intervenant (minutes)
CAPACITE_JOUR = 8 * 60


# --------------------------------------------------------------------------- #
# Utilitaires
# --------------------------------------------------------------------------- #

def _minutes(heure: str | None) -> int:
    if not heure:
        return 0
    try:
        h, m = heure.split(":")[:2]
        return int(h) * 60 + int(m)
    except (ValueError, AttributeError):
        return 0


def _hhmm(minutes: int) -> str:
    return f"{minutes // 60:02d}:{minutes % 60:02d}"


def duree_texte(minutes: int | None) -> str:
    minutes = int(minutes or 0)
    if minutes < 60:
        return f"{minutes} min"
    heures, reste = divmod(minutes, 60)
    return f"{heures} h" if reste == 0 else f"{heures} h {reste:02d}"


def duree_retenue(tache: dict) -> int:
    """Durée retenue par le bureau des méthodes, sinon durée constructeur."""
    return int(tache.get("duree_interne") or tache.get("duree_prevue") or 0)


# --------------------------------------------------------------------------- #
# §18 Arrêts machine
# --------------------------------------------------------------------------- #

def creer_arret(donnees: dict, utilisateur_id: int | None = None) -> int:
    arret_id = db.execute(
        "INSERT INTO arrets (machine_id, libelle, date_arret, heure_debut, heure_fin,"
        " type_arret, commentaire, cree_par) VALUES (?,?,?,?,?,?,?,?)",
        (donnees["machine_id"], donnees.get("libelle"), donnees["date_arret"],
         donnees.get("heure_debut", "08:00"), donnees.get("heure_fin", "16:00"),
         donnees.get("type_arret", "planifie"), donnees.get("commentaire"), utilisateur_id))
    db.journaliser("arret", arret_id, "creation",
                   f"{donnees.get('libelle') or 'Arrêt'} du {donnees['date_arret']}",
                   utilisateur_id)
    return arret_id


def modifier_arret(arret_id: int, donnees: dict, utilisateur_id: int | None = None) -> None:
    champs = [c for c in ("libelle", "date_arret", "heure_debut", "heure_fin",
                          "type_arret", "commentaire") if c in donnees]
    if not champs:
        return
    db.execute(f"UPDATE arrets SET {', '.join(f'{c}=?' for c in champs)} WHERE id = ?",
               [donnees[c] for c in champs] + [arret_id])
    db.journaliser("arret", arret_id, "modification", ", ".join(champs), utilisateur_id)


def supprimer_arret(arret_id: int, utilisateur_id: int | None = None) -> None:
    db.execute("UPDATE planning SET arret_id = NULL WHERE arret_id = ?", (arret_id,))
    db.execute("DELETE FROM arrets WHERE id = ?", (arret_id,))
    db.journaliser("arret", arret_id, "suppression", "", utilisateur_id)


def lister_arrets(machine_id: int | None = None, depuis: str | None = None) -> list[dict]:
    sql = ("SELECT a.*, m.nom AS machine_nom, m.code AS machine_code,"
           " (SELECT COUNT(*) FROM planning p WHERE p.arret_id = a.id) AS nb_taches"
           " FROM arrets a JOIN machines m ON m.id = a.machine_id WHERE 1=1")
    params: list = []
    if machine_id:
        sql += " AND a.machine_id = ?"
        params.append(machine_id)
    if depuis:
        sql += " AND a.date_arret >= ?"
        params.append(depuis)
    sql += " ORDER BY a.date_arret, a.heure_debut"
    arrets = db.query(sql, params)
    for a in arrets:
        a["duree_disponible"] = max(0, _minutes(a["heure_fin"]) - _minutes(a["heure_debut"]))
        a["duree_disponible_texte"] = duree_texte(a["duree_disponible"])
    return arrets


def get_arret(arret_id: int) -> dict | None:
    arrets = [a for a in lister_arrets() if a["id"] == arret_id]
    return arrets[0] if arrets else None


def taches_realisables(arret_id: int, marge_jours: int = 30) -> dict:
    """Cherche les gammes réalisables pendant un arrêt (§18).

    Retenues : les occurrences planifiées de la machine dont l'échéance tombe
    avant la fin de l'arrêt + `marge_jours` (on peut avancer un travail pour
    profiter de la fenêtre), triées par urgence puis par priorité.
    """
    arret = get_arret(arret_id)
    if not arret:
        raise ValueError("Arrêt introuvable")
    limite = (date.fromisoformat(arret["date_arret"]) + timedelta(days=marge_jours)).isoformat()

    lignes = db.query(
        "SELECT p.id AS planning_id, p.date_prevue, p.statut, p.priorite, p.seuil_compteur,"
        " p.ordre_travail_id, p.arret_id,"
        " t.id AS tache_id, t.code_gamme, t.nom, t.type_maintenance, t.duree_prevue,"
        " t.duree_interne, t.competence, t.nb_intervenants, t.frequence_texte,"
        " t.frequence_type, t.frequence_valeur, t.frequence_unite"
        " FROM planning p JOIN taches t ON t.id = p.tache_id"
        " WHERE p.machine_id = ? AND p.statut IN ('planifiee','reportee')"
        " AND p.date_prevue <= ?"
        " ORDER BY p.date_prevue", (arret["machine_id"], limite))

    aujourdhui = date.today().isoformat()
    for l in lignes:
        l["duree"] = duree_retenue(l)
        l["duree_texte"] = duree_texte(l["duree"])
        l["en_retard"] = l["date_prevue"] < aujourdhui
        l["deja_dans_arret"] = l["arret_id"] == arret_id
        l["urgence"] = (2 if l["en_retard"] else
                        1 if l["date_prevue"] <= arret["date_arret"] else 0)
    lignes.sort(key=lambda l: (-l["urgence"], -PRIORITES.get(l["priorite"], 2), l["date_prevue"]))

    # Sélection gloutonne tenant dans la fenêtre disponible
    disponible = arret["duree_disponible"]
    cumul = 0
    for l in lignes:
        l["tient_dans_arret"] = cumul + l["duree"] <= disponible
        if l["tient_dans_arret"]:
            cumul += l["duree"]

    retenues = [l for l in lignes if l["deja_dans_arret"]]
    total_retenu = sum(l["duree"] for l in retenues)
    return {
        "arret": arret,
        "duree_disponible": disponible,
        "duree_disponible_texte": duree_texte(disponible),
        "taches": lignes,
        "total_propose": cumul,
        "total_propose_texte": duree_texte(cumul),
        "total_retenu": total_retenu,
        "total_retenu_texte": duree_texte(total_retenu),
        "charge_pourcent": round(total_retenu / disponible * 100) if disponible else 0,
    }


def affecter_a_arret(arret_id: int, planning_ids: list[int],
                     utilisateur_id: int | None = None) -> dict:
    """Rattache des occurrences à un arrêt et cale leur date sur celle de l'arrêt."""
    arret = get_arret(arret_id)
    if not arret:
        raise ValueError("Arrêt introuvable")
    total = 0
    for pid in planning_ids:
        db.execute(
            "UPDATE planning SET arret_id = ?, date_prevue = ?, heure_prevue = ?,"
            " date_initiale = COALESCE(date_initiale, date_prevue) WHERE id = ?",
            (arret_id, arret["date_arret"], arret["heure_debut"], pid))
        total += 1
    db.journaliser("arret", arret_id, "affectation", f"{total} tâche(s)", utilisateur_id)
    return {"arret_id": arret_id, "nb": total}


def retirer_de_arret(planning_id: int, utilisateur_id: int | None = None) -> None:
    db.execute("UPDATE planning SET arret_id = NULL WHERE id = ?", (planning_id,))
    db.journaliser("planning", planning_id, "retrait_arret", "", utilisateur_id)


# --------------------------------------------------------------------------- #
# §19 / §24 Ordres de travail
# --------------------------------------------------------------------------- #

def _numero_ot() -> str:
    annee = date.today().year
    dernier = db.query_one(
        "SELECT numero FROM ordres_travail WHERE numero LIKE ? ORDER BY numero DESC LIMIT 1",
        (f"OT-{annee}-%",))
    suite = int(dernier["numero"].split("-")[-1]) + 1 if dernier else 1
    return f"OT-{annee}-{suite:05d}"


def creer_ordre_travail(donnees: dict, utilisateur_id: int | None = None) -> dict:
    """Regroupe des occurrences de planning dans un ordre de travail."""
    planning_ids = [int(i) for i in donnees.get("planning_ids", [])]
    if not planning_ids:
        raise ValueError("Aucune tâche sélectionnée pour l'ordre de travail")
    occurrences = db.query(
        "SELECT p.*, t.duree_prevue, t.duree_interne, t.competence FROM planning p"
        " JOIN taches t ON t.id = p.tache_id WHERE p.id IN"
        f" ({','.join('?' * len(planning_ids))})", planning_ids)
    if not occurrences:
        raise ValueError("Occurrences introuvables")
    machines = {o["machine_id"] for o in occurrences}
    if len(machines) > 1:
        raise ValueError("Un ordre de travail concerne une seule machine")

    machine_id = occurrences[0]["machine_id"]
    arret_id = donnees.get("arret_id") or occurrences[0].get("arret_id")
    arret = get_arret(arret_id) if arret_id else None
    date_prevue = (donnees.get("date_prevue") or (arret["date_arret"] if arret else
                                                  occurrences[0]["date_prevue"]))
    heure_debut = donnees.get("heure_debut") or (arret["heure_debut"] if arret else "08:00")
    duree = sum(duree_retenue(o) for o in occurrences)
    heure_fin = donnees.get("heure_fin") or _hhmm(min(_minutes(heure_debut) + duree, 23 * 60 + 59))
    priorite = donnees.get("priorite") or max(
        (o["priorite"] for o in occurrences), key=lambda p: PRIORITES.get(p, 2))

    numero = _numero_ot()
    ot_id = db.execute(
        "INSERT INTO ordres_travail (numero, machine_id, arret_id, date_prevue, heure_debut,"
        " heure_fin, responsable_id, priorite, duree_estimee, commentaire, cree_par)"
        " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (numero, machine_id, arret_id, date_prevue, heure_debut, heure_fin,
         donnees.get("responsable_id"), priorite, duree, donnees.get("commentaire"),
         utilisateur_id))

    for o in occurrences:
        db.execute(
            "UPDATE planning SET ordre_travail_id = ?, arret_id = COALESCE(?, arret_id),"
            " date_prevue = ?, heure_prevue = ?,"
            " date_initiale = COALESCE(date_initiale, date_prevue),"
            " intervenant_id = COALESCE(?, intervenant_id) WHERE id = ?",
            (ot_id, arret_id, date_prevue, heure_debut, donnees.get("responsable_id"), o["id"]))
    db.journaliser("ordre_travail", ot_id, "creation",
                   f"{numero} — {len(occurrences)} gamme(s)", utilisateur_id)

    ot = get_ordre_travail(ot_id)
    _notifier_techniciens(ot, "ot_attribue", "Nouvel ordre de travail", utilisateur_id)
    return ot


def _notifier_techniciens(ot: dict, type_: str, titre: str,
                          utilisateur_id: int | None = None) -> None:
    """Prévient les techniciens concernés : l'OT apparaît dans leur espace (§22, §34)."""
    from app.notifications import service as notifications

    destinataires = {l["intervenant_id"] for l in db.query(
        "SELECT DISTINCT intervenant_id FROM planning WHERE ordre_travail_id = ?"
        " AND intervenant_id IS NOT NULL", (ot["id"],))}
    if ot.get("responsable_id"):
        destinataires.add(ot["responsable_id"])
    for destinataire in destinataires:
        notifications.notifier(
            type_, f"{titre} {ot['numero']}",
            f"{ot['machine_nom']} — {ot['date_prevue']} {ot.get('heure_debut') or ''}"
            f" ({ot.get('duree_totale_texte') or ''}, {len(ot.get('lignes', []))} gamme(s))",
            destinataire_id=destinataire, lien="/mes-interventions",
            objet_type="ordre_travail", objet_id=ot["id"], emetteur_id=utilisateur_id)


def get_ordre_travail(ot_id: int) -> dict | None:
    ot = db.query_one(
        "SELECT o.*, m.nom AS machine_nom, m.code AS machine_code, m.criticite,"
        " u.nom AS responsable_nom, a.libelle AS arret_libelle"
        " FROM ordres_travail o JOIN machines m ON m.id = o.machine_id"
        " LEFT JOIN utilisateurs u ON u.id = o.responsable_id"
        " LEFT JOIN arrets a ON a.id = o.arret_id WHERE o.id = ?", (ot_id,))
    if not ot:
        return None
    ot["lignes"] = db.query(
        "SELECT p.id AS planning_id, p.date_prevue, p.heure_prevue, p.statut, p.priorite,"
        " t.id AS tache_id, t.code_gamme, t.nom, t.type_maintenance, t.duree_prevue,"
        " t.duree_interne, t.competence, t.etat_machine_requis, t.epi, t.materiel,"
        " t.consigne_securite, u.nom AS intervenant_nom"
        " FROM planning p JOIN taches t ON t.id = p.tache_id"
        " LEFT JOIN utilisateurs u ON u.id = p.intervenant_id"
        " WHERE p.ordre_travail_id = ? ORDER BY p.heure_prevue, t.code_gamme", (ot_id,))
    for l in ot["lignes"]:
        l["duree"] = duree_retenue(l)
        l["duree_texte"] = duree_texte(l["duree"])
    ot["duree_totale"] = sum(l["duree"] for l in ot["lignes"])
    ot["duree_totale_texte"] = duree_texte(ot["duree_totale"])
    ot["types_travaux"] = sorted({l["type_maintenance"] for l in ot["lignes"]
                                  if l["type_maintenance"]})
    return ot


def lister_ordres_travail(statut: str | None = None, machine_id: int | None = None,
                          debut: str | None = None, fin: str | None = None) -> list[dict]:
    sql = ("SELECT o.*, m.nom AS machine_nom, m.code AS machine_code,"
           " u.nom AS responsable_nom,"
           " (SELECT COUNT(*) FROM planning p WHERE p.ordre_travail_id = o.id) AS nb_taches"
           " FROM ordres_travail o JOIN machines m ON m.id = o.machine_id"
           " LEFT JOIN utilisateurs u ON u.id = o.responsable_id WHERE 1=1")
    params: list = []
    for champ, valeur, operateur in (("o.statut", statut, "="), ("o.machine_id", machine_id, "="),
                                     ("o.date_prevue", debut, ">="), ("o.date_prevue", fin, "<=")):
        if valeur:
            sql += f" AND {champ} {operateur} ?"
            params.append(valeur)
    sql += " ORDER BY o.date_prevue DESC, o.numero DESC"
    lignes = db.query(sql, params)
    for l in lignes:
        l["duree_estimee_texte"] = duree_texte(l["duree_estimee"])
    return lignes


def modifier_ordre_travail(ot_id: int, donnees: dict, utilisateur_id: int | None = None) -> None:
    champs = [c for c in ("date_prevue", "heure_debut", "heure_fin", "responsable_id",
                          "priorite", "statut", "commentaire") if c in donnees]
    if champs:
        db.execute(f"UPDATE ordres_travail SET {', '.join(f'{c}=?' for c in champs)}"
                   " WHERE id = ?", [donnees[c] for c in champs] + [ot_id])
        db.journaliser("ordre_travail", ot_id, "modification", ", ".join(champs), utilisateur_id)
    if donnees.get("responsable_id"):
        db.execute("UPDATE planning SET intervenant_id = ? WHERE ordre_travail_id = ?",
                   (donnees["responsable_id"], ot_id))
    if donnees.get("date_prevue"):
        db.execute("UPDATE planning SET date_prevue = ? WHERE ordre_travail_id = ?",
                   (donnees["date_prevue"], ot_id))
    if champs:
        ot = get_ordre_travail(ot_id)
        if ot:
            _notifier_techniciens(ot, "ot_modifie", "Ordre de travail modifié", utilisateur_id)


def supprimer_ordre_travail(ot_id: int, utilisateur_id: int | None = None) -> None:
    db.execute("UPDATE planning SET ordre_travail_id = NULL WHERE ordre_travail_id = ?", (ot_id,))
    db.execute("DELETE FROM ordres_travail WHERE id = ?", (ot_id,))
    db.journaliser("ordre_travail", ot_id, "suppression", "", utilisateur_id)


def rafraichir_statut_ot(ot_id: int) -> None:
    """Met l'OT à jour selon l'avancement de ses lignes."""
    lignes = db.query("SELECT statut FROM planning WHERE ordre_travail_id = ?", (ot_id,))
    if not lignes:
        return
    statuts = {l["statut"] for l in lignes}
    if statuts <= {"realisee", "non_realisee", "annulee"}:
        statut = "termine"
    elif statuts & {"en_cours", "realisee"}:
        statut = "en_cours"
    else:
        statut = "ouvert"
    db.execute("UPDATE ordres_travail SET statut = ? WHERE id = ?", (statut, ot_id))


# --------------------------------------------------------------------------- #
# §20 Charge de travail
# --------------------------------------------------------------------------- #

def charge_intervenants(debut: str | None = None, jours: int = 7) -> dict:
    """Charge planifiée par intervenant et par jour, sur `jours` jours."""
    depart = date.fromisoformat(debut) if debut else date.today()
    dates = [(depart + timedelta(days=i)).isoformat() for i in range(jours)]

    intervenants = db.query(
        "SELECT id, nom, role FROM utilisateurs WHERE actif = 1"
        " AND role IN ('intervenant','responsable') ORDER BY nom")
    lignes = db.query(
        "SELECT p.intervenant_id, p.date_prevue, t.duree_prevue, t.duree_interne,"
        " t.nb_intervenants FROM planning p JOIN taches t ON t.id = p.tache_id"
        " WHERE p.statut IN ('planifiee','en_cours') AND p.date_prevue BETWEEN ? AND ?",
        (dates[0], dates[-1]))

    charges: dict[int, dict[str, int]] = {}
    non_affecte: dict[str, int] = {j: 0 for j in dates}
    for l in lignes:
        minutes = duree_retenue(l)
        if l["intervenant_id"]:
            charges.setdefault(l["intervenant_id"], {j: 0 for j in dates})
            if l["date_prevue"] in charges[l["intervenant_id"]]:
                charges[l["intervenant_id"]][l["date_prevue"]] += minutes
        elif l["date_prevue"] in non_affecte:
            non_affecte[l["date_prevue"]] += minutes

    def niveau(minutes: int) -> str:
        if minutes > CAPACITE_JOUR:
            return "surcharge"          # 🔴
        if minutes >= CAPACITE_JOUR * 0.8:
            return "elevee"             # 🟠
        return "normale"                # 🟢

    resultat = []
    for u in intervenants:
        par_jour = charges.get(u["id"], {j: 0 for j in dates})
        total = sum(par_jour.values())
        resultat.append({
            "intervenant_id": u["id"], "nom": u["nom"], "role": u["role"],
            "jours": [{"date": j, "minutes": par_jour[j],
                       "texte": duree_texte(par_jour[j]), "niveau": niveau(par_jour[j])}
                      for j in dates],
            "total": total, "total_texte": duree_texte(total),
            "capacite": CAPACITE_JOUR * jours,
            "taux": round(total / (CAPACITE_JOUR * jours) * 100) if jours else 0,
        })
    return {
        "dates": dates, "capacite_jour": CAPACITE_JOUR, "intervenants": resultat,
        "non_affecte": [{"date": j, "minutes": non_affecte[j],
                         "texte": duree_texte(non_affecte[j])} for j in dates],
        "total_non_affecte": sum(non_affecte.values()),
    }


def alertes_charge(debut: str | None = None, jours: int = 7) -> list[dict]:
    alertes = []
    for u in charge_intervenants(debut, jours)["intervenants"]:
        for j in u["jours"]:
            if j["niveau"] == "surcharge":
                alertes.append({
                    "type": "charge", "icone": "👷", "gravite": "orange",
                    "message": f"{u['nom']} est surchargé le {j['date']} "
                               f"({j['texte']} planifiées pour {duree_texte(CAPACITE_JOUR)})",
                    "lien": "/charge",
                })
    return alertes


# --------------------------------------------------------------------------- #
# §21 Compétences
# --------------------------------------------------------------------------- #

def definir_competences(utilisateur_id: int, competences: list[dict | str]) -> None:
    db.execute("DELETE FROM competences WHERE utilisateur_id = ?", (utilisateur_id,))
    for c in competences:
        nom = c if isinstance(c, str) else c.get("competence")
        niveau = "confirme" if isinstance(c, str) else c.get("niveau", "confirme")
        if nom:
            db.execute("INSERT OR IGNORE INTO competences (utilisateur_id, competence, niveau)"
                       " VALUES (?,?,?)", (utilisateur_id, nom, niveau))


def competences_de(utilisateur_id: int) -> list[dict]:
    return db.query("SELECT competence, niveau FROM competences WHERE utilisateur_id = ?"
                    " ORDER BY competence", (utilisateur_id,))


def intervenants_compatibles(tache_id: int, jour: str | None = None) -> list[dict]:
    """Propose les intervenants disposant de la compétence requise, les moins chargés d'abord."""
    tache = db.query_one("SELECT competence FROM taches WHERE id = ?", (tache_id,))
    requise = (tache or {}).get("competence")
    jour = jour or date.today().isoformat()

    utilisateurs = db.query(
        "SELECT id, nom, role FROM utilisateurs WHERE actif = 1"
        " AND role IN ('intervenant','responsable') ORDER BY nom")
    charge = {u["intervenant_id"]: u for u in charge_intervenants(jour, 1)["intervenants"]}

    resultat = []
    for u in utilisateurs:
        comps = [c["competence"] for c in competences_de(u["id"])]
        minutes = charge.get(u["id"], {}).get("total", 0)
        resultat.append({
            "id": u["id"], "nom": u["nom"], "role": u["role"], "competences": comps,
            "competent": (not requise) or (requise in comps),
            "charge_minutes": minutes, "charge_texte": duree_texte(minutes),
            "disponible": minutes < CAPACITE_JOUR,
        })
    resultat.sort(key=lambda x: (not x["competent"], x["charge_minutes"], x["nom"]))
    return resultat


# --------------------------------------------------------------------------- #
# §27 Report d'une intervention
# --------------------------------------------------------------------------- #

def reporter(planning_id: int, nouvelle_date: str, motif: str,
             utilisateur_id: int | None = None, commentaire: str | None = None) -> dict:
    """Reporte une occurrence en conservant la date initiale et la trace du report."""
    occ = db.query_one("SELECT * FROM planning WHERE id = ?", (planning_id,))
    if not occ:
        raise ValueError("Occurrence introuvable")
    if not motif or not motif.strip():
        raise ValueError("Le motif du report est obligatoire")
    initiale = occ.get("date_initiale") or occ["date_prevue"]
    db.execute(
        "UPDATE planning SET date_prevue = ?, date_initiale = ?, motif_report = ?,"
        " reporte_par = ?, date_report = ?, statut = 'planifiee',"
        " commentaire = COALESCE(?, commentaire) WHERE id = ?",
        (nouvelle_date, initiale, motif.strip(), utilisateur_id,
         datetime.now().isoformat(timespec="seconds"), commentaire, planning_id))
    db.journaliser("planning", planning_id, "report",
                   f"{occ['date_prevue']} -> {nouvelle_date} ({motif.strip()})", utilisateur_id)
    from app.notifications import service as notifications
    detail = db.query_one(
        "SELECT t.code_gamme, t.nom AS tache_nom, m.nom AS machine_nom, p.intervenant_id"
        " FROM planning p JOIN taches t ON t.id = p.tache_id"
        " JOIN machines m ON m.id = p.machine_id WHERE p.id = ?", (planning_id,)) or {}
    notifications.notifier_methodes(
        "report", f"Intervention reportée au {nouvelle_date}",
        f"{detail.get('code_gamme') or ''} {detail.get('tache_nom') or ''}"
        f" — {detail.get('machine_nom') or ''} : {motif.strip()}",
        lien="/planning", objet_type="planning", objet_id=planning_id,
        emetteur_id=utilisateur_id)
    if detail.get("intervenant_id"):
        notifications.notifier(
            "report", f"Votre intervention est reportée au {nouvelle_date}",
            f"{detail.get('tache_nom') or ''} — {motif.strip()}",
            destinataire_id=detail["intervenant_id"], lien="/mon-planning",
            objet_type="planning", objet_id=planning_id, emetteur_id=utilisateur_id)
    return db.query_one("SELECT * FROM planning WHERE id = ?", (planning_id,)) or {}


def historique_reports(machine_id: int | None = None) -> list[dict]:
    sql = ("SELECT p.id, p.date_initiale, p.date_prevue, p.motif_report, p.date_report,"
           " t.code_gamme, t.nom AS tache_nom, m.nom AS machine_nom, u.nom AS reporte_par_nom"
           " FROM planning p JOIN taches t ON t.id = p.tache_id"
           " JOIN machines m ON m.id = p.machine_id"
           " LEFT JOIN utilisateurs u ON u.id = p.reporte_par"
           " WHERE p.motif_report IS NOT NULL")
    params: list = []
    if machine_id:
        sql += " AND p.machine_id = ?"
        params.append(machine_id)
    return db.query(sql + " ORDER BY p.date_report DESC", params)
