#!/bin/sh
# Container start for hosted deployments (Render uses it through render.yaml).
# Same steps as the Dockerfile CMD. With LOAD_DEMO_DATA=1 it also loads the sample ISE curriculum,
# the demo students and the ten load-test accounts. Use that only for the demo/staging environment.
set -e
python -m scripts.migrate
if [ "${LOAD_DEMO_DATA:-0}" = "1" ]; then
  python -m scripts.seed_demo
  python -m scripts.seed_load
fi
# The API also starts when an ITU page cannot be reached from the host; the log then shows the warning.
python -m scripts.import_official || echo "WARNING: official import failed, see the error above"
exec uvicorn app.main:app --host 0.0.0.0 --port "${PORT:-8000}"
