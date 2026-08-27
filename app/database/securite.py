"""Sécurité : hachage des mots de passe et gestion des rôles."""
from __future__ import annotations

import hashlib
import hmac
import os

ITERATIONS = 120_000

ROLES = ("administrateur", "responsable", "intervenant")

# Droits par rôle (préfixe de permission)
PERMISSIONS = {
    "administrateur": {"*"},
    "responsable": {
        "machines", "manuels", "taches", "planning", "interventions",
        "anomalies", "rapports", "compteurs", "alertes", "recherche",
        # Bureau des méthodes
        "arrets", "ordres_travail", "charge", "competences", "kpi", "pannes", "pieces",
        "audit", "notifications",
    },
    "intervenant": {"interventions", "anomalies", "planning:lecture", "recherche",
                    "ordres_travail:lecture", "pannes", "notifications"},
}


def hacher_mot_de_passe(mot_de_passe: str) -> str:
    sel = os.urandom(16)
    dk = hashlib.pbkdf2_hmac("sha256", mot_de_passe.encode("utf-8"), sel, ITERATIONS)
    return f"pbkdf2_sha256${ITERATIONS}${sel.hex()}${dk.hex()}"


def verifier_mot_de_passe(mot_de_passe: str, empreinte: str) -> bool:
    try:
        algo, iters, sel_hex, hash_hex = empreinte.split("$")
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac(
            "sha256", mot_de_passe.encode("utf-8"), bytes.fromhex(sel_hex), int(iters)
        )
        return hmac.compare_digest(dk.hex(), hash_hex)
    except Exception:
        return False


def a_le_droit(role: str, permission: str) -> bool:
    droits = PERMISSIONS.get(role, set())
    if "*" in droits:
        return True
    return permission in droits or permission.split(":")[0] in droits
