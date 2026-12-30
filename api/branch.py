"""Vercel ASGI entry. The CLI and local launcher still use app.main."""

import os
from urllib.parse import parse_qs

os.environ["APP_ENV"] = "production"
os.environ["BRANCH_SQLITE_DEMO"] = "0"
if len(os.getenv("PILOT_CODE", "").strip()) < 12:
    raise RuntimeError(
        "Set PILOT_CODE to a private teacher registration code of at least 12 characters."
    )
from backend.app.main import app


@app.middleware("http")
async def route_function(request, call_next):
    # Vercel can pass either the original URL or the function destination.
    if request.scope["path"] in ("/api/branch", "/api/branch.py"):
        path = parse_qs(request.scope["query_string"].decode("latin1")).get(
            "__branch_path", [""]
        )[0]
        request.scope["path"] = "/api/" + path
        request.scope["raw_path"] = request.scope["path"].encode()
    return await call_next(request)
