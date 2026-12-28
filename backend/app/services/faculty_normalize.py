from app.services.provenance import official_url
import re
from datetime import date

TITLES = {
    "prof dr": "Prof. Dr.",
    "doc dr": "Assoc. Prof. Dr.",
    "assoc prof dr": "Assoc. Prof. Dr.",
    "dr ogr uyesi": "Asst. Prof. Dr.",
    "asst prof dr": "Asst. Prof. Dr.",
    "dr": "Dr.",
}


class FacultyDataError(Exception):
    pass


def normalize_title(title):
    key = re.sub(r"[^a-z ]", " ", (title or "").lower()
                 .replace("ç", "c").replace("ğ", "g").replace("ı", "i").replace("ö", "o").replace("ş", "s").replace("ü", "u"))
    key = " ".join(key.split())
    return TITLES.get(key, (title or "").strip())


def normalize_terms(value):
    if isinstance(value, str):
        value = re.split(r"[;,\n]", value)
    seen = []
    for term in value or []:
        term = " ".join(str(term).strip().split()).lower()
        if term and term not in seen:
            seen.append(term)
    return seen


def normalize_publications(value):
    result = []
    for pub in value or []:
        if isinstance(pub, str):
            pub = {"title": pub}
        if not isinstance(pub, dict):
            raise FacultyDataError("Each publication needs a title")
        title = " ".join(str(pub.get("title", "")).split())
        if title:
            result.append({"title": title, "year": pub.get("year"), "type": pub.get("type", "publication")})
    return result


def parse_date(value):
    if isinstance(value, date):
        return value
    for fmt in ("%Y-%m-%d", "%d.%m.%Y", "%d/%m/%Y"):
        try:
            from datetime import datetime
            return datetime.strptime(str(value).strip(), fmt).date()
        except ValueError:
            pass
    raise FacultyDataError(f"Last-verified date '{value}' is not a valid date")


def normalize_profile(raw):
    name = " ".join(str(raw.get("name", "")).split())
    if not name:
        raise FacultyDataError("Name is required")
    url = (raw.get("official_url") or "").strip()
    if not official_url(url):
        raise FacultyDataError(f"{name}: an official source URL is required")
    areas = normalize_terms(raw.get("research_areas"))
    if not areas:
        raise FacultyDataError(f"{name}: at least one research area is required")
    if not normalize_title(raw.get("title")) or not normalize_publications(raw.get("publications")):
        raise FacultyDataError("Title and at least one publication or project are required")
    return {
        "name": name,
        "title": normalize_title(raw.get("title")),
        "department_code": str(raw.get("department_code", "")).strip().upper(),
        "research_areas": areas,
        "publications": normalize_publications(raw.get("publications")),
        "official_url": url,
        "last_verified_at": parse_date(raw.get("last_verified_at")),
    }
