from app import main
from .test_loop import client


def test_signed_out_and_registration(client, monkeypatch):
    monkeypatch.setattr(main, "demo", False)
    assert client.get("/api/session").json() == dict(authenticated=False, demo=False)
    assert client.get("/api/state").status_code == 401
    creds = dict(email="new@school.test", password="test-password")
    assert client.post("/api/login", json=creds).status_code == 401
    assert client.post("/api/login", json=dict(**creds, role="teacher")).is_success
    assert client.get("/api/session").json() == dict(authenticated=True, demo=False)
    assert client.get("/api/state").json()["role"] == "teacher"
    client.post("/api/logout")
    assert not client.get("/api/session").json()["authenticated"]
    assert client.post("/api/login", json=creds).is_success
    client.cookies.clear()
    client.cookies.set("branch", "invalid")
    assert client.get("/api/session").json() == dict(authenticated=False, demo=False)
    assert client.get("/api/state").status_code == 401
    monkeypatch.setattr(main, "demo", True)
    assert client.get("/api/session").json()["demo"]
