import os, secrets, hashlib, time, jwt
from fastapi import HTTPException, Request
from sqlalchemy import select
from .db import users, local

secret = os.getenv("JWT_SECRET") or (secrets.token_hex(32) if local else "")
if len(secret) < 32:
    raise RuntimeError("Provide a strong JWT_SECRET")


def require(ok, message="Access denied", code=403):
    if not ok:
        raise HTTPException(code, message)


def digest(value, salt=None):
    salt = salt or secrets.token_hex(16)
    return (
        salt
        + ":"
        + hashlib.scrypt(
            value.encode(), salt=salt.encode(), n=32768, r=8, p=1, maxmem=67108864
        ).hex()
    )


def issue(response, uid):
    token = jwt.encode(
        dict(sub=str(uid), exp=int(time.time()) + 28800), secret, algorithm="HS256"
    )
    response.set_cookie(
        "branch",
        token,
        max_age=28800,
        httponly=True,
        secure=not local,
        samesite="strict",
    )


def identity(db, request: Request):
    try:
        uid = int(
            jwt.decode(request.cookies.get("branch", ""), secret, algorithms=["HS256"])[
                "sub"
            ]
        )
    except (jwt.InvalidTokenError, ValueError, KeyError):
        raise HTTPException(401, "Sign in to continue")
    user = db.execute(select(users).where(users.c.id == uid)).first()
    require(user, "Session expired", 401)
    return user
