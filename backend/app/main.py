import os
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text

from app.database import Base, engine
from app import models, models_academic, models_docs, models_chat, models_extra
from app.routers import (
    auth, profile, departments, admin, completed_courses, conversations, assistant,
    document_updates, saved_items, dashboard, planner, supervisors,
)
from app.seed import run as run_seed

if engine.dialect.name == "sqlite":
    Base.metadata.create_all(bind=engine)
run_seed()

app = FastAPI(title="ITU Compass API")

origins = os.getenv("CORS_ORIGINS", "http://localhost:3000").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(RequestValidationError)
def validation_error(request: Request, exc: RequestValidationError):
    errors = {}
    for err in exc.errors():
        field = str(err["loc"][-1]) if err["loc"] else "body"
        message = err["msg"].replace("Value error, ", "")
        errors[field] = message
    return JSONResponse(status_code=422, content={"detail": "Please check the highlighted fields", "errors": errors})


for r in [auth, profile, departments, admin, completed_courses, conversations, assistant,
          document_updates, saved_items, dashboard, planner, supervisors]:
    app.include_router(r.router)


@app.get("/api/health")
def health():
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except Exception:
        return JSONResponse(status_code=503, content={"status": "unhealthy", "api": "ok", "database": "unavailable"})
    result = {"status": "ok", "api": "ok", "database": "ok"}
    # RELEASE_SHA is set by the host; Render sets RENDER_GIT_COMMIT to the deployed commit.
    revision = os.getenv("RELEASE_SHA") or os.getenv("RENDER_GIT_COMMIT")
    if revision:
        result["revision"] = revision
    return result
