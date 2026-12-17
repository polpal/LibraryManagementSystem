from datetime import datetime, timezone

from . import db


class BookDiscardRequest(db.Model):

    __tablename__ = "book_discard_requests"

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('Pending', 'Approved', 'Rejected')",
            name="ck_discard_request_valid_status",
        ),
        db.Index(
            "uq_one_pending_discard_per_book",
            "book_id",
            unique=True,
            sqlite_where=db.text("status = 'Pending'"),
        ),
    )

    id = db.Column(
        db.Integer,
        primary_key=True,
    )

    book_id = db.Column(
        db.Integer,
        db.ForeignKey("book.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    previous_status = db.Column(
        db.String(20),
        nullable=False,
    )

    reason = db.Column(
        db.Text,
        nullable=False,
    )

    status = db.Column(
        db.String(20),
        nullable=False,
        default="Pending",
        index=True,
    )

    requested_by = db.Column(
        db.Integer,
        db.ForeignKey("user.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    requested_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    reviewed_by = db.Column(
        db.Integer,
        db.ForeignKey("user.id", ondelete="RESTRICT"),
        nullable=True,
        index=True,
    )

    reviewed_at = db.Column(
        db.DateTime,
        nullable=True,
    )

    review_remarks = db.Column(
        db.Text,
        nullable=True,
    )

    authority_reference = db.Column(
        db.String(255),
        nullable=True,
    )

    book = db.relationship("Book")

    requester = db.relationship(
        "User",
        foreign_keys=[requested_by],
    )

    reviewer = db.relationship(
        "User",
        foreign_keys=[reviewed_by],
    )

    def __repr__(self):

        return f"<BookDiscardRequest {self.id}: " f"Book {self.book_id}, {self.status}>"
