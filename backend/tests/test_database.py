import pytest
from app.db import database_url


def test_postgres_default():
    url = database_url("postgresql://user:secret@sample.neon.tech/main?sslmode=require")
    assert url.drivername == "postgresql+psycopg2"
    assert url.query["sslmode"] == "require"
    for invalid in (
        "",
        "sqlite:///branch.db",
        "postgresql://sample.neon.tech/db?sslmode=disable",
    ):
        with pytest.raises(RuntimeError):
            database_url(invalid)
    assert database_url("sqlite://", True).drivername == "sqlite"
