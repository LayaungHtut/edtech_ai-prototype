import time, secrets, os
from typing import Literal, Annotated
from fastapi import FastAPI, Request, Response, Depends, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, StringConstraints
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from .db import *
from .auth import require, digest, issue, identity, user_query
from .recommendations import recommend
from .learning import defaults, progress, cycle

app = FastAPI(openapi_url="/openapi.json" if local else None)
Text = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)
]
clock = lambda: int(time.time())


@app.middleware("http")
async def guard(request: Request, call_next):
    if request.method != "GET" and request.headers.get("x-branch") != "1":
        return JSONResponse({"detail": "Missing request header"}, 403)
    response = await call_next(request)
    response.headers["Cache-Control"] = "no-store"
    return response


@app.exception_handler(IntegrityError)
async def conflict(request, exc):
    return JSONResponse({"detail": "Already exists or has been submitted."}, 409)


def connection():
    with engine.begin() as db:
        yield db


def account(request: Request, db=Depends(connection)):
    return identity(db, request)


@app.get("/api/session")
def session(request: Request):
    signed_in = False
    if request.cookies.get("branch"):
        try:
            with engine.connect() as db:
                identity(db, request)
            signed_in = True
        except HTTPException as exc:
            if exc.status_code != 401:
                raise
    return {
        "authenticated": signed_in,
        "demo": demo and engine.dialect.name == "sqlite",
    }


@app.get("/api/config")
def config():
    return dict(
        invite_only=bool(os.getenv("PILOT_CODE")),
        pdf_limit=4 if os.getenv("VERCEL") else 12,
    )


class Login(BaseModel):
    invite: str = Field("", max_length=160)
    email: Text
    password: str = Field(min_length=8, max_length=128)
    role: Literal["teacher", "student"] | None = None


@app.post("/api/login")
def login(data: Login, response: Response, db=Depends(connection)):
    email = data.email.lower()
    require("@" in email and len(email) < 255, "Enter a valid email", 422)
    version = 0
    if data.role:
        code = data.invite.strip()
        pilot = os.getenv("PILOT_CODE")
        room = None
        if data.role == "teacher" and pilot:
            require(
                secrets.compare_digest(pilot.encode(), code.encode()),
                "Enter the teacher registration code.",
            )
        if data.role == "student" and (code or pilot):
            room = db.scalar(select(rooms.c.id).where(rooms.c.code == code))
            require(room, "Enter a valid class invitation code.")
        require(
            not db.scalar(select(users.c.id).where(users.c.email == email)),
            "This email is already registered. Sign in instead.",
            409,
        )
        uid = add(
            db, users, email=email, password=digest(data.password), role=data.role
        )
        if room:
            add(db, members, room=room, student=uid, rules={})
    else:
        u = db.execute(user_query().where(users.c.email == email)).first()
        require(
            u
            and secrets.compare_digest(
                u.password, digest(data.password, u.password.split(":")[0])
            ),
            "Incorrect email or password. If this is your first visit, create an account.",
            401,
        )
        uid = u.id
        version = u.session_version or 0
    issue(response, uid, version)
    return True


class ProfileChange(BaseModel, extra="forbid"):
    display_name: Annotated[
        str, StringConstraints(strip_whitespace=True, max_length=60)
    ]
    avatar: Literal["indigo", "teal", "violet", "rose", "slate"]


class PasswordChange(BaseModel, extra="forbid"):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)


def update_profile(db, u, **values):
    # Serialize first-time profile creation, including accounts created before 003.
    db.execute(select(users.c.id).where(users.c.id == u.id).with_for_update()).one()
    existing = db.scalar(
        select(profiles.c.session_version).where(profiles.c.user_id == u.id)
    )
    require((existing or 0) == (u.session_version or 0), "Session expired", 401)
    if existing is None:
        db.execute(profiles.insert().values(user_id=u.id, **values))
    else:
        db.execute(update(profiles).where(profiles.c.user_id == u.id).values(**values))


@app.post("/api/profile")
def save_profile(data: ProfileChange, u=Depends(account), db=Depends(connection)):
    update_profile(db, u, **data.model_dump())
    return data


@app.post("/api/profile/password")
def change_password(
    data: PasswordChange, response: Response, u=Depends(account), db=Depends(connection)
):
    require(
        not (demo and u.email in ("student@branch.test", "teacher@branch.test")),
        "Sample account passwords cannot be changed.",
    )
    require(
        secrets.compare_digest(
            u.password, digest(data.current_password, u.password.split(":")[0])
        ),
        "Current password is incorrect.",
        403,
    )
    require(
        data.new_password != data.current_password, "Choose a different password.", 422
    )
    version = (u.session_version or 0) + 1
    hashed = digest(data.new_password)
    update_profile(db, u, session_version=version)
    db.execute(update(users).where(users.c.id == u.id).values(password=hashed))
    issue(response, u.id, version)
    return True


@app.post("/api/logout")
def logout(response: Response):
    response.delete_cookie("branch")


def rows(db, q):
    return [dict(r) for r in db.execute(q).mappings()]


def classrooms(u):
    if u.role == "teacher":
        return select(rooms).where(rooms.c.owner == u.id)
    return (
        select(rooms.c.id, rooms.c.name, rooms.c.rules)
        .join(members)
        .where(members.c.student == u.id)
    )


def access(db, u, r, role=None):
    room = db.execute(classrooms(u).where(rooms.c.id == r)).first()
    require(room and (not role or role == u.role))
    return room


class Name(BaseModel):
    name: Text


@app.post("/api/classroom")
def classroom(data: Name, u=Depends(account), db=Depends(connection)):
    if u.role == "teacher":
        return add(
            db,
            rooms,
            owner=u.id,
            name=data.name,
            code=secrets.token_urlsafe(16),
            rules={},
        )
    room = db.scalar(select(rooms.c.id).where(rooms.c.code == data.name))
    require(room, "Check your invite code", 404)
    if not db.scalar(
        select(members.c.id).where(members.c.room == room, members.c.student == u.id)
    ):
        add(db, members, room=room, student=u.id, rules={})
    return room


@app.post("/api/algebra")
def new_algebra_class(u=Depends(account), db=Depends(connection)):
    from .seed import populate_algebra

    require(u.role == "teacher")
    r = add(
        db,
        rooms,
        owner=u.id,
        name="Algebra lab",
        code=secrets.token_urlsafe(16),
        rules={},
    )
    populate_algebra(db, r)
    return r


def concepts(r):
    return select(nodes).join(courses).where(courses.c.room == r)


def history(db, m):
    return rows(
        db,
        select(attempts, items.c.mode, items.c.prompt, items.c.family)
        .join(items, items.c.id == attempts.c.item)
        .where(attempts.c.member == m)
        .order_by(attempts.c.id),
    )


def report(db, member, topics, rules):
    evidence = history(db, member["id"])
    done = [a for a in evidence if a["finished"]]
    effective = defaults | rules | member["rules"]
    return dict(
        **member,
        effective=effective,
        history=evidence,
        progress={
            n["id"]: progress([a for a in done if a["topic"] == n["id"]], effective)
            for n in topics
        },
    )


@app.get("/api/state")
def state(room: int = 0, u=Depends(account), db=Depends(connection)):
    classes = rows(db, classrooms(u))
    out = dict(
        email=u.email,
        role=u.role,
        rooms=classes,
        local=local,
        display_name=u.display_name or "",
        avatar=u.avatar or "indigo",
    )
    if not classes:
        return out
    r = room or classes[0]["id"]
    current = access(db, u, r)
    topics = rows(db, concepts(r).order_by(nodes.c.id))
    people = (
        select(members, users.c.email, profiles.c.display_name)
        .select_from(members)
        .join(users)
        .outerjoin(profiles, profiles.c.user_id == users.c.id)
        .where(members.c.room == r)
    )
    if u.role == "student":
        people = people.where(members.c.student == u.id)
    ids = [n["id"] for n in topics]
    links = rows(db, select(edges).where(edges.c.topic.in_(ids)).order_by(edges.c.id))
    reports = [report(db, m, topics, current.rules) for m in rows(db, people)]
    if u.role == "student":
        m = reports[0]
        families = {a["family"].strip().casefold() for a in m["history"]}
        prompts = {a["prompt"].strip().casefold() for a in m["history"]}
        available = {n["id"]: {} for n in topics}
        for q in db.execute(
            select(items).where(
                items.c.topic.in_(ids),
                (items.c.target == None) | (items.c.target == m["id"]),
            )
        ):
            if (
                q.family.strip().casefold() not in families
                and q.prompt.strip().casefold() not in prompts
            ):
                counts = available[q.topic]
                counts[q.mode] = counts.get(q.mode, 0) + 1
        for n in topics:
            n["available"] = available[n["id"]]
    return dict(
        **out,
        room=r,
        rules=defaults | current.rules,
        topics=topics,
        people=reports,
        courses=rows(db, select(courses).where(courses.c.room == r)),
        edges=links,
        pdf_limit=4 if os.getenv("VERCEL") else 12,
        next=recommend(topics, reports[0], links, clock())
        if u.role == "student"
        else None,
        assets=rows(db, select(assets).where(assets.c.topic.in_(ids))),
        bank=rows(db, select(items).where(items.c.topic.in_(ids)))
        if u.role == "teacher"
        else [],
    )


class Concept(Name):
    course: int
    parent: int | None = None
    lessons: list[Text] = Field(min_length=5, max_length=5)
    difficulty: int = Field(default=2, ge=1, le=5)
    active: bool = True


class Link(BaseModel):
    topic: int
    requires: int


class Rules(BaseModel):
    seconds: int | None = Field(None, ge=10, le=3600)
    days: int | None = Field(None, ge=1, le=30)
    passes: int | None = Field(None, ge=2, le=5)
    max_hint: int | None = Field(None, ge=1, le=3)


@app.post("/api/{r}/rules")
def rules(
    r: int, data: Rules, member: int = 0, u=Depends(account), db=Depends(connection)
):
    access(db, u, r, "teacher")
    stmt = (
        update(members).where(members.c.id == member, members.c.room == r)
        if member
        else update(rooms).where(rooms.c.id == r)
    )
    require(db.execute(stmt.values(rules=data.model_dump(exclude_none=True))).rowcount)


@app.post("/api/{r}/course")
def course(r: int, data: Name, u=Depends(account), db=Depends(connection)):
    access(db, u, r, "teacher")
    return add(db, courses, room=r, name=data.name)


@app.post("/api/{r}/concept")
def concept(
    r: int, data: Concept, key: int = 0, u=Depends(account), db=Depends(connection)
):
    access(db, u, r, "teacher")
    require(
        db.scalar(
            select(courses.c.id).where(courses.c.room == r, courses.c.id == data.course)
        )
    )
    ns = rows(db, concepts(r).where(nodes.c.course == data.course))
    graph = {n["id"]: [n["parent"]] for n in ns}
    require(
        data.parent is None
        or (data.parent in graph and not cycle(graph, key, data.parent)),
        "Invalid parent",
        422,
    )
    values = data.model_dump() | dict(active=int(data.active))
    if key:
        require(key in graph)
        db.execute(update(nodes).where(nodes.c.id == key).values(**values))
        return key
    return add(db, nodes, **values)


@app.post("/api/{r}/link")
def link(r: int, data: Link, u=Depends(account), db=Depends(connection)):
    access(db, u, r, "teacher")
    ns = rows(db, concepts(r).order_by(nodes.c.id).with_for_update())
    graph = {n["id"]: [] for n in ns}
    require(data.topic in graph and data.requires in graph)
    for e in db.execute(select(edges).where(edges.c.topic.in_(graph.keys()))):
        graph[e.topic].append(e.requires)
    require(not cycle(graph, data.topic, data.requires), "Circular prerequisite", 422)
    return add(db, edges, **data.model_dump())


class Question(BaseModel):
    topic: int
    prompt: Text
    family: Text
    mode: Literal["Evaluation", "Practice", "Check"]
    options: list[Text] = Field(min_length=4, max_length=4)
    answer: int = Field(ge=0, le=3)
    reasons: list[str] = Field(min_length=4, max_length=4)
    hints: list[Text] = Field(min_length=3, max_length=3)
    target: int | None = None


@app.post("/api/{r}/question")
def question(r: int, data: Question, u=Depends(account), db=Depends(connection)):
    access(db, u, r, "teacher")
    require(db.execute(concepts(r).where(nodes.c.id == data.topic)).first())
    if data.target is not None:
        require(
            db.scalar(
                select(members.c.id).where(
                    members.c.room == r, members.c.id == data.target
                )
            )
        )
    require(
        len(set(data.options)) == 4
        and all(
            reason.strip() or i == data.answer for i, reason in enumerate(data.reasons)
        ),
        "Use distinct options and explain each distractor",
        422,
    )
    return add(db, items, **data.model_dump())


def learner(db, u, r):
    room = access(db, u, r, "student")
    m = db.execute(
        select(members)
        .where(members.c.student == u.id, members.c.room == r)
        .with_for_update()
    ).one()
    return m.id, defaults | room.rules | m.rules


class Start(BaseModel):
    topic: int
    mode: Literal["Evaluation", "Practice", "Check"]


@app.post("/api/{r}/start")
def start(r: int, data: Start, u=Depends(account), db=Depends(connection)):
    m, rules = learner(db, u, r)
    past = history(db, m)
    pending = next((a for a in past if not a["finished"]), None)
    if pending:
        q = db.execute(select(items).where(items.c.id == pending["item"])).one()
        aid, end = pending["id"], pending["deadline"]
    else:
        require(
            db.execute(
                concepts(r).where(nodes.c.id == data.topic, nodes.c.active == 1)
            ).first()
        )
        seen = {a["family"].strip().casefold() for a in past}
        prompts = {a["prompt"].strip().casefold() for a in past}
        pool = db.execute(
            select(items)
            .where(
                items.c.topic == data.topic,
                items.c.mode == data.mode,
                (items.c.target == None) | (items.c.target == m),
            )
            .order_by(items.c.id)
        )
        q = next(
            (
                x
                for x in pool
                if x.family.strip().casefold() not in seen
                and x.prompt.strip().casefold() not in prompts
            ),
            None,
        )
        require(
            q,
            "No fresh question available. Your teacher can add another question family.",
            409,
        )
        now = clock()
        end = now + rules["seconds"] if q.mode != "Practice" else 0
        aid = add(
            db,
            attempts,
            member=m,
            item=q.id,
            topic=q.topic,
            started=now,
            deadline=end,
            level=0,
        )
    return dict(
        id=aid,
        topic=q.topic,
        prompt=q.prompt,
        options=q.options,
        deadline=end,
        mode=q.mode,
        max_hint=limit(q.mode, rules),
        now=clock(),
    )


def limit(mode, rules):
    return {"Evaluation": 0, "Check": 1, "Practice": rules["max_hint"]}[mode]


def pending_item(db, m, key):
    a = db.execute(
        select(attempts)
        .where(attempts.c.id == key, attempts.c.member == m)
        .with_for_update()
    ).first()
    require(a and not a.finished, "No open attempt", 409)
    return a, db.execute(select(items).where(items.c.id == a.item)).one()


@app.post("/api/{r}/hint/{key}")
def hint(r: int, key: int, level: int, u=Depends(account), db=Depends(connection)):
    m, rules = learner(db, u, r)
    a, q = pending_item(db, m, key)
    require(
        1 <= level <= limit(q.mode, rules) and (not a.deadline or clock() < a.deadline)
    )
    add(db, hints, attempt=key, level=level, requested=clock())
    db.execute(
        update(attempts).where(attempts.c.id == key).values(level=max(a.level, level))
    )
    return q.hints[level - 1]


class Answer(BaseModel):
    choice: int | None = Field(None, ge=0, le=3)
    confidence: Literal["Guessing", "Somewhat sure", "Sure"] | None = None


@app.post("/api/{r}/submit/{key}")
def submit(r: int, key: int, data: Answer, u=Depends(account), db=Depends(connection)):
    m, _ = learner(db, u, r)
    a, q = pending_item(db, m, key)
    now = clock()
    if a.deadline and now >= a.deadline:
        data.choice = None
        result, reason = "Time pressure", "Try a shorter solving procedure."
    else:
        require(data.choice is not None, "Select an answer", 422)
        reason = q.reasons[data.choice]
        result = (
            "Correct"
            if data.choice == q.answer
            else next(
                (
                    x
                    for x in ["Minor mistake", "Question misunderstanding"]
                    if reason.startswith(x)
                ),
                "Conceptual gap",
            )
        )
    db.execute(
        update(attempts)
        .where(attempts.c.id == key)
        .values(**data.model_dump(), finished=now, result=result, reason=reason)
    )
    return dict(
        result=result, reason=reason, answer=q.options[q.answer], solution=q.hints[2]
    )


from .providers import generate, upload


class Brief(BaseModel):
    text: Text


@app.post("/api/{r}/generate")
def draft(r: int, data: Brief, u=Depends(account), db=Depends(connection)):
    access(db, u, r, "teacher")
    return generate(data.text, "generate")


@app.post("/api/{r}/tutor")
def tutor(
    r: int,
    data: Brief,
    derive: bool = False,
    u=Depends(account),
    db=Depends(connection),
):
    m, _ = learner(db, u, r)
    require(
        not any(not a["finished"] and a["mode"] != "Practice" for a in history(db, m)),
        "Finish your check before tutoring.",
    )
    return generate(data.text, "derive" if derive else "tutor")


class Picture(BaseModel):
    image: str = Field(max_length=2700000)


@app.post("/api/{r}/image/{topic}")
def image(
    r: int, topic: int, data: Picture, u=Depends(account), db=Depends(connection)
):
    access(db, u, r, "teacher")
    require(db.execute(concepts(r).where(nodes.c.id == topic)).first())
    result = upload(data.image)
    return add(
        db, assets, topic=topic, public_id=result["public_id"], url=result["secure_url"]
    )


from fastapi import Query
from starlette.concurrency import run_in_threadpool
from . import documents


def import_teacher(r: int, u=Depends(account), db=Depends(connection)):
    access(db, u, r, "teacher")
    db.commit()


@app.post("/api/{r}/imports/ocr", dependencies=[Depends(import_teacher)])
async def import_pdf(
    request: Request, first: int = Query(1, ge=1), count: int = Query(1, ge=1, le=5)
):
    raw = await documents.read_pdf(request)
    return await run_in_threadpool(documents.extract, raw, first, count)


@app.post("/api/{r}/imports/analyze", dependencies=[Depends(import_teacher)])
def analyze_pdf(data: documents.Transcript):
    return generate(data.text, "analyze", documents.Analysis)


@app.post("/api/{r}/imports/question", dependencies=[Depends(import_teacher)])
def question_from_pdf(data: documents.SourceQuestion):
    return generate(data.model_dump_json(), "generate")
