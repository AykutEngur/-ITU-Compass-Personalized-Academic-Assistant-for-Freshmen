from types import SimpleNamespace

import pytest
from app.routers import assistant, dashboard
from app.services.document_versions import same_document
from app.services.embeddings import EmbeddingError
from app.services.grades import grade_at_least
from app.services.provenance import official_url
from app.services.llm import ask_llm, LlmUnavailable
from tests.helpers import auth, login, CAN, admin_token


@pytest.mark.parametrize("code,field,value", [
    ("ISE 304", "eligible", True), ("ISE 401", "eligible", False),
    ("MAT 103E", "already_passed", True), ("ISE 341", "eligible", True),
    ("ISE 453", "eligible", False),
])
def test_rules_01_05(client, code, field, value):
    data = client.get("/api/planner/eligibility/" + code, headers=auth(login(client, *CAN))).json()
    assert data[field] == value


@pytest.mark.parametrize("code,grade,key,result", [
    ("ISE 304", "CC", "newly_eligible", "ISE 401"),
    ("ISE 341", "AA", "newly_eligible", "ISE 453"),
    ("ISE 302", "FF", "no_longer_eligible", "ISE 333"),
])
def test_rules_06_08(client, code, grade, key, result):
    headers = auth(login(client, *CAN))
    response = client.post("/api/planner/what-if", headers=headers,
        json={"changes":[{"course_code":code, "outcome":"RETAKE", "grade":grade}]})
    assert result in response.json()[key]


@pytest.mark.parametrize("field,expected", [("earned_credits",97), ("completion_percent",64)])
def test_rules_09_10(client,field,expected):
    assert client.get("/api/graduation", headers=auth(login(client, *CAN))).json()[field] == expected


def test_scope_and_links(monkeypatch):
    monkeypatch.delenv("COMPASS_FIXTURES")
    assert official_url("https://sis.itu.edu.tr/course.pdf")
    for bad in ("https://example.edu/test", "https://itu.edu.tr.example.com/a", "httpfoo", "https://itu.edu.tr@other.com/x"):
        assert not official_url(bad)
    def doc(i):
        return SimpleNamespace(applicability_scope="DEPARTMENT", departments=[SimpleNamespace(department_id=i)],
                               title="Guide", document_type="DIRECTIVE")
    assert not same_document(doc(1),doc(2))
    assert grade_at_least("CC+", "CC") and not grade_at_least("CC", "CC+")


def test_errors_and_budget(client,monkeypatch):
    headers = auth(login(client,*CAN))
    def fail(*args):
        raise EmbeddingError("offline")
    monkeypatch.setattr(assistant,"search",fail)
    result = client.post("/api/assistant/ask",headers=headers,json={"question":"Course rules?"}).json()
    assert result["reply"]["evidence_status"] == "SERVICE_ERROR"
    history = client.get("/api/conversations/"+str(result["conversation_id"]),headers=headers).json()
    assert [m["sender"] for m in history["messages"]] == ["STUDENT"]
    monkeypatch.setenv("LLM_MAX_CHARS","1")
    with pytest.raises(LlmUnavailable,match="budget"):
        ask_llm("hello",[],[],"")
    monkeypatch.setattr(dashboard,"user_items",fail)
    data = client.get("/api/dashboard",headers=headers).json()
    assert data["widget_errors"] == ["saved_items"] and data["progress"]


def test_admin_edits(client):
    headers = auth(admin_token(client))
    for entity,key,field in [("faculty","faculty_id","name"),("events","event_id","title")]:
        base = "/api/admin/"+entity
        item = client.get(base,headers=headers).json()[0]
        path = base+"/"+str(item[key])
        try:
            assert client.put(path, headers=headers,json={**item,field:"Updated"}).status_code == 200
            assert any(x[key]==item[key] and x[field]=="Updated" for x in client.get(base,headers=headers).json())
        finally:
            assert client.put(path,headers=headers,json=item).status_code == 200


def test_health_unavailable(client, monkeypatch):
    from app import main
    def disconnected():
        raise ConnectionError("unavailable")
    monkeypatch.setattr(main.engine, "connect", disconnected)
    response = client.get("/api/health")
    assert response.status_code == 503 and response.json()["status"] == "unhealthy"


def test_unavailable_llm_and_partial_citations(client,monkeypatch):
    headers = auth(login(client,*CAN))
    question = {"question":"How many credits can I take if I am on academic probation?"}
    original = assistant.search
    def fixture_search(*args):
        with monkeypatch.context() as scoped:
            scoped.setenv("COMPASS_FIXTURES","1")
            return original(*args)
    monkeypatch.setattr(assistant,"search",fixture_search)
    monkeypatch.delenv("COMPASS_FIXTURES")
    reply = client.post("/api/assistant/ask",headers=headers,json=question).json()["reply"]
    assert reply["evidence_status"] == "SERVICE_ERROR" and reply["citations"]
    monkeypatch.setattr(assistant,"llm_enabled", lambda: True)
    monkeypatch.setattr(assistant,"ask_llm",lambda *args: "First claim [1]. Another claim.")
    reply = client.post("/api/assistant/ask",headers=headers,json=question).json()["reply"]
    assert reply["evidence_status"] == "INSUFFICIENT"
