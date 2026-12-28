# Aykut Engür: Authentication, Student Profile, Configuration Manager

## WBS activities covered
- WBS-2.1 Register users securely, WBS-2.2 JWT login/logout (T-02)
- WBS-3.1 Access roles, WBS-3.2 Protected access (T-03)
- WBS-4.1 Academic profile (T-04)
- WBS-5.1 Curate sources: `data/sources.json` and the sample PDFs
- WBS-5.3 Document updates: supersede, retry, archive
- WBS-7.2 Restore conversation context: `services/context.py`
- WBS-13.2 Dashboard data: `/api/dashboard` and saved items
- Configuration: `config.py`, `database.py`, `.env.example`

## What it does
- Registration with bcrypt hashes. A role sent by the client is ignored.
- Login gives a JWT with user id, role, token version and expiry. Wrong passwords and inactive accounts get the same message.
- Logout increases `token_version`, so all older tokens stop working.
- `require_student` / `require_admin` in `deps.py`. Every other module uses these.
- The profile picks the curriculum version that matches department and entry year.
- When a new document version becomes Active, the older one with the same title and type becomes Superseded. Admins can retry failed documents and archive any document.
- The assistant gets the last N messages of the conversation as context (`CONTEXT_MESSAGES`).
- Dashboard: progress summary, upcoming events, recent conversations and saved items.

## Tests
`cd backend && python -m pytest -q tests/test_auth.py tests/test_profile.py tests/test_access.py tests/test_dashboard.py`

## Access matrix (WBS-3.1)
| Feature | Visitor | Student | Administrator |
|---|---|---|---|
| Register, log in | Yes | – | – |
| Log out, own account, department list | – | Yes | Yes |
| Own profile, courses, chat, planner, tracker, matching, dashboard | – | Own data only | No (403) |
| Documents, curricula, faculty, events | – | No (403) | Yes |
| Other students' data | – | No | No |

## Fixed after the code review (25 December 2026)
- Registration no longer returns a token. Only the login response contains one (NFR-03); the register page now logs in right after registering (`routers/auth.py`, `frontend/app/register/page.js`).
- No JWT secret is kept in the code any more. Without `JWT_SECRET` a random key is used for that run only (NFR-14, `config.py`).
- Dashboard: if the progress widget fails, the other widgets are still shown with an error and a Retry button (UC-10 E1). Event links are returned (`routers/dashboard.py`).
- Saved items: an answer is saved only once, and only by the student who owns it (UC-04 A4, `routers/saved_items.py`).
