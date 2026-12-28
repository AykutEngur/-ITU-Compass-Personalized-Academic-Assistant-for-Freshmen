"""Alternative and exception flows of UC-01, UC-08 and UC-09 that had no API test before the 28 Dec audit."""
from uuid import uuid4

from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from tests.helpers import auth


def test_uc01_e1_database_unavailable_on_register(client, monkeypatch):
    email = f"down_{uuid4().hex}@test.com"

    def database_down(self):
        raise OperationalError("INSERT INTO users", {}, Exception("database is down"))

    monkeypatch.setattr(Session, "commit", database_down)
    r = client.post("/api/auth/register", json={"display_name": "Test Student", "email": email, "password": "Secret123"})
    monkeypatch.undo()
    assert r.status_code == 503
    assert "temporarily unavailable" in r.json()["detail"]
    # No account exists after the failed insert.
    assert client.post("/api/auth/login", json={"email": email, "password": "Secret123"}).status_code == 401


def test_uc08_a2_no_completed_courses(client, ise_student):
    token = ise_student()
    data = client.get("/api/graduation", headers=auth(token)).json()
    assert data["earned_credits"] == 0
    assert data["completion_percent"] == 0
    assert data["all_requirements_met"] is False
    assert data["required_remaining"] and data["required_completed"] == []


def test_uc09_a3_save_a_faculty_match(client, ise_student):
    token = ise_student()
    top = client.post("/api/supervisors/match", headers=auth(token),
                      json={"query": "machine learning for student data mining"}).json()["results"][0]
    r = client.post("/api/saved-items", headers=auth(token),
                    json={"item_type": "FACULTY_MATCH", "title": top["name"], "data": top})
    assert r.status_code == 201 and r.json()["item_type"] == "FACULTY_MATCH"
    saved = client.get("/api/saved-items", headers=auth(token)).json()
    assert [item["title"] for item in saved] == [top["name"]]
