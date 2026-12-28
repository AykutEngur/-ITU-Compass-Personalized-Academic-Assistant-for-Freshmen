from tests.helpers import auth


def departments(client, token):
    return {d["code"]: d["department_id"] for d in client.get("/api/departments", headers=auth(token)).json()}


def test_new_profile_is_incomplete(client, make_student):
    _, token = make_student()
    r = client.get("/api/profile", headers=auth(token))
    assert r.status_code == 200
    body = r.json()
    assert body["is_complete"] is False
    assert body["department"] is None
    assert "complete your profile" in body["notice"]


def test_save_profile_and_reload(client, make_student):
    _, token = make_student()
    ise = departments(client, token)["ISE"]
    data = {"department_id": ise, "entry_year": 2024, "class_level": 3, "research_interests": "data analytics, AI in education"}
    r = client.put("/api/profile", json=data, headers=auth(token))
    assert r.status_code == 200
    again = client.get("/api/profile", headers=auth(token)).json()
    assert again["department"]["code"] == "ISE"
    assert again["entry_year"] == 2024
    assert again["class_level"] == 3
    assert again["research_interests"] == "data analytics, AI in education"
    assert again["curriculum"]["entry_year_from"] == 2024
    assert again["curriculum"]["entry_year_to"] == 2025
    assert again["is_complete"] is True
    assert again["notice"] is None


def test_open_ended_curriculum(client, make_student):
    _, token = make_student()
    ise = departments(client, token)["ISE"]
    r = client.put("/api/profile", json={"department_id": ise, "entry_year": 2026, "class_level": 1}, headers=auth(token))
    assert r.json()["curriculum"]["entry_year_from"] == 2026
    assert r.json()["curriculum"]["entry_year_to"] is None


def test_unknown_department_rejected(client, make_student):
    _, token = make_student()
    r = client.put("/api/profile", json={"department_id": 9999, "entry_year": 2024, "class_level": 1}, headers=auth(token))
    assert r.status_code == 422


def test_invalid_year_and_class(client, make_student):
    _, token = make_student()
    ise = departments(client, token)["ISE"]
    r = client.put("/api/profile", json={"department_id": ise, "entry_year": 1990, "class_level": 7}, headers=auth(token))
    assert r.status_code == 422
    assert "entry_year" in r.json()["errors"] and "class_level" in r.json()["errors"]


def test_no_curriculum_notice(client, make_student):
    _, token = make_student()
    blg = departments(client, token)["BLG"]
    r = client.put("/api/profile", json={"department_id": blg, "entry_year": 2024, "class_level": 2}, headers=auth(token))
    assert r.status_code == 200
    assert r.json()["curriculum"] is None
    assert "no supported curriculum" in r.json()["notice"]


def test_profiles_are_private(client, make_student):
    _, token_a = make_student()
    _, token_b = make_student()
    ise = departments(client, token_a)["ISE"]
    client.put("/api/profile", json={"department_id": ise, "entry_year": 2024, "class_level": 3, "research_interests": "secret topic"}, headers=auth(token_a))
    b = client.get("/api/profile", headers=auth(token_b)).json()
    assert b["research_interests"] is None
    assert b["department"] is None
