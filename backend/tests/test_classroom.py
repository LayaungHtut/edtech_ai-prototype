from .test_loop import client


def test_new_class(client):
    def post(path, **payload):
        response = client.post("/api/" + path, json=payload)
        assert response.status_code == 200, response.text
        return response.json()

    post("login", role="teacher", email="new@teacher.test", password="testing123")
    room = post("classroom", name="Algebra")
    code = client.get("/api/state").json()["rooms"][0]["code"]
    course = post(f"{room}/course", name="Algebra I")
    base = post(f"{room}/concept", course=course, name="Signs", lessons=["a"] * 5)
    topic = post(
        f"{room}/concept",
        course=course,
        name="Products",
        parent=base,
        lessons=["b"] * 5,
    )
    post(f"{room}/link", topic=topic, requires=base)
    post(
        f"{room}/question",
        topic=topic,
        prompt="-2 times 3",
        family="signs1",
        mode="Evaluation",
        options=["-6", "6", "1", "5"],
        answer=0,
        reasons=["", "Minor mistake", "Wrong operation", "Wrong operation"],
        hints=["Signs", "Product", "-6"],
    )
    post("logout")
    post("login", role="student", email="new@student.test", password="testing123")
    post("classroom", name=code)
    assert client.get("/api/state").json()["bank"] == []
    q = post(f"{room}/start", topic=topic, mode="Evaluation")
    assert post(f"{room}/submit/{q['id']}", choice=1)["result"] == "Minor mistake"
    assert (
        client.post(
            f"/api/{room}/start", json=dict(topic=topic, mode="Evaluation")
        ).status_code
        == 409
    )


def test_provider_fallback(monkeypatch):
    from app import providers
    import httpx

    monkeypatch.setenv("TUTOR_PROVIDERS", "GROQ,UNOROUTER")
    for name in ["GROQ", "UNOROUTER"]:
        monkeypatch.setenv(name + "_API_KEY", "test")
        monkeypatch.setenv(name + "_MODEL", "test")
    calls = []

    def post(url, **kwargs):
        calls.append(url)
        return httpx.Response(
            429 if len(calls) == 1 else 200,
            json={"choices": [{"message": {"content": "What is the product?"}}]},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(httpx, "post", post)
    assert providers.generate("explanation", "tutor")["provider"] == "UNOROUTER"
    assert len(calls) == 2
