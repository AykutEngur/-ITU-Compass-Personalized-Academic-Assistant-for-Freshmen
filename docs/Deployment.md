# Deployment and verification

Use Python 3.12, Node 22 and a fresh PostgreSQL 16 database. The [local quick start](../README.md) uses SQLite and sample students. Keep those credentials and databases isolated from the public release.

## Production

1. Provision a private PostgreSQL database and persistent volume for STORAGE_DIR. Set DATABASE_URL (postgresql+psycopg2), JWT_SECRET (at least 32 random bytes), ADMIN_EMAIL, ADMIN_PASSWORD, CORS_ORIGINS (exact frontend origin), STORAGE_DIR, RELEASE_SHA and optional model endpoint, key and model variables in the host secret manager. Never enable COMPASS_FIXTURES. Use a new database for this release. A legacy database without schema_migrations requires a reviewed baseline and backup before migration.
2. Build backend/Dockerfile from backend. Startup applies numbered SQL files in order, verifies stored checksums, seeds departments and the administrator, and imports the reviewed directive and public profiles. The SHA-256 check stops import if the PDF changes. Review the new version and its applicability before replacing the pinned digest. Back up the database and PDFs together. Change embedding providers only after re-indexing all applicable documents.
3. Build frontend/Dockerfile from frontend with NEXT_PUBLIC_API_URL set to the public HTTPS API origin. Route HTTPS to the web container on 3000 and to the backend on PORT (default 8000). With Compose supply a URL-safe POSTGRES_PASSWORD and the environment variables named in docker-compose.yml. Run docker compose config --quiet before docker compose up --build. Keep database ports private.
4. Enter validated curricula in Admin before student use. Verify entry years, required credits, electives and prerequisite boundaries. Add calendar events and additional reviewed PDFs. The deployment does not load sample credentials or invent a curriculum. Use the local demo only for sample coursework.
5. Check /api/health, /docs and /openapi.json. Expect 200, database ok and the exact release SHA. In staging, stop the database after the API has started and verify 503, unhealthy and database unavailable. Restore service and check again.

## GitHub

Require backend, frontend and acceptance on main and disallow bypass. The workflow runs on pull requests and main pushes. Set the repository variable DEPLOY_ENABLED to true only after provisioning the target. Until then the deploy job is skipped and no release is claimed. Configure a production environment with DEPLOY_HOOK as a secret and HEALTH_URL and WEB_URL as variables. The hook must accept an HTTPS POST carrying a revision field, deploy both images from that commit and set RELEASE_SHA. The job requires a healthy matching revision and a reachable login page. An unconfigured hook fails the deployment job. Configure rollback to the previous image pair and restore from backup when schema compatibility requires it. No cloud account, repository rule or production endpoint is provisioned by this file.
