from tests.helpers import auth, login, CAN


def test_sc01_new_freshman_journey(client):
    r = client.post("/api/auth/register", json={"display_name": "New Freshman", "email": "freshman@test.com", "password": "Freshman26"})
    assert r.status_code == 201
    token = login(client, "freshman@test.com", "Freshman26")
    first = client.post("/api/assistant/ask", headers=auth(token), json={"question": "What is the attendance requirement?"}).json()
    assert first["reply"]["evidence_status"] == "PROFILE_INCOMPLETE"
    assert first["stored"] is False

    deps = client.get("/api/departments", headers=auth(token)).json()
    ise = [d for d in deps if d["code"] == "ISE"][0]["department_id"]
    profile = client.put("/api/profile", headers=auth(token), json={"department_id": ise, "entry_year": 2026, "class_level": 1}).json()
    assert profile["curriculum"]["entry_year_from"] == 2026

    answer = client.post("/api/assistant/ask", headers=auth(token), json={"question": "What is the attendance requirement?"}).json()
    assert answer["reply"]["evidence_status"] == "SUPPORTED"

    guidance = client.get("/api/planner/guidance", headers=auth(token)).json()
    first_semester = {c["course_code"] for items in guidance["eligible"].values() for c in items if c["semester"] == 1}
    assert {"MAT 103E", "PHY 101E", "ISE 101"} <= first_semester

    dash = client.get("/api/dashboard", headers=auth(token)).json()
    assert dash["progress"]["completion_percent"] == 0
    assert len(dash["recent_conversations"]) == 1  # the question asked with an incomplete profile was not stored


def test_sc_conversation_survives_logout(client):
    token = login(client, *CAN)
    cid = client.post("/api/assistant/ask", headers=auth(token), json={"question": "When do fall final exams start?"}).json()["conversation_id"]
    client.post("/api/auth/logout", headers=auth(token))
    assert client.get("/api/conversations", headers=auth(token)).status_code == 401
    token = login(client, *CAN)
    ids = [c["conversation_id"] for c in client.get("/api/conversations", headers=auth(token)).json()]
    assert cid in ids
    messages = client.get(f"/api/conversations/{cid}", headers=auth(token)).json()["messages"]
    assert messages[0]["sender"] == "STUDENT" and messages[1]["citations"]


def test_sc_plan_save_and_dashboard(client, ise_student):
    token = ise_student()
    plan = client.get("/api/planner/guidance", headers=auth(token)).json()
    r = client.post("/api/saved-items", headers=auth(token), json={"item_type": "COURSE_PLAN", "title": "Next semester plan", "data": plan})
    assert r.status_code == 201
    dash = client.get("/api/dashboard", headers=auth(token)).json()
    assert dash["saved_items"][0]["item_type"] == "COURSE_PLAN"
