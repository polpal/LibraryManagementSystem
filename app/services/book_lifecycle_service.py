from sqlalchemy import update

from app.models import (
    db,
    Book,
    User,
    Transaction,
    BookStatusHistory,
)

from app.services.book_status_service import (
    is_valid_manual_status_transition,
)

from app.utils.logger import logger
from app.utils.notification_manager import (
    notify_dashboard_update,
    notify_books_update,
)


def change_book_status(book_id, new_status, reason, changed_by):

    try:

        user = db.session.get(User, changed_by)

        if (
            not user
            or user.status != "Active"
            or user.role not in ("Admin", "Librarian")
        ):
            return False, "You are not authorized to change book status."

        book = db.session.get(Book, book_id)

        if not book:
            return False, "Book not found."

        old_status = book.status

        if not is_valid_manual_status_transition(
            old_status,
            new_status,
        ):
            return False, "Invalid book status transition."

        reason = (reason or "").strip()

        if not reason:
            return False, "Reason is required."

        active_transaction = Transaction.query.filter_by(
            book_id=book_id,
            return_date=None,
        ).first()

        if active_transaction:
            return False, "Book has an active borrowing transaction."

        statement = (
            update(Book)
            .where(
                Book.id == book_id,
                Book.status == old_status,
            )
            .values(status=new_status)
        )

        result = db.session.execute(statement)

        if result.rowcount != 1:

            db.session.rollback()

            return False, "Book status has changed. Please refresh and try again."

        history = BookStatusHistory(
            book_id=book_id,
            old_status=old_status,
            new_status=new_status,
            reason=reason,
            changed_by=changed_by,
        )

        db.session.add(history)

        db.session.commit()

    except Exception:

        db.session.rollback()

        logger.exception(
            "Error while changing book status. book_id=%s",
            book_id,
        )

        return False, "Database error occurred."

    logger.info(
        "Book status changed. book_id=%s, old_status=%s, "
        "new_status=%s, changed_by=%s",
        book_id,
        old_status,
        new_status,
        changed_by,
    )

    try:

        notify_dashboard_update(include_members=True)

    except Exception:

        logger.exception("Dashboard notification failed after book status change.")
    notify_books_update()
    return True, "Book status changed successfully."
