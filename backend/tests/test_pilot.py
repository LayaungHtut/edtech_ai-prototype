from .test_loop import client


def test_private_algebra_invitation(client, monkeypatch):
    monkeypatch.setenv("PILOT_CODE", "teacher-only-code")

    def register(role, invite, email):
        return client.post(
            "/api/login",
            json=dict(role=role, invite=invite, email=email, password="testing123"),
        )

    assert register("teacher", "", "owner@school.test").status_code == 403
    assert register("teacher", "teacher-only-code", "owner@school.test").is_success
    room = client.post("/api/algebra").json()
    state = client.get("/api/state").json()
    assert len(state["bank"]) >= 15 and state["people"] == []
    code = state["rooms"][0]["code"]
    assert code != "sample2026"
    client.post("/api/logout")
    assert register("teacher", code, "guest@school.test").status_code == 403
    assert register("student", "bad", "guest@school.test").status_code == 403
    assert register("student", code, "guest@school.test").is_success
    state = client.get("/api/state").json()
    assert state["room"] == room and state["bank"] == []
    assert state["people"][0]["history"] == []
    assert state["topics"][-1]["available"]["Evaluation"] == 2
    assert client.post("/api/algebra").status_code == 403
    assert client.post("/api/classroom", json={"name": code}).json() == room
    assert register("student", code, "second@school.test").is_success
    assert len(client.get("/api/state").json()["people"]) == 1
