from datetime import datetime, timezone

from . import db


class BookDeletionAudit(db.Model):

    __tablename__ = "book_deletion_audits"

    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    original_book_id = db.Column(
        db.Integer,
        nullable=False,
        index=True,
    )

    accession_no = db.Column(
        db.String(50),
        nullable=False,
        index=True,
    )

    serial_no = db.Column(
        db.String(50),
        nullable=False,
    )

    book_name = db.Column(
        db.String(200),
        nullable=False,
    )

    author = db.Column(
        db.String(150),
        nullable=True,
    )

    publisher = db.Column(
        db.String(200),
        nullable=True,
    )

    category_name = db.Column(
        db.String(200),
        nullable=False,
    )

    previous_status = db.Column(
        db.String(20),
        nullable=False,
    )

    reason = db.Column(
        db.Text,
        nullable=False,
    )

    deleted_by = db.Column(
        db.Integer,
        db.ForeignKey("user.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    deleted_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True,
    )

    deleted_by_user = db.relationship("User")

    def __repr__(self):

        return f"<BookDeletionAudit {self.id}: " f"{self.accession_no}>"
