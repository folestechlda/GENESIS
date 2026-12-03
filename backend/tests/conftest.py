import os
import sys
import subprocess
from pathlib import Path
import os
os.environ["TESTING"] = "1"

import os
os.environ["MASTER_DATABASE_URL"] = "sqlite:///./test_master.db"

import pytest
from fastapi.testclient import TestClient
BACKEND_DIR = Path(__file__).resolve().parent.parent

os.environ["SECRET_KEY"] = "test-secret-key-nao-usar-em-producao"
os.environ["INITIAL_ADMIN_USERNAME"] = "admin"
os.environ["INITIAL_ADMIN_PASSWORD"] = "admin-test-password"
os.environ["DATABASE_URL"] = "sqlite:///./test_genesis.db"

BACKEND_DIR = Path(__file__).resolve().parent.parent

for _f in (
    "test_genesis.db", "test_genesis.db-journal",
    "test_master.db", "test_master.db-journal",
):
    p = BACKEND_DIR / _f
    if p.exists():
        try:
            p.unlink()
        except OSError:
            pass


subprocess.run(
    [sys.executable, "-m", "alembic", "upgrade", "head"],
    cwd=str(BACKEND_DIR),
    check=True,
    capture_output=True,
    text=True,
    env=os.environ.copy(),
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def admin_token(client):
    r = client.post(
        "/api/auth/login",
        data={"username": "admin", "password": "admin-test-password"},
    )
    assert r.status_code == 200, r.text
    return r.json()["access_token"]


@pytest.fixture
def auth_headers(admin_token):
    return {"Authorization": f"Bearer {admin_token}"}