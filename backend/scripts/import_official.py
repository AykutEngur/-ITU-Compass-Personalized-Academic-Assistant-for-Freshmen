"""Import a reviewed, pinned ITU PDF and manually curated public profiles."""
import hashlib
from scripts.official_web import import_regulations, import_calendar, import_more
from scripts.official_academics import import_academics
from scripts.import_faculty import import_faculty
from pathlib import Path
import sys
import httpx
from sqlalchemy import select
from app.database import SessionLocal
from app.models import User
from app.models_docs import SourceDocument
from app.models_extra import FacultyProfile
from app.routers.admin import save_faculty, store_document
from app.seed import seed

URL = "https://df.itu.edu.tr/docs/librariesprovider60/gmi-m-21-05-2026/1-it%C3%BC-staj-genel-esaslar%C4%B1.pdf"
DIGEST = "3168272c52d5b159e1fee2a8dd07afe1e8634ff10ff1e76b3acbc17f6bd1ce5e"
TITLE = "İTÜ Staj Genel Esasları"
PROFILES = [
    ("alicakmak", "Ali Çakmak", "BLG", "bioinformatics, data mining, metabolic flux, veri madenciliği, biyoinformatik",
     "Genome-Scale Metabolic Flux Analysis Meets Polygenic Risk Scores", 2026),
    ("tantug", "Ahmet Cüneyd Tantuğ", "YAP", "machine learning, natural language processing, named entity recognition, yapay öğrenme, doğal dil işleme",
     "ANEC: An Amharic Named Entity Corpus and Transformer Based Recognizer", 2023),
    ("sariel", "Sanem Sarıel", "YAP", "robotics, action recognition, algorithms, robotik, algoritmalar",
     "Real-Time Manipulation Action Recognition with a Factorized Graph Sequence Encoder", 2025),
    ("merturk", "Mehmet Ali Ertürk", "SIB", "cyber security, computer networks, 5G, siber güvenlik, bilgisayar ağları",
     "Emulation Digital Twin Framework: Case Study on NGAP Attacks in 5G Control Plane", 2026),
]


def import_directive(db, admin, path=None):
    existing = db.scalar(select(SourceDocument).where(SourceDocument.official_url == URL))
    if not existing:
        if path:
            pdf = Path(path).read_bytes()
        else:
            try:
                response = httpx.get(URL, timeout=30)
                response.raise_for_status()
                pdf = response.content
            except httpx.ConnectError:
                import subprocess
                pdf = subprocess.check_output(["curl", "-fsS", "--max-time", "30", URL])
        if hashlib.sha256(pdf).hexdigest() != DIGEST:
            raise ValueError("Document changed. Review the new edition before import.")
        existing = store_document(db, admin, dict(title=TITLE, version="Senato 894 · 15.10.2025",
            document_type="DIRECTIVE", publication_date="2025-10-15", official_url=URL,
            entry_year_from="", entry_year_to="", applicability_scope="UNIVERSITY",
            department_codes=""), pdf, "staj.pdf")
    if existing.status == "FAILED":
        raise RuntimeError(existing.failure_reason)


def run(path=None):
    failed = []
    with SessionLocal() as db:
        seed(db)
        import_academics(db)
        admin = db.scalar(select(User).where(User.role == "ADMIN"))
        # Each web source is imported on its own, so one unreachable page does not stop the others.
        for name, step in (("regulations", lambda: import_regulations(db, admin)),
                           ("academic calendar", lambda: import_calendar(db, admin)),
                           ("internship directive", lambda: import_directive(db, admin, path))):
            try:
                step()
            except Exception as exc:
                db.rollback()
                failed.append(name)
                print(f"WARNING: {name} not imported: {exc}", file=sys.stderr)
        for slug, name, code, areas, title, year in PROFILES:
            link = f"https://akademi.itu.edu.tr/en/{slug}/Publications"
            if not db.scalar(select(FacultyProfile).where(FacultyProfile.official_url == link)):
                save_faculty(db, dict(name=name, department_code=code, research_areas=areas,
                    title="Prof. Dr." if slug == "sariel" else "Assoc. Prof. Dr.",
                    publications=[dict(title=title, year=year)], official_url=link,
                    last_verified_at="2026-12-28"))
        import_faculty(db)
        # Extra sources only widen the knowledge base: a page that cannot be read is reported, not fatal.
        for title in import_more(db, admin):
            print(f"WARNING: extra source not imported: {title}", file=sys.stderr)
    if failed:
        sys.exit("Official import incomplete: " + ", ".join(failed))


if __name__ == "__main__":
    run(sys.argv[1] if len(sys.argv) > 1 else None)
