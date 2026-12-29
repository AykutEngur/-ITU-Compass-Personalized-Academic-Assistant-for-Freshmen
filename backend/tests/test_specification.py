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


def test_sbl_and_sample_records_are_separate(client, ise_student):
    from app.database import SessionLocal
    from scripts.official_academics import import_academics
    with SessionLocal() as db:
        import_academics(db)
        import_academics(db)
    headers = auth(ise_student(entry_year=2024))
    departments = {d["code"]:d["department_id"] for d in client.get("/api/departments", headers=headers).json()}
    def switch(code):
        response = client.put("/api/profile", headers=headers, json=dict(department_id=departments[code],entry_year=2024,class_level=1,research_interests="test"))
        assert response.status_code == 200
    switch("SBL")
    assert client.get("/api/graduation",headers=headers).json()["required_credits"] == 62
    checks = client.get("/api/graduation",headers=headers).json()["suny"]["checks"]
    assert checks[0]["pending"] == ["ISE 102", "ISE 112", "MTH 102"]
    assert checks[1]["minimum"] == "DC" and checks[2]["threshold"] == 2
    url = "/api/planner/eligibility/MTH 102"
    assert not client.get(url,headers=headers).json()["eligible"]
    assert client.post("/api/profile/courses",headers=headers,json=dict(course_code="MTH 101",semester="2024 Fall",letter_grade="DD")).status_code == 201
    assert client.get(url,headers=headers).json()["eligible"]
    switch("ISE")
    assert not client.get("/api/profile/courses",headers=headers).json()
    switch("SBL")
    assert client.get("/api/graduation",headers=headers).json()["earned_credits"] == 4


def test_structured_answer_uses_only_source_text(monkeypatch):
    from app.services import llm
    monkeypatch.setenv("LLM_STRUCTURED","1")
    passage = {"document":SimpleNamespace(title="Example"),"chunk":SimpleNamespace(page_number=1,content="The internship requires documented evidence.")}
    for choice, expected in [(1,passage["chunk"].content+" [1]"), (0,"INSUFFICIENT"), (5,"INSUFFICIENT")]:
        reply=SimpleNamespace(status_code=200,raise_for_status=lambda:None,json=lambda:{"choices":[{"message":{"content":'{"excerpt":%d}'%choice}}]})
        monkeypatch.setattr(llm.httpx,"post",lambda *a,**kw:reply)
        assert llm.ask_llm("Evidence?",[passage],[],"") == expected


def test_registration_clarification(client, ise_student):
    result = client.post("/api/assistant/ask", headers=auth(ise_student()),
                         json={"question": "Ders kayıtları ne zaman?"}).json()
    assert "Hangi yarıyıl" in str(result["reply"])


def test_calendar_ranking_and_source_structure(monkeypatch):
    from scripts.official_web import calendar_sections, articles
    from app.services import retrieval
    import json
    with pytest.raises(ValueError):
        articles("MADDE 2 – invalid", 1)
    assert articles("<b>MADDE 1</b> – test", 1)[0][0] == 1
    rows = ["17 Eylül 2026 — 4. Sınıf, ÇAP ve Tüm UOLP Öğrencilerin WEB Ders Kaydı",
            "26 Ocak 2027 — 4. Sınıf, ÇAP ve Tüm UOLP Öğrencilerin WEB Ders Kaydı",
            "27 Ocak 2027 — 2. Sınıf Öğrencilerin WEB Ders Kaydı",
            "01 Şubat 2027 ( Devam ediyor. Bitmesine 1 gün kaldı. ) Bahar Yarıyılı Başlangıcı"]
    html = "".join("Takvimime Ekle "+r+" Lisans / Ön Lisans Akademik Takvimi /" for r in rows)
    with pytest.raises(ValueError):
        calendar_sections(html)
    assert "Devam" not in calendar_sections(html * 10)[3][1]
    monkeypatch.delenv("COMPASS_FIXTURES")
    doc = SimpleNamespace(document_id=1, document_type="CALENDAR", storage_path="test.sections.json",
                          title="Takvim", official_url="https://www.sis.itu.edu.tr/calendar")
    monkeypatch.setattr(retrieval, "applicable_documents", lambda *args: [doc])
    chunks = [SimpleNamespace(document_id=1, content=r, embedding=json.dumps(v))
              for r,v in zip(rows, retrieval.embed(rows))]
    db = SimpleNamespace(scalars=lambda _: SimpleNamespace(all=lambda:chunks))
    for q,i in [("Bahar UOLP ders kaydı ne zaman?",1), ("Bahar 2. sınıf ders kaydı ne zaman?",2),
                ("Güz UOLP ders kaydı ne zaman?",0), ("Bahar yarıyılı ne zaman başlıyor?",3)]:
        assert retrieval.search(db,q,1,2024)[0]["chunk"].content == rows[i]


def test_degreeworks_credit_blocks():
    from app.services.degreeworks import audit, parse_pdf
    sample = """Information Systems BS Catalog year: 2024-2025 Audit date 02.01.2026 50% 50%
    Transfer Credits 30 Overall GPA 3,10 Your GPA is 3.11; a GPA of 2.0 is required
    A minimum of 126 Credits are required. You have earned 63 credits. You need 63 more credits
    60 Credits Required in Liberal Arts. You have earned 30 credits. You need 30 more credits
    45 Upper-Level Credits Required. You have earned 15 credits. You need 30 more credits
    48 Engineering Credits Required. You have earned 18 credits. You need 30 more credits
    MATH 314 Discrete Mathematics Satisfied by: ISE112
    Year 4: Fall One Technical Elective Still needed: 1 Class in CS 320 or 325 or 320"""
    result = audit(" ".join(sample.split()))
    assert result["rows"][0]["applied"] == 63
    assert result["electives"] == ["320", "325"]
    assert result["transfers"]["ISE112"] == ["MATH 314"]
    with pytest.raises(ValueError):
        audit(" ".join(sample.replace("63 more", "64 more").split()))
    with pytest.raises(ValueError):
        parse_pdf(b"invalid")

def test_calendar_questions_in_turkish_and_english(monkeypatch):
    """'ne zaman' and English wording must not stop an indexed calendar entry from being found."""
    from app.services import retrieval
    import json
    rows = ["02 Ocak 2027 — 17 Ocak 2027 Güz Yarıyılı Sonu Sınavları",
            "01 Şubat 2027 Bahar Yarıyılı Başlangıcı",
            "18 Ocak 2027 — 20 Ocak 2027 Güz Yarıyılı Bütünleme Sınavları"]
    monkeypatch.delenv("COMPASS_FIXTURES")
    doc = SimpleNamespace(document_id=1, document_type="CALENDAR", storage_path="test.sections.json",
                          title="Takvim", official_url="https://www.sis.itu.edu.tr/calendar")
    monkeypatch.setattr(retrieval, "applicable_documents", lambda *args: [doc])
    chunks = [SimpleNamespace(document_id=1, content=r, embedding=json.dumps(v))
              for r, v in zip(rows, retrieval.embed(rows))]
    db = SimpleNamespace(scalars=lambda _: SimpleNamespace(all=lambda: chunks))
    for question, row in [("Final sınavları ne zaman?", 0), ("Finaller hangi tarihte?", 0),
                          ("When are the final exams?", 0), ("When does the spring semester start?", 1),
                          ("Bütünleme sınavları ne zaman?", 2), ("When are the make-up exams?", 2)]:
        found = retrieval.search(db, question, 1, 2024)
        assert found and found[0]["chunk"].content == rows[row], question
    assert retrieval.search(db, "When is the dormitory application?", 1, 2024) == []
