import os
from uuid import uuid4
import shutil
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TMP = tempfile.mkdtemp(prefix="itu_compass_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{TMP}/test.db"
os.environ["JWT_SECRET"] = "test-secret-key-for-itu-compass-tests"
os.environ["STORAGE_DIR"] = os.path.join(TMP, "storage")
os.environ.pop("RELEASE_SHA", None)
os.environ.pop("RENDER_GIT_COMMIT", None)
os.environ["COMPASS_FIXTURES"] = "1"
os.environ["LLM_API_URL"] = ""
os.environ["LLM_STRUCTURED"] = "0"
os.environ["EMBEDDING_API_URL"] = ""

import pytest
from fastapi.testclient import TestClient

from app.main import app
from scripts.seed_demo import run as seed_demo

seed_demo()


@pytest.fixture
def client():
    return TestClient(app)


@pytest.fixture
def make_student(client):

    def make(password="Secret123"):
        email = f"student_{uuid4().hex}@test.com"
        r = client.post("/api/auth/register", json={"display_name": "Test Student", "email": email, "password": password})
        assert r.status_code == 201
        login = client.post("/api/auth/login", json={"email": email, "password": password})
        assert login.status_code == 200
        return email, login.json()["access_token"]

    return make


@pytest.fixture
def ise_student(client, make_student):
    def make(entry_year=2024):
        email, token = make_student()
        deps = client.get("/api/departments", headers={"Authorization": f"Bearer {token}"}).json()
        ise = [d for d in deps if d["code"] == "ISE"][0]["department_id"]
        r = client.put("/api/profile", json={"department_id": ise, "entry_year": entry_year, "class_level": 2},
                       headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200
        return token

    return make


def pytest_sessionfinish(session, exitstatus):
    shutil.rmtree(TMP, ignore_errors=True)
