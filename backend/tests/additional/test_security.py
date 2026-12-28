"""Security tests SEC-01 to SEC-09 (Test Specification, Section 3.1).

Pass criterion for every case: the expected response is returned and no request causes a server error (5xx).
"""
import base64
import json
import os
from datetime import datetime, timedelta, timezone

import jwt
import pymupdf

from app.database import SessionLocal
from app.models import User
from app.models_docs import SourceDocument
from app.services import ai_config
from tests.helpers import CAN, admin_token, auth, login


def b64(data):
    return base64.urlsafe_b64encode(json.dumps(data).encode()).rstrip(b"=").decode()


def admin_claims(client):
    """The claims of a real administrator token, read without checking the signature."""
    return jwt.decode(admin_token(client), options={"verify_signature": False})


def pdf_bytes(text):
    doc = pymupdf.open()
    doc.new_page().insert_text((72, 72), text)
    data = doc.tobytes()
    doc.close()
    return data


def test_sec_01_unsigned_token_rejected(client):
    claims = admin_claims(client)
    token = f"{b64({'alg': 'none', 'typ': 'JWT'})}.{b64(claims)}."
    r = client.get("/api/admin/overview", headers=auth(token))
    assert r.status_code == 401


def test_sec_02_token_with_wrong_secret_rejected(client):
    claims = admin_claims(client)
    claims["exp"] = datetime.now(timezone.utc) + timedelta(hours=1)
    token = jwt.encode(claims, "attacker-secret-attacker-secret-1234", algorithm="HS256")
    assert client.get("/api/admin/overview", headers=auth(token)).status_code == 401
    assert client.get("/api/admin/overview", headers=auth(admin_token(client))).status_code == 200


def test_sec_03_sql_injection_in_login(client):
    attempts = [
        {"email": "admin@itucompass.dev' OR '1'='1", "password": "x"},
        {"email": "admin@itucompass.dev", "password": "' OR '1'='1' --"},
        {"email": "can@demo.itucompass.dev", "password": "anything\"); DROP TABLE users; --"},
    ]
    for body in attempts:
        r = client.post("/api/auth/login", json=body)
        assert r.status_code in (401, 422), body
    r = client.post("/api/auth/register", json={"display_name": "Robert'); DROP TABLE users;--",
                                                "email": "x@test.com'; DROP TABLE users; --", "password": "Secret123"})
    assert r.status_code == 422
    assert login(client, *CAN)  # the users table is still there and normal login works


def test_sec_04_role_cannot_be_chosen_at_registration(client):
    body = {"display_name": "Mallory", "email": "mallory@sectest.com", "password": "Secret123", "role": "ADMIN"}
    r = client.post("/api/auth/register", json=body)
    assert r.status_code == 201 and r.json()["role"] == "STUDENT"
    token = login(client, body["email"], body["password"])
    assert client.get("/api/admin/overview", headers=auth(token)).status_code == 403
    assert client.get("/api/admin/documents", headers=auth(token)).status_code == 403


def test_sec_05_no_secret_data_in_responses(client, ise_student):
    register = client.post("/api/auth/register", json={"display_name": "Leak Check", "email": "leak@sectest.com", "password": "Secret123"})
    token = ise_student()
    ask = client.post("/api/assistant/ask", headers=auth(token), json={"question": "What is the attendance requirement for labs?"})
    responses = [register, ask] + [client.get(path, headers=auth(token)) for path in (
        "/api/auth/me", "/api/profile", "/api/profile/courses", "/api/dashboard", "/api/conversations", "/api/saved-items")]
    for r in responses:
        text = r.text
        assert r.status_code < 500
        assert token not in text, r.url
        assert '"password' not in text and "password_hash" not in text and "$2b$" not in text, r.url


def test_sec_06_student_ids_cannot_be_guessed(client, ise_student):
    owner, other = ise_student(), ise_student()
    conversation_id = client.post("/api/assistant/ask", headers=auth(owner),
                                  json={"question": "When do fall final exams start?"}).json()["conversation_id"]
    assert client.get(f"/api/conversations/{conversation_id}", headers=auth(other)).status_code == 404
    assert client.delete(f"/api/conversations/{conversation_id}", headers=auth(other)).status_code == 404
    r = client.post("/api/assistant/ask", headers=auth(other), json={"question": "And the spring exams?", "conversation_id": conversation_id})
    assert r.status_code == 404
    assert client.get(f"/api/conversations/{conversation_id}", headers=auth(owner)).status_code == 200


def test_sec_07_upload_filename_cannot_choose_path(client):
    token = admin_token(client)
    form = {"title": "Path Check Notice", "document_type": "OTHER", "version": "1", "publication_date": "2026-12-01",
            "official_url": "https://example.edu/path-check", "applicability_scope": "UNIVERSITY"}
    r = client.post("/api/admin/documents", headers=auth(token), data=form,
                    files={"file": ("../../evil.pdf", pdf_bytes("Path check notice for the security test."), "application/pdf")})
    assert r.status_code == 201
    db = SessionLocal()
    path = db.get(SourceDocument, r.json()["document_id"]).storage_path
    db.close()
    assert os.path.dirname(os.path.abspath(path)) == os.path.abspath(ai_config.STORAGE_DIR)
    assert os.path.basename(path) != "evil.pdf"
    assert not os.path.exists(os.path.join(ai_config.STORAGE_DIR, "..", "..", "evil.pdf"))
    client.post(f"/api/admin/documents/{r.json()['document_id']}/archive", headers=auth(token))


def test_sec_08_script_text_is_stored_as_plain_text(client, ise_student):
    token = ise_student()
    question = "<script>alert('x')</script> What is the attendance requirement for labs?"
    r = client.post("/api/assistant/ask", headers=auth(token), json={"question": question})
    assert r.status_code == 200 and r.headers["content-type"].startswith("application/json")
    messages = client.get(f"/api/conversations/{r.json()['conversation_id']}", headers=auth(token)).json()["messages"]
    assert messages[0]["content"] == question  # stored and returned unchanged as JSON text, never as HTML


def test_sec_09_inactive_user_token_rejected(client, make_student):
    email, token = make_student()
    assert client.get("/api/auth/me", headers=auth(token)).status_code == 200
    db = SessionLocal()
    db.query(User).filter_by(email=email).first().is_active = False
    db.commit()
    db.close()
    assert client.get("/api/auth/me", headers=auth(token)).status_code == 401
