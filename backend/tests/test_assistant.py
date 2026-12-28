import pytest

from app.services import ai_config
from app.services.context import build_context
from app.models_chat import Conversation
from app.database import SessionLocal
from tests.helpers import auth, login, CAN, ELIF


def ask(client, token, question, conversation_id=None):
    return client.post("/api/assistant/ask", headers=auth(token), json={"question": question, "conversation_id": conversation_id})


def test_incomplete_profile_gets_complete_message(client):
    token = login(client, *ELIF)
    before = client.get("/api/conversations", headers=auth(token)).json()
    r = ask(client, token, "How many credits can I take on probation?")
    body = r.json()
    assert body["reply"]["evidence_status"] == "PROFILE_INCOMPLETE"
    assert "complete your profile" in body["reply"]["content"]
    # UC-04 A3: nothing is stored
    assert body["stored"] is False
    assert client.get("/api/conversations", headers=auth(token)).json() == before


def fake_llm(answer):
    def ask_llm(question, passages, history, profile_summary):
        return answer
    return ask_llm


def test_llm_answer_cites_only_the_numbered_passages(client, monkeypatch):
    from app.routers import assistant as assistant_router
    monkeypatch.setattr(assistant_router, "llm_enabled", lambda: True)
    monkeypatch.setattr(assistant_router, "ask_llm", fake_llm("On probation you can take at most 20 credits [1]."))
    reply = ask(client, login(client, *CAN), "How many credits can I take if I am on academic probation?").json()["reply"]
    assert reply["evidence_status"] == "SUPPORTED"
    assert [c["numbers"] for c in reply["citations"]] == [[1]]
    assert reply["citations"][0]["title"] == "Undergraduate Education Regulation"


def test_llm_answer_without_passage_number_is_not_supported(client, monkeypatch):
    from app.routers import assistant as assistant_router
    monkeypatch.setattr(assistant_router, "llm_enabled", lambda: True)
    monkeypatch.setattr(assistant_router, "ask_llm", fake_llm("You can probably take 20 credits."))
    reply = ask(client, login(client, *CAN), "How many credits can I take if I am on academic probation?").json()["reply"]
    assert reply["evidence_status"] == "INSUFFICIENT"
    assert reply["citations"] == []


def test_supported_answer_stores_citation_rows(client):
    from app.models_chat import Citation
    reply = ask(client, login(client, *CAN), "How many credits can I take if I am on academic probation?").json()["reply"]
    db = SessionLocal()
    rows = db.query(Citation).filter_by(message_id=reply["message_id"]).all()
    db.close()
    expected = {(c["document_id"], page) for c in reply["citations"] for page in c["pages"]}
    assert rows and {(r.document_id, r.page_number) for r in rows} == expected


def test_supported_answer_has_citations(client):
    r = ask(client, login(client, *CAN), "How many credits can I take if I am on academic probation?").json()
    reply = r["reply"]
    assert reply["evidence_status"] == "SUPPORTED"
    assert "20 credits" in reply["content"]
    cite = reply["citations"][0]
    assert cite["title"] == "Undergraduate Education Regulation"
    assert cite["version"] == "2023 (sample)"
    assert cite["pages"] == [3]
    assert cite["official_url"].startswith("https://")
    assert "official academic advising" in r["notice"]


def test_department_documents_are_filtered(client):
    reply = ask(client, login(client, *CAN), "How many working days must the internship be?").json()["reply"]
    titles = [c["title"] for c in reply["citations"]]
    assert "ISE Internship Directive" in titles
    assert "BLG Internship Directive" not in titles


def test_out_of_scope_question(client):
    reply = ask(client, login(client, *CAN), "What is on the cafeteria menu today?").json()["reply"]
    assert reply["evidence_status"] == "INSUFFICIENT"
    assert "academic advisor" in reply["content"]
    assert reply["citations"] == []


def test_empty_and_long_question(client):
    token = login(client, *CAN)
    assert ask(client, token, "  ").status_code == 422
    assert ask(client, token, "x" * 1001).status_code == 422


def test_llm_unavailable_shows_notice_and_sources(client, monkeypatch):
    monkeypatch.setattr(ai_config, "LLM_API_URL", "http://127.0.0.1:9/unreachable")
    monkeypatch.setattr(ai_config, "LLM_TIMEOUT", 1)
    reply = ask(client, login(client, *CAN), "When is spring course registration?").json()["reply"]
    assert reply["evidence_status"] == "SERVICE_ERROR"
    assert "temporarily unavailable" in reply["content"]
    assert reply["citations"][0]["title"] == "Academic Calendar 2026-2027"
    assert client.get("/api/planner/guidance", headers=auth(login(client, *CAN))).status_code == 200


def test_follow_up_continues_conversation_and_context_is_limited(client, monkeypatch):
    token = login(client, *CAN)
    first = ask(client, token, "What is the attendance requirement?").json()
    cid = first["conversation_id"]
    for q in ["When do fall final exams start?", "What GPA do I need to graduate?", "When is spring course registration?"]:
        assert ask(client, token, q, cid).json()["conversation_id"] == cid
    conv = client.get(f"/api/conversations/{cid}", headers=auth(token)).json()
    assert len(conv["messages"]) == 8
    monkeypatch.setattr(ai_config, "CONTEXT_MESSAGES", 4)
    db = SessionLocal()
    context = build_context(db, db.get(Conversation, cid))
    db.close()
    assert len(context) == 4
    assert context[-1]["sender"] == "ASSISTANT"


def test_conversations_are_private(client, ise_student):
    token = login(client, *CAN)
    cid = ask(client, token, "What is the normal course load per semester?").json()["conversation_id"]
    other = ise_student()
    assert client.get(f"/api/conversations/{cid}", headers=auth(other)).status_code == 404
    assert ask(client, other, "And on probation?", cid).status_code == 404
    assert all(c["conversation_id"] != cid for c in client.get("/api/conversations", headers=auth(other)).json())
