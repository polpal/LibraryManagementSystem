"""Enforce valid book lifecycle statuses

Revision ID: 683b53d139d9
Revises: 3b3e7a2d3109
Create Date: 2026-12-11 14:10:18.708143

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "683b53d139d9"
down_revision = "3b3e7a2d3109"
branch_labels = None
depends_on = None


def upgrade():

    with op.batch_alter_table("book", schema=None) as batch_op:

        batch_op.alter_column(
            "status",
            existing_type=sa.VARCHAR(length=20),
            nullable=False,
            server_default="Available",
        )

        batch_op.create_check_constraint(
            "ck_book_valid_status",
            "status IN ('Available', 'Issued', 'Damaged', "
            "'Lost', 'Withdrawn', 'Discarded')",
        )


def downgrade():

    with op.batch_alter_table("book", schema=None) as batch_op:

        batch_op.drop_constraint(
            "ck_book_valid_status",
            type_="check",
        )

        batch_op.alter_column(
            "status",
            existing_type=sa.VARCHAR(length=20),
            nullable=True,
            server_default=None,
        )
