from .test_loop import client


def test_profile_is_private_and_role_is_fixed(client):
    assert (
        client.post(
            "/api/profile", json={"display_name": "A", "avatar": "teal"}
        ).status_code
        == 401
    )
    client.post(
        "/api/login", json=dict(email="student@branch.test", password="branch-demo")
    )
    assert client.get("/api/state").json()["avatar"] == "indigo"
    data = dict(display_name="  Alex  ", avatar="teal")
    assert (
        client.post("/api/profile", json=dict(**data, role="teacher")).status_code
        == 422
    )
    assert client.post("/api/profile", json=dict(**data, user_id=1)).status_code == 422
    assert client.post("/api/profile", json=data).json()["display_name"] == "Alex"
    assert client.get("/api/state").json()["avatar"] == "teal"
    client.post(
        "/api/login", json=dict(email="teacher@branch.test", password="branch-demo")
    )
    state = client.get("/api/state").json()
    assert state["display_name"] == ""
    assert state["people"][0]["display_name"] == "Alex"
    assert "password" not in state["people"][0]


def test_password_revokes_other_sessions(client):
    account = dict(email="tester@example.test", password="first-pass")
    client.post("/api/login", json=dict(**account, role="teacher"))
    old = client.cookies.get("branch")
    body = dict(current_password="wrong", new_password="second-pass")
    assert client.post("/api/profile/password", json=body).status_code == 403
    body["current_password"] = account["password"]
    assert client.post("/api/profile/password", json=body).is_success
    assert client.get("/api/session").json()["authenticated"]
    client.cookies.clear()
    client.cookies.set("branch", old)
    assert client.get("/api/state").status_code == 401
    client.cookies.clear()
    assert client.post("/api/login", json=account).status_code == 401
    account["password"] = body["new_password"]
    assert client.post("/api/login", json=account).is_success
    assert client.get("/api/state").is_success
