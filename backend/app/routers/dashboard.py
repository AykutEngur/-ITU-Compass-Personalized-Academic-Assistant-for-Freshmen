from datetime import date
from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.deps import require_student
from app.models import User
from app.models_extra import AcademicEvent
from app.routers.saved_items import user_items, item_out
from app.services.conversations import list_conversations
from app.services.curriculum import load_version, student_grades
from app.services.graduation import graduation_progress

router = APIRouter(prefix="/api/dashboard", tags=["dashboard"])


@router.get("")
def dashboard(user: User = Depends(require_student), db: Session = Depends(get_db)):
    profile = user.profile
    progress = None
    progress_notice = None
    progress_error = None
    if profile and profile.curriculum_version_id:
        try:
            courses, rules, requirements = load_version(db, profile.curriculum_version_id)
            if not requirements:
                progress_notice = "Graduation requirements are not defined for your curriculum version yet."
            else:
                full = graduation_progress(courses, requirements, student_grades(db, profile))
                progress = {
                    "earned_credits": full["earned_credits"],
                    "required_credits": full["required_credits"],
                    "completion_percent": full["completion_percent"],
                    "required_remaining": len(full["required_remaining"]),
                    "all_requirements_met": full["all_requirements_met"],
                }
        except Exception:
            # UC-10 E1: one widget failing must not hide the others.
            db.rollback()
            progress_error = "Your progress could not be loaded. Please try again."

    widget_errors = []

    def widget(name, fetch):
        try:
            with db.begin_nested():
                return fetch()
        except Exception:
            widget_errors.append(name)
            return []

    today = date.today()
    events = widget("events", lambda: db.scalars(select(AcademicEvent).where(AcademicEvent.end_date >= today).order_by(AcademicEvent.start_date)).all())
    # Previous local demo installations retain synthetic events. Keep records intact.
    if any(e.link and "takvim.sis.itu.edu.tr" in e.link for e in events):
        legacy = {"Fall 2026 final exams", "Spring 2027 course registration", "Spring 2027 add and drop week"}
        events = [e for e in events if e.link or e.title not in legacy]
    saved = widget("saved_items", lambda: [item_out(i) for i in user_items(db, user)])
    recent = widget("recent_conversations", lambda: list_conversations(db, user, 5))
    return {
        "display_name": user.display_name,
        "profile_complete": bool(profile and profile.department_id and profile.entry_year),
        "has_curriculum": bool(profile and profile.curriculum_version_id),
        "progress": progress,
        "progress_notice": progress_notice,
        "progress_error": progress_error,
        "events": [
            {"event_id": e.event_id, "title": e.title, "start_date": e.start_date.isoformat(), "end_date": e.end_date.isoformat(), "link": e.link}
            for e in events
        ],
        "widget_errors": widget_errors,
        "saved_items": saved,
        "recent_conversations": [
            {"conversation_id": c.conversation_id, "title": c.title, "last_activity": c.last_activity.isoformat()}
            for c in recent
        ],
    }
