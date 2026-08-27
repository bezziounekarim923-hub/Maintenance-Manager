"""Serveur applicatif local (FastAPI) — API + interface web locale."""
from __future__ import annotations

import secrets
import shutil
from datetime import date, datetime, timedelta
from pathlib import Path

from fastapi import Body, Depends, FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles

from app.alerts import alertes as alertes_mod
from app.anomalies import service as anomalies_mod
from app.checklists import interventions as interventions_mod
from app.config import (
    APP_NAME, APP_VERSION, DOCS_DIR, PHOTOS_DIR, ensure_dirs,
)
from app.database import db, sauvegarde
from app.database.securite import a_le_droit, hacher_mot_de_passe, verifier_mot_de_passe
from app.maintenance import taches as taches_mod
from app.methodes import bureau, indicateurs
from app.notifications import service as notifications
from app.technicien import service as technicien
from app.manuals import service as manuels_mod
from app.planning import planificateur
from app.reports import pdf_export, rapports

STATIC_DIR = Path(__file__).resolve().parent.parent / "ui" / "static"

app = FastAPI(title=APP_NAME, version=APP_VERSION, docs_url="/api/docs")

SESSIONS: dict[str, dict] = {}


@app.on_event("startup")
def _demarrage() -> None:
    ensure_dirs()
    db.init_db()
    try:
        sauvegarde.sauvegarde_auto_si_necessaire()
    except Exception:
        pass


# --------------------------------------------------------------------------- #
# Authentification
# --------------------------------------------------------------------------- #


def utilisateur_courant(request: Request) -> dict:
    jeton = request.cookies.get("mm_session")
    utilisateur = SESSIONS.get(jeton or "")
    if not utilisateur:
        raise HTTPException(status_code=401, detail="Authentification requise")
    return utilisateur


def exiger(permission: str):
    def _dep(utilisateur: dict = Depends(utilisateur_courant)) -> dict:
        if not a_le_droit(utilisateur["role"], permission):
            raise HTTPException(status_code=403, detail="Droits insuffisants")
        return utilisateur
    return _dep


@app.post("/api/connexion")
def connexion(identifiant: str = Body(...), mot_de_passe: str = Body(...)):
    u = db.query_one("SELECT * FROM utilisateurs WHERE identifiant = ? AND actif = 1",
                     (identifiant,))
    if not u or not verifier_mot_de_passe(mot_de_passe, u["mot_de_passe"]):
        raise HTTPException(status_code=401, detail="Identifiant ou mot de passe incorrect")
    jeton = secrets.token_urlsafe(24)
    profil = {"id": u["id"], "nom": u["nom"], "identifiant": u["identifiant"], "role": u["role"]}
    SESSIONS[jeton] = profil
    reponse = JSONResponse(profil)
    reponse.set_cookie("mm_session", jeton, httponly=True, samesite="lax")
    db.journaliser("utilisateur", u["id"], "connexion", "", u["id"])
    return reponse


@app.post("/api/deconnexion")
def deconnexion(request: Request):
    jeton = request.cookies.get("mm_session")
    SESSIONS.pop(jeton or "", None)
    reponse = JSONResponse({"ok": True})
    reponse.delete_cookie("mm_session")
    return reponse


@app.get("/api/moi")
def moi(utilisateur: dict = Depends(utilisateur_courant)):
    return utilisateur


# --------------------------------------------------------------------------- #
# Tableau de bord / alertes / recherche
# --------------------------------------------------------------------------- #


@app.get("/api/tableau-de-bord")
def tableau_de_bord(u: dict = Depends(utilisateur_courant)):
    return {
        "indicateurs": alertes_mod.tableau_de_bord(),
        "aujourdhui": planificateur.maintenance_du_jour(),
        "retard": planificateur.en_retard(),
        "alertes": alertes_mod.toutes_les_alertes()[:20],
    }


@app.get("/api/prochaine-etape")
def prochaine_etape(u: dict = Depends(utilisateur_courant)):
    """Assistant : indique au responsable la prochaine action concrète à faire.

    Le parcours du logiciel est toujours le même :
    machine -> manuel -> analyse -> validation -> planning -> affectation -> intervention.
    """
    def compter(sql: str, params: tuple = ()) -> int:
        r = db.query_one(f"SELECT COUNT(*) AS n FROM {sql}", params)
        return r["n"] if r else 0

    machines = compter("machines")
    manuels = compter("manuels")
    manuels_non_analyses = compter(
        "manuels m WHERE NOT EXISTS (SELECT 1 FROM taches t WHERE t.manuel_id = m.id)")
    proposees = compter("taches WHERE statut = 'proposee'")
    validees_non_planifiees = compter(
        "taches t WHERE t.statut = 'validee' AND NOT EXISTS"
        " (SELECT 1 FROM planning p WHERE p.tache_id = t.id AND p.statut IN ('planifiee','en_cours'))")
    sans_intervenant = compter(
        "planning WHERE statut = 'planifiee' AND intervenant_id IS NULL")
    planifiees = compter("planning WHERE statut = 'planifiee'")

    if machines == 0:
        etape = ("1", "Créer votre première machine",
                 "Aucune machine n'est enregistrée. Commencez par créer la machine à entretenir.",
                 "➕ Créer une machine", "/machines")
    elif manuels == 0:
        etape = ("2", "Importer le manuel de maintenance (PDF)",
                 "Aucun manuel importé. Importez le PDF du fabricant et rattachez-le à la machine.",
                 "📚 Importer un manuel", "/manuels")
    elif manuels_non_analyses:
        etape = ("3", f"Analyser {manuels_non_analyses} manuel(s) importé(s)",
                 "Le manuel est importé mais pas encore analysé : lancez l'analyse pour en "
                 "extraire les tâches proposées.",
                 "🔍 Analyser le manuel", "/manuels")
    elif proposees:
        etape = ("4", f"Valider {proposees} tâche(s) proposée(s)",
                 "Les tâches extraites du manuel attendent votre validation. Tant qu'elles ne "
                 "sont pas validées, elles n'apparaissent pas dans le planning.",
                 "✅ Valider les tâches", "/taches?statut=proposee")
    elif validees_non_planifiees:
        etape = ("5", f"Planifier {validees_non_planifiees} tâche(s) validée(s)",
                 "Des tâches validées n'ont pas encore d'échéance. Lancez la planification "
                 "automatique pour créer les prochaines dates.",
                 "📅 Planifier maintenant", "/planning")
    elif sans_intervenant:
        etape = ("6", f"Affecter un intervenant à {sans_intervenant} intervention(s)",
                 "Les échéances sont planifiées : désignez maintenant qui doit les réaliser.",
                 "👷 Affecter les intervenants", "/planning")
    elif planifiees:
        etape = ("7", "Réaliser les interventions planifiées",
                 "Tout est prêt : ouvrez la maintenance du jour, remplissez la checklist et "
                 "clôturez l'intervention.",
                 "🔔 Maintenance du jour", "/aujourdhui")
    else:
        etape = ("", "Tout est à jour",
                 "Aucune action en attente. Importez un nouveau manuel ou consultez l'historique.",
                 "📚 Manuels", "/manuels")

    numero, titre, explication, bouton, lien = etape
    return {
        "numero": numero, "titre": titre, "explication": explication,
        "bouton": bouton, "lien": lien,
        "compteurs": {
            "machines": machines, "manuels": manuels,
            "manuels_non_analyses": manuels_non_analyses, "taches_proposees": proposees,
            "taches_non_planifiees": validees_non_planifiees,
            "sans_intervenant": sans_intervenant, "planifiees": planifiees,
        },
    }


@app.get("/api/alertes")
def api_alertes(u: dict = Depends(utilisateur_courant)):
    return alertes_mod.toutes_les_alertes()


@app.get("/api/recherche")
def api_recherche(q: str, u: dict = Depends(utilisateur_courant)):
    if len(q.strip()) < 2:
        raise HTTPException(400, "Recherche trop courte")
    return rapports.recherche_globale(q.strip())


# --------------------------------------------------------------------------- #
# Machines & compteurs
# --------------------------------------------------------------------------- #

CHAMPS_MACHINE = ("nom", "code", "designation", "reference", "marque", "modele",
                  "numero_serie", "numero_interne", "fabricant", "site", "atelier",
                  "ligne_production", "localisation", "criticite", "date_mise_en_service",
                  "etat", "photo", "commentaire")


@app.get("/api/machines")
def liste_machines(u: dict = Depends(utilisateur_courant)):
    machines = db.query(
        "SELECT m.*, (SELECT COUNT(*) FROM taches t WHERE t.machine_id=m.id AND t.statut='validee')"
        " AS nb_taches, (SELECT COUNT(*) FROM manuels man WHERE man.machine_id=m.id) AS nb_manuels,"
        " (SELECT COUNT(*) FROM anomalies a WHERE a.machine_id=m.id AND a.etat<>'resolue')"
        " AS nb_anomalies FROM machines m ORDER BY m.nom")
    for m in machines:
        m["compteurs"] = db.query("SELECT * FROM compteurs WHERE machine_id=?", (m["id"],))
    return machines


@app.get("/api/machines/{machine_id}")
def get_machine(machine_id: int, u: dict = Depends(utilisateur_courant)):
    m = db.query_one("SELECT * FROM machines WHERE id=?", (machine_id,))
    if not m:
        raise HTTPException(404, "Machine introuvable")
    m["compteurs"] = db.query("SELECT * FROM compteurs WHERE machine_id=?", (machine_id,))
    m["manuels"] = manuels_mod.lister_manuels(machine_id)
    m["taches"] = taches_mod.lister_taches(machine_id)
    return m


@app.post("/api/machines")
def creer_machine(donnees: dict = Body(...), u: dict = Depends(exiger("machines"))):
    valeurs = {c: donnees.get(c) for c in CHAMPS_MACHINE if c in donnees}
    if not valeurs.get("nom"):
        raise HTTPException(400, "Le nom de la machine est obligatoire")
    colonnes = ", ".join(valeurs)
    machine_id = db.execute(
        f"INSERT INTO machines ({colonnes}) VALUES ({', '.join('?' * len(valeurs))})",
        list(valeurs.values()))
    for c in donnees.get("compteurs", []):
        db.execute("INSERT INTO compteurs (machine_id, nom, unite, valeur_actuelle)"
                   " VALUES (?,?,?,?)",
                   (machine_id, c.get("nom"), c.get("unite"), c.get("valeur_actuelle") or 0))
    db.journaliser("machine", machine_id, "creation", valeurs.get("nom", ""), u["id"])
    return {"id": machine_id}


@app.put("/api/machines/{machine_id}")
def modifier_machine(machine_id: int, donnees: dict = Body(...),
                     u: dict = Depends(exiger("machines"))):
    valeurs = {c: donnees[c] for c in CHAMPS_MACHINE if c in donnees}
    if valeurs:
        db.execute(f"UPDATE machines SET {', '.join(f'{c} = ?' for c in valeurs)} WHERE id = ?",
                   [*valeurs.values(), machine_id])
    db.journaliser("machine", machine_id, "modification", "", u["id"])
    return {"ok": True}


@app.delete("/api/machines/{machine_id}")
def supprimer_machine(machine_id: int, u: dict = Depends(exiger("machines"))):
    db.execute("DELETE FROM machines WHERE id=?", (machine_id,))
    db.journaliser("machine", machine_id, "suppression", "", u["id"])
    return {"ok": True}


@app.post("/api/machines/{machine_id}/photo")
def photo_machine(machine_id: int, fichier: UploadFile = File(...),
                  u: dict = Depends(exiger("machines"))):
    ensure_dirs()
    nom = f"machine_{machine_id}_{datetime.now():%Y%m%d%H%M%S}{Path(fichier.filename).suffix}"
    with open(PHOTOS_DIR / nom, "wb") as f:
        shutil.copyfileobj(fichier.file, f)
    db.execute("UPDATE machines SET photo=? WHERE id=?", (nom, machine_id))
    return {"photo": nom}


@app.post("/api/machines/{machine_id}/compteurs")
def creer_compteur(machine_id: int, donnees: dict = Body(...),
                   u: dict = Depends(exiger("compteurs"))):
    compteur_id = db.execute(
        "INSERT INTO compteurs (machine_id, nom, unite, valeur_actuelle) VALUES (?,?,?,?)",
        (machine_id, donnees.get("nom"), donnees.get("unite", "h"),
         donnees.get("valeur_actuelle") or 0))
    return {"id": compteur_id}


@app.post("/api/compteurs/{compteur_id}/releve")
def releve_compteur(compteur_id: int, donnees: dict = Body(...),
                    u: dict = Depends(exiger("compteurs"))):
    valeur = float(donnees.get("valeur", 0))
    db.execute("UPDATE compteurs SET valeur_actuelle=?, date_maj=datetime('now') WHERE id=?",
               (valeur, compteur_id))
    db.execute("INSERT INTO releves_compteur (compteur_id, valeur, utilisateur_id) VALUES (?,?,?)",
               (compteur_id, valeur, u["id"]))
    return {"ok": True, "alertes": alertes_mod.alertes_compteur()}


@app.delete("/api/compteurs/{compteur_id}")
def supprimer_compteur(compteur_id: int, u: dict = Depends(exiger("compteurs"))):
    db.execute("DELETE FROM compteurs WHERE id=?", (compteur_id,))
    return {"ok": True}


# --------------------------------------------------------------------------- #
# Manuels
# --------------------------------------------------------------------------- #


@app.get("/api/manuels")
def liste_manuels(machine_id: int | None = None, u: dict = Depends(utilisateur_courant)):
    return manuels_mod.lister_manuels(machine_id)


@app.post("/api/manuels")
async def importer_manuel(
    fichier: UploadFile = File(...),
    machine_id: int | None = Form(None),
    nom: str | None = Form(None),
    fabricant: str | None = Form(None),
    version: str | None = Form("V1"),
    date_document: str | None = Form(None),
    numero_document: str | None = Form(None),
    langue: str | None = Form("fr"),
    u: dict = Depends(exiger("manuels")),
):
    if not (fichier.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "Seuls les fichiers PDF sont acceptés dans cette version")
    ensure_dirs()
    temporaire = DOCS_DIR / f"tmp_{datetime.now():%Y%m%d%H%M%S}_{fichier.filename}"
    with open(temporaire, "wb") as f:
        shutil.copyfileobj(fichier.file, f)
    try:
        resultat = manuels_mod.importer_manuel(temporaire, {
            "machine_id": machine_id, "nom": nom or Path(fichier.filename).stem,
            "fabricant": fabricant, "version": version, "date_document": date_document,
            "numero_document": numero_document, "langue": langue, "activer": True,
        }, u["id"])
    finally:
        temporaire.unlink(missing_ok=True)
    return resultat


@app.get("/api/manuels/{manuel_id}/fichier")
def fichier_manuel(manuel_id: int, page: int | None = None,
                   u: dict = Depends(utilisateur_courant)):
    chemin = manuels_mod.chemin_manuel(manuel_id)
    if not chemin:
        raise HTTPException(404, "Fichier introuvable")
    return FileResponse(chemin, media_type="application/pdf", filename=chemin.name)


@app.post("/api/manuels/{manuel_id}/analyser")
def analyser_manuel(manuel_id: int, langue: str = "fr",
                    u: dict = Depends(exiger("manuels"))):
    """Analyse le manuel. `langue` sélectionne la version d'un manuel multilingue."""
    try:
        return manuels_mod.analyser(manuel_id, langue)
    except FileNotFoundError as e:
        raise HTTPException(404, str(e))


@app.post("/api/manuels/{manuel_id}/taches")
def enregistrer_taches(manuel_id: int, donnees: dict = Body(...),
                       u: dict = Depends(exiger("manuels"))):
    manuel = db.query_one("SELECT * FROM manuels WHERE id=?", (manuel_id,))
    if not manuel:
        raise HTTPException(404, "Manuel introuvable")
    machine_id = donnees.get("machine_id") or manuel["machine_id"]
    if not machine_id:
        raise HTTPException(400, "Machine non définie pour ce manuel")
    ids = manuels_mod.enregistrer_propositions(
        manuel_id, machine_id, donnees.get("taches", []), u["id"])
    return {"ids": ids, "nb": len(ids)}


@app.post("/api/manuels/{manuel_id}/activer")
def activer_manuel(manuel_id: int, u: dict = Depends(exiger("manuels"))):
    manuels_mod.activer_version(manuel_id, u["id"])
    return {"ok": True}


@app.delete("/api/manuels/{manuel_id}")
def supprimer_manuel(manuel_id: int, u: dict = Depends(exiger("manuels"))):
    manuels_mod.supprimer_manuel(manuel_id, u["id"])
    return {"ok": True}


# --------------------------------------------------------------------------- #
# Tâches
# --------------------------------------------------------------------------- #


@app.get("/api/taches")
def liste_taches(machine_id: int | None = None, statut: str | None = None,
                 u: dict = Depends(utilisateur_courant)):
    return taches_mod.lister_taches(machine_id, statut)


@app.get("/api/taches/{tache_id}")
def get_tache(tache_id: int, u: dict = Depends(utilisateur_courant)):
    t = taches_mod.get_tache(tache_id)
    if not t:
        raise HTTPException(404, "Tâche introuvable")
    t["checklist"] = interventions_mod.generer_checklist(tache_id)
    return t


@app.post("/api/taches")
def creer_tache(donnees: dict = Body(...), u: dict = Depends(exiger("taches"))):
    etapes = donnees.pop("etapes", None)
    tache_id = taches_mod.creer_tache(donnees, etapes, u["id"])
    return {"id": tache_id}


@app.put("/api/taches/{tache_id}")
def modifier_tache(tache_id: int, donnees: dict = Body(...),
                   u: dict = Depends(exiger("taches"))):
    etapes = donnees.pop("etapes", None)
    taches_mod.modifier_tache(tache_id, donnees, etapes, u["id"])
    return {"ok": True}


@app.post("/api/taches/valider")
def valider_taches(donnees: dict = Body(...), u: dict = Depends(exiger("taches"))):
    ids = donnees.get("ids", [])
    planifier = donnees.get("planifier", True)
    planifiees = 0
    for tache_id in ids:
        taches_mod.valider_tache(tache_id, u["id"])
        if planifier and planificateur.planifier_tache(tache_id, date.today()):
            planifiees += 1
    return {"validees": len(ids), "planifiees": planifiees}


@app.post("/api/taches/{tache_id}/refuser")
def refuser_tache(tache_id: int, u: dict = Depends(exiger("taches"))):
    taches_mod.refuser_tache(tache_id, u["id"])
    return {"ok": True}


@app.delete("/api/taches/{tache_id}")
def supprimer_tache(tache_id: int, u: dict = Depends(exiger("taches"))):
    taches_mod.supprimer_tache(tache_id, u["id"])
    return {"ok": True}


@app.post("/api/taches/fusionner")
def fusionner_taches(donnees: dict = Body(...), u: dict = Depends(exiger("taches"))):
    taches_mod.fusionner_taches(donnees["cible_id"], donnees.get("sources", []), u["id"])
    return {"ok": True}


# --------------------------------------------------------------------------- #
# Planning
# --------------------------------------------------------------------------- #


@app.get("/api/planning")
def liste_planning(debut: str | None = None, fin: str | None = None,
                   machine_id: int | None = None, intervenant_id: int | None = None,
                   statut: str | None = None, u: dict = Depends(utilisateur_courant)):
    if u["role"] == "intervenant":
        intervenant_id = u["id"]
    return planificateur.lister_planning(debut, fin, machine_id, intervenant_id, statut)


@app.post("/api/planning/generer")
def generer_planning(donnees: dict = Body(default={}), u: dict = Depends(exiger("planning"))):
    nb = planificateur.planifier_toutes(donnees.get("machine_id"))
    return {"planifiees": nb}


@app.post("/api/planning/{planning_id}/affecter")
def affecter_planning(planning_id: int, donnees: dict = Body(...),
                      u: dict = Depends(exiger("planning"))):
    planificateur.affecter(planning_id, donnees.get("intervenant_id"),
                           donnees.get("date_prevue"), donnees.get("heure_prevue"))
    return {"ok": True}


@app.post("/api/planning/{planning_id}/statut")
def statut_planning(planning_id: int, donnees: dict = Body(...),
                    u: dict = Depends(exiger("planning"))):
    db.execute("UPDATE planning SET statut=?, commentaire=COALESCE(?, commentaire) WHERE id=?",
               (donnees.get("statut", "planifiee"), donnees.get("commentaire"), planning_id))
    return {"ok": True}


@app.post("/api/planning/urgente")
def intervention_urgente(donnees: dict = Body(...), u: dict = Depends(exiger("planning"))):
    return planificateur.creer_intervention_urgente(
        donnees["machine_id"], donnees.get("titre", "Intervention urgente"),
        donnees.get("description", ""), donnees.get("intervenant_id"),
        donnees.get("priorite", "critique"), donnees.get("date_prevue"),
        donnees.get("categorie", "urgente"), u["id"])


# --------------------------------------------------------------------------- #
# Interventions
# --------------------------------------------------------------------------- #


@app.post("/api/interventions/demarrer")
def demarrer_intervention(donnees: dict = Body(...), u: dict = Depends(exiger("interventions"))):
    intervention_id = interventions_mod.demarrer_intervention(
        donnees["planning_id"], donnees.get("intervenant_id") or u["id"])
    return {"id": intervention_id}


@app.get("/api/interventions/{intervention_id}")
def get_intervention(intervention_id: int, u: dict = Depends(utilisateur_courant)):
    i = interventions_mod.get_intervention(intervention_id)
    if not i:
        raise HTTPException(404, "Intervention introuvable")
    return i


@app.post("/api/interventions/{intervention_id}/enregistrer")
def enregistrer_progression(intervention_id: int, donnees: dict = Body(...),
                            u: dict = Depends(exiger("interventions"))):
    """Sauvegarde intermédiaire de la checklist sans clôturer l'intervention."""
    interventions_mod.enregistrer_checklist(intervention_id, donnees.get("checklist", []))
    db.execute("UPDATE interventions SET observations=?, signature=?, valeur_compteur=?"
               " WHERE id=?", (donnees.get("observations"), donnees.get("signature"),
                               donnees.get("valeur_compteur"), intervention_id))
    return {"ok": True}


@app.post("/api/interventions/{intervention_id}/cloturer")
def cloturer_intervention(intervention_id: int, donnees: dict = Body(...),
                          u: dict = Depends(exiger("interventions"))):
    return interventions_mod.cloturer_intervention(intervention_id, donnees, u["id"])


@app.post("/api/interventions/{intervention_id}/valider")
def valider_intervention(intervention_id: int, u: dict = Depends(exiger("interventions"))):
    if u["role"] == "intervenant":
        raise HTTPException(403, "Validation réservée au responsable")
    interventions_mod.valider_par_responsable(intervention_id, u["id"])
    return {"ok": True}


@app.post("/api/interventions/{intervention_id}/photo")
def photo_intervention(intervention_id: int, fichier: UploadFile = File(...),
                       u: dict = Depends(exiger("interventions"))):
    return _enregistrer_piece("intervention", intervention_id, fichier)


@app.post("/api/anomalies/{anomalie_id}/photo")
def photo_anomalie(anomalie_id: int, fichier: UploadFile = File(...),
                   u: dict = Depends(exiger("anomalies"))):
    return _enregistrer_piece("anomalie", anomalie_id, fichier)


def _enregistrer_piece(type_parent: str, parent_id: int, fichier: UploadFile) -> dict:
    ensure_dirs()
    suffixe = Path(fichier.filename or "piece").suffix.lower()
    est_photo = suffixe in (".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp")
    dossier = PHOTOS_DIR if est_photo else DOCS_DIR
    nom = f"{type_parent}_{parent_id}_{datetime.now():%Y%m%d%H%M%S}{suffixe}"
    with open(dossier / nom, "wb") as f:
        shutil.copyfileobj(fichier.file, f)
    piece_id = db.execute(
        "INSERT INTO pieces_jointes (type_parent, parent_id, type_fichier, nom, fichier)"
        " VALUES (?,?,?,?,?)",
        (type_parent, parent_id, "photo" if est_photo else "document",
         fichier.filename or nom, nom))
    return {"id": piece_id, "fichier": nom, "type": "photo" if est_photo else "document"}


@app.get("/api/pieces/{nom}")
def telecharger_piece(nom: str, u: dict = Depends(utilisateur_courant)):
    for dossier in (PHOTOS_DIR, DOCS_DIR):
        chemin = dossier / nom
        if chemin.exists():
            return FileResponse(chemin)
    raise HTTPException(404, "Pièce jointe introuvable")


@app.get("/api/historique")
def api_historique(machine_id: int | None = None, tache_id: int | None = None,
                   intervenant_id: int | None = None, u: dict = Depends(utilisateur_courant)):
    return interventions_mod.historique(machine_id, tache_id, intervenant_id)


# --------------------------------------------------------------------------- #
# Anomalies
# --------------------------------------------------------------------------- #


@app.get("/api/anomalies")
def liste_anomalies(machine_id: int | None = None, etat: str | None = None,
                    gravite: str | None = None, u: dict = Depends(utilisateur_courant)):
    return anomalies_mod.lister_anomalies(machine_id, etat, gravite)


@app.post("/api/anomalies")
def creer_anomalie(donnees: dict = Body(...), u: dict = Depends(exiger("anomalies"))):
    return {"id": anomalies_mod.creer_anomalie(donnees, u["id"])}


@app.put("/api/anomalies/{anomalie_id}")
def modifier_anomalie(anomalie_id: int, donnees: dict = Body(...),
                      u: dict = Depends(exiger("anomalies"))):
    anomalies_mod.modifier_anomalie(anomalie_id, donnees, u["id"])
    return {"ok": True}


# --------------------------------------------------------------------------- #
# Rapports, statistiques, exports PDF
# --------------------------------------------------------------------------- #


@app.get("/api/rapports/maintenance")
def rapport_maintenance(debut: str | None = None, fin: str | None = None,
                        u: dict = Depends(exiger("rapports"))):
    return rapports.rapport_maintenance(debut, fin)


@app.get("/api/rapports/anomalies")
def rapport_anomalies(debut: str | None = None, fin: str | None = None,
                      u: dict = Depends(exiger("rapports"))):
    return rapports.rapport_anomalies(debut, fin)


@app.get("/api/rapports/machine/{machine_id}")
def rapport_machine(machine_id: int, u: dict = Depends(exiger("rapports"))):
    return rapports.rapport_machine(machine_id)


@app.get("/api/statistiques")
def api_statistiques(debut: str | None = None, fin: str | None = None,
                     u: dict = Depends(exiger("rapports"))):
    return rapports.statistiques(debut, fin)


def _pdf(chemin: Path) -> FileResponse:
    return FileResponse(chemin, media_type="application/pdf", filename=chemin.name)


@app.get("/api/export/checklist/{tache_id}")
def export_checklist(tache_id: int, planning_id: int | None = None,
                     u: dict = Depends(utilisateur_courant)):
    return _pdf(pdf_export.exporter_checklist(tache_id, planning_id))


@app.get("/api/export/checklists")
def export_checklists(debut: str, fin: str, machine_id: int | None = None,
                      u: dict = Depends(utilisateur_courant)):
    return _pdf(pdf_export.exporter_checklists_periode(debut, fin, machine_id))


@app.get("/api/export/planning")
def export_planning(debut: str, fin: str, machine_id: int | None = None,
                    u: dict = Depends(utilisateur_courant)):
    return _pdf(pdf_export.exporter_planning(debut, fin, machine_id))


@app.get("/api/export/historique")
def export_historique(machine_id: int | None = None, tache_id: int | None = None,
                      u: dict = Depends(utilisateur_courant)):
    return _pdf(pdf_export.exporter_historique(machine_id, tache_id))


@app.get("/api/export/anomalies")
def export_anomalies(etat: str | None = None, u: dict = Depends(utilisateur_courant)):
    return _pdf(pdf_export.exporter_anomalies(etat))


@app.get("/api/export/rapport")
def export_rapport(debut: str | None = None, fin: str | None = None,
                   u: dict = Depends(utilisateur_courant)):
    return _pdf(pdf_export.exporter_rapport(debut, fin))


@app.get("/api/export/machine/{machine_id}")
def export_machine(machine_id: int, u: dict = Depends(utilisateur_courant)):
    return _pdf(pdf_export.exporter_fiche_machine(machine_id))


@app.get("/api/export/intervention/{intervention_id}")
def export_intervention(intervention_id: int, u: dict = Depends(utilisateur_courant)):
    return _pdf(pdf_export.exporter_intervention(intervention_id))


# --------------------------------------------------------------------------- #
# Utilisateurs, paramètres, sauvegardes
# --------------------------------------------------------------------------- #


@app.get("/api/utilisateurs")
def liste_utilisateurs(u: dict = Depends(utilisateur_courant)):
    # §45 : le technicien n'a pas accès à la liste du personnel
    if u["role"] == "intervenant":
        raise HTTPException(403, "Accès réservé au bureau des méthodes")
    return db.query("SELECT id, nom, identifiant, role, email, telephone, actif, matricule,"
                    " service, atelier, habilitations, disponibilite"
                    " FROM utilisateurs WHERE actif = 1 ORDER BY nom")


@app.post("/api/utilisateurs")
def creer_utilisateur(donnees: dict = Body(...), u: dict = Depends(exiger("utilisateurs"))):
    if db.query_one("SELECT id FROM utilisateurs WHERE identifiant=?",
                    (donnees.get("identifiant"),)):
        raise HTTPException(400, "Identifiant déjà utilisé")
    uid = db.execute(
        "INSERT INTO utilisateurs (nom, identifiant, mot_de_passe, role, email, telephone,"
        " matricule, service, atelier, habilitations, disponibilite) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (donnees["nom"], donnees["identifiant"],
         hacher_mot_de_passe(donnees.get("mot_de_passe") or "1234"),
         donnees.get("role", "intervenant"), donnees.get("email"), donnees.get("telephone"),
         donnees.get("matricule"), donnees.get("service"), donnees.get("atelier"),
         donnees.get("habilitations"), donnees.get("disponibilite", "disponible")))
    return {"id": uid}


@app.put("/api/utilisateurs/{utilisateur_id}")
def modifier_utilisateur(utilisateur_id: int, donnees: dict = Body(...),
                         u: dict = Depends(exiger("utilisateurs"))):
    champs = {c: donnees[c] for c in ("nom", "role", "email", "telephone", "actif",
                                      "matricule", "service", "atelier", "habilitations",
                                      "disponibilite")
              if c in donnees}
    if champs:
        db.execute(f"UPDATE utilisateurs SET {', '.join(f'{c}=?' for c in champs)} WHERE id=?",
                   [*champs.values(), utilisateur_id])
    if donnees.get("mot_de_passe"):
        db.execute("UPDATE utilisateurs SET mot_de_passe=? WHERE id=?",
                   (hacher_mot_de_passe(donnees["mot_de_passe"]), utilisateur_id))
    return {"ok": True}


@app.delete("/api/utilisateurs/{utilisateur_id}")
def supprimer_utilisateur(utilisateur_id: int, u: dict = Depends(exiger("utilisateurs"))):
    if utilisateur_id == u["id"]:
        raise HTTPException(400, "Impossible de supprimer votre propre compte")
    db.execute("UPDATE utilisateurs SET actif=0 WHERE id=?", (utilisateur_id,))
    return {"ok": True}


@app.get("/api/parametres")
def get_parametres(u: dict = Depends(utilisateur_courant)):
    return {p["cle"]: p["valeur"] for p in db.query("SELECT * FROM parametres")}


@app.put("/api/parametres")
def set_parametres(donnees: dict = Body(...), u: dict = Depends(exiger("parametres"))):
    for cle, valeur in donnees.items():
        db.execute("INSERT OR REPLACE INTO parametres (cle, valeur) VALUES (?,?)",
                   (cle, str(valeur)))
    return {"ok": True}


@app.get("/api/sauvegardes")
def liste_sauvegardes(u: dict = Depends(exiger("sauvegardes"))):
    return sauvegarde.lister_sauvegardes()


@app.post("/api/sauvegardes")
def creer_sauvegarde(u: dict = Depends(exiger("sauvegardes"))):
    chemin = sauvegarde.sauvegarder()
    return {"fichier": chemin.name}


@app.post("/api/sauvegardes/restaurer")
def restaurer_sauvegarde(donnees: dict = Body(...), u: dict = Depends(exiger("sauvegardes"))):
    sauvegarde.restaurer(donnees["nom"])
    return {"ok": True}


# --------------------------------------------------------------------------- #
# Bureau des méthodes : arrêts, ordres de travail, charge, compétences
# --------------------------------------------------------------------------- #


@app.get("/api/arrets")
def api_arrets(machine_id: int | None = None, depuis: str | None = None,
               u: dict = Depends(utilisateur_courant)):
    return bureau.lister_arrets(machine_id, depuis)


@app.post("/api/arrets")
def api_creer_arret(donnees: dict = Body(...), u: dict = Depends(exiger("arrets"))):
    if not donnees.get("machine_id") or not donnees.get("date_arret"):
        raise HTTPException(400, "Machine et date de l'arrêt obligatoires")
    return {"id": bureau.creer_arret(donnees, u["id"])}


@app.get("/api/arrets/{arret_id}")
def api_arret(arret_id: int, u: dict = Depends(utilisateur_courant)):
    arret = bureau.get_arret(arret_id)
    if not arret:
        raise HTTPException(404, "Arrêt introuvable")
    return arret


@app.put("/api/arrets/{arret_id}")
def api_modifier_arret(arret_id: int, donnees: dict = Body(...),
                       u: dict = Depends(exiger("arrets"))):
    bureau.modifier_arret(arret_id, donnees, u["id"])
    return {"ok": True}


@app.delete("/api/arrets/{arret_id}")
def api_supprimer_arret(arret_id: int, u: dict = Depends(exiger("arrets"))):
    bureau.supprimer_arret(arret_id, u["id"])
    return {"ok": True}


@app.get("/api/arrets/{arret_id}/taches-realisables")
def api_taches_realisables(arret_id: int, marge_jours: int = 30,
                           u: dict = Depends(exiger("arrets"))):
    try:
        return bureau.taches_realisables(arret_id, marge_jours)
    except ValueError as e:
        raise HTTPException(404, str(e))


@app.post("/api/arrets/{arret_id}/affecter")
def api_affecter_arret(arret_id: int, donnees: dict = Body(...),
                       u: dict = Depends(exiger("arrets"))):
    try:
        return bureau.affecter_a_arret(arret_id, donnees.get("planning_ids", []), u["id"])
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/ordres-travail")
def api_ordres_travail(statut: str | None = None, machine_id: int | None = None,
                       debut: str | None = None, fin: str | None = None,
                       u: dict = Depends(utilisateur_courant)):
    return bureau.lister_ordres_travail(statut, machine_id, debut, fin)


@app.post("/api/ordres-travail")
def api_creer_ot(donnees: dict = Body(...), u: dict = Depends(exiger("ordres_travail"))):
    try:
        return bureau.creer_ordre_travail(donnees, u["id"])
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/ordres-travail/{ot_id}")
def api_ot(ot_id: int, u: dict = Depends(utilisateur_courant)):
    ot = bureau.get_ordre_travail(ot_id)
    if not ot:
        raise HTTPException(404, "Ordre de travail introuvable")
    return ot


@app.put("/api/ordres-travail/{ot_id}")
def api_modifier_ot(ot_id: int, donnees: dict = Body(...),
                    u: dict = Depends(exiger("ordres_travail"))):
    bureau.modifier_ordre_travail(ot_id, donnees, u["id"])
    return bureau.get_ordre_travail(ot_id)


@app.delete("/api/ordres-travail/{ot_id}")
def api_supprimer_ot(ot_id: int, u: dict = Depends(exiger("ordres_travail"))):
    bureau.supprimer_ordre_travail(ot_id, u["id"])
    return {"ok": True}


@app.get("/api/export/ordre-travail/{ot_id}")
def api_export_ot(ot_id: int, u: dict = Depends(utilisateur_courant)):
    ot = bureau.get_ordre_travail(ot_id)
    if not ot:
        raise HTTPException(404, "Ordre de travail introuvable")
    chemin = pdf_export.ordre_travail_pdf(ot)
    return FileResponse(chemin, media_type="application/pdf", filename=Path(chemin).name)


@app.get("/api/charge")
def api_charge(debut: str | None = None, jours: int = 7,
               u: dict = Depends(exiger("charge"))):
    return bureau.charge_intervenants(debut, jours)


@app.get("/api/utilisateurs/{utilisateur_id}/competences")
def api_competences(utilisateur_id: int, u: dict = Depends(utilisateur_courant)):
    return bureau.competences_de(utilisateur_id)


@app.put("/api/utilisateurs/{utilisateur_id}/competences")
def api_definir_competences(utilisateur_id: int, donnees: dict = Body(...),
                            u: dict = Depends(exiger("competences"))):
    bureau.definir_competences(utilisateur_id, donnees.get("competences", []))
    db.journaliser("utilisateur", utilisateur_id, "competences",
                   ", ".join(str(c) for c in donnees.get("competences", [])), u["id"])
    return {"ok": True}


@app.get("/api/taches/{tache_id}/intervenants-compatibles")
def api_intervenants_compatibles(tache_id: int, jour: str | None = None,
                                 u: dict = Depends(utilisateur_courant)):
    return bureau.intervenants_compatibles(tache_id, jour)


@app.post("/api/planning/{planning_id}/reporter")
def api_reporter(planning_id: int, donnees: dict = Body(...),
                 u: dict = Depends(exiger("planning"))):
    try:
        return bureau.reporter(planning_id, donnees.get("nouvelle_date"),
                               donnees.get("motif", ""), u["id"], donnees.get("commentaire"))
    except ValueError as e:
        raise HTTPException(400, str(e))


@app.get("/api/reports")
def api_historique_reports(machine_id: int | None = None,
                           u: dict = Depends(utilisateur_courant)):
    return bureau.historique_reports(machine_id)


# --------------------------------------------------------------------------- #
# Indicateurs du bureau des méthodes
# --------------------------------------------------------------------------- #


@app.get("/api/kpi")
def api_kpi(debut: str | None = None, fin: str | None = None,
            u: dict = Depends(exiger("kpi"))):
    return indicateurs.kpi(debut, fin)


@app.get("/api/ecarts-temps")
def api_ecarts(debut: str | None = None, fin: str | None = None,
               machine_id: int | None = None, u: dict = Depends(exiger("kpi"))):
    return indicateurs.ecarts_temps(debut, fin, machine_id)


@app.get("/api/plan-annuel")
def api_plan_annuel(annee: int | None = None, machine_id: int | None = None,
                    u: dict = Depends(utilisateur_courant)):
    return indicateurs.plan_annuel(annee, machine_id)


# --------------------------------------------------------------------------- #
# Espace technicien (§22, §23, §36, §51)
# --------------------------------------------------------------------------- #


@app.get("/api/mon-espace")
def api_mon_espace(u: dict = Depends(utilisateur_courant)):
    return technicien.mon_tableau_de_bord(u["id"])


@app.get("/api/mes-interventions")
def api_mes_interventions(tous: bool = False, u: dict = Depends(utilisateur_courant)):
    return technicien.mes_ordres_travail(u["id"], inclure_termines=tous)


@app.get("/api/mon-planning")
def api_mon_planning(debut: str | None = None, fin: str | None = None,
                     u: dict = Depends(utilisateur_courant)):
    return technicien.mon_planning(u["id"], debut, fin)


@app.get("/api/mes-anomalies")
def api_mes_anomalies(etat: str | None = None, u: dict = Depends(utilisateur_courant)):
    return technicien.mes_anomalies(u["id"], etat)


@app.get("/api/mon-historique")
def api_mon_historique(u: dict = Depends(utilisateur_courant)):
    return technicien.mon_historique(u["id"])


@app.get("/api/motifs-non-realisation")
def api_motifs(u: dict = Depends(utilisateur_courant)):
    return [{"code": c, "libelle": l} for c, l in technicien.MOTIFS_NON_REALISATION.items()]


@app.post("/api/planning/{planning_id}/non-realisee")
def api_non_realisee(planning_id: int, donnees: dict = Body(...),
                     u: dict = Depends(exiger("interventions"))):
    try:
        return technicien.declarer_non_realisee(
            planning_id, donnees.get("motif", ""), donnees.get("commentaire", ""), u["id"])
    except ValueError as e:
        raise HTTPException(400, str(e))


# --------------------------------------------------------------------------- #
# Notifications (§34)
# --------------------------------------------------------------------------- #


@app.get("/api/notifications")
def api_notifications(non_lues: bool = False, u: dict = Depends(utilisateur_courant)):
    return {"notifications": notifications.lister(u, non_lues),
            "non_lues": notifications.nb_non_lues(u)}


@app.post("/api/notifications/{notification_id}/lue")
def api_notification_lue(notification_id: int, u: dict = Depends(utilisateur_courant)):
    notifications.marquer_lue(notification_id, u)
    return {"ok": True}


@app.post("/api/notifications/tout-lu")
def api_notifications_tout_lu(u: dict = Depends(utilisateur_courant)):
    return {"nb": notifications.tout_marquer_lu(u)}


# --------------------------------------------------------------------------- #
# Journal d'audit (§42)
# --------------------------------------------------------------------------- #


@app.get("/api/audit")
def api_audit(type_objet: str | None = None, objet_id: int | None = None,
              utilisateur_id: int | None = None, action: str | None = None,
              debut: str | None = None, fin: str | None = None, limite: int = 200,
              u: dict = Depends(exiger("audit"))):
    sql = ("SELECT h.*, u.nom AS utilisateur_nom FROM historique h"
           " LEFT JOIN utilisateurs u ON u.id = h.utilisateur_id WHERE 1=1")
    params: list = []
    for champ, valeur, operateur in (("h.type_objet", type_objet, "="),
                                     ("h.objet_id", objet_id, "="),
                                     ("h.utilisateur_id", utilisateur_id, "="),
                                     ("h.action", action, "="),
                                     ("date(h.date_evenement)", debut, ">="),
                                     ("date(h.date_evenement)", fin, "<=")):
        if valeur not in (None, ""):
            sql += f" AND {champ} {operateur} ?"
            params.append(valeur)
    sql += " ORDER BY h.date_evenement DESC LIMIT ?"
    params.append(min(limite, 1000))
    return db.query(sql, params)


@app.get("/api/version")
def version():
    return {"application": APP_NAME, "version": APP_VERSION,
            "date": datetime.now().isoformat(timespec="seconds")}


# --------------------------------------------------------------------------- #
# Interface
# --------------------------------------------------------------------------- #


@app.get("/")
def racine():
    return RedirectResponse("/static/index.html")


app.mount("/static", StaticFiles(directory=str(STATIC_DIR), html=True), name="static")
