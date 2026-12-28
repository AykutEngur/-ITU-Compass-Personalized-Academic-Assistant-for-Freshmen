# ITU Compass API

Generated from the FastAPI routes. Interactive docs with request and response schemas: http://localhost:8000/docs

| Module | Method | Path | Access |
|---|---|---|---|
|  | GET | `/api/health` | Public (reports API and database status, 503 if the database is down) |
| admin | GET | `/api/admin/curricula` | Administrator |
| admin | POST | `/api/admin/curricula` | Administrator |
| admin | GET | `/api/admin/curricula/{version_id}` | Administrator |
| admin | PUT | `/api/admin/curricula/{version_id}` | Administrator |
| admin | GET | `/api/admin/documents` | Administrator |
| admin | POST | `/api/admin/documents` | Administrator |
| admin | GET | `/api/admin/events` | Administrator |
| admin | POST | `/api/admin/events` | Administrator |
| admin | PUT | `/api/admin/events/{event_id}` | Administrator |
| admin | DELETE | `/api/admin/events/{event_id}` | Administrator |
| admin | GET | `/api/admin/faculty` | Administrator |
| admin | POST | `/api/admin/faculty` | Administrator |
| admin | PUT | `/api/admin/faculty/{faculty_id}` | Administrator |
| admin | DELETE | `/api/admin/faculty/{faculty_id}` | Administrator |
| admin | GET | `/api/admin/overview` | Administrator |
| assistant | POST | `/api/assistant/ask` | Student (own data only) |
| auth | POST | `/api/auth/login` | Public |
| auth | POST | `/api/auth/logout` | Logged-in user |
| auth | GET | `/api/auth/me` | Logged-in user |
| auth | POST | `/api/auth/register` | Public |
| completed courses | GET | `/api/profile/courses` | Student (own data only) |
| completed courses | POST | `/api/profile/courses` | Student (own data only) |
| completed courses | DELETE | `/api/profile/courses/{record_id}` | Student (own data only) |
| completed courses | PUT | `/api/profile/courses/{record_id}` | Student (own data only) |
| conversations | GET | `/api/conversations` | Student (own data only) |
| conversations | DELETE | `/api/conversations/{conversation_id}` | Student (own data only) |
| conversations | GET | `/api/conversations/{conversation_id}` | Student (own data only) |
| dashboard | GET | `/api/dashboard` | Student (own data only) |
| departments | GET | `/api/departments` | Logged-in user |
| document updates | POST | `/api/admin/documents/{document_id}/archive` | Administrator |
| document updates | POST | `/api/admin/documents/{document_id}/retry` | Administrator |
| planner | GET | `/api/graduation` | Student (own data only) |
| planner | POST | `/api/graduation/worksheet` | SBL student, multipart PDF up to 5 MB, processed in memory |
| planner | GET | `/api/planner/courses` | Student (own data only) |
| planner | GET | `/api/planner/eligibility/{course_code}` | Student (own data only) |
| planner | GET | `/api/planner/guidance` | Student (own data only) |
| planner | POST | `/api/planner/what-if` | Student (own data only) |
| profile | GET | `/api/profile` | Student (own data only) |
| profile | PUT | `/api/profile` | Student (own data only) |
| saved items | GET | `/api/saved-items` | Student (own data only) |
| saved items | POST | `/api/saved-items` | Student (own data only) |
| saved items | DELETE | `/api/saved-items/{item_id}` | Student (own data only) |
| supervisors | POST | `/api/supervisors/match` | Student (own data only) |

`POST /api/auth/register` returns the new user without a token; the client then calls `/api/auth/login`. Only the login response contains an access token (NFR-03).

`PUT /api/admin/curricula/{version_id}` changes the courses, prerequisite rules and graduation requirements of a version in place. Department and entry years cannot change, and a course that has completed-course records cannot be removed.

Errors use `{"detail": ...}`. Validation errors also return `errors` with one message per field. 401 means the token is missing, expired, tampered or revoked by logout. 403 means the role is not allowed.
