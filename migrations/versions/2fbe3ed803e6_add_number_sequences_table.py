"""Add number sequences table

Revision ID: 2fbe3ed803e6
Revises: 4ee6f8de8462
Create Date: 2026-12-08 17:23:18.916284

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "2fbe3ed803e6"
down_revision = "4ee6f8de8462"
branch_labels = None
depends_on = None


def upgrade():

    op.create_table(
        "number_sequences",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("sequence_name", sa.String(50), nullable=False),
        sa.Column("last_number", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("sequence_name"),
    )

    # Get the current database connection.
    connection = op.get_bind()

    # Read existing book serial numbers.
    serial_numbers = (
        connection.execute(
            sa.text("SELECT serial_no FROM book " "WHERE serial_no IS NOT NULL")
        )
        .scalars()
        .all()
    )

    # Find the highest existing numeric serial number.
    last_number = max(
        (
            int(serial)
            for serial in serial_numbers
            if serial and serial.isascii() and serial.isdecimal()
        ),
        default=0,
    )

    # Initialize the book serial number sequence.
    connection.execute(
        sa.text(
            "INSERT INTO number_sequences "
            "(sequence_name, last_number) "
            "VALUES (:sequence_name, :last_number)"
        ),
        {
            "sequence_name": "BOOK_SERIAL",
            "last_number": last_number,
        },
    )


def downgrade():

    op.drop_table("number_sequences")
    # ### end Alembic commands ###
