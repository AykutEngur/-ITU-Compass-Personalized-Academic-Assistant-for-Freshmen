from app.main import app
from tests.helpers import auth, login, CAN

PUBLIC = {"/api/auth/register", "/api/auth/login", "/api/health"}


def fill(path):
    parts = []
    for part in path.split("/"):
        if part.startswith("{") and part.endswith("_id}"):
            parts.append("1")
        elif part == "{course_code}":
            parts.append("MAT%20103E")
        else:
            parts.append(part)
    return "/".join(parts)


def test_health_reports_database(client):
    r = client.get("/api/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "api": "ok", "database": "ok"}


def test_every_route_is_protected(client):
    paths = app.openapi()["paths"]
    checked = 0
    for path, methods in paths.items():
        if path in PUBLIC or not path.startswith("/api"):
            continue
        for method in methods:
            r = client.request(method.upper(), fill(path))
            assert r.status_code == 401, f"{method.upper()} {path} returned {r.status_code} without a token"
            checked += 1
    assert checked > 30


def test_modules_work_together_for_can(client):
    token = login(client, *CAN)
    profile = client.get("/api/profile", headers=auth(token)).json()
    courses = client.get("/api/profile/courses", headers=auth(token)).json()
    graduation = client.get("/api/graduation", headers=auth(token)).json()
    dashboard = client.get("/api/dashboard", headers=auth(token)).json()
    assert profile["curriculum"]["department_code"] == "ISE"
    assert len(courses) == 19
    assert dashboard["progress"]["earned_credits"] == graduation["earned_credits"]


def test_release_openapi_matches_server():
    import json
    from pathlib import Path
    contract = Path(__file__).resolve().parents[2] / "docs" / "openapi.json"
    assert json.loads(contract.read_text(encoding="utf-8")) == app.openapi()
