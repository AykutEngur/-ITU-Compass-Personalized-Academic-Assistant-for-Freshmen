"""Apply immutable PostgreSQL migrations under a transaction-scoped lock."""
from hashlib import sha256
from pathlib import Path
from sqlalchemy import text
from app.database import engine


def migrate():
    if engine.dialect.name != "postgresql":
        raise RuntimeError("Set DATABASE_URL to a PostgreSQL database")
    with engine.begin() as conn:
        conn.execute(text("SELECT pg_advisory_xact_lock(3042026)"))
        conn.execute(text("CREATE TABLE IF NOT EXISTS schema_migrations (version text PRIMARY KEY, digest text NOT NULL)"))
        applied = dict(conn.execute(text("SELECT version, digest FROM schema_migrations")).all())
        for path in sorted((Path(__file__).resolve().parents[1] / "migrations").glob("*.sql")):
            sql = path.read_text()
            digest = sha256(sql.encode()).hexdigest()
            if path.name in applied:
                if applied[path.name] != digest:
                    raise RuntimeError(f"Unexpected change to {path.name}")
                continue
            conn.exec_driver_sql(sql)
            conn.execute(text("INSERT INTO schema_migrations VALUES (:v, :d)"), dict(v=path.name, d=digest))


if __name__ == "__main__":
    migrate()
