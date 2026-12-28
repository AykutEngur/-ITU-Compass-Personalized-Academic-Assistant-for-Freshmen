from app.services.provenance import official_url
from datetime import date
from sqlalchemy import select

from app.models import Department

DOCUMENT_TYPES = {"REGULATION", "CURRICULUM", "CALENDAR", "DIRECTIVE", "OTHER"}
MAX_PDF_SIZE = 20 * 1024 * 1024


def validate_document_form(db, form, file_bytes, filename):
    errors = {}
    if not filename or not filename.lower().endswith(".pdf") or not file_bytes.startswith(b"%PDF"):
        errors["file"] = "Please upload a PDF file"
    elif len(file_bytes) > MAX_PDF_SIZE:
        errors["file"] = "The PDF is larger than 20 MB"

    for field in ("title", "version", "official_url", "publication_date"):
        if not (form.get(field) or "").strip():
            errors[field] = "This field is required"

    if form.get("official_url") and not official_url(form["official_url"]):
        errors["official_url"] = "Enter an HTTPS link to an ITU source"

    if form.get("document_type") not in DOCUMENT_TYPES:
        errors["document_type"] = "Choose a document type"

    pub = None
    if form.get("publication_date") and "publication_date" not in errors:
        try:
            pub = date.fromisoformat(form["publication_date"])
        except ValueError:
            errors["publication_date"] = "Use the format YYYY-MM-DD"

    year_from = form.get("entry_year_from")
    year_to = form.get("entry_year_to")
    try:
        year_from = int(year_from) if year_from else None
        year_to = int(year_to) if year_to else None
        if year_from and year_to and year_to < year_from:
            errors["entry_year_to"] = "End year is before the start year"
    except ValueError:
        errors["entry_year_from"] = "Entry years must be numbers"

    scope = form.get("applicability_scope")
    departments = []
    if scope not in ("UNIVERSITY", "DEPARTMENT"):
        errors["applicability_scope"] = "Choose university-wide or department-specific"
    elif scope == "DEPARTMENT":
        codes = [c.strip().upper() for c in (form.get("department_codes") or "").split(",") if c.strip()]
        if not codes:
            errors["department_codes"] = "Choose at least one department"
        for code in codes:
            dept = db.scalar(select(Department).where(Department.code == code))
            if dept is None:
                errors["department_codes"] = f"Unknown department {code}"
            else:
                departments.append(dept)

    return errors, {"publication_date": pub, "entry_year_from": year_from, "entry_year_to": year_to, "departments": departments}


def validate_event(data):
    errors = {}
    if not (data.get("title") or "").strip():
        errors["title"] = "This field is required"
    try:
        start = date.fromisoformat(data.get("start_date", ""))
        end = date.fromisoformat(data.get("end_date", ""))
        if end < start:
            errors["end_date"] = "End date is before the start date"
    except ValueError:
        errors["start_date"] = "Use the format YYYY-MM-DD"
        start = end = None
    if data.get("link") and not official_url(data["link"]):
        errors["link"] = "Use an HTTPS link to an ITU source"
    return errors, start, end
