"""Accès à la base de données SQLite."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any, Iterable

from app.config import DB_PATH, ensure_dirs

SCHEMA_PATH = Path(__file__).with_name("schema.sql")

_connection: sqlite3.Connection | None = None


def get_connection() -> sqlite3.Connection:
    """Connexion unique (mode local mono-poste)."""
    global _connection
    if _connection is None:
        ensure_dirs()
        _connection = sqlite3.connect(DB_PATH, check_same_thread=False)
        _connection.row_factory = sqlite3.Row
        _connection.execute("PRAGMA foreign_keys = ON")
        _connection.execute("PRAGMA journal_mode = WAL")
    return _connection


def close_connection() -> None:
    global _connection
    if _connection is not None:
        _connection.close()
        _connection = None


def init_db() -> None:
    conn = get_connection()
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    conn.commit()
    _migrer()
    _creer_donnees_initiales()


def _migrer() -> None:
    """Migrations légères : ajout des colonnes manquantes sur une base existante."""
    ajouts = {
        "etapes": [("mesure_limite_type", "TEXT DEFAULT 'min'")],
        "machines": [("code", "TEXT"), ("designation", "TEXT"), ("localisation", "TEXT"),
                     ("fabricant", "TEXT"),
                     ("criticite", "TEXT NOT NULL DEFAULT 'normale'")],
        "taches": [("code_gamme", "TEXT"), ("nb_intervenants", "INTEGER NOT NULL DEFAULT 1"),
                   ("competence", "TEXT"), ("frequence_interne_valeur", "REAL"),
                   ("frequence_interne_unite", "TEXT"), ("duree_interne", "INTEGER"),
                   ("jour_prefere", "TEXT"), ("regle_interne", "TEXT"),
                   ("justification", "TEXT")],
        "planning": [("date_initiale", "TEXT"), ("motif_report", "TEXT"),
                     ("reporte_par", "INTEGER"), ("date_report", "TEXT"),
                     ("arret_id", "INTEGER"), ("ordre_travail_id", "INTEGER")],
        "pieces_jointes": [("categorie", "TEXT NOT NULL DEFAULT 'autre'")],
        "utilisateurs": [("matricule", "TEXT"), ("service", "TEXT"), ("atelier", "TEXT"),
                         ("habilitations", "TEXT"),
                         ("disponibilite", "TEXT NOT NULL DEFAULT 'disponible'")],
        "interventions": [("motif_non_realisation", "TEXT"),
                          ("commentaire_non_realisation", "TEXT")],
        "checklist_resultats": [("motif_non_realisation", "TEXT"), ("date_validation", "TEXT"),
                                ("validee_par", "INTEGER")],
    }
    ajouts["planning"] = ajouts["planning"] + [("motif_non_realisation", "TEXT"),
                                               ("commentaire_non_realisation", "TEXT")]
    ajouts["machines"] = ajouts["machines"] + [("actif", "INTEGER NOT NULL DEFAULT 1")]
    for table, colonnes in list(ajouts.items()):
        existantes = {r["name"] for r in query(f"PRAGMA table_info({table})")}
        if not existantes:
            continue
        for nom, definition in colonnes:
            if nom not in existantes:
                execute(f"ALTER TABLE {table} ADD COLUMN {nom} {definition}")
    # Code de gamme pour les tâches existantes (GM-0047 à partir du n° de fiche)
    for t in query("SELECT id, numero_fiche FROM taches WHERE code_gamme IS NULL"):
        execute("UPDATE taches SET code_gamme = ? WHERE id = ?",
                (code_gamme(t["id"], t.get("numero_fiche")), t["id"]))
    # Date initiale des occurrences déjà planifiées (traçabilité des reports)
    execute("UPDATE planning SET date_initiale = date_prevue WHERE date_initiale IS NULL")
    # Harmonisation du vocabulaire de criticité et de gravité (§5, §27)
    execute("UPDATE machines SET criticite = 'haute' WHERE criticite = 'importante'")
    execute("UPDATE machines SET criticite = 'moyenne' WHERE criticite = 'normale'")
    execute("UPDATE anomalies SET gravite = 'haute' WHERE gravite = 'majeure'")
    execute("UPDATE anomalies SET gravite = 'faible' WHERE gravite = 'mineure'")


def code_gamme(tache_id: int, numero_fiche: str | None = None) -> str:
    """Code d'une gamme de maintenance : GM-0047 (n° de fiche) ou GM-I0012 (interne)."""
    if numero_fiche and str(numero_fiche).strip().isdigit():
        return f"GM-{int(numero_fiche):04d}"
    return f"GM-I{int(tache_id):04d}"


def query(sql: str, params: Iterable[Any] = ()) -> list[dict]:
    cur = get_connection().execute(sql, tuple(params))
    return [dict(r) for r in cur.fetchall()]


def query_one(sql: str, params: Iterable[Any] = ()) -> dict | None:
    rows = query(sql, params)
    return rows[0] if rows else None


def execute(sql: str, params: Iterable[Any] = ()) -> int:
    conn = get_connection()
    cur = conn.execute(sql, tuple(params))
    conn.commit()
    return cur.lastrowid if cur.lastrowid is not None else cur.rowcount


def executemany(sql: str, seq: Iterable[Iterable[Any]]) -> None:
    conn = get_connection()
    conn.executemany(sql, [tuple(p) for p in seq])
    conn.commit()


def journaliser(type_objet: str, objet_id: int | None, action: str,
                details: str = "", utilisateur_id: int | None = None) -> None:
    execute(
        "INSERT INTO historique (utilisateur_id, type_objet, objet_id, action, details)"
        " VALUES (?,?,?,?,?)",
        (utilisateur_id, type_objet, objet_id, action, details),
    )


def _creer_donnees_initiales() -> None:
    from app.database.securite import hacher_mot_de_passe

    if query_one("SELECT id FROM utilisateurs LIMIT 1") is None:
        execute(
            "INSERT INTO utilisateurs (nom, identifiant, mot_de_passe, role) VALUES (?,?,?,?)",
            ("Administrateur", "admin", hacher_mot_de_passe("admin"), "administrateur"),
        )
    defauts = {
        "alerte_jours_avance": "7",
        "alerte_compteur_avance": "50",
        "sauvegarde_auto": "quotidienne",
        "societe": "",
    }
    for cle, valeur in defauts.items():
        execute("INSERT OR IGNORE INTO parametres (cle, valeur) VALUES (?,?)", (cle, valeur))
