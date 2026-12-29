import json

from app.routers import assistant as assistant_router
from app.services import assistant_ai
from tests.test_assistant import CAN, ask, fake_llm, login


def use_llm(monkeypatch, answer, plan=None):
    seen = {}
    monkeypatch.setattr(assistant_router, "llm_enabled", lambda: True)
    monkeypatch.setattr(assistant_ai, "_complete", lambda *a, **k: json.dumps(plan) if plan else None)

    def reply(question, passages, *args):
        seen["passages"] = passages
        return answer
    monkeypatch.setattr(assistant_router, "ask_llm", reply)
    return seen


def test_rewritten_question_finds_passages_an_informal_one_misses(client, monkeypatch):
    seen = use_llm(monkeypatch, "En fazla 20 kredi alabilirsin [1].",
                   {"search": "Akademik sınamalı öğrenci en fazla kaç kredi alabilir? How many credits on academic probation?"})
    reply = ask(client, login(client, *CAN), "ortalamam düştü napcam").json()["reply"]
    assert seen["passages"] and reply["evidence_status"] == "SUPPORTED"


def test_personal_question_uses_the_rule_engine_record(client, monkeypatch):
    seen = use_llm(monkeypatch, "Mezuniyet için kalan derslerin var [1].")
    reply = ask(client, login(client, *CAN), "Mezun olmama kaç kredim kaldı?").json()["reply"]
    record = seen["passages"][-1]
    assert "Credits earned" in record["chunk"].content and "Can" not in record["chunk"].content.split()
    assert reply["evidence_status"] == "SUPPORTED"


def test_greeting_is_answered_without_sources(client, monkeypatch):
    use_llm(monkeypatch, "unused")
    reply = ask(client, login(client, *CAN), "Merhaba!").json()["reply"]
    assert reply["evidence_status"] == "INFO" and reply["citations"] == []


def test_uncited_paragraph_is_still_refused():
    assert assistant_router.grounded("Şunlar gerekli:\n- A [1].\n- B [2].", 2)
    assert not assistant_router.grounded("A [1].\nB without a source.", 2)
    assert not assistant_router.grounded("A [1]. Another claim.", 2)
    assert not assistant_router.grounded("A [3].", 2)


def test_request_options_follow_the_model_family(monkeypatch):
    from app.services import ai_config
    monkeypatch.setattr(ai_config, "LLM_MODEL", "gpt-6-luna")
    assert ai_config.request_options(600) == {"max_completion_tokens": 600, "temperature": 0, "reasoning_effort": "none"}
    monkeypatch.setattr(ai_config, "LLM_MODEL", "llama-3.1-8b-instant")
    assert ai_config.request_options(600) == {"max_tokens": 600, "temperature": 0}


def test_gpt_oss_gets_room_for_its_reasoning(monkeypatch):
    from app.services import ai_config
    monkeypatch.setattr(ai_config, "LLM_MODEL", "openai/gpt-oss-120b")
    assert ai_config.request_options(200) == {"max_tokens": 1200, "temperature": 0, "reasoning_effort": "low"}


def test_search_words_ignore_turkish_letters():
    from app.services.retrieval import fold
    assert fold("Staj Şartları KAÇ İş Günü") == "staj sartlari kac is gunu"
    assert fold("staj sartlari kac is gunu") == fold("Staj Şartları KAÇ İş Günü")


def test_informal_greeting_is_smalltalk(monkeypatch):
    monkeypatch.setattr(assistant_ai, "_complete", lambda *a, **k: None)
    for text in ("naber", "Selamlar!", "nasilsin?", "tesekkurler"):
        assert assistant_ai.understand(text, [])["smalltalk"], text
