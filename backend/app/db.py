import os
from pathlib import Path
from sqlalchemy.engine import make_url
from dotenv import load_dotenv
from sqlalchemy import (
    Column as C,
    Integer as I,
    String as S,
    JSON,
    ForeignKey,
    MetaData,
    Table,
    UniqueConstraint,
    create_engine,
)

load_dotenv(Path(__file__).resolve().parents[1] / ".env")
local = os.getenv("APP_ENV", "local") == "local"


def database_url(value, allow_demo=False):
    if not value:
        raise RuntimeError(
            "Set DATABASE_URL in backend/.env to your Neon PostgreSQL URL or run npm run dev:demo."
        )
    parsed = make_url(value)
    if allow_demo and parsed.get_backend_name() == "sqlite":
        return parsed
    if parsed.get_backend_name() != "postgresql":
        raise RuntimeError("A PostgreSQL DATABASE_URL is required.")
    if (parsed.host or "").endswith(".neon.tech") and parsed.query.get(
        "sslmode"
    ) not in ("require", "verify-ca", "verify-full"):
        raise RuntimeError(
            "Use the Neon connection string with sslmode=require or stricter."
        )
    return parsed.set(drivername="postgresql+psycopg2")


demo = local and os.getenv("BRANCH_SQLITE_DEMO") == "1"
url = database_url(os.getenv("DATABASE_URL"), demo)
engine = create_engine(
    url,
    pool_pre_ping=True,
    **({"pool_size": 2, "max_overflow": 2} if os.getenv("VERCEL") else {}),
)
meta = MetaData()


def table(name, *cols):
    return Table(name, meta, C("id", I, primary_key=True), *cols)


def ref(name, target, optional=False):
    return C(name, I, ForeignKey(target.name + ".id"), nullable=optional, index=True)


def field(name, kind=S):
    return C(name, kind, nullable=False)


users = table(
    "users",
    C("email", S, unique=True, nullable=False),
    field("password"),
    field("role"),
)
profiles = Table(
    "user_profiles",
    meta,
    C("user_id", I, ForeignKey("users.id", ondelete="CASCADE"), primary_key=True),
    C("display_name", S(60), nullable=False, server_default=""),
    C("avatar", S(16), nullable=False, server_default="indigo"),
    C("session_version", I, nullable=False, server_default="0"),
)
rooms = table(
    "classrooms",
    ref("owner", users),
    field("name"),
    C("code", S, unique=True),
    field("rules", JSON),
)
members = table(
    "memberships",
    ref("room", rooms),
    ref("student", users),
    field("rules", JSON),
    UniqueConstraint("room", "student"),
)
courses = table("curricula", ref("room", rooms), field("name"))
nodes = table(
    "concepts",
    ref("course", courses),
    field("name"),
    C("parent", I, ForeignKey("concepts.id")),
    field("lessons", JSON),
    field("difficulty", I),
    field("active", I),
)
edges = table(
    "prerequisites",
    ref("topic", nodes),
    ref("requires", nodes),
    UniqueConstraint("topic", "requires"),
)
items = table(
    "questions",
    ref("topic", nodes),
    field("prompt"),
    field("options", JSON),
    field("answer", I),
    field("reasons", JSON),
    field("hints", JSON),
    field("mode"),
    field("family"),
    ref("target", members, True),
    UniqueConstraint("topic", "prompt"),
)
attempts = table(
    "attempts",
    ref("member", members),
    ref("item", items),
    ref("topic", nodes),
    field("started", I),
    field("deadline", I),
    C("finished", I),
    C("choice", I),
    C("confidence", S),
    C("result", S),
    C("reason", S),
    C("level", I),
    UniqueConstraint("member", "item"),
)
hints = table(
    "hint_interactions",
    ref("attempt", attempts),
    field("level", I),
    field("requested", I),
)
assets = table("media_assets", ref("topic", nodes), field("public_id"), field("url"))


def add(db, t, **values):
    return db.execute(t.insert().values(**values)).inserted_primary_key[0]
