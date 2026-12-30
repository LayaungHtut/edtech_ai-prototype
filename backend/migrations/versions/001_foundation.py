from alembic import op
from app.db import users, rooms, members, courses, nodes, edges

revision = "001"
down_revision = None
tables = [users, rooms, members, courses, nodes, edges]


def upgrade():
    if op.get_bind().dialect.name == "postgresql" and revision == "001":
        op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    for t in tables:
        t.create(op.get_bind())


def downgrade():
    for t in reversed(tables):
        t.drop(op.get_bind())
