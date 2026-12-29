"""Load the faculty directory taken from official ITU department pages (data/official)."""
import json
from datetime import date
from pathlib import Path
from urllib.parse import quote

from sqlalchemy import select

from app.models import Department
from app.models_extra import FacultyProfile

DIRECTORY = Path(__file__).resolve().parent.parent / "data" / "official" / "faculty_directory.json"


def import_faculty(db):
    data = json.loads(DIRECTORY.read_text(encoding="utf-8"))
    departments = {d.code: d.department_id for d in db.scalars(select(Department)).all()}
    # A profile with publications (curated or entered by an administrator) is never replaced.
    known = {f.name for f in db.scalars(select(FacultyProfile)).all()}
    added = 0
    for row in data["profiles"]:
        if row["name"] in known or row["department_code"] not in departments:
            continue
        db.add(FacultyProfile(
            name=row["name"], title=row["title"], department_id=departments[row["department_code"]],
            research_areas=json.dumps(row["areas"], ensure_ascii=False), publications="[]",
            official_url=row["source_url"] + "#" + quote(row["name"]),
            last_verified_at=date.fromisoformat(data["verified_at"])))
        added += 1
    db.commit()
    return added
