"""Import bounded, publicly available ITU sources with article-level references."""
import hashlib
import html
import json
import re
from datetime import date
from pathlib import Path

import ssl
import subprocess

import certifi
import httpx
from sqlalchemy import select

from app.models import Department
from app.models_docs import SourceDocument, DocumentDepartment
from app.services import ai_config
from app.services.indexing import process_document

BASE = "https://www.sis.itu.edu.tr/TR/mevzuat/"
REGULATIONS = [
    ("lisans-yonetmelik", "Lisans Eğitim ve Öğretim Yönetmeliği", "2016-07-11", 43, False),
    ("UOLP-yonetmelik", "Çift Diplomaya Yönelik UOLP Yönetmeliği", "2018-03-07", 27, True),
    ("cift-diplomaya-yonelik", "UOLP İngilizce Hazırlık Yönetmeliği", "2022-11-21", 16, True),
]


def plain_text(source):
    clean = re.sub(r"<(script|style)\b.*?</\1>", " ", source, flags=re.I|re.S)
    return " ".join(html.unescape(re.sub("<[^>]*>", " ", clean)).split())


def articles(source, count):
    text = plain_text(source)
    parts = re.split(r"\bMADDE\s*(\d+)\b", text)
    if list(map(int, parts[1::2])) != list(range(1, count+1)):
        raise ValueError("Regulation layout or article count changed. Review before re-indexing.")
    result = []
    for number, body in zip(parts[1::2], parts[2::2]):
        body = body.split(" Akademik Takvim Lisans Akademik Takvimi")[0].strip()
        if not body:
            raise ValueError("Empty article")
        result.append([int(number), f"MADDE {number} {body}"])
    return result


def publish(db, admin, title, url, issued, kind, sections, joint=False):
    encoded = json.dumps(sections, ensure_ascii=False).encode()
    digest = hashlib.sha256(encoded).hexdigest()
    existing = db.scalar(select(SourceDocument).where(SourceDocument.official_url == url,
                                                      SourceDocument.version == digest[:12]))
    if existing and existing.status != "FAILED":
        return existing
    path = Path(ai_config.STORAGE_DIR) / (digest + ".sections.json")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(encoded)
    doc = existing or SourceDocument(title=title, version=digest[:12], official_url=url,
        publication_date=date.fromisoformat(issued), document_type=kind, uploaded_by=admin.user_id,
        applicability_scope="DEPARTMENT" if joint else "UNIVERSITY", status="UPLOADED")
    doc.storage_path = str(path)
    if joint and not existing:
        ids = db.scalars(select(Department.department_id).where(Department.code.in_(["ISE","SBL"]))).all()
        doc.departments = [DocumentDepartment(department_id=i) for i in ids]
    db.add(doc)
    db.commit()
    if not process_document(db,doc):
        raise RuntimeError(doc.failure_reason)
    return doc


def import_regulations(db, admin):
    for slug, title, issued, count, joint in REGULATIONS:
        url = BASE + slug + ".php"
        source = fetch(url)
        publish(db,admin,title,url,issued,"REGULATION",articles(source,count),joint)


# www.sis.itu.edu.tr sends only its own certificate. The missing public Let's Encrypt intermediates are
# kept in backend/certs and added to the normal CA bundle, so the chain is still fully verified.
EXTRA_CA = Path(__file__).resolve().parent.parent / "certs" / "letsencrypt-gen-y.pem"


def tls_context():
    context = ssl.create_default_context(cafile=certifi.where())
    if EXTRA_CA.exists():
        context.load_verify_locations(cafile=str(EXTRA_CA))
    return context


def fetch(url):
    try:
        response = httpx.get(url, timeout=30, follow_redirects=False, verify=tls_context())
        response.raise_for_status()
        return response.text
    except httpx.ConnectError:
        return subprocess.check_output(["curl", "-fsS", "--max-time", "30", url]).decode()


def calendar_sections(source):
    records = []
    for row in plain_text(source).split("Takvimime Ekle")[1:]:
        text, sep, category = row.partition("Lisans / Ön Lisans Akademik Takvimi /")
        if sep and re.search(r"202[67]", text):
            text = re.sub(r"\s*\(\s*(?:\d+\s*gün\s*(?:kaldı|geçti)|Bugün|Devam ediyor\.[^)]*)\s*\)\s*", " — ", text, flags=re.I)
            records.append([len(records)+1, text.strip()])
    if len(records) < 40 or not any("Bahar Yarıyılı Başlangıcı" in r for _, r in records):
        raise ValueError("Unexpected academic calendar layout or year")
    return records


def import_calendar(db, admin):
    from scripts.official_academics import CALENDAR
    rows = calendar_sections(fetch(CALENDAR))
    publish(db, admin, "İTÜ Lisans Akademik Takvimi 2026–2027", CALENDAR,
            date.today().isoformat(), "CALENDAR", rows)
