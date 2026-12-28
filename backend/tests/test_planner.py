import copy
import json
import os

from app.database import SessionLocal
from app.models_academic import CompletedCourse
from tests.helpers import auth, login, CAN, ELIF, admin_token

DATA = os.path.join(os.path.dirname(__file__), "..", "data", "curricula")


def can(client):
    return login(client, *CAN)


def test_eligibility_positive_negative_boundary(client):
    token = can(client)
    ok = client.get("/api/planner/eligibility/ISE 304", headers=auth(token)).json()
    assert ok["eligible"] is True and ok["unmet_prerequisites"] == []
    blocked = client.get("/api/planner/eligibility/ISE 401", headers=auth(token)).json()
    assert blocked["eligible"] is False
    assert blocked["unmet_prerequisites"][0] == {"course_code": "ISE 304", "min_grade": "CC", "current_grade": None}
    passed = client.get("/api/planner/eligibility/MAT 103E", headers=auth(token)).json()
    assert passed["already_passed"] is True and passed["eligible"] is False
    assert client.get("/api/planner/eligibility/ABC 123", headers=auth(token)).status_code == 404


def test_min_grade_boundary(client, ise_student):
    token = ise_student()
    for code, sem, grade in [("BLG 101E", "2024 Fall", "AA"), ("ISE 102", "2025 Spring", "AA"), ("ISE 211", "2025 Fall", "AA"),
                             ("ISE 222", "2026 Spring", "AA")]:
        client.post("/api/profile/courses", headers=auth(token), json={"course_code": code, "semester": sem, "letter_grade": grade})
    client.post("/api/profile/courses", headers=auth(token), json={"course_code": "ISE 304", "semester": "2026 Fall", "letter_grade": "DC"})
    r = client.get("/api/planner/eligibility/ISE 401", headers=auth(token)).json()
    assert r["eligible"] is False and r["unmet_prerequisites"][0]["current_grade"] == "DC"
    rec = [x for x in client.get("/api/profile/courses", headers=auth(token)).json() if x["course_code"] == "ISE 304"][0]
    client.put(f"/api/profile/courses/{rec['record_id']}", headers=auth(token),
               json={"course_code": "ISE 304", "semester": "2026 Fall", "letter_grade": "CC"})
    assert client.get("/api/planner/eligibility/ISE 401", headers=auth(token)).json()["eligible"] is True


def test_guidance_lists_expected_courses(client):
    data = client.get("/api/planner/guidance", headers=auth(can(client))).json()
    eligible = {c["course_code"] for items in data["eligible"].values() for c in items}
    blocked = {c["course_code"] for c in data["blocked"]}
    assert eligible == {"PHY 102E", "ISE 304", "ISE 333", "ISE 341", "ISE 451", "ISE 452", "ISE 454", "ISE 455"}
    assert blocked == {"ISE 401", "ISE 402", "ISE 453"}
    assert "TECH_ELECTIVE" in data["eligible"] and "REQUIRED" in data["eligible"]


def test_graduation_values(client):
    data = client.get("/api/graduation", headers=auth(can(client))).json()
    assert data["earned_credits"] == 97
    assert data["required_credits"] == 151
    assert data["completion_percent"] == 64
    assert len(data["required_remaining"]) == 6
    assert data["elective_groups"][0]["remaining_credits"] == 15


def test_what_if_is_hypothetical_and_changes_nothing(client):
    token = can(client)
    db = SessionLocal()
    before = [(r.course_id, r.semester, r.letter_grade) for r in db.query(CompletedCourse).order_by(CompletedCourse.record_id)]
    r = client.post("/api/planner/what-if", headers=auth(token),
                    json={"changes": [{"course_code": "ISE 304", "outcome": "PASS", "grade": "BB"}, {"course_code": "ISE 341", "outcome": "PASS"}]})
    data = r.json()
    assert data["hypothetical"] is True
    assert set(data["newly_eligible"]) == {"ISE 401", "ISE 453"}
    assert data["no_longer_eligible"] == []
    assert set(data["passed_in_scenario"]) == {"ISE 304", "ISE 341"}
    assert data["credits_after"] == data["credits_before"] + 12
    db.expire_all()
    after = [(r.course_id, r.semester, r.letter_grade) for r in db.query(CompletedCourse).order_by(CompletedCourse.record_id)]
    db.close()
    assert before == after


def test_what_if_fail_blocks(client):
    data = client.post("/api/planner/what-if", headers=auth(can(client)),
                       json={"changes": [{"course_code": "ISE 302", "outcome": "FAIL"}]}).json()
    assert {"ISE 333", "ISE 341"} <= set(data["no_longer_eligible"])


def test_no_curriculum_disables_planner(client):
    token = login(client, *ELIF)
    r = client.get("/api/planner/guidance", headers=auth(token))
    assert r.status_code == 409


def base_curriculum():
    with open(os.path.join(DATA, "ise_sample_curriculum.json"), encoding="utf-8") as f:
        data = json.load(f)
    data["department_code"] = "MAK"
    data["entry_year_from"] = 2020
    data["entry_year_to"] = 2021
    return data


def test_curriculum_validation(client):
    token = admin_token(client)
    cycle = base_curriculum()
    cycle["prerequisites"].append({"course_code": "MAT 103E", "requires": "MAT 104E"})
    r = client.post("/api/admin/curricula", json=cycle, headers=auth(token))
    assert r.status_code == 422 and "cycle" in r.json()["detail"] and "MAT 103E" in r.json()["detail"]

    unknown = base_curriculum()
    unknown["prerequisites"].append({"course_code": "ISE 304", "requires": "XYZ 100"})
    r = client.post("/api/admin/curricula", json=unknown, headers=auth(token))
    assert r.status_code == 422 and "XYZ 100" in r.json()["detail"]

    overlap = base_curriculum()
    overlap["department_code"] = "ISE"
    overlap["entry_year_from"] = 2025
    overlap["entry_year_to"] = 2025
    r = client.post("/api/admin/curricula", json=overlap, headers=auth(token))
    assert r.status_code == 422 and "overlap" in r.json()["detail"]

    good = base_curriculum()
    assert client.post("/api/admin/curricula", json=good, headers=auth(token)).status_code == 201


def test_progress_is_not_100_while_a_required_course_is_missing():
    from types import SimpleNamespace as N
    from app.services.graduation import graduation_progress
    a = N(course_code="A 100", name="A", credits=10, category="REQUIRED")
    b = N(course_code="B 100", name="B", credits=10, category="REQUIRED")
    reqs = [N(requirement_type="TOTAL_CREDITS", required_credits=10, category=None, description=None, course=None),
            N(requirement_type="REQUIRED_COURSE", required_credits=None, category=None, description=None, course=b)]
    missing = graduation_progress([a, b], reqs, {"A 100": "AA"})
    assert missing["completion_percent"] == 99 and missing["all_requirements_met"] is False
    done = graduation_progress([a, b], reqs, {"A 100": "AA", "B 100": "CC"})
    assert done["completion_percent"] == 100 and done["all_requirements_met"] is True and done["notice"]
    assert graduation_progress([a, b], [], {"A 100": "AA"})["completion_percent"] is None


def test_what_if_no_change_and_retake_needs_grade(client):
    token = can(client)
    same = client.post("/api/planner/what-if", headers=auth(token),
                       json={"changes": [{"course_code": "ISE 101", "outcome": "PASS", "grade": "AA"}]}).json()
    assert same["no_change"] is True
    r = client.post("/api/planner/what-if", headers=auth(token), json={"changes": [{"course_code": "ISE 304", "outcome": "RETAKE"}]})
    assert r.status_code == 422 and "retake" in r.json()["detail"]
    r = client.post("/api/planner/what-if", headers=auth(token), json={"changes": [{"course_code": "ISE 304", "outcome": "PASS", "grade": "FF"}]})
    assert r.status_code == 422


def test_curriculum_rejects_zero_credits_and_incomplete_requirements(client):
    token = admin_token(client)
    zero = base_curriculum()
    zero["entry_year_from"], zero["entry_year_to"] = 2010, 2011
    zero["courses"][0]["credits"] = 0
    r = client.post("/api/admin/curricula", json=zero, headers=auth(token))
    assert r.status_code == 422 and "credits" in r.json()["detail"]
    group = base_curriculum()
    group["entry_year_from"], group["entry_year_to"] = 2012, 2013
    group["graduation_requirements"] = [{"requirement_type": "ELECTIVE_GROUP", "required_credits": 15}]
    r = client.post("/api/admin/curricula", json=group, headers=auth(token))
    assert r.status_code == 422 and "category" in r.json()["detail"]


def test_admin_edits_an_existing_version(client):
    token = admin_token(client)
    versions = client.get("/api/admin/curricula", headers=auth(token)).json()
    ise = [v for v in versions if v["department_code"] == "ISE" and v["entry_year_from"] == 2024][0]
    data = client.get(f"/api/admin/curricula/{ise['curriculum_version_id']}", headers=auth(token)).json()
    assert data["department_code"] == "ISE" and data["courses"]

    data["courses"].append({"course_code": "ISE 499", "name": "New Elective (sample)", "credits": 3, "category": "TECH_ELECTIVE", "semester": 8})
    data["prerequisites"].append({"course_code": "ISE 499", "requires": "ISE 304", "min_grade": "CC"})
    r = client.put(f"/api/admin/curricula/{ise['curriculum_version_id']}", json=data, headers=auth(token))
    assert r.status_code == 200
    check = client.get("/api/planner/eligibility/ISE 499", headers=auth(can(client))).json()
    assert check["eligible"] is False and check["unmet_prerequisites"][0]["course_code"] == "ISE 304"
    assert client.get("/api/graduation", headers=auth(can(client))).json()["earned_credits"] == 97

    cycle = json.loads(json.dumps(data))
    cycle["prerequisites"].append({"course_code": "ISE 304", "requires": "ISE 499", "min_grade": "DD"})
    r = client.put(f"/api/admin/curricula/{ise['curriculum_version_id']}", json=cycle, headers=auth(token))
    assert r.status_code == 422 and "cycle" in r.json()["detail"]

    moved = json.loads(json.dumps(data))
    moved["entry_year_from"] = 2023
    assert client.put(f"/api/admin/curricula/{ise['curriculum_version_id']}", json=moved, headers=auth(token)).status_code == 422

    used = json.loads(json.dumps(data))
    used["courses"] = [c for c in used["courses"] if c["course_code"] != "MAT 103E"]
    used["prerequisites"] = [p for p in used["prerequisites"] if "MAT 103E" not in (p["course_code"], p["requires"])]
    used["graduation_requirements"] = [g for g in used["graduation_requirements"] if g.get("course_code") != "MAT 103E"]
    r = client.put(f"/api/admin/curricula/{ise['curriculum_version_id']}", json=used, headers=auth(token))
    assert r.status_code == 422 and "MAT 103E" in r.json()["detail"]
    assert client.get("/api/admin/curricula/99999", headers=auth(token)).status_code == 404
