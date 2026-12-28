from tests.helpers import auth


def add(client, token, code, semester, grade, retake=False):
    return client.post("/api/profile/courses", headers=auth(token),
                       json={"course_code": code, "semester": semester, "letter_grade": grade, "confirm_retake": retake})


def test_needs_curriculum_first(client, make_student):
    _, token = make_student()
    assert add(client, token, "MAT 103E", "2024 Fall", "BB").status_code == 409


def test_add_edit_remove(client, ise_student):
    token = ise_student()
    r = add(client, token, "mat 103e", "2024 Fall", "bb")
    assert r.status_code == 201
    record = r.json()[0]
    assert record["course_code"] == "MAT 103E" and record["letter_grade"] == "BB" and record["status"] == "Passed"

    r = client.put(f"/api/profile/courses/{record['record_id']}", headers=auth(token),
                   json={"course_code": "MAT 103E", "semester": "2024 Fall", "letter_grade": "AA"})
    assert r.json()[0]["letter_grade"] == "AA"

    r = client.delete(f"/api/profile/courses/{record['record_id']}", headers=auth(token))
    assert r.json() == []


def test_invalid_course_grade_and_semester(client, ise_student):
    token = ise_student()
    r = add(client, token, "XYZ 999", "2024 Fall", "BB")
    assert r.status_code == 422 and r.json()["detail"]["field"] == "course_code"
    r = add(client, token, "MAT 103E", "2024 Fall", "XY")
    assert r.status_code == 422 and r.json()["detail"]["field"] == "letter_grade"
    r = add(client, token, "MAT 103E", "Fall 2024", "BB")
    assert r.status_code == 422 and r.json()["detail"]["field"] == "semester"
    r = add(client, token, "MAT 103E", "2022 Fall", "BB")
    assert r.status_code == 422 and r.json()["detail"]["field"] == "semester"


def test_retake_needs_confirmation_and_latest_is_used(client, ise_student):
    token = ise_student()
    assert add(client, token, "PHY 101E", "2024 Fall", "FF").status_code == 201
    r = add(client, token, "PHY 101E", "2025 Spring", "CB")
    assert r.status_code == 409 and r.json()["detail"]["needs_retake_confirmation"]
    r = add(client, token, "PHY 101E", "2025 Spring", "CB", retake=True)
    records = r.json()
    assert len(records) == 2
    assert records[1]["status"] == "Passed · latest attempt" and records[1]["is_latest"]
    assert records[0]["status"] == "Not passed"
    elig = client.get("/api/planner/eligibility/PHY 102E", headers=auth(token)).json()
    assert elig["eligible"] is True


def test_records_are_private(client, ise_student):
    a = ise_student()
    b = ise_student()
    record = add(client, a, "MAT 103E", "2024 Fall", "BB").json()[0]
    assert client.get("/api/profile/courses", headers=auth(b)).json() == []
    assert client.delete(f"/api/profile/courses/{record['record_id']}", headers=auth(b)).status_code == 404
