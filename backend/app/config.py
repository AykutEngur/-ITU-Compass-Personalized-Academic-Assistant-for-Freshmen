import os
import secrets
import warnings
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./itu_compass.db")
# Hosts such as Render give postgresql:// or postgres:// addresses. SQLAlchemy 2.1 would then load
# psycopg 3, but this project installs psycopg2, so the driver is named explicitly.
for _prefix in ("postgresql://", "postgres://"):
    if DATABASE_URL.startswith(_prefix):
        DATABASE_URL = "postgresql+psycopg2://" + DATABASE_URL[len(_prefix):]
JWT_SECRET = os.getenv("JWT_SECRET", "")
if not JWT_SECRET:
    # No secret is kept in the repository (NFR-14). Without JWT_SECRET a random key is used for this run only.
    JWT_SECRET = secrets.token_urlsafe(48)
    warnings.warn("JWT_SECRET is not set: using a random key, so tokens become invalid after a restart.")
JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))
ADMIN_EMAIL = os.getenv("ADMIN_EMAIL", "admin@itucompass.dev")
ADMIN_PASSWORD = os.getenv("ADMIN_PASSWORD", "")
if DATABASE_URL.startswith("postgresql") and (not os.getenv("JWT_SECRET") or not ADMIN_PASSWORD):
    raise RuntimeError("PostgreSQL requires JWT_SECRET and ADMIN_PASSWORD")
if not ADMIN_PASSWORD:
    ADMIN_PASSWORD = "Admin12345" if os.getenv("COMPASS_FIXTURES") == "1" else secrets.token_urlsafe(32)
