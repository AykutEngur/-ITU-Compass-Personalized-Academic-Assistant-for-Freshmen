from tests.helpers import auth, admin_token


def test_student_cannot_open_admin(client, make_student):
    _, token = make_student()
    for path in ["/api/admin/overview", "/api/admin/documents", "/api/admin/faculty"]:
        r = client.get(path, headers=auth(token))
        assert r.status_code == 403
        assert r.json()["detail"] == "You do not have permission to access this page"


def test_admin_can_open_admin(client):
    r = client.get("/api/admin/overview", headers=auth(admin_token(client)))
    assert r.status_code == 200


def test_admin_cannot_read_student_data(client):
    token = admin_token(client)
    for path in ["/api/profile", "/api/conversations", "/api/dashboard", "/api/saved-items", "/api/profile/courses"]:
        assert client.get(path, headers=auth(token)).status_code == 403


def test_token_only_in_login_response(client, make_student):
    r = client.post("/api/auth/register", json={"display_name": "Token Check", "email": "token.check@test.com", "password": "Secret123"})
    assert r.status_code == 201 and "access_token" not in r.json()
    _, token = make_student()
    for path in ["/api/auth/me", "/api/profile", "/api/departments", "/api/dashboard"]:
        body = client.get(path, headers=auth(token)).text
        assert token not in body
        assert "password" not in body.lower()
