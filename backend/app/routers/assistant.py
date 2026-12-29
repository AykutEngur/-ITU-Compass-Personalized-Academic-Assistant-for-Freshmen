import os
import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_student
from app.models import User
from app.services.conversations import get_own_conversation, start_conversation, add_message, message_out
from app.services.context import build_context, profile_summary
from app.services.retrieval import search
from app.services.assistant_ai import understand, record_passage, faculty_passage
from app.services.embeddings import EmbeddingError
from app.services.web_search import web_enabled, web_answer
from app.services.llm import llm_enabled, ask_llm, extractive_answer, cited_numbers, LlmUnavailable

router = APIRouter(prefix="/api/assistant", tags=["assistant"])

DISCLAIMER = "Answers do not replace official academic advising."
COMPLETE_PROFILE = "Please complete your profile (department and entry year) first, so I can answer from the documents that apply to you."
INSUFFICIENT = (
    "I could not find reliable official information about this. "
    "Please contact your academic advisor or the Student Affairs office."
)
SERVICE_NOTICE = "The assistant is temporarily unavailable. You can read the most relevant official sources below or ask again later."
EMBED_NOTICE = "The assistant is temporarily unavailable. Please ask your question again later."


class Question(BaseModel):
    question: str
    conversation_id: int | None = None


def citations_for(passages, only=None):
    """One citation per document. `only` limits it to the passage numbers [n] used in the answer."""
    seen = {}
    for i, p in enumerate(passages):
        if only is not None and i + 1 not in only:
            continue
        doc = p["document"]
        key = doc.document_id
        if key not in seen:
            seen[key] = {
                "number": i + 1,
                "numbers": [],
                "document_id": doc.document_id,
                "title": doc.title,
                "version": doc.version,
                "official_url": doc.official_url,
                "location": p.get("location") or (("event" if doc.document_type == "CALENDAR" else "article")
                    if getattr(doc,"storage_path","").endswith(".sections.json") else "page"),
                "pages": [],
                "excerpts": [],
                "status": doc.status,
            }
        seen[key]["numbers"].append(i + 1)
        seen[key]["excerpts"].append({"page": p["chunk"].page_number, "text": p["chunk"].content})
        # Passages built from the app's own data have no page, so no citation row is stored for them.
        if not p.get("location") and p["chunk"].page_number not in seen[key]["pages"]:
            seen[key]["pages"].append(p["chunk"].page_number)
    return list(seen.values())


HELLO = ("Merhaba! Ben ITU Compass asistanıyım. Yönetmelik, akademik takvim ve staj kurallarını resmi "
         "kaynaklarıyla cevaplar; kalan derslerini, alabileceğin dersleri ve ilgi alanına uyan hocaları söylerim. "
         "İstediğin gibi, Türkçe veya İngilizce sorabilirsin.")


OFF_TOPIC = ("Ben yalnızca İTÜ ve İTÜ'deki öğrencilik konularında yardımcı olabiliyorum. "
             "Dersler, takvim, yönetmelikler, staj veya hocalar hakkında sorabilirsin.")


# Characters of passages sent with one question. The free Groq plan allows 8,000 tokens per minute, and the
# system prompt plus a 6,000-character context keeps one question at about 5,000 tokens.
PASSAGE_CHARS = int(os.getenv("PASSAGE_CHARS") or "6000")


def fit(passages, limit=PASSAGE_CHARS):
    """Keeps the prompt under the request budget: long articles push out the lowest ranked passages."""
    kept, total = [], 0
    for passage in passages:
        total += len(passage["chunk"].content)
        if kept and total > limit:
            break
        kept.append(passage)
    return kept


def not_found(db, conversation, query):
    """Nothing in our own sources answers it: look on ITU's web sites, otherwise say so."""
    found = web_answer(query) if web_enabled() else None
    if found:
        return add_message(db, conversation, "ASSISTANT", found[0], "WEB", found[1])
    return add_message(db, conversation, "ASSISTANT", INSUFFICIENT, "INSUFFICIENT")


def grounded(answer, count):
    """Every paragraph or list item must end with a passage that was sent; a lead-in line ending in ':' may not."""
    numbers = re.findall(r"\[(\d+)\]", answer)
    if not numbers or any(len(n) > 6 or not 1 <= int(n) <= count for n in numbers):
        return False
    lines = [line.strip() for line in answer.split("\n") if line.strip()]
    return all(re.search(r"\[\d+\][\s.!?\"')*]*$", line) or line.endswith(":") for line in lines)


def merge(first, second, limit):
    seen, result = set(), []
    for passage in sorted(first + second, key=lambda p: -p["score"]):
        key = (passage["document"].document_id, passage["chunk"].content)
        if key not in seen:
            seen.add(key)
            result.append(passage)
    return result[:limit]


def not_stored_reply(conversation_id, content, status):
    return {
        "conversation_id": conversation_id,
        "stored": False,
        "reply": {"message_id": None, "sender": "ASSISTANT", "content": content, "evidence_status": status,
                  "citations": [], "created_at": None},
        "notice": DISCLAIMER,
    }


@router.post("/ask")
def ask(data: Question, user: User = Depends(require_student), db: Session = Depends(get_db)):
    question = data.question.strip()
    if len(question) < 3:
        raise HTTPException(status_code=422, detail="Please enter a question")
    if len(question) > 1000:
        raise HTTPException(status_code=422, detail="Your question is too long, please shorten it to 1000 characters")

    conversation = None
    if data.conversation_id:
        conversation = get_own_conversation(db, user, data.conversation_id)
        if conversation is None:
            raise HTTPException(status_code=404, detail="Conversation not found")

    profile = user.profile
    if profile is None or profile.department_id is None or profile.entry_year is None:
        # UC-04 A3: nothing is stored, the knowledge base is not searched and the LLM is not called.
        return not_stored_reply(data.conversation_id, COMPLETE_PROFILE, "PROFILE_INCOMPLETE")

    if conversation is None:
        conversation = start_conversation(db, user, question)
    history = build_context(db, conversation)
    add_message(db, conversation, "STUDENT", question)

    query = question.lower().replace("̇", "")
    if (re.search(r"ders kay[ıi]?[td]", query) and re.search(r"ne zaman|hangi tarih|kaçında|hangi gün", query)
            and not re.search("cezalı|yeniden", query)
            and (not re.search("güz|bahar", query) or not re.search(r"uolp|çap|[1-4]\.?\s*sınıf", query))):
        prompt = "Hangi yarıyıl ve kayıt grubu? Örneğin “Bahar UOLP ders kaydı ne zaman?” veya “Güz 2. sınıf ders kaydı ne zaman?”"
        reply = add_message(db, conversation, "ASSISTANT", prompt, "INSUFFICIENT")
        db.commit()
        return {"conversation_id": conversation.conversation_id, "reply": message_out(reply), "notice": DISCLAIMER}

    plan = understand(question, history) if llm_enabled() else {}
    if plan.get("smalltalk"):
        reply = add_message(db, conversation, "ASSISTANT", HELLO, "INFO")
        db.commit()
        return {"conversation_id": conversation.conversation_id, "reply": message_out(reply), "notice": DISCLAIMER}
    if plan.get("off_topic"):
        reply = add_message(db, conversation, "ASSISTANT", OFF_TOPIC, "INFO")
        db.commit()
        return {"conversation_id": conversation.conversation_id, "reply": message_out(reply), "notice": DISCLAIMER}
    try:
        passages = search(db, question, profile.department_id, profile.entry_year)
        if plan.get("search"):
            passages = merge(passages, search(db, plan["search"], profile.department_id, profile.entry_year), 6)
    except EmbeddingError:
        db.commit()
        return not_stored_reply(conversation.conversation_id, EMBED_NOTICE, "SERVICE_ERROR")

    own = []
    if plan.get("record"):
        own.append(record_passage(db, user))
    if plan.get("faculty"):
        own.append(faculty_passage(db, f"{question} {plan.get('search') or ''}"))
    own = [p for p in own if p]
    passages = fit(passages, PASSAGE_CHARS - sum(len(p["chunk"].content) for p in own)) + own

    if not passages:
        reply = not_found(db, conversation, plan.get("search") or question)
        db.commit()
        return {"conversation_id": conversation.conversation_id, "reply": message_out(reply), "notice": DISCLAIMER}

    if llm_enabled():
        try:
            answer = ask_llm(question, passages, history, profile_summary(profile))
            # The page shows plain text, so Markdown emphasis would appear as literal asterisks.
            answer = re.sub(r"\*\*(.+?)\*\*|__(.+?)__", lambda m: m.group(1) or m.group(2), answer)
            used = cited_numbers(answer, len(passages))
            invalid = not grounded(answer, len(passages))
            if os.getenv("LLM_STRUCTURED") == "1" and len(used) == 1:
                # The selected source text may itself contain multiple sentences.
                suffix = f" [{used[0]}]"
                invalid = not (answer.endswith(suffix) and answer[:-len(suffix)] in passages[used[0]-1]["chunk"].content)
            if answer.strip().upper().startswith("INSUFFICIENT") or not used or invalid:
                # An answer without a valid passage number is not treated as supported (FR-08, FR-09).
                reply = not_found(db, conversation, plan.get("search") or question)
            else:
                reply = add_message(db, conversation, "ASSISTANT", answer, "SUPPORTED", citations_for(passages, set(used)))
        except LlmUnavailable:
            # FR-22: service notice with links to the retrieved official sources.
            reply = add_message(db, conversation, "ASSISTANT", SERVICE_NOTICE, "SERVICE_ERROR", citations_for(passages))
    elif os.getenv("COMPASS_FIXTURES") == "1":
        used = [p for p in passages[:2] if p["score"] >= passages[0]["score"] * 0.8]
        reply = add_message(db, conversation, "ASSISTANT", extractive_answer(used), "SUPPORTED", citations_for(used))
    else:
        reply = add_message(db, conversation, "ASSISTANT", SERVICE_NOTICE, "SERVICE_ERROR", citations_for(passages))

    db.commit()
    return {"conversation_id": conversation.conversation_id, "reply": message_out(reply), "notice": DISCLAIMER, "understood_as": plan.get("search")}
