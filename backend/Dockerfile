FROM python:3.12-slim
WORKDIR /app
# The official importer falls back to curl for ITU pages whose certificate chain httpx cannot verify.
RUN apt-get update && apt-get install -y --no-install-recommends curl ca-certificates && rm -rf /var/lib/apt/lists/*
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["sh", "-c", "python -m scripts.migrate && python -m scripts.import_official && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
