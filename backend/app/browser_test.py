import os, tempfile
import uvicorn

if __name__ == "__main__":
    os.environ["PILOT_CODE"]=""
    with tempfile.TemporaryDirectory() as folder:
        os.environ["DATABASE_URL"] = "sqlite:///" + folder + "/browser.db"
        os.environ["APP_ENV"] = "local"
        os.environ["BRANCH_SQLITE_DEMO"] = "1"
        from alembic.config import Config
        from alembic.command import upgrade
        from .main import app, engine
        from .seed import seed

        upgrade(Config("alembic.ini"), "head")
        with engine.begin() as db:
            seed(db)
        uvicorn.run(app, port=8112)
