import os, secrets, hashlib, time, jwt
from fastapi import HTTPException, Request
from sqlalchemy import select
from .db import users, profiles, local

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


def user_query():
    return select(
        users, profiles.c.display_name, profiles.c.avatar, profiles.c.session_version
    ).outerjoin(profiles)


def issue(response, uid, version=0):
    token = jwt.encode(
        dict(sub=str(uid), ver=version, exp=int(time.time()) + 28800),
        secret,
        algorithm="HS256",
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
        claims = jwt.decode(
            request.cookies.get("branch", ""), secret, algorithms=["HS256"]
        )
        uid = int(claims["sub"])
    except (jwt.InvalidTokenError, ValueError, KeyError, TypeError):
        raise HTTPException(401, "Sign in to continue")
    user = db.execute(user_query().where(users.c.id == uid)).first()
    require(
        user and claims.get("ver", 0) == (user.session_version or 0),
        "Session expired",
        401,
    )
    return user
