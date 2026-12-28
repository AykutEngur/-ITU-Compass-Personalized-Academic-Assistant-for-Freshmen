# Deployment and verification

Use Python 3.12, Node 22 and a fresh PostgreSQL 16 database. The [local quick start](../README.md) uses SQLite and sample students. Keep those credentials and databases isolated from the public release.

## Current deployment (Render)

The course release runs on Render, region Frankfurt, as described in the Blueprint file `render.yaml`:

- `itu-compass-api`: Docker web service from `backend/Dockerfile`, command `sh start.sh`, health check `/api/health`, https://itu-compass-api.onrender.com
- `itu-compass-web`: Docker web service from `frontend/Dockerfile` with `NEXT_PUBLIC_API_URL=https://itu-compass-api.onrender.com`, https://itu-compass-web.onrender.com
- `itu-compass-db`: managed PostgreSQL 16. `config.py` changes a `postgresql://` URL to the psycopg2 driver.

`start.sh` applies the migrations, loads the demo data when `LOAD_DEMO_DATA=1`, imports the official ITU data and starts uvicorn. An import error is printed as a warning and does not stop the API. Render generates `JWT_SECRET`; `ADMIN_PASSWORD` and the optional `LLM_API_URL`, `LLM_API_KEY` and `LLM_MODEL` are entered in the Render dashboard, never in the repository. `www.sis.itu.edu.tr` sends an incomplete certificate chain, so `scripts/official_web.py` adds `backend/certs/letsencrypt-gen-y.pem` to the certifi trust store.

The free plan has limits: a service sleeps after 15 minutes without requests and the first request then takes about a minute, the instance has 0.1 CPU, and the free database expires after 30 days. The demo release keeps `LOAD_DEMO_DATA=1` so that the sample students Can and Elif exist; a real release turns it off. The Blueprint was created from the public Git URL, so Render does not deploy by itself: use Manual Deploy → Deploy latest commit, or the CI deploy job below.

## Production

1. Provision a private PostgreSQL database and persistent volume for STORAGE_DIR. Set DATABASE_URL (postgresql+psycopg2), JWT_SECRET (at least 32 random bytes), ADMIN_EMAIL, ADMIN_PASSWORD, CORS_ORIGINS (exact frontend origin), STORAGE_DIR, RELEASE_SHA and optional model endpoint, key and model variables in the host secret manager. Never enable COMPASS_FIXTURES. Use a new database for this release. A legacy database without schema_migrations requires a reviewed baseline and backup before migration.
2. Build backend/Dockerfile from backend. Startup applies numbered SQL files in order, verifies stored checksums, seeds departments and the administrator, and imports the reviewed directive and public profiles. The SHA-256 check stops import if the PDF changes. Review the new version and its applicability before replacing the pinned digest. Back up the database and PDFs together. Change embedding providers only after re-indexing all applicable documents.
3. Build frontend/Dockerfile from frontend with NEXT_PUBLIC_API_URL set to the public HTTPS API origin. Route HTTPS to the web container on 3000 and to the backend on PORT (default 8000). With Compose supply a URL-safe POSTGRES_PASSWORD and the environment variables named in docker-compose.yml. Run docker compose config --quiet before docker compose up --build. Keep database ports private.
4. Enter validated curricula in Admin before student use. Verify entry years, required credits, electives and prerequisite boundaries. Add calendar events and additional reviewed PDFs. The deployment does not load sample credentials or invent a curriculum. Use the local demo only for sample coursework.
5. Check /api/health, /docs and /openapi.json. Expect 200, database ok and the exact release SHA. In staging, stop the database after the API has started and verify 503, unhealthy and database unavailable. Restore service and check again.

## GitHub

Require backend, frontend and acceptance on main and disallow bypass. The workflow runs on pull requests and main pushes. Set the repository variable DEPLOY_ENABLED to true only after provisioning the target. Until then the deploy job is skipped and no release is claimed. Add the Render deploy hook URLs of the API and of the web service as the secrets DEPLOY_HOOK and DEPLOY_HOOK_WEB, and HEALTH_URL and WEB_URL as variables. The job calls each hook with `ref=<tested commit>` and waits until the health check reports that commit; on Render the health check reports `RENDER_GIT_COMMIT` when `RELEASE_SHA` is not set. The job requires a healthy matching revision and a reachable login page. An unconfigured hook fails the deployment job. Configure rollback to the previous image pair and restore from backup when schema compatibility requires it. Branch protection is set by the repository owner.
