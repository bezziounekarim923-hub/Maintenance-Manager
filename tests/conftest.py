import os
import tempfile
from pathlib import Path

import pytest

# Base de test isolée : doit être défini avant l'import des modules applicatifs
_TMP = Path(tempfile.mkdtemp(prefix="mm_tests_"))
os.environ["MM_DATA_DIR"] = str(_TMP)


@pytest.fixture(scope="session", autouse=True)
def base_de_donnees():
    from app.database import db
    db.init_db()
    yield
    db.close_connection()


@pytest.fixture()
def client():
    from fastapi.testclient import TestClient
    from app.api.serveur import app

    with TestClient(app) as c:
        c.post("/api/connexion", json={"identifiant": "admin", "mot_de_passe": "admin"})
        yield c


@pytest.fixture(scope="session")
def manuel_exemple():
    from outils.generer_manuel_exemple import generer
    return generer(_TMP / "manuel_master_400.pdf")
