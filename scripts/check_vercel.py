"""Exercise the Vercel entry point with synthetic credentials and an isolated database."""

import os
import sys
import secrets
from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.pool import StaticPool
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.update(
    DATABASE_URL="postgresql://test@127.0.0.1:1/unused",
    VERCEL="1",
    PILOT_CODE=secrets.token_hex(16),
    JWT_SECRET=secrets.token_hex(32),
)
from api.branch import app
from backend.app import main

main.engine = create_engine(
    "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
)
main.meta.create_all(main.engine)
with TestClient(
    app, base_url="https://branch.example", headers={"X-Branch": "1"}
) as client:
    assert client.get("/api/branch?__branch_path=session").json() == dict(
        authenticated=False, demo=False
    )
    assert client.get("/api/config").json() == dict(invite_only=True, pdf_limit=4)
    assert client.get("/docs").status_code == 404
    account = dict(
        email="teacher@example.test", role="teacher", password=secrets.token_hex()
    )
    assert client.post("/api/login", json=account).status_code == 403
    login = client.post(
        "/api/branch?__branch_path=login",
        json=dict(**account, invite=os.environ["PILOT_CODE"]),
    )
    assert login.status_code == 200 and "secure" in login.headers["set-cookie"].lower()
    room = client.post("/api/algebra").json()
    state = client.get(f"/api/branch?__branch_path=state&room={room}").json()
    assert len(state["bank"]) == 15
    code = state["rooms"][0]["code"]
    client.post("/api/logout")
    assert client.post(
        "/api/login",
        json=dict(
            email="learner@example.test",
            role="student",
            invite=code,
            password=secrets.token_hex(),
        ),
    ).is_success
    learner = client.get("/api/state").json()
    assert learner["room"] == room and not learner["bank"]
    rec = learner["next"]
    quiz = client.post(
        f"/api/branch?__branch_path={room}/start",
        json={"topic": rec["topic"], "mode": rec["mode"]},
    ).json()
    assert len(quiz["options"]) == 4 and "answer" not in quiz
print("Vercel entry passed private registration, cookies, invitation and quiz checks.")
