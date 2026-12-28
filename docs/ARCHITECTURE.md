# ITU Compass Architecture

## Components

| Layer | Technology | Folder |
|---|---|---|
| Frontend | Next.js (React), runs in the browser | `frontend/` |
| Backend API | FastAPI (Python) | `backend/app/` |
| Database | PostgreSQL in deployment, SQLite for local development | set by `DATABASE_URL` |
| File storage | Folder or volume for uploaded PDFs | set by `STORAGE_DIR` |
| LLM Service (UT-03) | Any OpenAI-compatible chat API | set by `LLM_API_URL` |
| Embedding Service (UT-04) | Any OpenAI-compatible embedding API | set by `EMBEDDING_API_URL` |

An unset LLM endpoint returns SERVICE_ERROR and source links when evidence exists. Extractive responses and example.edu data are isolated to the fixture suite. A change of embedding model requires re-indexing.

## Backend modules

| Module | Files | Requirements |
|---|---|---|
| Authentication and roles | `security.py`, `deps.py`, `routers/auth.py` | FR-01 – FR-03, NFR-01 – NFR-03 |
| Profile | `routers/profile.py`, `routers/departments.py` | FR-04 |
| Completed courses | `routers/completed_courses.py`, `services/grades.py` | FR-05 |
| Documents and indexing | `routers/admin.py`, `routers/document_updates.py`, `services/pdf_text.py`, `chunking.py`, `embeddings.py`, `indexing.py`, `document_versions.py` | FR-06, FR-07 |
| Assistant (RAG) | `routers/assistant.py`, `services/retrieval.py`, `llm.py`, `context.py`, `conversations.py` | FR-08 – FR-11, FR-22 |
| Curriculum and rules | `services/curriculum.py`, `prerequisites.py`, `planner.py`, `whatif.py`, `graduation.py`, `routers/planner.py` | FR-12 – FR-15, FR-19 |
| Supervisor matching | `services/matching.py`, `services/faculty_normalize.py`, `routers/supervisors.py` | FR-16, FR-17, FR-20 |
| Dashboard and saved items | `routers/dashboard.py`, `routers/saved_items.py` | FR-18, FR-21 |

## Data model

The tables follow Section 5 of the Requirements Analysis Report:

- `models.py`: USER, DEPARTMENT, STUDENT_PROFILE, CURRICULUM_VERSION
- `models_academic.py`: COURSE, PREREQUISITE_RULE, GRADUATION_REQUIREMENT, COMPLETED_COURSE
- `models_docs.py`: SOURCE_DOCUMENT, DOCUMENT_DEPARTMENT, DOCUMENT_CHUNK
- `models_chat.py`: CONVERSATION, MESSAGE, CITATION
- `models_extra.py`: FACULTY_PROFILE, SAVED_ITEM, ACADEMIC_EVENT

Embeddings are stored as JSON text in `document_chunks.embedding` and compared in Python. For larger document sets, change this column to a pgvector `vector` column and run the similarity search in PostgreSQL.

## Request flow for a question (UC-04)

1. The frontend sends `POST /api/assistant/ask` with the JWT.
2. `require_student` checks the token signature, expiry, role and token version.
3. If the profile has no department or entry year, the assistant asks the student to complete it and nothing is stored (UC-04 A3). Otherwise the question is stored.
4. Search filters by status, official domain, department and year. Local retrieval combines term and adjacent-pair overlap with cosine similarity. Remote retrieval uses cosine similarity.
5. Insufficient evidence skips generation. Every generated sentence needs a valid passage number. Source numbers alone cannot establish factual entailment.
6. The reply, its citations and evidence status are stored in the conversation; each cited document page is also stored in the `citations` table.

Default limits are 1,000 question characters, 6 recent messages, 4 passages, 18,000 input characters, 600 output tokens, 5 seconds for embeddings and 9 seconds for generation. Measure end-to-end latency separately.

## Rules that never use the LLM

Eligibility, course guidance, what-if and graduation progress are calculated by the rule engine in `services/`, so the same input always gives the same output.

## Local delivery model

Set LLM_STRUCTURED=1 for an endpoint supporting JSON Schema. The model selects a numbered excerpt or refuses. The server checks that the excerpt comes from the cited passage before attaching a page link. The local launcher selects one top passage for Llama 3.1 8B with a 13-second timeout. Run python -m scripts.acceptance_chat against a seeded demo with BASE_URL set to its API origin.
