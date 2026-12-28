# Konuralp Polat: Frontend & Dashboard, UI/UX

## WBS activities covered
- WBS-12.1 Matching and ranking: `services/matching.py`. Ranks faculty by the number of shared terms (keyword baseline, FR-16).
- WBS-12.2 Explain recommendations: matched areas, related work, official link, last-verified date and the advisory notice. There is no contact or apply action (FR-17).
- WBS-13.1 Student dashboard: `app/dashboard/page.js`
- WBS-15.1 Core pages: assistant, planner, graduation, supervisors, plus `NavBar.js` and `compass.css`
- WBS-15.2 Connect frontend to APIs: every page uses `lib/api.js`, with loading and error states. A 401 sends the user to login with "Your session has expired".
- `components/CompletedCourses.js`: the completed-courses table on the profile page, including the retake confirmation.

## Tests
`cd backend && python -m pytest -q tests/test_matching.py`
Frontend: `cd frontend && npm install && npm run build`

## Fixed after the code review (25 December 2026)
- Assistant page: handles the not-stored profile reply, shows all passage numbers of a citation and sends the message ID when an answer is saved.
- Dashboard: confirmation before removing a saved item, links to open saved items and events, error and Retry for the progress widget.
- Graduation page: shows the "all requirements met" notice and explains when progress is held at 99 %. Planner: "No change" message for what-if, FF offered only for a retake.
- Matching returns at most 10 results (`services/matching.py`). Removing a course record asks for confirmation (UC-03 A3).
