"""Account preferences and session revocation for existing and new users."""

from alembic import op
import sqlalchemy as sa

revision = "003"
down_revision = "002"


def upgrade():
    op.create_table(
        "user_profiles",
        sa.Column(
            "user_id",
            sa.Integer,
            sa.ForeignKey("users.id", ondelete="CASCADE"),
            primary_key=True,
        ),
        sa.Column("display_name", sa.String(60), nullable=False, server_default=""),
        sa.Column("avatar", sa.String(16), nullable=False, server_default="indigo"),
        sa.Column("session_version", sa.Integer, nullable=False, server_default="0"),
    )


def downgrade():
    op.drop_table("user_profiles")
