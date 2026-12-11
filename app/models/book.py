from . import db
from app.constants.book_status import BookStatus


class Book(db.Model):

    __table_args__ = (
        db.CheckConstraint(
            "status IN ('Available', 'Issued', 'Damaged', "
            "'Lost', 'Withdrawn', 'Discarded')",
            name="ck_book_valid_status",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)

    accession_no = db.Column(db.String(50), unique=True, nullable=False)
    serial_no = db.Column(db.String(50), unique=True, nullable=False)
    book_name = db.Column(db.String(200), nullable=False)

    author = db.Column(db.String(150))

    publisher = db.Column(db.String(200), nullable=True)

    category_id = db.Column(
        db.Integer, db.ForeignKey("book_categories.id"), nullable=False
    )

    category = db.relationship("BookCategory", backref="books")

    status = db.Column(
        db.String(20),
        nullable=False,
        default=BookStatus.AVAILABLE,
        server_default=BookStatus.AVAILABLE,
    )
