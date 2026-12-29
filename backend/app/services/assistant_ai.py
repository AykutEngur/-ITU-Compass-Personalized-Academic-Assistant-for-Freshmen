"""The model-driven steps around retrieval: understanding a question and the student's own context."""
import json
import logging
import os
import re
from datetime import date

import httpx
from sqlalchemy import select

from app.models_extra import FacultyProfile
from app.services import ai_config
from app.services.curriculum import load_version, student_grades
from app.services.graduation import graduation_progress
from app.services.matching import match_faculty
from app.services.planner import course_guidance
from app.services.provenance import official_url

logger = logging.getLogger("itu_compass.llm")

UNDERSTAND_PROMPT = (
    "You prepare searches for an assistant of Istanbul Technical University. Its documents are Turkish: "
    "undergraduate regulations, the academic calendar and internship rules. It also knows the student's own "
    "courses and a faculty directory. Read the conversation and the last question, which may be informal, "
    "misspelled, in any language or a follow-up. 'The school' means this university: for example 'okul ne zaman "
    "kapanıyor' asks when this semester's classes and final exams end. Reply with JSON only: "
    '{"search": "<the question rewritten as one clear, complete Turkish question using official terms>", '
    '"record": <true if it concerns the student\'s own courses, credits, prerequisites, graduation or what to take>, '
    '"faculty": <true if it asks for an instructor, supervisor or research group>, '
    '"smalltalk": <true if it is only a greeting, thanks or a question about what you can do>, '
    '"itu": <false only if it clearly has nothing to do with this university or student life there; if unsure true>}'
)
TOPIC_PROMPT = (
    "A student describes a research interest. Reply with at most 8 short research keywords, in both English "
    "and Turkish, comma separated, closely related to it. No other text."
)

RECORD = (r"mezuniyetime|mezun olma(ma|m için)|kaç kredim|kalan (ders|kredi)|derslerim|hangi dersleri (alabilirim|almalıyım)|"
          r"[a-z]{3} ?\d{3}e?\b.*(alabilir|can i take)|can i take [a-z]{3} ?\d{3}|my (credits|courses|graduation)|what should i take|do i (still )?need to graduate")
FACULTY = r"hoca|danışman|öğretim üyesi|supervisor|advisor|professor|araştırma grubu"
SMALLTALK = (r"^\W*(merhaba|merhabalar|selam|selamlar|slm|mrb|hey|hi|hello|naber|nbr|nasılsın|nasilsin|günaydın|gunaydin|"
             r"iyi akşamlar|iyi aksamlar|teşekkürler|tesekkurler|teşekkür ederim|tesekkur ederim|sağ ?ol|sag ?ol|eyvallah|"
             r"thanks|thank you|neler yapabilirsin|ne yapabilirsin|ne işe yarıyorsun|what can you do|help|yardım|yardim)\W*$")


def _complete(system, user, timeout=8, max_tokens=200):
    """One short model call. Returns None when no model is configured or it fails: callers then go on without it."""
    if not ai_config.LLM_API_URL:
        return None
    try:
        res = httpx.post(
            ai_config.LLM_API_URL,
            headers={"Authorization": f"Bearer {ai_config.LLM_API_KEY}"} if ai_config.LLM_API_KEY else {},
            json={"model": ai_config.LLM_MODEL, **ai_config.request_options(max_tokens),
                  "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
            timeout=timeout,
        )
        res.raise_for_status()
        body = res.json()
        usage = body.get("usage") or {}
        logger.info("LLM helper model=%s prompt_tokens=%s completion_tokens=%s",
                    ai_config.LLM_MODEL, usage.get("prompt_tokens"), usage.get("completion_tokens"))
        return body["choices"][0]["message"]["content"].strip()
    except Exception as e:
        logger.warning("LLM helper call failed: %s", type(e).__name__)
        return None


def understand(question, history):
    lowered = question.replace("İ", "i").lower()
    plan = {
        "search": None,
        "record": bool(re.search(RECORD, lowered)),
        "faculty": bool(re.search(FACULTY, lowered)),
        "smalltalk": bool(re.search(SMALLTALK, lowered)),
        "off_topic": False,
    }
    talk = "\n".join(f"{m['sender']}: {m['content'][:300]}" for m in history[-4:])
    answer = _complete(UNDERSTAND_PROMPT, f"Today: {date.today().isoformat()}\nConversation:\n{talk}\n\nQuestion: {question}")
    if answer:
        try:
            data = json.loads(answer[answer.index("{"):answer.rindex("}") + 1])
            search = str(data.get("search") or "").strip()[:300]
            if search and search.lower() != question.lower():
                plan["search"] = search
            for key in ("record", "faculty", "smalltalk"):
                plan[key] = plan[key] or data.get(key) is True
            plan["off_topic"] = data.get("itu") is False and not any(plan[k] for k in ("record", "faculty", "smalltalk"))
        except (ValueError, TypeError, AttributeError):
            pass
    return plan


def expand_topic(query):
    answer = _complete(TOPIC_PROMPT, query[:500], max_tokens=80)
    return answer.replace("\n", " ")[:200] if answer else None


class _Source:
    """A passage built from ITU Compass's own data, shaped like a retrieved document passage."""
    def __init__(self, document_id, title, url, content, location):
        self.score = 1.0
        self.document = type("Doc", (), dict(document_id=document_id, title=title, version="ITU Compass",
                                             official_url=url, storage_path="", status="ACTIVE",
                                             document_type=location.upper()))()
        self.chunk = type("Chunk", (), dict(content=content, page_number=1))()
        self.location = location

    def passage(self):
        return {"score": self.score, "chunk": self.chunk, "document": self.document, "location": self.location}


def record_passage(db, user):
    """The student's progress as computed by the rule engine. No name, e-mail or grades are included."""
    profile = user.profile
    if not profile or not profile.curriculum_version_id:
        return None
    courses, rules, requirements = load_version(db, profile.curriculum_version_id)
    grades = student_grades(db, profile)
    lines = []
    if requirements:
        p = graduation_progress(courses, requirements, grades)
        lines.append(f"Credits earned: {p['earned_credits']} of {p['required_credits']} ({p['completion_percent']}% complete).")
        lines.append("Required courses still missing: " + (", ".join(
            f"{c['course_code']} {c['name']}" for c in p["required_remaining"]) or "none") + ".")
        for g in p["elective_groups"]:
            lines.append(f"{g['description']}: {g['remaining_credits']} credits remaining.")
    guide = course_guidance(courses, rules, grades)
    lines.append("Courses the student can take now: " + (", ".join(
        f"{c['course_code']} {c['name']}" for group in guide["eligible"].values() for c in group) or "none") + ".")
    lines.append("Blocked courses: " + ("; ".join(
        f"{c['course_code']} needs {', '.join(m['course_code'] for m in c['missing'])}" for c in guide["blocked"]) or "none") + ".")
    return _Source(0, "Your academic record (rule engine)", "/graduation", " ".join(lines), "record").passage()


def faculty_passage(db, text):
    profiles = [p for p in db.scalars(select(FacultyProfile)).all() if official_url(p.official_url)]
    results = match_faculty(profiles, text)[:6]
    if not results:
        return None
    lines = [f"{r['title']} {r['name']} ({r['department_code']}): {', '.join(r['areas'][:4])}.".strip() for r in results]
    content = "Faculty members whose listed research areas match (no statement about availability): " + " ".join(lines)
    return _Source(-1, "ITU faculty directory", "/supervisors", content, "directory").passage()
