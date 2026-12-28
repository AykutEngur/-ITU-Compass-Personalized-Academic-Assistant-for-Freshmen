# Emre Erbek: Backend & API, Project Manager

## WBS activities covered
- WBS-1.1 Database schema: `models_academic.py`, `models_docs.py`, `models_chat.py`, `models_extra.py`. The user/profile tables are in Aykut's `models.py`.
- WBS-1.2 Core API: `main.py` registers every router and the validation error format.
- WBS-4.2 Record completed courses: `routers/completed_courses.py`
- WBS-7.1 Persist chat sessions: `services/conversations.py`, `routers/conversations.py`
- WBS-14.1 Admin views: `routers/admin.py` and `frontend/app/admin/page.js` (documents, curricula, faculty, events)
- WBS-14.2 Validate admin actions: `services/admin_validation.py`
- WBS-17.1 Architecture and API docs: `docs/ARCHITECTURE.md`, `docs/API.md`

## What it does
- Completed courses accept only courses of the student's curriculum and the ITU grade scale. A second record for the same course needs retake confirmation. The latest attempt is marked.
- Conversations are listed by last activity and only their owner can open them ("Conversation not found" otherwise).
- Document upload checks that the file is a real PDF and that all metadata is there. Department-specific documents need at least one department. After upload the document is indexed right away (Efe's `process_document`).

## Tests
`cd backend && python -m pytest -q tests/test_completed_courses.py`
Upload validation is also tested in Efe's `tests/test_documents.py`.

## Fixed after the code review (25 December 2026)
- New CITATION table (`models_chat.py`): every cited document page of a supported answer is stored, so the database now has all 17 entities of the Requirements Analysis data model.
- Health check now tests the database and returns 503 when it is down (NFR-14, `main.py`).
- Admin can edit an existing curriculum version: `GET` and `PUT /api/admin/curricula/{version_id}` and an Edit button in the admin panel (UC-12 main flow, SC-11).
- Admin panel asks for confirmation before archiving or deleting, and handles an expired session during upload.
- Editing a completed-course record can no longer create two records of the same course in one semester.
