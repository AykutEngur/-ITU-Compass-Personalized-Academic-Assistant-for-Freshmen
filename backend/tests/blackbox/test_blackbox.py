"""Black box test cases BB-01 to BB-56 (Test Specification, Section 2.3.2).

The cases are derived from the equivalence classes EC-01 to EC-58 and call the API only through HTTP.
Each case changes one input and keeps the others valid. The pytest parameter ID is the test case ID,
so the output shows for example test_register[BB-07].
"""
from datetime import date

import pymupdf
import pytest

from tests.helpers import CAN, admin_token, auth, login

THIS_YEAR = date.today().year


def pdf_bytes(text):
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_textbox(pymupdf.Rect(50, 50, 550, 800), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def department_id(client, token, code="ISE"):
    return [d for d in client.get("/api/departments", headers=auth(token)).json() if d["code"] == code][0]["department_id"]


# ---------- UC-01 Register account (EC-01 to EC-10) ----------

REGISTER = [
    pytest.param("Elif Kaya", "bb-01@bbtest.com", "Secret123", 201, None, id="BB-01"),
    pytest.param("Al", "bb-02@bbtest.com", "Secret123", 201, None, id="BB-02"),
    pytest.param("   ", "bb-03@bbtest.com", "Secret123", 422, "display_name", id="BB-03"),
    pytest.param("A", "bb-04@bbtest.com", "Secret123", 422, "display_name", id="BB-04"),
    pytest.param("Elif Kaya", "not-an-email", "Secret123", 422, "email", id="BB-05"),
    pytest.param("Elif Kaya", "bb-06@bbtest.com", "Abcdef12", 201, None, id="BB-06"),
    pytest.param("Elif Kaya", "bb-07@bbtest.com", "Abcde12", 422, "password", id="BB-07"),
    pytest.param("Elif Kaya", "bb-08@bbtest.com", "abcdefgh", 422, "password", id="BB-08"),
    pytest.param("Elif Kaya", "bb-09@bbtest.com", "a1" * 36, 201, None, id="BB-09"),
    pytest.param("Elif Kaya", "bb-10@bbtest.com", "a1" * 36 + "b", 422, "password", id="BB-10"),
]


@pytest.mark.parametrize("name, email, password, status, field", REGISTER)
def test_register(client, name, email, password, status, field):
    r = client.post("/api/auth/register", json={"display_name": name, "email": email, "password": password})
    assert r.status_code == status
    if status == 201:
        assert r.json()["role"] == "STUDENT" and r.json()["email"] == email
        assert "access_token" not in r.json()
    else:
        assert field in r.json()["errors"]


def test_bb_11_register_duplicate_email(client):
    data = {"display_name": "Elif Kaya", "email": "bb-11@bbtest.com", "password": "Secret123"}
    assert client.post("/api/auth/register", json=data).status_code == 201
    r = client.post("/api/auth/register", json={**data, "email": "BB-11@BBTEST.COM"})
    assert r.status_code == 409


# ---------- UC-02 Log in (EC-11 to EC-13) ----------

@pytest.mark.parametrize("email, password, status", [
    pytest.param(CAN[0], CAN[1], 200, id="BB-12"),
    pytest.param(CAN[0], "Wrong12345", 401, id="BB-13"),
    pytest.param("nobody@bbtest.com", "Demo12345", 401, id="BB-14"),
])
def test_login(client, email, password, status):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == status
    if status == 200:
        assert r.json()["access_token"] and r.json()["user"]["role"] == "STUDENT"
    else:
        assert r.json()["detail"] == "E-mail or password is incorrect"


# ---------- UC-03 Profile (EC-15 to EC-22) ----------

@pytest.mark.parametrize("change, status, field", [
    pytest.param({}, 200, None, id="BB-15"),
    pytest.param({"department_id": 9999}, 422, None, id="BB-16"),
    pytest.param({"entry_year": 2000}, 200, None, id="BB-17"),
    pytest.param({"entry_year": 1999}, 422, "entry_year", id="BB-18"),
    pytest.param({"entry_year": THIS_YEAR + 1}, 422, "entry_year", id="BB-19"),
    pytest.param({"class_level": 1}, 200, None, id="BB-20"),
    pytest.param({"class_level": 0}, 422, "class_level", id="BB-21"),
    pytest.param({"class_level": 5}, 422, "class_level", id="BB-22"),
])
def test_profile(client, make_student, change, status, field):
    _, token = make_student()
    body = {"department_id": department_id(client, token), "entry_year": 2024, "class_level": 4, **change}
    r = client.put("/api/profile", headers=auth(token), json=body)
    assert r.status_code == status
    if status == 200:
        assert r.json()["entry_year"] == body["entry_year"] and r.json()["class_level"] == body["class_level"]
    elif field:
        assert field in r.json()["errors"]
    else:
        assert r.json()["detail"] == "Please choose a department from the list"


# ---------- UC-03 Completed courses (EC-23 to EC-31) ----------

@pytest.mark.parametrize("record, status, field", [
    pytest.param({"course_code": "MAT 103E", "semester": "2024 Fall", "letter_grade": "BB"}, 201, None, id="BB-23"),
    pytest.param({"course_code": "XYZ 999", "semester": "2024 Fall", "letter_grade": "BB"}, 422, "course_code", id="BB-24"),
    pytest.param({"course_code": "MAT 103E", "semester": "Fall 2024", "letter_grade": "BB"}, 422, "semester", id="BB-25"),
    pytest.param({"course_code": "MAT 103E", "semester": "2023 Fall", "letter_grade": "BB"}, 422, "semester", id="BB-26"),
    pytest.param({"course_code": "MAT 103E", "semester": f"{THIS_YEAR + 1} Spring", "letter_grade": "BB"}, 422, "semester", id="BB-27"),
    pytest.param({"course_code": "MAT 103E", "semester": "2024 Fall", "letter_grade": "XY"}, 422, "letter_grade", id="BB-28"),
    pytest.param({"course_code": "PHY 101E", "semester": "2024 Fall", "letter_grade": "VF"}, 201, None, id="BB-29"),
])
def test_completed_course(client, ise_student, record, status, field):
    token = ise_student(entry_year=2024)
    r = client.post("/api/profile/courses", headers=auth(token), json=record)
    assert r.status_code == status
    if status == 201:
        saved = r.json()[0]
        assert saved["course_code"] == record["course_code"] and saved["letter_grade"] == record["letter_grade"]
    else:
        assert r.json()["detail"]["field"] == field
        assert client.get("/api/profile/courses", headers=auth(token)).json() == []


# ---------- UC-04 Ask a question (EC-32 to EC-36) ----------

@pytest.mark.parametrize("question, status, evidence", [
    pytest.param("What is the attendance requirement for labs?", 200, "SUPPORTED", id="BB-30"),
    pytest.param("abc", 200, None, id="BB-31"),
    pytest.param("   ", 422, None, id="BB-32"),
    pytest.param("a" * 1001, 422, None, id="BB-33"),
    pytest.param("What is on the cafeteria menu today?", 200, "INSUFFICIENT", id="BB-34"),
])
def test_ask(client, ise_student, question, status, evidence):
    token = ise_student(entry_year=2024)
    r = client.post("/api/assistant/ask", headers=auth(token), json={"question": question})
    assert r.status_code == status
    if evidence == "SUPPORTED":
        assert r.json()["reply"]["evidence_status"] == "SUPPORTED" and r.json()["reply"]["citations"]
    elif evidence == "INSUFFICIENT":
        assert r.json()["reply"]["evidence_status"] == "INSUFFICIENT" and r.json()["reply"]["citations"] == []
    elif status == 200:
        assert r.json()["reply"]["evidence_status"] in ("SUPPORTED", "INSUFFICIENT")


def test_bb_35_ask_with_incomplete_profile(client, make_student):
    _, token = make_student()
    r = client.post("/api/assistant/ask", headers=auth(token), json={"question": "What is the attendance requirement for labs?"})
    assert r.status_code == 200
    assert r.json()["reply"]["evidence_status"] == "PROFILE_INCOMPLETE" and r.json()["stored"] is False
    assert client.get("/api/conversations", headers=auth(token)).json() == []


# ---------- UC-07 What-if (EC-37 to EC-42) ----------

@pytest.mark.parametrize("changes, status", [
    pytest.param([{"course_code": "ISE 304", "outcome": "PASS", "grade": "BB"}], 200, id="BB-36"),
    pytest.param([{"course_code": "ISE 302", "outcome": "FAIL"}], 200, id="BB-37"),
    pytest.param([{"course_code": "ISE 304", "outcome": "RETAKE", "grade": "CC"}], 200, id="BB-38"),
    pytest.param([{"course_code": "ISE 304", "outcome": "MAYBE"}], 422, id="BB-39"),
    pytest.param([{"course_code": "XYZ 100", "outcome": "PASS", "grade": "BB"}], 422, id="BB-40"),
    pytest.param([], 422, id="BB-41"),
])
def test_what_if(client, changes, status):
    token = login(client, *CAN)
    before = client.get("/api/profile/courses", headers=auth(token)).json()
    r = client.post("/api/planner/what-if", headers=auth(token), json={"changes": changes})
    assert r.status_code == status
    if status == 200:
        assert r.json()["hypothetical"] is True
    assert client.get("/api/profile/courses", headers=auth(token)).json() == before


# ---------- UC-06 Eligibility (EC-43 to EC-45) ----------

@pytest.mark.parametrize("code, eligible, missing", [
    pytest.param("ISE 304", True, [], id="BB-42"),
    pytest.param("ISE 401", False, ["ISE 304"], id="BB-43"),
    pytest.param("ISE 455", True, [], id="BB-44"),
])
def test_eligibility(client, code, eligible, missing):
    r = client.get(f"/api/planner/eligibility/{code}", headers=auth(login(client, *CAN)))
    assert r.status_code == 200
    assert r.json()["eligible"] is eligible
    assert [m["course_code"] for m in r.json()["unmet_prerequisites"]] == missing


# ---------- UC-09 Supervisor matching (EC-46 to EC-48) ----------

@pytest.mark.parametrize("query, status, has_results", [
    pytest.param("machine learning", 200, True, id="BB-45"),
    pytest.param("ancient pottery restoration", 200, False, id="BB-46"),
    pytest.param("ai", 422, None, id="BB-47"),
])
def test_supervisor_match(client, query, status, has_results):
    r = client.post("/api/supervisors/match", headers=auth(login(client, *CAN)), json={"query": query})
    assert r.status_code == status
    if status == 200:
        assert bool(r.json()["results"]) is has_results


# ---------- UC-11 Upload (EC-49 to EC-54) ----------

FORM = {
    "title": "Black Box Robotics Club Notice",
    "document_type": "OTHER",
    "version": "1",
    "publication_date": "2026-12-01",
    "official_url": "https://example.edu/robotics-club",
    "applicability_scope": "UNIVERSITY",
}
TEXT = "Robotics club notice. The robotics club meets in room 104 every Thursday evening."


@pytest.mark.parametrize("change, filename, status, field", [
    pytest.param({}, "notice.pdf", 201, None, id="BB-48"),
    pytest.param({}, "doc.txt", 422, "file", id="BB-49"),
    pytest.param({"title": ""}, "notice.pdf", 422, "title", id="BB-50"),
    pytest.param({"publication_date": "01.05.2026"}, "notice.pdf", 422, "publication_date", id="BB-51"),
    pytest.param({"applicability_scope": "DEPARTMENT", "department_codes": ""}, "notice.pdf", 422, "department_codes", id="BB-52"),
    pytest.param({"applicability_scope": "DEPARTMENT", "department_codes": "ISE"}, "notice.pdf", 201, None, id="BB-53"),
])
def test_upload(client, change, filename, status, field):
    token = admin_token(client)
    content = b"Robotics club notice in plain text" if filename.endswith(".txt") else pdf_bytes(TEXT)
    r = client.post("/api/admin/documents", headers=auth(token), data={**FORM, **change},
                    files={"file": (filename, content, "application/pdf")})
    assert r.status_code == status
    if status == 201:
        assert r.json()["status"] == "ACTIVE"
        # keep the shared test database clean for the other tests
        assert client.post(f"/api/admin/documents/{r.json()['document_id']}/archive", headers=auth(token)).status_code == 200
    else:
        assert field in r.json()["detail"]["errors"]


# ---------- UC-12 Faculty profile and events (EC-55 to EC-58) ----------

def test_bb_54_faculty_profile_url(client):
    token = admin_token(client)
    profile = {"name": "Black Box Person (sample)", "title": "Dr.", "department_code": "ISE",
               "research_areas": "medieval manuscripts", "publications": ["Research on medieval manuscripts"], "last_verified_at": "2026-12-01"}
    r = client.post("/api/admin/faculty", headers=auth(token), json={**profile, "official_url": "https://example.edu/bb-person"})
    assert r.status_code == 201
    assert client.delete(f"/api/admin/faculty/{r.json()['faculty_id']}", headers=auth(token)).status_code == 204
    r = client.post("/api/admin/faculty", headers=auth(token), json=profile)
    assert r.status_code == 422 and "URL" in r.json()["detail"]


@pytest.mark.parametrize("start, end, status", [
    pytest.param("2027-03-01", "2027-03-01", 201, id="BB-55"),
    pytest.param("2027-03-02", "2027-03-01", 422, id="BB-56"),
])
def test_event_dates(client, start, end, status):
    token = admin_token(client)
    r = client.post("/api/admin/events", headers=auth(token), json={"title": "Black box event", "start_date": start, "end_date": end})
    assert r.status_code == status
    if status == 201:
        assert client.delete(f"/api/admin/events/{r.json()['event_id']}", headers=auth(token)).status_code == 204
    else:
        assert "end_date" in r.json()["detail"]["errors"]
