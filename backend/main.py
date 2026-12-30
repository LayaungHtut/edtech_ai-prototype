"""Vercel service entry point. Local development still runs app.main:app."""

import os

os.environ["APP_ENV"] = "production"
os.environ["BRANCH_SQLITE_DEMO"] = "0"
if len(os.getenv("PILOT_CODE", "").strip()) < 12:
    raise RuntimeError(
        "Set PILOT_CODE to a private teacher registration code of at least 12 characters."
    )

from app.main import app  # noqa: E402

__all__ = ["app"]
