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
    }
    for table, colonnes in ajouts.items():
        existantes = {r["name"] for r in query(f"PRAGMA table_info({table})")}
        for nom, definition in colonnes:
            if nom not in existantes:
                execute(f"ALTER TABLE {table} ADD COLUMN {nom} {definition}")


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
