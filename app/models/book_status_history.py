from datetime import datetime, timezone

from . import db


class BookStatusHistory(db.Model):

    __tablename__ = "book_status_history"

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

    old_status = db.Column(
        db.String(20),
        nullable=False,
    )

    new_status = db.Column(
        db.String(20),
        nullable=False,
    )

    reason = db.Column(
        db.Text,
        nullable=False,
    )

    changed_by = db.Column(
        db.Integer,
        db.ForeignKey("user.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )

    changed_at = db.Column(
        db.DateTime,
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
    )

    book = db.relationship("Book")

    changed_by_user = db.relationship("User")

    def __repr__(self):

        return (
            f"<BookStatusHistory {self.book_id}: "
            f"{self.old_status} -> {self.new_status}>"
        )
