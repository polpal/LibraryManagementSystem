"""Enforce unique and non-null book serial numbers

Revision ID: 3b3e7a2d3109
Revises: 2fbe3ed803e6
Create Date: 2026-12-09 16:33:20.328649

"""

from alembic import op
import sqlalchemy as sa

revision = "3b3e7a2d3109"
down_revision = "2fbe3ed803e6"
branch_labels = None
depends_on = None


def upgrade():

    connection = op.get_bind()

    max_serial = connection.execute(sa.text("""
            SELECT COALESCE(
                MAX(CAST(serial_no AS INTEGER)),
                0
            )
            FROM book
        """)).scalar()

    missing_books = connection.execute(sa.text("""
            SELECT id
            FROM book
            WHERE serial_no IS NULL
               OR TRIM(serial_no) = ''
            ORDER BY id
        """)).fetchall()

    for book in missing_books:

        max_serial += 1

        connection.execute(
            sa.text("""
                UPDATE book
                SET serial_no = :serial_no
                WHERE id = :book_id
            """),
            {"serial_no": str(max_serial), "book_id": book.id},
        )

    connection.execute(
        sa.text("""
            UPDATE number_sequences
            SET last_number = MAX(last_number, :max_serial)
            WHERE sequence_name = 'BOOK_SERIAL'
        """),
        {"max_serial": max_serial},
    )
    with op.batch_alter_table("book") as batch_op:

        batch_op.alter_column(
            "serial_no", existing_type=sa.VARCHAR(length=50), nullable=False
        )

        batch_op.create_unique_constraint("uq_book_serial_no", ["serial_no"])


def downgrade():

    with op.batch_alter_table("book") as batch_op:

        batch_op.drop_constraint("uq_book_serial_no", type_="unique")

        batch_op.alter_column(
            "serial_no", existing_type=sa.VARCHAR(length=50), nullable=True
        )
