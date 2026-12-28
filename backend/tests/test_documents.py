import os
import pymupdf

from app.database import SessionLocal
from app.services.retrieval import search
from tests.helpers import auth, admin_token

FORM = {
    "title": "Test Scholarship Directive",
    "document_type": "DIRECTIVE",
    "version": "1",
    "publication_date": "2026-01-10",
    "official_url": "https://example.edu/test",
    "applicability_scope": "UNIVERSITY",
}


def pdf_bytes(text):
    doc = pymupdf.open()
    page = doc.new_page()
    page.insert_textbox(pymupdf.Rect(50, 50, 550, 800), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def upload(client, token, data, file_bytes, name="doc.pdf"):
    return client.post("/api/admin/documents", headers=auth(token), data=data, files={"file": (name, file_bytes, "application/pdf")})


def ise_id():
    from app.models import Department
    db = SessionLocal()
    d = db.query(Department).filter_by(code="ISE").first().department_id
    db.close()
    return d


def test_upload_validation(client):
    token = admin_token(client)
    r = upload(client, token, FORM, b"hello", "notes.txt")
    assert r.status_code == 422 and "file" in r.json()["detail"]["errors"]
    r = upload(client, token, {**FORM, "title": "", "official_url": ""}, pdf_bytes("x"))
    assert {"title", "official_url"} <= set(r.json()["detail"]["errors"])
    r = upload(client, token, {**FORM, "applicability_scope": "DEPARTMENT", "department_codes": ""}, pdf_bytes("x"))
    assert "department_codes" in r.json()["detail"]["errors"]


def test_upload_index_and_retrieve_with_page(client):
    token = admin_token(client)
    r = upload(client, token, FORM, pdf_bytes("Scholarship rule. Students with a GPA above 3.50 receive a full tuition scholarship for honours."))
    assert r.status_code == 201 and r.json()["status"] == "ACTIVE" and r.json()["chunks"] >= 1
    db = SessionLocal()
    results = search(db, "Which GPA gives a full tuition scholarship?", ise_id(), 2024)
    db.close()
    assert results[0]["document"].title == "Test Scholarship Directive"
    assert results[0]["chunk"].page_number == 1


def test_corrupted_pdf_fails_and_retry(client):
    token = admin_token(client)
    r = upload(client, token, {**FORM, "title": "Broken file"}, b"%PDF-1.4 this is not really a pdf")
    doc = r.json()
    assert doc["status"] == "FAILED" and doc["failure_reason"]
    r = client.post(f"/api/admin/documents/{doc['document_id']}/retry", headers=auth(token))
    assert r.json()["status"] == "FAILED"
    active = [d for d in client.get("/api/admin/documents", headers=auth(token)).json() if d["status"] == "ACTIVE"][0]
    assert client.post(f"/api/admin/documents/{active['document_id']}/retry", headers=auth(token)).status_code == 409


def test_new_version_supersedes_and_archive_hides(client):
    token = admin_token(client)
    form = {**FORM, "title": "Exchange Program Guide"}
    old = upload(client, token, {**form, "version": "1", "publication_date": "2025-01-01"},
                 pdf_bytes("Exchange program rule. Students may join the exchange program after the second semester.")).json()
    new = upload(client, token, {**form, "version": "2", "publication_date": "2026-01-01"},
                 pdf_bytes("Exchange program rule. Students may join the exchange program after the third semester.")).json()
    docs = {d["document_id"]: d for d in client.get("/api/admin/documents", headers=auth(token)).json()}
    assert docs[old["document_id"]]["status"] == "SUPERSEDED"
    assert docs[new["document_id"]]["status"] == "ACTIVE"

    assert client.post(f"/api/admin/documents/{new['document_id']}/archive", headers=auth(token)).json()["status"] == "ARCHIVED"
    db = SessionLocal()
    results = search(db, "When can students join the exchange program?", ise_id(), 2024)
    db.close()
    assert all(r["document"].document_id != new["document_id"] for r in results)
