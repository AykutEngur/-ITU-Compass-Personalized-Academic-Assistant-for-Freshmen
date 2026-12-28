# ITU Compass User Guide

## Demo accounts

| Role | E-mail | Password |
|---|---|---|
| Student with academic records (Can) | can@demo.itucompass.dev | Demo12345 |
| New student with empty profile (Elif) | elif@demo.itucompass.dev | Demo12345 |
| Administrator | admin@itucompass.dev | Set ADMIN_PASSWORD before initial setup |

Student records and the ISE curriculum are examples. The SBL plan covers only ITU terms. The 13 selected calendar events link to ITU. Chat also searches 71 calendar entries, the internship directive and three regulations. For registration dates specify the term and group, e.g. “Bahar UOLP ders kaydı ne zaman?” The Graduation page lists US terms separately from ITU credit progress. Check the GPA estimate against your transcript and confirm internships and transfer credits with both schools.

## Students

1. **Register** with your name, e-mail and a password of at least 8 characters with a letter and a number. Do not use your ITU password. After registering you are logged in and the profile page opens.
2. **Profile**: choose your department, entry year and class level and save. The system selects your curriculum. Then add your completed courses with semester and grade. If you add a course again, confirm that it is a retake; the latest attempt counts.
3. **Assistant**: try “Staj yapabilmek için kaç kredi gerekli?” Open the cited PDF page. If the model is unavailable, follow the source links. Every answer shows its sources with page numbers. If nothing reliable is found, the assistant tells you to contact your advisor. You can reopen old conversations and save an answer.
4. **Planner**: check if you can take a course, see eligible and blocked courses for next semester, and try what-if scenarios. Select eligible courses before saving a plan. Saved plans and hypothetical results reopen from Dashboard. Run a saved scenario again to refresh its results.
5. **Graduation**: see earned and required credits, remaining required courses and elective groups.
6. **Supervisors**: enter research interests or keywords to see matching faculty members. Filter by department. Matches are advisory only.
7. **Dashboard**: progress, upcoming events, recent conversations and saved items.

## Administrators

The admin panel has four tabs:

- **Documents**: upload a PDF with title, type, version, publication date, official URL, entry years and scope. The file is indexed right away. A newer version of the same title, scope, department set and type supersedes the old one. Failed documents can be retried, and any document can be archived.
- **Curricula**: paste a new curriculum version as JSON (see `backend/data/curricula/`), or select **Edit** on a version to add or change its courses, prerequisites and graduation requirements. Cycles, unknown courses, courses with 0 credits and overlapping entry years are rejected.
- **Faculty profiles**: add, edit or delete profiles. An official URL is required.
- **Academic events**: add, edit or delete events shown on student dashboards until their end date.

## Setup

See [local setup](../README.md) and [deployment](Deployment.md). Use a separate application password. Administrator credentials are created on the first seed only.

## Review a combined degree audit

With an SBL profile, open Graduation and select the original Binghamton Degree Works PDF under Combined degree audit. Choose Review worksheet. This reader supports incomplete 2024–25 Information Systems audits that report shortfalls for all four credit blocks. The API processes the file in memory and the page discards results on navigation. Leave the page before sharing your screen.

The combined totals already include accepted transfer credits. The ITU course percentage remains separate. The worksheet can include in-progress work. Its requirements percentage comes directly from Degree Works. Upload a refreshed audit after grade changes. The detected checklist may omit waivers or unrecognized requirements. Confirm writing substitutions, security electives, independent study, internships and DDP clearance with both schools.

## Local credit scenario

On the SBL graduation screen choose a JSON file with grades keyed by ITU course code, an applied Degree Works credit total, its transfer subtotal, and an accepted array of matching ITU course codes. For example, `{"grades":{"MTH 101":"AA","ISE 302":"IP"},"applied":4,"transfer":4,"accepted":["MTH 101"]}`. Use IP for current courses. This calculator assumes one-to-one credit transfers and a baseline without pending ITU courses. It does not grant credit or update the student profile. Reload the file to reset trial grades.
