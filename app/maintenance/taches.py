"""Gestion des tâches de maintenance (création, validation, checklists types)."""
from __future__ import annotations

from app.database import db
from app.maintenance.frequences import Frequence, analyser_frequence

CHAMPS_TACHE = (
    "machine_id", "manuel_id", "numero_fiche", "code_gamme", "nom", "type_maintenance",
    "categorie", "frequence_type", "frequence_valeur", "frequence_unite", "frequence_texte",
    "condition_declenchement", "compteur_id", "duree_prevue", "nb_intervenants",
    "competence", "etat_machine_requis", "materiel", "epi", "personnel", "instructions",
    "consigne_securite", "securite_obligatoire", "priorite", "page_source", "statut",
    "origine", "derniere_execution", "derniere_valeur_compteur",
    # Règle interne de l'entreprise (§41), distincte de la donnée constructeur
    "frequence_interne_valeur", "frequence_interne_unite", "duree_interne", "jour_prefere",
    "regle_interne", "justification",
)


def creer_tache(donnees: dict, etapes: list | None = None,
                utilisateur_id: int | None = None) -> int:
    valeurs = {c: donnees.get(c) for c in CHAMPS_TACHE if c in donnees}
    valeurs.setdefault("statut", "proposee")
    valeurs.setdefault("categorie", "preventive")
    if not valeurs.get("frequence_type"):
        f = analyser_frequence(donnees.get("frequence_texte", ""))
        valeurs.update(
            frequence_type=f.type, frequence_valeur=f.valeur,
            frequence_unite=f.unite, condition_declenchement=f.condition,
        )
    colonnes = ", ".join(valeurs)
    marques = ", ".join("?" for _ in valeurs)
    tache_id = db.execute(
        f"INSERT INTO taches ({colonnes}) VALUES ({marques})", list(valeurs.values())
    )
    if not valeurs.get("code_gamme"):
        db.execute("UPDATE taches SET code_gamme = ? WHERE id = ?",
                   (db.code_gamme(tache_id, valeurs.get("numero_fiche")), tache_id))
    if etapes:
        enregistrer_etapes(tache_id, etapes)
    db.journaliser("tache", tache_id, "creation", valeurs.get("nom", ""), utilisateur_id)
    return tache_id


def enregistrer_etapes(tache_id: int, etapes: list) -> None:
    db.execute("DELETE FROM etapes WHERE tache_id = ?", (tache_id,))
    lignes = []
    for i, etape in enumerate(etapes, start=1):
        if isinstance(etape, str):
            lignes.append((tache_id, i, etape, None, None, None, None, None, "min"))
        else:
            lignes.append((
                tache_id, etape.get("ordre", i), etape.get("description", ""),
                etape.get("mesure_nom"), etape.get("mesure_unite"),
                etape.get("mesure_min"), etape.get("mesure_max"), etape.get("mesure_limite"),
                etape.get("mesure_limite_type") or "min",
            ))
    if lignes:
        db.executemany(
            "INSERT INTO etapes (tache_id, ordre, description, mesure_nom, mesure_unite,"
            " mesure_min, mesure_max, mesure_limite, mesure_limite_type)"
            " VALUES (?,?,?,?,?,?,?,?,?)", lignes
        )


LIBELLES_CHAMPS = {
    "nom": "libellé", "frequence_valeur": "fréquence (constructeur)",
    "frequence_unite": "unité de fréquence", "duree_prevue": "durée constructeur",
    "duree_interne": "durée retenue (interne)", "frequence_interne_valeur":
    "fréquence interne", "frequence_interne_unite": "unité de fréquence interne",
    "jour_prefere": "jour de réalisation", "regle_interne": "règle interne",
    "competence": "compétence requise", "nb_intervenants": "nombre d'intervenants",
    "priorite": "priorité", "materiel": "matériel", "epi": "EPI",
    "consigne_securite": "consigne de sécurité", "instructions": "procédure",
}


def modifier_tache(tache_id: int, donnees: dict, etapes: list | None = None,
                   utilisateur_id: int | None = None) -> None:
    """Modifie une gamme en journalisant précisément ce qui change (§48)."""
    avant = db.query_one("SELECT * FROM taches WHERE id = ?", (tache_id,)) or {}
    valeurs = {c: donnees[c] for c in CHAMPS_TACHE if c in donnees}
    changements = []
    for champ, nouvelle in valeurs.items():
        ancienne = avant.get(champ)
        if str(ancienne or "") != str(nouvelle or ""):
            libelle = LIBELLES_CHAMPS.get(champ, champ)
            changements.append(f"{libelle} : « {ancienne if ancienne not in (None, '') else '—'} »"
                               f" → « {nouvelle if nouvelle not in (None, '') else '—'} »")
    if valeurs:
        set_clause = ", ".join(f"{c} = ?" for c in valeurs)
        db.execute(f"UPDATE taches SET {set_clause} WHERE id = ?",
                   [*valeurs.values(), tache_id])
    if etapes is not None:
        enregistrer_etapes(tache_id, etapes)
        changements.append(f"procédure : {len(etapes)} étape(s)")
    details = " ; ".join(changements)
    if donnees.get("justification"):
        details += f" — justification : {donnees['justification']}"
    db.journaliser("tache", tache_id, "modification", details, utilisateur_id)


def valider_tache(tache_id: int, utilisateur_id: int | None = None) -> None:
    db.execute(
        "UPDATE taches SET statut='validee', validee_par=?, date_validation=datetime('now')"
        " WHERE id = ?", (utilisateur_id, tache_id)
    )
    db.journaliser("tache", tache_id, "validation", "", utilisateur_id)


def refuser_tache(tache_id: int, utilisateur_id: int | None = None) -> None:
    db.execute("UPDATE taches SET statut='refusee' WHERE id = ?", (tache_id,))
    db.journaliser("tache", tache_id, "refus", "", utilisateur_id)


def supprimer_tache(tache_id: int, utilisateur_id: int | None = None) -> None:
    db.execute("DELETE FROM taches WHERE id = ?", (tache_id,))
    db.journaliser("tache", tache_id, "suppression", "", utilisateur_id)


def fusionner_taches(cible_id: int, sources: list[int], utilisateur_id: int | None = None) -> None:
    """Fusionne des tâches proposées : les étapes des sources sont reprises."""
    cible = db.query_one("SELECT * FROM taches WHERE id = ?", (cible_id,))
    if not cible:
        raise ValueError("Tâche cible introuvable")
    etapes = [e["description"] for e in
              db.query("SELECT description FROM etapes WHERE tache_id=? ORDER BY ordre", (cible_id,))]
    instructions = [cible.get("instructions") or ""]
    for src in sources:
        if src == cible_id:
            continue
        t = db.query_one("SELECT * FROM taches WHERE id = ?", (src,))
        if not t:
            continue
        instructions.append(t.get("instructions") or "")
        etapes += [e["description"] for e in db.query(
            "SELECT description FROM etapes WHERE tache_id=? ORDER BY ordre", (src,))]
        db.execute("DELETE FROM taches WHERE id = ?", (src,))
    vues, uniques = set(), []
    for e in etapes:
        if e.lower() not in vues:
            vues.add(e.lower())
            uniques.append(e)
    db.execute("UPDATE taches SET instructions = ? WHERE id = ?",
               ("\n".join(i for i in instructions if i).strip(), cible_id))
    enregistrer_etapes(cible_id, uniques)
    db.journaliser("tache", cible_id, "fusion", f"sources={sources}", utilisateur_id)


def get_tache(tache_id: int) -> dict | None:
    tache = db.query_one(
        "SELECT t.*, m.nom AS machine_nom, man.nom AS manuel_nom, man.fichier AS manuel_fichier"
        " FROM taches t LEFT JOIN machines m ON m.id = t.machine_id"
        " LEFT JOIN manuels man ON man.id = t.manuel_id WHERE t.id = ?", (tache_id,))
    if tache:
        tache["etapes"] = db.query(
            "SELECT * FROM etapes WHERE tache_id = ? ORDER BY ordre", (tache_id,))
        tache["frequence_libelle"] = Frequence(
            tache["frequence_type"], tache["frequence_valeur"], tache["frequence_unite"],
            tache["condition_declenchement"], tache["frequence_texte"] or "").libelle()
    return tache


def lister_taches(machine_id: int | None = None, statut: str | None = None) -> list[dict]:
    sql = ("SELECT t.*, m.nom AS machine_nom FROM taches t"
           " LEFT JOIN machines m ON m.id = t.machine_id WHERE 1=1")
    params: list = []
    if machine_id:
        sql += " AND t.machine_id = ?"
        params.append(machine_id)
    if statut:
        sql += " AND t.statut = ?"
        params.append(statut)
    sql += " ORDER BY CAST(COALESCE(t.numero_fiche,'999999') AS INTEGER), t.id"
    taches = db.query(sql, params)
    for t in taches:
        t["frequence_libelle"] = Frequence(
            t["frequence_type"], t["frequence_valeur"], t["frequence_unite"],
            t["condition_declenchement"], t["frequence_texte"] or "").libelle()
    return taches
