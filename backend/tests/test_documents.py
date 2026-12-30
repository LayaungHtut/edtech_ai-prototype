import io, base64
import httpx
from PIL import Image
import pytest
from .test_loop import client
from app import providers


def login(client, role="teacher"):
    result = client.post(
        "/api/login", json={"email": role + "@branch.test", "password": "branch-demo"}
    )
    assert result.is_success


def scan():
    buf = io.BytesIO()
    Image.new("RGB", (200, 280), "white").save(
        buf, "PDF", save_all=True, append_images=[Image.new("RGB", (200, 280), "black")]
    )
    return buf.getvalue()


def send(client, pdf, params=""):
    return client.post(
        "/api/1/imports/ocr" + params,
        content=pdf,
        headers={"Content-Type": "application/pdf"},
    )


def test_permissions(client):
    login(client, "student")
    assert send(client, scan()).status_code == 403
    for path in ("analyze", "question"):
        assert (
            client.post(
                "/api/1/imports/" + path,
                json=dict(text="x", concept="x", objective="x"),
            ).status_code
            == 403
        )
    login(client)
    assert client.post("/api/2/imports/analyze", json={"text": "x"}).status_code == 403


def test_validation(client, monkeypatch):
    login(client)
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    assert send(client, b"not pdf").status_code == 422
    assert send(client, b"%PDF-broken").status_code == 422
    assert send(client, scan(), "?count=6").status_code == 422
    assert send(client, scan(), "?first=3").status_code == 422
    assert send(client, scan()).status_code == 503
    assert send(client, b"%PDF-" + bytes(12 * 1024 * 1024)).status_code == 413


def test_pipeline(client, monkeypatch):
    import json

    login(client)
    calls = []
    for key, val in dict(
        OPENROUTER_OCR_MODEL="vision",
        OPENROUTER_ANALYZE_MODEL="analyzer",
        OPENROUTER_API_KEY="test",
        OPENROUTER_GENERATE_MODEL="writer",
        ANALYZE_PROVIDERS="GROQ",
        GENERATE_PROVIDERS="OPENROUTER",
    ).items():
        monkeypatch.setenv(key, val)

    def mock(url, **kwargs):
        body = kwargs["json"]
        model = body["model"]
        assert url == "https://openrouter.ai/api/v1/chat/completions"
        assert kwargs["headers"]["Authorization"] == "Bearer test"
        if model in ("analyzer", "writer"):
            assert body["response_format"]["type"] == "json_schema"
            assert (
                body["response_format"]["json_schema"]["schema"]["additionalProperties"]
                is False
            )
        calls.append(model)
        content = body["messages"][1]["content"]
        if model == "vision":
            assert "openrouter" in url
            image = content[1]["image_url"]["url"]
            assert image.startswith("data:image/jpeg;base64,")
            with Image.open(io.BytesIO(base64.b64decode(image.split(",")[1]))) as im:
                assert im.getpixel((0, 0))[0] == 0
            value = "x² + 3x + 2"
        elif model == "analyzer":
            assert "openrouter" in url and isinstance(content, str)
            value = json.dumps(
                dict(
                    summary="Algebra",
                    concepts=[
                        dict(
                            name="Factors",
                            evidence="page 2",
                            lessons=["x"] * 5,
                            prerequisites=[],
                            misconceptions=["Signs"],
                            objective="Factor",
                        )
                    ],
                )
            )
        else:
            assert "openrouter" in url and "Factor" in content
            value = json.dumps(
                dict(
                    prompt="Factor?",
                    options=list("ABCD"),
                    reasons=["", "b", "c", "d"],
                    answer=0,
                    hints=list("xyz"),
                )
            )
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": value}}]},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(providers.httpx, "post", mock)
    original = client.get("/api/state").json()
    response = send(client, scan(), "?first=2&count=3")
    assert response.status_code == 200, response.text
    page = response.json()["pages"][0]
    assert page["number"] == 2
    analysis = client.post(
        "/api/1/imports/analyze", json=dict(text=page["text"])
    ).json()
    c = analysis["value"]["concepts"][0]
    q = client.post(
        "/api/1/imports/question",
        json=dict(text=page["text"], concept=c["name"], objective=c["objective"]),
    )
    assert q.json()["value"]["answer"] == 0
    assert calls == ["vision", "analyzer", "writer"]
    after = client.get("/api/state").json()
    assert original["bank"] == after["bank"] and original["topics"] == after["topics"]


def test_partial(client, monkeypatch):
    login(client)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")
    monkeypatch.setenv("OPENROUTER_OCR_MODEL", "vision")
    codes = iter([200, 429])

    def mock(url, **kw):
        return httpx.Response(
            next(codes),
            json={"choices": [{"message": {"content": "ok"}}]},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(providers.httpx, "post", mock)
    response = send(client, scan(), "?count=2").json()
    assert len(response["pages"]) == 1 and "429" in response["warning"]


@pytest.mark.parametrize("task", ["ocr", "tutor", "derive"])
def test_free_router(monkeypatch, task):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")
    monkeypatch.setenv("OPENROUTER_MODEL", "")
    monkeypatch.setenv(f"OPENROUTER_{task.upper()}_MODEL", " ")
    monkeypatch.setenv("AI_PROVIDERS", "UNOROUTER,GROQ")

    def post(url, **kwargs):
        assert url == "https://openrouter.ai/api/v1/chat/completions"
        assert kwargs["json"]["model"] == "openrouter/free"
        return httpx.Response(
            200,
            json={
                "model": "selected-model",
                "choices": [{"message": {"content": "ok"}}],
            },
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(providers.httpx, "post", post)
    assert providers.generate("sample", task) == dict(
        provider="OpenRouter", model="selected-model", value="ok"
    )


def test_ocr_404_guidance(client, monkeypatch):
    login(client)
    monkeypatch.setenv("OPENROUTER_API_KEY", "test")

    def post(url, **kwargs):
        return httpx.Response(
            404,
            json={"error": {"message": "private upstream data"}},
            request=httpx.Request("POST", url),
        )

    monkeypatch.setattr(providers.httpx, "post", post)
    response = send(client, scan())
    assert response.status_code == 503
    assert "OPENROUTER_OCR_MODEL" in response.json()["detail"]
    assert "private upstream data" not in response.text
