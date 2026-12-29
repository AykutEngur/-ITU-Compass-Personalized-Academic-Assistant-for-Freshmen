from app.routers import assistant as assistant_router
from app.services import web_search
from scripts.official_web import loose_articles
from tests.test_assistant import CAN, ask, fake_llm, login
from tests.test_assistant_ai import use_llm

PAGE = "https://www.sis.itu.edu.tr/TR/x.php"
TEXT = "Dersler 1 Ocak'ta biter ([sis.itu.edu.tr](%s))." % PAGE


def body(url=PAGE, text=TEXT):
    start = text.find("([") + 1
    note = {"type": "url_citation", "url": url, "title": "Takvim", "start_index": start, "end_index": len(text) - 2}
    return {"output": [{"type": "web_search_call"}, {"type": "message", "content": [
        {"type": "output_text", "text": text, "annotations": [note]}]}]}


def test_web_answer_keeps_only_itu_citations():
    text, citations = web_search.read_answer(body())
    assert text == "Dersler 1 Ocak'ta biter [1]."
    assert citations[0]["official_url"] == PAGE
    assert web_search.read_answer(body(url="https://example.com/a")) is None
    assert web_search.read_answer({"output": []}) is None


def test_unanswered_question_falls_back_to_the_web(client, monkeypatch):
    use_llm(monkeypatch, "INSUFFICIENT")
    monkeypatch.setattr(assistant_router, "web_enabled", lambda: True)
    monkeypatch.setattr(assistant_router, "web_answer", lambda q: web_search.read_answer(body()))
    reply = ask(client, login(client, *CAN), "Kütüphane kaçta kapanıyor?").json()["reply"]
    assert reply["evidence_status"] == "WEB" and reply["citations"][0]["location"] == "web"


def test_unrelated_question_is_neither_answered_nor_searched(client, monkeypatch):
    use_llm(monkeypatch, "unused", {"search": "Menemen nasıl yapılır?", "itu": False})
    monkeypatch.setattr(assistant_router, "web_enabled", lambda: True)
    monkeypatch.setattr(assistant_router, "web_answer", lambda q: (_ for _ in ()).throw(AssertionError("searched")))
    reply = ask(client, login(client, *CAN), "menemen tarifi ver").json()["reply"]
    assert reply["evidence_status"] == "INFO" and reply["citations"] == []


def test_web_search_is_only_for_openai(monkeypatch):
    monkeypatch.setattr(web_search.ai_config, "LLM_API_URL", "https://api.groq.com/openai/v1/chat/completions")
    assert not web_search.web_enabled()


def test_loose_articles_keeps_references_inside_the_article():
    rows = loose_articles("<p>MADDE 1 Amaç. MADDE 2 Bkz. MADDE 9 hükmü. MADDE 3 Son.</p>")
    assert [n for n, _ in rows] == [1, 2, 3] and "MADDE 9" in rows[1][1]


def test_loose_articles_reads_the_dashed_style_too():
    rows = loose_articles("<p>Madde 1- Amaç. Madde 2 - Bkz. Madde 9 hükmü. Madde 3- Son.</p>")
    assert [n for n, _ in rows] == [1, 2, 3] and "Madde 9" in rows[1][1]
