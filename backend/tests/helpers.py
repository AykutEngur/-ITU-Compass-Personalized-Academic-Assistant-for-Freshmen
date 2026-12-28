from app.config import ADMIN_EMAIL, ADMIN_PASSWORD

CAN = ("can@demo.itucompass.dev", "Demo12345")
ELIF = ("elif@demo.itucompass.dev", "Demo12345")


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def login(client, email, password):
    r = client.post("/api/auth/login", json={"email": email, "password": password})
    assert r.status_code == 200
    return r.json()["access_token"]


def admin_token(client):
    return login(client, ADMIN_EMAIL, ADMIN_PASSWORD)
