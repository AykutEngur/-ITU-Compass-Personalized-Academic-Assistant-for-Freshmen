import json
import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from pydantic import BaseModel
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_admin
from app.models import User, Department, CurriculumVersion
from app.models_docs import SourceDocument, DocumentDepartment
from app.models_extra import FacultyProfile, AcademicEvent
from app.services import ai_config
from app.services.admin_validation import validate_document_form, validate_event
from app.services.curriculum import save_curriculum, update_curriculum, export_curriculum, CurriculumError, CurriculumNotFound
from app.services.faculty_normalize import normalize_profile, FacultyDataError
from app.services.indexing import process_document

router = APIRouter(prefix="/api/admin", tags=["admin"])


def document_out(d):
    return {
        "document_id": d.document_id,
        "title": d.title,
        "document_type": d.document_type,
        "version": d.version,
        "publication_date": d.publication_date.isoformat(),
        "official_url": d.official_url,
        "entry_year_from": d.entry_year_from,
        "entry_year_to": d.entry_year_to,
        "applicability_scope": d.applicability_scope,
        "departments": [dd.department.code for dd in d.departments],
        "status": d.status,
        "indexed_pages": len({c.page_number for c in d.chunks}),
        "failure_reason": d.failure_reason,
        "chunks": len(d.chunks),
    }


@router.get("/overview")
def admin_overview(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    students = db.scalar(select(func.count()).select_from(User).where(User.role == "STUDENT"))
    documents = db.scalar(select(func.count()).select_from(SourceDocument))
    faculty = db.scalar(select(func.count()).select_from(FacultyProfile))
    return {"admin": admin.display_name, "student_accounts": students, "documents": documents, "faculty_profiles": faculty}


@router.get("/documents")
def list_documents(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    docs = db.scalars(select(SourceDocument).order_by(SourceDocument.uploaded_at.desc(), SourceDocument.document_id.desc())).all()
    return [document_out(d) for d in docs]


def store_document(db, admin, form, file_bytes, filename):
    errors, parsed = validate_document_form(db, form, file_bytes, filename)
    if errors:
        raise HTTPException(status_code=422, detail={"message": "Please check the highlighted fields", "errors": errors})
    os.makedirs(ai_config.STORAGE_DIR, exist_ok=True)
    path = os.path.join(ai_config.STORAGE_DIR, f"{uuid.uuid4().hex}.pdf")
    with open(path, "wb") as f:
        f.write(file_bytes)
    document = SourceDocument(
        title=form["title"].strip(),
        document_type=form["document_type"],
        version=form["version"].strip(),
        publication_date=parsed["publication_date"],
        official_url=form["official_url"].strip(),
        entry_year_from=parsed["entry_year_from"],
        entry_year_to=parsed["entry_year_to"],
        applicability_scope=form["applicability_scope"],
        storage_path=path,
        status="UPLOADED",
        uploaded_by=admin.user_id,
    )
    for dept in parsed["departments"]:
        document.departments.append(DocumentDepartment(department_id=dept.department_id))
    db.add(document)
    db.commit()
    process_document(db, document)
    db.refresh(document)
    return document


@router.post("/documents", status_code=201)
async def upload_document(
    file: UploadFile = File(None),
    title: str = Form(""),
    document_type: str = Form(""),
    version: str = Form(""),
    publication_date: str = Form(""),
    official_url: str = Form(""),
    entry_year_from: str = Form(""),
    entry_year_to: str = Form(""),
    applicability_scope: str = Form(""),
    department_codes: str = Form(""),
    admin: User = Depends(require_admin),
    db: Session = Depends(get_db),
):
    file_bytes = await file.read(20 * 1024 * 1024 + 1) if file else b""
    form = {
        "title": title, "document_type": document_type, "version": version, "publication_date": publication_date,
        "official_url": official_url, "entry_year_from": entry_year_from, "entry_year_to": entry_year_to,
        "applicability_scope": applicability_scope, "department_codes": department_codes,
    }
    document = store_document(db, admin, form, file_bytes, file.filename if file else None)
    return document_out(document)


@router.get("/curricula")
def list_curricula(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    versions = db.scalars(select(CurriculumVersion).order_by(CurriculumVersion.department_id, CurriculumVersion.entry_year_from)).all()
    return [
        {
            "curriculum_version_id": v.curriculum_version_id,
            "department_code": v.department.code,
            "entry_year_from": v.entry_year_from,
            "entry_year_to": v.entry_year_to,
            "is_validated": v.is_validated,
        }
        for v in versions
    ]


@router.post("/curricula", status_code=201)
def add_curriculum(data: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    try:
        version = save_curriculum(db, data)
    except CurriculumError as e:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(e))
    return {"curriculum_version_id": version.curriculum_version_id}


@router.get("/curricula/{version_id}")
def get_curriculum(version_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    try:
        return export_curriculum(db, version_id)
    except CurriculumNotFound:
        raise HTTPException(status_code=404, detail="Curriculum version not found")


@router.put("/curricula/{version_id}")
def edit_curriculum(version_id: int, data: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    """UC-12 main flow: add or change courses, prerequisite rules and graduation requirements of a version."""
    try:
        version = update_curriculum(db, version_id, data)
    except CurriculumNotFound:
        raise HTTPException(status_code=404, detail="Curriculum version not found")
    except CurriculumError as e:
        db.rollback()
        raise HTTPException(status_code=422, detail=str(e))
    return {"curriculum_version_id": version.curriculum_version_id}


def faculty_out(f):
    return {
        "faculty_id": f.faculty_id,
        "name": f.name,
        "title": f.title,
        "department_code": f.department.code,
        "research_areas": json.loads(f.research_areas),
        "publications": json.loads(f.publications),
        "official_url": f.official_url,
        "last_verified_at": f.last_verified_at.isoformat(),
    }


def save_faculty(db, raw, existing=None):
    data = normalize_profile(raw)
    dept = db.scalar(select(Department).where(Department.code == data["department_code"]))
    if dept is None:
        raise FacultyDataError(f"Unknown department {data['department_code']}")
    fields = dict(
        name=data["name"],
        title=data["title"],
        department_id=dept.department_id,
        research_areas=json.dumps(data["research_areas"]),
        publications=json.dumps(data["publications"]),
        official_url=data["official_url"],
        last_verified_at=data["last_verified_at"],
    )
    profile = existing if existing is not None else FacultyProfile()
    for key, value in fields.items():
        setattr(profile, key, value)
    db.add(profile)
    db.commit()
    db.refresh(profile)
    return profile


@router.get("/faculty")
def list_faculty(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    return [faculty_out(f) for f in db.scalars(select(FacultyProfile).order_by(FacultyProfile.name)).all()]


@router.post("/faculty", status_code=201)
def add_faculty(data: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    try:
        return faculty_out(save_faculty(db, data))
    except FacultyDataError as e:
        raise HTTPException(status_code=422, detail=str(e))


@router.put("/faculty/{faculty_id}")
def edit_faculty(faculty_id: int, data: dict, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    existing = db.get(FacultyProfile, faculty_id)
    if existing is None:
        raise HTTPException(404, "Faculty profile not found")
    try:
        return faculty_out(save_faculty(db, data, existing))
    except FacultyDataError as e:
        raise HTTPException(422, str(e))


@router.delete("/faculty/{faculty_id}", status_code=204)
def delete_faculty(faculty_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    profile = db.get(FacultyProfile, faculty_id)
    if profile is None:
        raise HTTPException(status_code=404, detail="Faculty profile not found")
    db.delete(profile)
    db.commit()


class EventIn(BaseModel):
    title: str
    start_date: str
    end_date: str
    link: str | None = None


@router.get("/events")
def list_events(admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    events = db.scalars(select(AcademicEvent).order_by(AcademicEvent.start_date)).all()
    return [{"event_id": e.event_id, "title": e.title, "start_date": e.start_date.isoformat(), "end_date": e.end_date.isoformat(), "link": e.link} for e in events]


@router.post("/events", status_code=201)
def add_event(data: EventIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    errors, start, end = validate_event(data.model_dump())
    if errors:
        raise HTTPException(status_code=422, detail={"message": "Please check the highlighted fields", "errors": errors})
    event = AcademicEvent(title=data.title.strip(), start_date=start, end_date=end, link=data.link or None)
    db.add(event)
    db.commit()
    return {"event_id": event.event_id}


@router.put("/events/{event_id}")
def edit_event(event_id: int, data: EventIn, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    event = db.get(AcademicEvent, event_id)
    if event is None:
        raise HTTPException(404, "Event not found")
    errors, start, end = validate_event(data.model_dump())
    if errors:
        raise HTTPException(422, {"message": "Check the fields", "errors": errors})
    event.title, event.start_date, event.end_date = data.title.strip(), start, end
    event.link = data.link or None
    db.commit()
    return {"event_id": event_id}


@router.delete("/events/{event_id}", status_code=204)
def delete_event(event_id: int, admin: User = Depends(require_admin), db: Session = Depends(get_db)):
    event = db.get(AcademicEvent, event_id)
    if event is None:
        raise HTTPException(status_code=404, detail="Event not found")
    db.delete(event)
    db.commit()
