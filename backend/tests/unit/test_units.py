"""Unit tests UNIT-01 to UNIT-39 (Test Specification, Section 2.4.2).

Each test checks one function of the backend in isolation. External services (httpx), the database
session and ORM entities are replaced, so no network access or database is needed. The function name
starts with the test ID, so the pytest output shows which test case passed or failed.
"""
import json
from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import httpx
import jwt
import pymupdf
import pytest

from app.config import JWT_ALGORITHM, JWT_SECRET
from app.security import create_access_token, decode_access_token, hash_password, verify_password
from app.services import ai_config
from app.services.admin_validation import validate_event
from app.services.chunking import chunk_page, chunk_pages
from app.services.context import build_context
from app.services.curriculum import ranges_overlap
from app.services.document_versions import on_activated, same_document
from app.services.embeddings import DIM, EmbeddingError, cosine, embed, local_embedding
from app.services.faculty_normalize import FacultyDataError, normalize_profile, normalize_title, parse_date
from app.services.grades import grade_at_least, is_passing, latest_attempts, parse_semester, semester_key
from app.services.graduation import ALL_MET, graduation_progress
from app.services.llm import LlmUnavailable, ask_llm, cited_numbers, extractive_answer
from app.services.matching import match_faculty, terms
from app.services.pdf_text import PdfError, extract_pages
from app.services.planner import course_guidance
from app.services.prerequisites import build_graph, check_eligibility, find_cycle, unmet_prerequisites
from app.services.retrieval import year_in_range
from app.services.whatif import ScenarioError, apply_changes, run_scenario


# ---------- stubs that replace ORM entities ----------

def course(code, credits=5, category="REQUIRED", semester=1, name=None):
    return SimpleNamespace(course_code=code, name=name or f"Course {code}", credits=credits, category=category, semester=semester)


def requirement(kind, credits=None, course=None, category=None):
    return SimpleNamespace(requirement_type=kind, required_credits=credits, course=course, category=category, description=f"{kind} {category or ''}")


def passage(title, page, content):
    return {"score": 0.5, "document": SimpleNamespace(title=title), "chunk": SimpleNamespace(page_number=page, content=content)}


def faculty(fid, name, areas, pubs=()):
    return SimpleNamespace(
        faculty_id=fid, name=name, title="Prof. Dr.", department=SimpleNamespace(code="ISE"),
        research_areas=json.dumps(list(areas)), publications=json.dumps([{"title": t} for t in pubs]),
        official_url=f"https://example.edu/{fid}", last_verified_at=date(2026, 12, 1),
    )


def http_response(status, body=None):
    res = MagicMock()
    res.status_code = status
    res.json.return_value = body or {}
    if status >= 400:
        res.raise_for_status.side_effect = httpx.HTTPStatusError("error", request=MagicMock(), response=res)
    return res


# ---------- CMP-03 Auth & Access Control ----------

def test_unit_01_hash_and_verify_password():
    first = hash_password("Secret123")
    second = hash_password("Secret123")
    assert first != "Secret123" and first != second  # a new salt every time
    assert verify_password("Secret123", first)


def test_unit_02_wrong_password_and_malformed_hash():
    stored = hash_password("Secret123")
    assert verify_password("Secret124", stored) is False
    assert verify_password("Secret123", "not-a-bcrypt-hash") is False


def test_unit_03_token_claims():
    user = SimpleNamespace(user_id=7, role="STUDENT", token_version=2)
    payload = decode_access_token(create_access_token(user))
    assert payload["sub"] == "7" and payload["role"] == "STUDENT" and payload["ver"] == 2
    assert payload["exp"] > datetime.now(timezone.utc).timestamp()


def test_unit_04_changed_signature_is_rejected():
    token = create_access_token(SimpleNamespace(user_id=7, role="STUDENT", token_version=0))
    header, body, signature = token.split(".")
    forged = f"{header}.{body}.{'B' if signature[0] == 'A' else 'A'}{signature[1:]}"  # first character: all 6 bits count
    with pytest.raises(jwt.PyJWTError):
        decode_access_token(forged)


def test_unit_05_expired_token_is_rejected():
    payload = {"sub": "7", "role": "STUDENT", "ver": 0, "exp": datetime.now(timezone.utc) - timedelta(minutes=1)}
    token = jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGORITHM)
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


# ---------- CMP-07 Academic Rules Engine ----------

def test_unit_06_passing_grades():
    assert is_passing("DD") and is_passing("AA")
    assert not is_passing("FF") and not is_passing("VF") and not is_passing("XY")


def test_unit_07_min_grade_boundary():
    assert grade_at_least("CC", "CC")
    assert grade_at_least("AA", "CC")
    assert not grade_at_least("DC", "CC")
    assert not grade_at_least("FF", "DD")


def test_unit_08_parse_semester():
    assert parse_semester("2025 Fall") == (2025, "Fall")
    assert parse_semester("Fall 2025") is None
    assert parse_semester("") is None
    assert semester_key("2025 Spring") > semester_key("2024 Fall")
    assert semester_key("2025 Fall") > semester_key("2025 Summer") > semester_key("2025 Spring")
    assert semester_key("bad") == -1


def test_unit_09_latest_attempt_used():
    records = [("PHY 101E", "2024 Fall", "FF"), ("PHY 101E", "2025 Spring", "CB"), ("MAT 103E", "2024 Fall", "BB")]
    assert latest_attempts(records) == {"PHY 101E": "CB", "MAT 103E": "BB"}
    assert latest_attempts(list(reversed(records))) == {"PHY 101E": "CB", "MAT 103E": "BB"}


def test_unit_10_cycle_detected():
    cyclic = build_graph(["A", "B", "C"], [("B", "A", "DD"), ("C", "B", "DD"), ("A", "C", "DD")])
    assert set(find_cycle(cyclic)) == {"A", "B", "C"}
    acyclic = build_graph(["A", "B", "C"], [("B", "A", "DD"), ("C", "B", "DD")])
    assert find_cycle(acyclic) is None


def test_unit_11_unmet_prerequisite_lists_min_grade():
    graph = build_graph(["ISE 304", "ISE 401"], [("ISE 401", "ISE 304", "CC")])
    assert unmet_prerequisites(graph, "ISE 401", {"ISE 304": "DC"}) == [
        {"course_code": "ISE 304", "min_grade": "CC", "current_grade": "DC"}
    ]
    assert unmet_prerequisites(graph, "ISE 401", {}) == [{"course_code": "ISE 304", "min_grade": "CC", "current_grade": None}]
    assert unmet_prerequisites(graph, "ISE 401", {"ISE 304": "CC"}) == []


def test_unit_12_already_passed_not_eligible():
    graph = build_graph(["ISE 222", "ISE 304"], [("ISE 304", "ISE 222", "DD")])
    passed = check_eligibility(graph, "ISE 304", {"ISE 222": "BA", "ISE 304": "BB"})
    assert passed["already_passed"] and not passed["eligible"]
    retake = check_eligibility(graph, "ISE 304", {"ISE 222": "BA", "ISE 304": "FF"})
    assert not retake["already_passed"] and retake["eligible"]


def test_unit_13_entry_year_ranges_overlap():
    assert not ranges_overlap(2021, 2023, 2024, 2025)
    assert ranges_overlap(2021, 2024, 2024, 2025)  # shared boundary year
    assert ranges_overlap(2024, None, 2026, None)  # two open-ended versions
    assert not ranges_overlap(2024, 2025, 2026, None)


def test_unit_14_guidance_groups_eligible_and_blocked():
    courses = [
        course("A", semester=1), course("D", semester=1), course("B", semester=2),
        course("E", semester=2), course("C", category="TECH_ELECTIVE", semester=7),
    ]
    rules = [("B", "A", "DD"), ("E", "D", "DD")]
    result = course_guidance(courses, rules, {"D": "BB"})
    eligible = {cat: [i["course_code"] for i in items] for cat, items in result["eligible"].items()}
    assert eligible == {"REQUIRED": ["A", "E"], "TECH_ELECTIVE": ["C"]}
    reasons = {i["course_code"]: i["reason"] for items in result["eligible"].values() for i in items}
    assert reasons["A"] == "No prerequisites" and reasons["E"] == "Prerequisites met: D (min DD)"
    assert [b["course_code"] for b in result["blocked"]] == ["B"]
    assert result["blocked"][0]["missing"][0]["course_code"] == "A"


def test_unit_15_graduation_progress_values():
    x, y = course("X", 6), course("Y", 5)
    z, w = course("Z", 5, "TECH_ELECTIVE"), course("W", 5, "TECH_ELECTIVE")
    courses = [x, y, z, w]
    reqs = [requirement("TOTAL_CREDITS", 20), requirement("REQUIRED_COURSE", course=x),
            requirement("REQUIRED_COURSE", course=y), requirement("ELECTIVE_GROUP", 10, category="TECH_ELECTIVE")]

    partial = graduation_progress(courses, reqs, {"X": "BB", "Y": "FF", "Z": "CC"})
    assert partial["earned_credits"] == 11 and partial["completion_percent"] == 55
    assert [c["course_code"] for c in partial["required_remaining"]] == ["Y"]
    assert partial["elective_groups"][0]["remaining_credits"] == 5 and not partial["all_requirements_met"]

    # enough credits but a required course missing: never 100 %
    short = graduation_progress(courses, [requirement("TOTAL_CREDITS", 10)] + reqs[1:2] + reqs[2:3], {"X": "BB", "Z": "CC"})
    assert short["completion_percent"] == 99 and not short["all_requirements_met"]

    done = graduation_progress(courses, reqs, {"X": "BB", "Y": "CC", "Z": "CC", "W": "AA"})
    assert done["completion_percent"] == 100 and done["all_requirements_met"] and done["notice"] == ALL_MET

    none = graduation_progress(courses, [], {"X": "BB"})
    assert none["completion_percent"] is None and not none["requirements_defined"]


def test_unit_16_whatif_fail_sets_ff():
    assert apply_changes({}, [{"course_code": "A", "outcome": "FAIL"}], {"A"}) == {"A": "FF"}
    assert apply_changes({}, [{"course_code": "A", "outcome": "PASS"}], {"A"}) == {"A": "CC"}
    assert apply_changes({"A": "FF"}, [{"course_code": "A", "outcome": "RETAKE", "grade": "BB"}], {"A"}) == {"A": "BB"}


@pytest.mark.parametrize("change", [
    {"course_code": "XYZ 100", "outcome": "PASS"},
    {"course_code": "A", "outcome": "MAYBE"},
    {"course_code": "A", "outcome": "RETAKE"},
    {"course_code": "A", "outcome": "PASS", "grade": "FF"},
    {"course_code": "A", "outcome": "PASS", "grade": "XY"},
], ids=["unknown course", "unknown outcome", "retake without grade", "pass with failing grade", "grade off scale"])
def test_unit_17_whatif_rejects_bad_input(change):
    with pytest.raises(ScenarioError):
        apply_changes({}, [change], {"A"})


def test_unit_18_whatif_does_not_touch_input_and_reports_no_change():
    courses = [course("A", 5), course("B", 5, semester=2)]
    rules = [("B", "A", "DD")]
    grades = {"A": "BB"}
    same = run_scenario(courses, rules, [requirement("TOTAL_CREDITS", 10)], grades, [{"course_code": "A", "outcome": "PASS", "grade": "BB"}])
    assert grades == {"A": "BB"} and same["hypothetical"] and same["no_change"]

    fail = run_scenario(courses, rules, [requirement("TOTAL_CREDITS", 10)], grades, [{"course_code": "A", "outcome": "FAIL"}])
    assert grades == {"A": "BB"}
    assert not fail["no_change"] and fail["no_longer_eligible"] == ["B"] and fail["credits_after"] == 0


# ---------- CMP-05 Knowledge Base Management ----------

def test_unit_19_chunk_page_respects_word_limit():
    text = " ".join(f"Sentence number {i} has exactly eight words here." for i in range(60))
    chunks = chunk_page(text, max_words=120)
    assert len(chunks) > 1
    assert all(len(c.split()) <= 120 for c in chunks)
    last_sentence = chunks[0].split(". ")[-1]
    assert chunks[1].startswith(last_sentence)  # one sentence of overlap


def test_unit_20_chunks_keep_page_numbers():
    long_page = " ".join(f"Rule {i} applies to every student in the program." for i in range(40))
    result = chunk_pages([(1, "Short first page."), (3, long_page)])
    assert result[0] == {"page_number": 1, "chunk_index": 0, "content": "Short first page."}
    third = [c for c in result if c["page_number"] == 3]
    assert len(third) > 1 and [c["chunk_index"] for c in third] == list(range(len(third)))


def test_unit_21_local_embedding_normalized_and_deterministic():
    a = local_embedding("What is the attendance requirement for labs?")
    assert a == local_embedding("What is the attendance requirement for labs?")
    assert len(a) == DIM
    assert abs(sum(v * v for v in a) - 1.0) < 1e-9


def test_unit_22_cosine_similarity():
    v = local_embedding("course registration dates")
    assert abs(cosine(v, v) - 1.0) < 1e-9
    related = cosine(local_embedding("attendance requirement for labs"), local_embedding("lab attendance requirement"))
    unrelated = cosine(local_embedding("attendance requirement for labs"), local_embedding("football match yesterday"))
    assert related > 0.5 and unrelated < 0.12


def test_unit_23_remote_embedding_used_when_configured(monkeypatch):
    monkeypatch.setattr(ai_config, "EMBEDDING_API_URL", "https://embeddings.test/v1/embeddings")
    monkeypatch.setattr(ai_config, "EMBEDDING_API_KEY", "test-key")
    with patch("app.services.embeddings.httpx.post", return_value=http_response(200, {"data": [{"embedding": [0.1, 0.2]}]})) as post:
        assert embed(["hello"]) == [[0.1, 0.2]]
    kwargs = post.call_args.kwargs
    assert post.call_args.args[0] == "https://embeddings.test/v1/embeddings"
    assert kwargs["json"] == {"model": ai_config.EMBEDDING_MODEL, "input": ["hello"]}
    assert kwargs["headers"]["Authorization"] == "Bearer test-key"
    assert kwargs["timeout"] == ai_config.EMBEDDING_TIMEOUT


def test_unit_24_remote_embedding_failure(monkeypatch):
    monkeypatch.setattr(ai_config, "EMBEDDING_API_URL", "https://embeddings.test/v1/embeddings")
    with patch("app.services.embeddings.httpx.post", side_effect=httpx.TimeoutException("timed out")):
        with pytest.raises(EmbeddingError):
            embed(["hello"])
    with patch("app.services.embeddings.httpx.post", return_value=http_response(500)):
        with pytest.raises(EmbeddingError):
            embed(["hello"])


# ---------- CMP-06 Academic Assistant ----------

PASSAGES = [passage("Undergraduate Education Regulation", 3, "A student on probation may take at most 20 credits."),
            passage("Academic Calendar 2026-2027", 1, "Final exams start on 4 January 2027.")]


def test_unit_25_llm_returns_answer(monkeypatch):
    monkeypatch.setattr(ai_config, "LLM_API_URL", "https://llm.test/v1/chat/completions")
    body = {"choices": [{"message": {"content": "  You may take at most 20 credits [1].  "}}], "usage": {"prompt_tokens": 120, "completion_tokens": 12}}
    with patch("app.services.llm.httpx.post", return_value=http_response(200, body)) as post:
        answer = ask_llm("How many credits on probation?", PASSAGES, [{"sender": "STUDENT", "content": "Hi"}], "department ISE")
    assert answer == "You may take at most 20 credits [1]."
    messages = post.call_args.kwargs["json"]["messages"]
    assert messages[0]["role"] == "system"
    assert messages[1] == {"role": "user", "content": "Hi"}
    assert "[1] (Undergraduate Education Regulation, page 3)" in messages[-1]["content"]
    assert "[2] (Academic Calendar 2026-2027, page 1)" in messages[-1]["content"]
    assert post.call_args.kwargs["timeout"] == ai_config.LLM_TIMEOUT


def test_unit_26_llm_rate_limit_and_timeout(monkeypatch):
    monkeypatch.setattr(ai_config, "LLM_API_URL", "https://llm.test/v1/chat/completions")
    with patch("app.services.llm.httpx.post", return_value=http_response(429)):
        with pytest.raises(LlmUnavailable):
            ask_llm("question", PASSAGES, [], "")
    with patch("app.services.llm.httpx.post", side_effect=httpx.TimeoutException("timed out")):
        with pytest.raises(LlmUnavailable):
            ask_llm("question", PASSAGES, [], "")


def test_unit_27_extractive_answer_cites_passage():
    answer = extractive_answer(PASSAGES)
    assert "A student on probation may take at most 20 credits. [1]" in answer
    assert "Final exams start on 4 January 2027. [2]" in answer
    assert answer.startswith("Here is what the official documents say")


def test_unit_28_year_in_range():
    assert year_in_range(2024, None, None)
    assert year_in_range(2023, 2020, 2023)  # upper boundary included
    assert not year_in_range(2024, 2025, None)
    assert not year_in_range(2024, 2020, 2023)


# ---------- CMP-08 Supervisor Matching ----------

def test_unit_29_matching_ranks_by_shared_terms():
    profiles = [
        faculty(1, "Networks Person", ["computer networks"]),
        faculty(2, "Analytics Person", ["learning analytics"]),
        faculty(3, "ML Person", ["machine learning", "data mining"], ["Deep learning for student data"]),
    ]
    results = match_faculty(profiles, "machine learning")
    assert [r["name"] for r in results] == ["ML Person", "Analytics Person"]
    assert results[0]["score"] == 2 and results[1]["score"] == 1
    assert results[0]["matched_areas"] == ["machine learning"]
    assert results[0]["related_work"] == [{"title": "Deep learning for student data"}]


def test_unit_30_terms_drop_stopwords():
    assert terms("I am interested in the analysis of machine learning systems") == {"machine", "learning"}


def test_unit_31_title_normalization():
    assert normalize_title("prof dr") == "Prof. Dr."
    assert normalize_title("Doç. Dr.") == "Assoc. Prof. Dr."
    assert normalize_title("Dr. Öğr. Üyesi") == "Asst. Prof. Dr."
    assert normalize_title("Lecturer") == "Lecturer"


def test_unit_32_profile_without_url_rejected():
    raw = {"name": "No Link", "title": "Dr.", "department_code": "ISE", "research_areas": "testing", "publications": ["Research on testing"], "last_verified_at": "2026-12-01"}
    with pytest.raises(FacultyDataError):
        normalize_profile(raw)
    ok = normalize_profile({**raw, "official_url": "https://example.edu/no-link", "department_code": "ise"})
    assert ok["department_code"] == "ISE" and ok["research_areas"] == ["testing"]


def test_unit_33_date_formats():
    assert parse_date("05.12.2026") == date(2026, 12, 5)
    assert parse_date("2026-12-05") == date(2026, 12, 5)
    assert parse_date("05/12/2026") == date(2026, 12, 5)
    with pytest.raises(FacultyDataError):
        parse_date("yesterday")


# ---------- CMP-05 document versions ----------

def document(doc_id, title, kind="DIRECTIVE", published=date(2026, 1, 1), status="ACTIVE"):
    return SimpleNamespace(document_id=doc_id, title=title, document_type=kind, publication_date=published, status=status)


def test_unit_34_same_document_rule():
    assert same_document(document(1, " Exchange Program Guide "), document(2, "exchange program guide"))
    assert not same_document(document(1, "Exchange Program Guide"), document(2, "Exchange Program Guide", kind="REGULATION"))
    assert not same_document(document(1, "Exchange Program Guide"), document(2, "Internship Guide"))


def test_unit_35_on_activated_supersedes_older_version():
    new = document(10, "Exchange Program Guide", published=date(2026, 1, 1))
    older = document(1, "Exchange Program Guide", published=date(2025, 1, 1))
    other = document(2, "Internship Guide", published=date(2024, 1, 1))
    later = document(3, "Exchange Program Guide", published=date(2027, 1, 1))
    db = MagicMock()
    db.scalars.return_value.all.return_value = [older, other, later]
    assert on_activated(db, new) == [1]
    assert older.status == "SUPERSEDED" and other.status == "ACTIVE" and later.status == "ACTIVE"


# ---------- CMP-06 context ----------

def test_unit_36_context_limit_and_skips_service_errors():
    messages = []
    for i in range(5):
        messages.append(SimpleNamespace(sender="STUDENT", content=f"q{i}", evidence_status=None))
        status = "SERVICE_ERROR" if i == 4 else "SUPPORTED"
        messages.append(SimpleNamespace(sender="ASSISTANT", content=f"a{i}", evidence_status=status))
    conversation = SimpleNamespace(messages=messages)
    context = build_context(None, conversation, limit=4)
    assert [m["content"] for m in context] == ["a2", "q3", "a3", "q4"]
    assert all(m["content"] != "a4" for m in build_context(None, conversation))
    assert len(build_context(None, conversation)) == ai_config.CONTEXT_MESSAGES


# ---------- CMP-11 Administration ----------

def test_unit_37_event_dates_validated():
    assert validate_event({"title": "Exam week", "start_date": "2027-03-01", "end_date": "2027-03-01"})[0] == {}
    errors, _, _ = validate_event({"title": "Exam week", "start_date": "2027-03-02", "end_date": "2027-03-01"})
    assert "end_date" in errors
    errors, _, _ = validate_event({"title": "", "start_date": "01.03.2027", "end_date": "2027-03-01"})
    assert "title" in errors and "start_date" in errors


# ---------- CMP-05 PDF text ----------

def test_unit_38_pdf_text_extraction(tmp_path):
    good = tmp_path / "two_pages.pdf"
    doc = pymupdf.open()
    for text in ("Page one says hello.", "Page two says goodbye."):
        page = doc.new_page()
        page.insert_text((72, 72), text)
    doc.save(str(good))
    doc.close()
    assert extract_pages(str(good)) == [(1, "Page one says hello."), (2, "Page two says goodbye.")]

    damaged = tmp_path / "damaged.pdf"
    damaged.write_bytes(b"%PDF-1.4 this is not really a pdf")
    with pytest.raises(PdfError):
        extract_pages(str(damaged))

    blank = tmp_path / "scanned.pdf"
    doc = pymupdf.open()
    doc.new_page()
    doc.save(str(blank))
    doc.close()
    with pytest.raises(PdfError):
        extract_pages(str(blank))


# ---------- CMP-06 citations ----------

def test_unit_39_cited_numbers_only_valid_passages():
    assert cited_numbers("Rule A [1]. Rule B [3]. Rule C [7].", 3) == [1, 3]
    assert cited_numbers("See [2] and again [2].", 2) == [2]
    assert cited_numbers("No citation here.", 3) == []
    assert cited_numbers("Bad [0] number.", 3) == []
