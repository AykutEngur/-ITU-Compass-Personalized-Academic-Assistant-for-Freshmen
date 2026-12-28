# ITU Compass User Guide

## Demo accounts

| Role | E-mail | Password |
|---|---|---|
| Student with academic records (Can) | can@demo.itucompass.dev | Demo12345 |
| New student with empty profile (Elif) | elif@demo.itucompass.dev | Demo12345 |
| Administrator | admin@itucompass.dev | Admin12345 |

All documents, faculty profiles and the curriculum in the demo are **sample data** written for the demo. They are not official ITU data.

## Students

1. **Register** with your name, e-mail and a password of at least 8 characters with a letter and a number. Do not use your ITU password. After registering you are logged in and the profile page opens.
2. **Profile**: choose your department, entry year and class level and save. The system selects your curriculum. Then add your completed courses with semester and grade. If you add a course again, confirm that it is a retake; the latest attempt counts.
3. **Assistant**: ask questions about regulations, the calendar or your department's directives. Every answer shows its sources with page numbers. If nothing reliable is found, the assistant tells you to contact your advisor. You can reopen old conversations and save an answer.
4. **Planner**: check if you can take a course, see eligible and blocked courses for next semester, and try what-if scenarios. Scenarios never change your real records.
5. **Graduation**: see earned and required credits, remaining required courses and elective groups.
6. **Supervisors**: enter research interests or keywords to see matching faculty members. Matches are advisory only.
7. **Dashboard**: progress, upcoming events, recent conversations and saved items.

## Administrators

The admin panel has four tabs:

- **Documents**: upload a PDF with title, type, version, publication date, official URL, entry years and scope. The file is indexed right away. A newer version of the same title and type supersedes the old one. Failed documents can be retried, and any document can be archived.
- **Curricula**: paste a new curriculum version as JSON (see `backend/data/curricula/`), or select **Edit** on a version to add or change its courses, prerequisites and graduation requirements. Cycles, unknown courses, courses with 0 credits and overlapping entry years are rejected.
- **Faculty profiles**: add or delete profiles. An official URL is required.
- **Academic events**: add or delete events shown on student dashboards until their end date.

## Running the system

Local development:

```
cd backend
pip install -r requirements.txt
python -m scripts.seed_demo
uvicorn app.main:app --reload --port 8000
```

```
cd frontend
npm install
npm run dev
```

Open http://localhost:3000.

With Docker: `docker compose up --build`, then open http://localhost:3000.

Tests: `cd backend && python -m pytest -q`. Chatbot evaluation: `python eval/evaluate.py` (after seeding).

To reset the demo data, delete `backend/itu_compass.db` and `backend/storage/`, then run the seed script again.
