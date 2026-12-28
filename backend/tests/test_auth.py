import jwt
from datetime import datetime, timedelta, timezone

from app.database import SessionLocal
from app.models import User
from tests.helpers import auth


def test_register_creates_student(client):
    r = client.post("/api/auth/register", json={
        "display_name": "Elif Yilmaz", "email": "Elif@Test.com", "password": "Secret123", "role": "ADMIN"
    })
    assert r.status_code == 201
    body = r.json()
    assert body["role"] == "STUDENT"
    assert body["email"] == "elif@test.com"
    assert "password" not in str(body)
    assert "access_token" not in body  # NFR-03: only the login response contains a token


def test_register_duplicate_email(client):
    data = {"display_name": "Can Demir", "email": "can@test.com", "password": "Secret123"}
    assert client.post("/api/auth/register", json=data).status_code == 201
    r = client.post("/api/auth/register", json={**data, "email": "CAN@test.com"})
    assert r.status_code == 409
    assert r.json()["detail"] == "This e-mail address is already registered"


def test_register_invalid_fields(client):
    r = client.post("/api/auth/register", json={"display_name": "", "email": "not-an-email", "password": "short"})
    assert r.status_code == 422
    errors = r.json()["errors"]
    assert "email" in errors and "password" in errors and "display_name" in errors


def test_password_is_hashed(client):
    client.post("/api/auth/register", json={"display_name": "Deniz", "email": "deniz@test.com", "password": "Secret123"})
    db = SessionLocal()
    user = db.query(User).filter_by(email="deniz@test.com").first()
    db.close()
    assert user.password_hash != "Secret123"
    assert user.password_hash.startswith("$2")


def test_login_returns_token_with_claims(client, make_student):
    email, _ = make_student()
    r = client.post("/api/auth/login", json={"email": email, "password": "Secret123"})
    assert r.status_code == 200
    payload = jwt.decode(r.json()["access_token"], options={"verify_signature": False})
    assert payload["role"] == "STUDENT"
    assert "sub" in payload and "exp" in payload and "ver" in payload


def test_login_wrong_credentials_generic_message(client, make_student):
    email, _ = make_student()
    wrong_pass = client.post("/api/auth/login", json={"email": email, "password": "Wrong1234"})
    no_user = client.post("/api/auth/login", json={"email": "nobody@test.com", "password": "Secret123"})
    assert wrong_pass.status_code == 401 and no_user.status_code == 401
    assert wrong_pass.json()["detail"] == no_user.json()["detail"] == "E-mail or password is incorrect"


def test_inactive_account_cannot_login(client, make_student):
    email, _ = make_student()
    db = SessionLocal()
    user = db.query(User).filter_by(email=email).first()
    user.is_active = False
    db.commit()
    db.close()
    r = client.post("/api/auth/login", json={"email": email, "password": "Secret123"})
    assert r.status_code == 401
    assert r.json()["detail"] == "E-mail or password is incorrect"


def test_logout_revokes_old_tokens(client, make_student):
    email, first_token = make_student()
    second_token = client.post("/api/auth/login", json={"email": email, "password": "Secret123"}).json()["access_token"]
    assert client.get("/api/auth/me", headers=auth(second_token)).status_code == 200
    assert client.post("/api/auth/logout", headers=auth(second_token)).status_code == 204
    assert client.get("/api/auth/me", headers=auth(second_token)).status_code == 401
    assert client.get("/api/auth/me", headers=auth(first_token)).status_code == 401
    new_token = client.post("/api/auth/login", json={"email": email, "password": "Secret123"}).json()["access_token"]
    assert client.get("/api/auth/me", headers=auth(new_token)).status_code == 200


def test_missing_tampered_and_expired_tokens(client, make_student):
    _, token = make_student()
    assert client.get("/api/auth/me").status_code == 401
    assert client.get("/api/auth/me", headers=auth(token[:-3] + "abc")).status_code == 401
    payload = jwt.decode(token, options={"verify_signature": False})
    payload["exp"] = datetime.now(timezone.utc) - timedelta(minutes=1)
    expired = jwt.encode(payload, "test-secret-key-for-itu-compass-tests", algorithm="HS256")
    assert client.get("/api/auth/me", headers=auth(expired)).status_code == 401
    payload["exp"] = datetime.now(timezone.utc) + timedelta(minutes=10)
    payload["role"] = "ADMIN"
    fake_admin = jwt.encode(payload, "test-secret-key-for-itu-compass-tests", algorithm="HS256")
    assert client.get("/api/admin/overview", headers=auth(fake_admin)).status_code == 401
