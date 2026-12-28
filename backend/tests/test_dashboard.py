from tests.helpers import auth, login, CAN


def test_dashboard_shows_own_data(client):
    token = login(client, *CAN)
    data = client.get("/api/dashboard", headers=auth(token)).json()
    assert data["display_name"] == "Can Demir"
    assert data["progress"]["completion_percent"] == 64
    titles = [e["title"] for e in data["events"]]
    assert "Fall 2026 midterm week" not in titles
    assert "Spring 2027 course registration" in titles


def test_saved_items_add_and_remove(client, ise_student):
    token = ise_student()
    other = ise_student()
    r = client.post("/api/saved-items", headers=auth(token), json={"item_type": "ANSWER", "title": "Probation rule", "data": {"text": "20 credits"}})
    assert r.status_code == 201
    item = r.json()
    assert client.get("/api/dashboard", headers=auth(token)).json()["saved_items"][0]["title"] == "Probation rule"
    assert client.get("/api/saved-items", headers=auth(other)).json() == []
    assert client.delete(f"/api/saved-items/{item['saved_item_id']}", headers=auth(other)).status_code == 404
    assert client.delete(f"/api/saved-items/{item['saved_item_id']}", headers=auth(token)).status_code == 204
    assert client.get("/api/saved-items", headers=auth(token)).json() == []


def test_answer_is_saved_once_and_only_by_its_owner(client, ise_student):
    token = login(client, *CAN)
    r = client.post("/api/assistant/ask", headers=auth(token), json={"question": "When do fall final exams start?"}).json()
    item = {"item_type": "ANSWER", "title": "Final exams", "data": {"message_id": r["reply"]["message_id"], "conversation_id": r["conversation_id"]}}
    first = client.post("/api/saved-items", headers=auth(token), json=item)
    second = client.post("/api/saved-items", headers=auth(token), json=item)
    assert first.status_code == 201 and second.status_code == 200
    assert first.json()["saved_item_id"] == second.json()["saved_item_id"]
    assert client.post("/api/saved-items", headers=auth(ise_student()), json=item).status_code == 404


def test_progress_widget_error_keeps_other_widgets(client, monkeypatch):
    from app.routers import dashboard as dashboard_router

    def broken(*args):
        raise RuntimeError("rule engine failed")

    monkeypatch.setattr(dashboard_router, "graduation_progress", broken)
    data = client.get("/api/dashboard", headers=auth(login(client, *CAN))).json()
    assert data["progress"] is None and data["progress_error"]
    assert data["events"] and "recent_conversations" in data


def test_unknown_saved_item_type(client, ise_student):
    token = ise_student()
    r = client.post("/api/saved-items", headers=auth(token), json={"item_type": "PHOTO", "title": "x", "data": {}})
    assert r.status_code == 422
