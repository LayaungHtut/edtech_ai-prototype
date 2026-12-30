import os

# Never connect test fixtures to a developer's Neon branch.
os.environ.update(APP_ENV="local", DATABASE_URL="sqlite://", BRANCH_SQLITE_DEMO="1")

os.environ["PILOT_CODE"]=""
