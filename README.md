# ITU Compass: Personalized Academic Assistant for Freshmen

ISE304 Software Engineering group project. A web app where ITU students ask questions answered from official documents with citations, plan courses with prerequisite checks and what-if scenarios, track graduation progress and find thesis supervisors.

[![CI](https://github.com/AykutEngur/-ITU-Compass-Personalized-Academic-Assistant-for-Freshmen/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/AykutEngur/-ITU-Compass-Personalized-Academic-Assistant-for-Freshmen/actions/workflows/ci.yml)

## Live demo

- Web app: https://itu-compass-web.onrender.com
- API health check: https://itu-compass-api.onrender.com/api/health
- API documentation (OpenAPI): https://itu-compass-api.onrender.com/docs

The release runs on Render (free plan) and deploys every commit to `main` automatically; see [deployment](docs/Deployment.md). The services sleep after 15 minutes without requests, so the first page can take about a minute to load. The assistant uses a hosted model through Groq. Sample login: `can@demo.itucompass.dev` / `Demo12345` (sample data only).

## Local delivery

Run **bash run-demo.sh** on macOS or Linux with Python 3.12, Node 22 and npm. Start Ollama with llama3.1:8b available for the model-assisted demo. First setup needs internet access. Use [the demonstration guide](docs/Demo.md) for credentials, the four-minute walkthrough and data boundaries.

## Manual setup

```
cd backend
pip install -r requirements.txt
# Set ADMIN_PASSWORD before the first seed to enable administrator access.
python -m scripts.seed_demo
python -m scripts.import_official
uvicorn app.main:app --reload --port 8000
```

In a second terminal:

```
cd frontend
npm install
npm run dev
```

Open http://localhost:3000 and log in with `can@demo.itucompass.dev` / `Demo12345`. More accounts and instructions: [docs/USER_GUIDE.md](docs/USER_GUIDE.md).

## Documentation

- [Architecture](docs/ARCHITECTURE.md)
- [API reference](docs/API.md)
- [User guide](docs/USER_GUIDE.md)
- [Testing](docs/TESTING.md): `cd backend && python -m pytest -q`

## Team and ownership

| Member | Role | Main code |
|---|---|---|
| Emre Erbek | Backend & API, Project Manager | database models, `main.py`, completed courses, conversation storage, admin API and panel, architecture and API docs |
| Aykut Engür | Authentication & Student Profile, Configuration Manager | auth, JWT, roles, profile, document version updates, conversation context, dashboard data, saved items, demo sources |
| Efe Sürücü | AI/RAG & Knowledge Base | PDF text, chunking, embeddings, retrieval, LLM, assistant, evaluation, faculty data |
| Konuralp Polat | Frontend & Dashboard, UI/UX | supervisor matching, navigation, dashboard, assistant, planner, graduation, supervisor pages |
| Samet Sav | QA & DevOps, Release Manager | faculty normalization, graduation criteria, demo seed, test setup, integration and acceptance tests, Docker, CI, user guide |
| Yeşim Gündoğdu | Academic Rules & Graduation Planner | grades, curriculum validation, prerequisite graph, course guidance, what-if, graduation progress, sample curriculum |

The demo transcript and ISE curricula are illustrative. The separate SBL plan includes 62 ITU credits and the calendar contains 13 selected events. The official importer indexes 86 articles across three regulations, 71 calendar entries and one [ITU internship directive](https://df.itu.edu.tr/docs/librariesprovider60/gmi-m-21-05-2026/1-it%C3%BC-staj-genel-esaslar%C4%B1.pdf) and four manually curated faculty profiles. HTTPS access is required for the regulations and calendar even when the internship PDF is supplied locally. Re-run the importer to refresh the sources. The calendar date in metadata is the retrieval date. The [Binghamton roadmap](https://www.binghamton.edu/international/dual-diploma-programs/roadmap.html) informs the separate 64-credit US outline and progression checks. Confirm equivalencies and the applicable plan at the fall 2026 boundary. Without LLM_API_URL the assistant supplies official links and reports service unavailability. Never use ITU credentials.

See [deployment](docs/Deployment.md), [design](docs/Design_Specification.md) and [acceptance evidence](docs/Test_Specification.md).
