import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from app import main
from app.seed import seed
from app.db import meta


@pytest.fixture
def client(monkeypatch):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    monkeypatch.setattr(main, "engine", engine)
    meta.create_all(engine)
    with engine.begin() as db:
        seed(db)
    with TestClient(main.app, headers={"x-branch": "1"}) as c:
        yield c


def test_loop(client, monkeypatch):
    def post(path, **body):
        r = client.post("/api/" + path, json=body)
        assert r.status_code == 200, r.text
        return r.json()

    def state():
        return client.get("/api/state").json()["people"][0]["progress"]

    now = 1800000000
    monkeypatch.setattr(main, "clock", lambda: now)
    post("login", email="student@branch.test", password="branch-demo")
    assert client.post("/api/1/course", json={"name": "x"}).status_code == 403

    def play(topic, mode, answer, hint=0):
        q = post("1/start", topic=topic, mode=mode)
        assert "answer" not in q
        key = str(q["id"])
        if hint:
            post("1/hint/" + key + "?level=" + str(hint))
        resp = post("1/submit/" + key, choice=q["options"].index(answer))
        assert (
            client.post("/api/1/submit/" + key, json={"choice": 0}).status_code == 409
        )
        return resp["result"]

    assert play(8, "Evaluation", "(x+2)(x+6)") == "Conceptual gap"
    assert state()["8"]["problem"]
    assert play(6, "Practice", "(x+4)(x+5)", 3) == "Correct"
    assert state()["6"]["passes"] == 0
    assert play(6, "Check", "x + 5", 1) == "Correct"
    assert play(6, "Check", "(x−4)(x+4)") == "Correct"
    assert state()["6"]["status"] == "Needs review"
    now += 8 * 86400
    assert play(6, "Check", "11") == "Correct"
    assert state()["6"]["status"] == "Mastered"
    assert state()["8"]["problem"]
    post("login", email="teacher@branch.test", password="branch-demo")
    assert state()["6"]["status"] == "Mastered"
    assert (
        client.post("/api/1/link", json={"topic": 6, "requires": 8}).status_code == 422
    )
    post("1/rules?member=1", seconds=180)
    assert client.get("/api/state").json()["people"][0]["effective"]["seconds"] == 180
    post("login", email="other@branch.test", password="branch-demo", role="teacher")
    assert client.post("/api/1/course", json={"name": "x"}).status_code == 403


def test_timeout(client, monkeypatch):
    client.post(
        "/api/login", json=dict(email="student@branch.test", password="branch-demo")
    )
    q = client.post("/api/1/start", json=dict(topic=8, mode="Evaluation")).json()
    monkeypatch.setattr(main, "clock", lambda: q["deadline"])
    assert (
        client.post("/api/1/submit/" + str(q["id"]), json=dict(choice=2)).json()[
            "result"
        ]
        == "Time pressure"
    )
    p = client.get("/api/state").json()["people"][0]["progress"]["8"]
    assert p["pace"] == 1 and not p["problem"]
