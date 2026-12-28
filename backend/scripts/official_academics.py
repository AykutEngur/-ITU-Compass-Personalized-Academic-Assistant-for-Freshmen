import json
from datetime import date
from pathlib import Path
from sqlalchemy import select
from app.models import Department, CurriculumVersion
from app.models_extra import AcademicEvent
from app.services.curriculum import save_curriculum

CALENDAR = "https://www.takvim.sis.itu.edu.tr/AkademikTakvim/TR/akademik-takvim/index.php?takvimadi=15&taslak=856&akademikyil=854"
EVENTS = [
    ("Fall final examinations","01-02","01-17"),
    ("Spring course schedule published","01-04","01-04"),
    ("Fall make-up examinations","01-18","01-20"),
    ("UOLP, fourth-year and double major registration · 10:00–13:00","01-26","01-26"),
    ("Third-year registration · 14:00–17:00","01-26","01-26"),
    ("First-year registration · 14:00–17:00","01-27","01-27"),
    ("Second-year registration · 10:00–13:00","01-27","01-27"),
    ("Registration reopens for undergraduates","01-28","01-29"),
    ("Spring semester begins","02-01","02-01"),
    ("Spring course changes","02-01","02-12"),
    ("Course withdrawal","02-15","02-19"),
    ("Spring break","03-08","03-12"),
    ("Spring examination timetable published","03-22","03-22"),
]


def import_academics(db):
    department = db.scalar(select(Department).where(Department.code == "SBL"))
    if not db.scalar(select(CurriculumVersion).where(CurriculumVersion.department_id == department.department_id)):
        plan = Path(__file__).parents[1] / "data/official/sbl.json"
        save_curriculum(db, json.loads(plan.read_text()))
    for title, start, end in EVENTS:
        if not db.scalar(select(AcademicEvent).where(AcademicEvent.link == CALENDAR, AcademicEvent.title == title)):
            db.add(AcademicEvent(title=title, link=CALENDAR, start_date=date.fromisoformat("2027-"+start),
                                 end_date=date.fromisoformat("2027-"+end)))
    db.commit()
