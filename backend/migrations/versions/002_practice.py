from alembic import op
from app.db import items, attempts, hints, assets

revision = "002"
down_revision = "001"
tables = [items, attempts, hints, assets]


def upgrade():
    if op.get_bind().dialect.name == "postgresql" and revision == "001":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    for t in tables:
        t.create(op.get_bind())


def downgrade():
    for t in reversed(tables):
        t.drop(op.get_bind())
