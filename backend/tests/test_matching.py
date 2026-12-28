from tests.helpers import auth, login, CAN, admin_token


def test_ranking_and_card_fields(client):
    data = client.post("/api/supervisors/match", headers=auth(login(client, *CAN)),
                       json={"query": "machine learning for student data mining"}).json()
    results = data["results"]
    assert results[0]["name"] == "Ayla Demirtas (sample)"
    scores = [r["score"] for r in results]
    assert scores == sorted(scores, reverse=True)
    top = results[0]
    assert top["matched_areas"] and top["related_work"] and top["official_url"] and top["last_verified_at"]
    assert "advisory" in data["notice"]
    assert all("contact" not in key and "apply" not in key for key in top)


def test_no_match(client):
    data = client.post("/api/supervisors/match", headers=auth(login(client, *CAN)), json={"query": "ancient pottery restoration"}).json()
    assert data["results"] == [] and "No relevant" in data["message"]


def test_faculty_without_url_rejected(client):
    r = client.post("/api/admin/faculty", headers=auth(admin_token(client)),
                    json={"name": "No Link", "title": "Dr.", "department_code": "ISE", "research_areas": "testing", "last_verified_at": "2026-12-01"})
    assert r.status_code == 422 and "URL" in r.json()["detail"]


def test_new_faculty_appears_in_matching(client):
    admin = admin_token(client)
    r = client.post("/api/admin/faculty", headers=auth(admin), json={
        "name": "Test Person (sample)", "title": "prof dr", "department_code": "ise",
        "research_areas": "quantum computing; cryptography", "publications": ["Research on quantum computing; cryptography"], "official_url": "https://example.edu/test-person",
        "last_verified_at": "05.12.2026"})
    assert r.status_code == 201
    assert r.json()["title"] == "Prof. Dr." and r.json()["department_code"] == "ISE"
    data = client.post("/api/supervisors/match", headers=auth(login(client, *CAN)), json={"query": "quantum cryptography"}).json()
    assert data["results"][0]["name"] == "Test Person (sample)"
