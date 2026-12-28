# ITU Compass User Guide

## Demo accounts

| Role | E-mail | Password |
|---|---|---|
| Student with academic records (Can) | can@demo.itucompass.dev | Demo12345 |
| New student with empty profile (Elif) | elif@demo.itucompass.dev | Demo12345 |
| Administrator | admin@itucompass.dev | Set ADMIN_PASSWORD before initial setup |

The student records, curriculum and events are examples. The initial official collection covers internships and four faculty profiles.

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
