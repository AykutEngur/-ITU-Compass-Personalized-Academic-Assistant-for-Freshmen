# Efe Sürücü: AI/RAG & Knowledge Base

## WBS activities covered
- WBS-5.2 Index documents: `pdf_text.py` (page-by-page text), `chunking.py`, `embeddings.py`, `indexing.py`
- WBS-6.1 Grounded RAG pipeline: `retrieval.py`, `llm.py`, `routers/assistant.py`
- WBS-6.2 Citations and gaps: citations with title, version, link and pages; "no reliable information" reply under the threshold; service notice when the LLM fails
- WBS-6.3 Evaluate responses: `eval/questions.json`, `eval/evaluate.py`
- WBS-11.1 Curate faculty profiles: `data/faculty_profiles.json` (sample profiles; replace with real public ITU profiles)

## How it works
- Only applicable documents are searched: Active ones, plus Superseded ones whose entry-year range includes the student's entry year. A document must be university-wide or list the student's department.
- Without API keys it uses local keyword-hash embeddings and quotes the best passages. Set `LLM_API_URL`, `LLM_API_KEY`, `EMBEDDING_API_URL`, `EMBEDDING_API_KEY` in `.env` to use a real OpenAI-compatible LLM and embeddings.
- Relevance threshold: `RELEVANCE_THRESHOLD=0.12`. Tune it again if you switch to real embeddings, because the scores change.

## Checks
- `python -m scripts.seed_demo && python eval/evaluate.py`. Current result: top-1 retrieval 10/10, out-of-scope refused 3/3, no passages from another department.
- `python -m pytest -q tests/test_assistant.py tests/test_documents.py`

## Fixed after the code review (25 December 2026)
- Incomplete profile: nothing is stored and no search or LLM call is made; the question stays in the input field (UC-04 A3, `routers/assistant.py`).
- Citations: only the passages whose numbers [n] appear in the LLM answer are cited. An answer without a valid number is stored as INSUFFICIENT (FR-08, FR-09).
- Timeouts: LLM 9 s (was 20 s) and embedding 5 s (was 30 s), so replies stay within 15 s (NFR-05). Token usage of each LLM request is logged (NFR-17).
- Relevance threshold: 0.12 for the local keyword vectors and 0.60 when a real embedding service is set; both provisional (`services/ai_config.py`).
