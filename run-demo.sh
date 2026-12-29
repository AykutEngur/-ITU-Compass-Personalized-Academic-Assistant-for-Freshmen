#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
ROOT=$PWD
umask 077
mkdir -p .demo
if [ ! -x .demo/bin/python ]; then
  python3.12 -m venv .demo
fi
source .demo/bin/activate
python -m pip install -q -r backend/requirements.txt
if [ ! -e .demo/secrets ]; then
  python - <<'PY'
import secrets
with open(".demo/secrets","x") as f:
    for key in ("JWT_SECRET","ADMIN_PASSWORD"):
        print("export",key+"="+secrets.token_hex(24),file=f)
PY
fi
source .demo/secrets
export DATABASE_URL="sqlite:///$ROOT/.demo/demo.db" STORAGE_DIR="$ROOT/.demo/storage"
export CORS_ORIGINS=http://localhost:3000 NEXT_PUBLIC_API_URL=http://localhost:8000
export NEXT_TELEMETRY_DISABLED=1
unset COMPASS_FIXTURES
if [ -z "${LLM_API_URL:-}" ] && curl -fsS --max-time 3 http://127.0.0.1:11434/api/tags 2>/dev/null | grep -q 'llama3.1:8b'; then
  export LLM_API_URL=http://127.0.0.1:11434/v1/chat/completions LLM_MODEL=llama3.1:8b LLM_TIMEOUT=13 TOP_K=1 LLM_STRUCTURED=1
  export LLM_API_KEY=""
  curl -fsS -d '{"model":"llama3.1:8b","keep_alive":"30m"}' http://127.0.0.1:11434/api/generate >/dev/null
elif [ -z "${LLM_API_URL:-}" ]; then
  echo "Local model unavailable. Without an external model, the assistant will show sources only."
fi
(cd frontend && npm ci && npm run build)
cd backend
python -m scripts.seed_demo
python -m scripts.import_official
python -m uvicorn app.main:app --port 8000 --host 127.0.0.1 &
api=$!
trap 'kill "$api" 2>/dev/null || true' EXIT
cd ../frontend
echo "Open http://localhost:3000/login · Local administrator password is in .demo/secrets"
node node_modules/next/dist/bin/next start -H 127.0.0.1 -p 3000
