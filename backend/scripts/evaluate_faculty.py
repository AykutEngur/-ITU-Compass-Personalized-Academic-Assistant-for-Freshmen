from sqlalchemy import select
from app.database import SessionLocal
from app.models_extra import FacultyProfile
from app.services.matching import match_faculty
from app.services.provenance import official_url

TOPICS = {
    "robotics": "Sanem Sarıel",
    "bioinformatics": "Ali Çakmak",
    "natural language processing": "Ahmet Cüneyd Tantuğ",
    "computer networks": "Mehmet Ali Ertürk",
    "metabolic flux": "Ali Çakmak",
}

if __name__ == "__main__":
    with SessionLocal() as db:
        # Directory entries carry no publications; this check is about the curated profiles that do.
        profiles = [p for p in db.scalars(select(FacultyProfile)) if official_url(p.official_url) and p.publications != "[]"]
        for topic, expected in TOPICS.items():
            results = match_faculty(profiles, topic)
            assert results and results[0]["name"] == expected, topic
            assert all(r["related_work"] and r["shared_terms"] and r["last_verified_at"] for r in results)
            print(topic, "→", expected)
        assert not match_faculty(profiles, "medieval ceramics")
