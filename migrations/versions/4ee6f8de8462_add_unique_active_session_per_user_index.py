
"""add unique active session per user index

Revision ID: 4ee6f8de8462
Revises: 17d8d6bce5b3
"""

from alembic import op
import sqlalchemy as sa


revision = "4ee6f8de8462"
down_revision = "17d8d6bce5b3"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index(
        "uq_one_active_session_per_user",
        "user_sessions",
        ["user_id"],
        unique=True,
        sqlite_where=sa.text("is_active = 1"),
    )


def downgrade():
    op.drop_index(
        "uq_one_active_session_per_user",
        table_name="user_sessions",
    )
