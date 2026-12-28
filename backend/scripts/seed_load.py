"""Prepare ten separate accounts in an isolated demo database after seed_demo."""
from app.database import SessionLocal
from scripts.seed_demo import seed_transcript

if __name__ == "__main__":
    with SessionLocal() as db:
        for i in range(10):
            seed_transcript(db, f"load{i}@demo.itucompass.dev", f"Load tester {i}")
