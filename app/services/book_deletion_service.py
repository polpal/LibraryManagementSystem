from sqlalchemy import delete, select, exists

from app.models import (
    db,
    Book,
    User,
    BookCategory,
    Transaction,
    BookStatusHistory,
    BookDiscardRequest,
    BookDeletionAudit,
)

from app.constants.book_status import BookStatus

from app.utils.logger import logger

from app.utils.notification_manager import (
    notify_dashboard_update,
    notify_books_update,
)


def get_deletable_book_ids(book_id=None):

    statement = select(Book.id).where(
        Book.status == BookStatus.AVAILABLE,
        ~exists().where(Transaction.book_id == Book.id),
        ~exists().where(BookStatusHistory.book_id == Book.id),
        ~exists().where(BookDiscardRequest.book_id == Book.id),
    )

    if book_id is not None:

        statement = statement.where(Book.id == book_id)

    return set(db.session.execute(statement).scalars().all())


def delete_book_permanently(
    book_id,
    reason,
    deleted_by,
    expected_serial_no,
):

    try:

        # 1. Validate authorization

        user = db.session.get(User, deleted_by)

        if not user or user.status != "Active" or user.role != "Admin":
            return False, "You are not authorized to delete books."

        # 2. Validate book

        book = db.session.get(Book, book_id)

        if not book:
            return False, "Book not found."

        # Validate the original book identity

        expected_serial_no = str(expected_serial_no or "").strip()

        if not expected_serial_no:

            return False, "Book serial number is required."

        if book.serial_no != expected_serial_no:

            return False, (
                "Book identity has changed. " "Please refresh and try again."
            )

        # 3. Validate book status

        if book.status != BookStatus.AVAILABLE:
            return False, "Only Available books can be permanently deleted."

        # 4. Validate deletion reason

        reason = (reason or "").strip()

        if not reason:
            return False, "Deletion reason is required."

        # 5. Check transaction history

        has_transactions = db.session.scalar(
            select(exists().where(Transaction.book_id == book_id))
        )

        if has_transactions:
            return False, "Book has borrowing transaction history."

        # 6. Check lifecycle history

        has_status_history = db.session.scalar(
            select(exists().where(BookStatusHistory.book_id == book_id))
        )

        if has_status_history:
            return False, "Book has lifecycle history."

        # 7. Check discard request history

        has_discard_history = db.session.scalar(
            select(exists().where(BookDiscardRequest.book_id == book_id))
        )

        if has_discard_history:
            return False, "Book has discard request history."

        # 8. Preserve book information

        accession_no = book.accession_no

        audit = BookDeletionAudit(
            original_book_id=book.id,
            accession_no=book.accession_no,
            serial_no=book.serial_no,
            book_name=book.book_name,
            author=book.author,
            publisher=book.publisher,
            category_name=book.category.name,
            previous_status=book.status,
            reason=reason,
            deleted_by=deleted_by,
        )

        # 9. Conditional permanent deletion

        statement = (
            delete(Book)
            .where(
                # Verify book identity
                Book.id == book_id,
                Book.serial_no == expected_serial_no,
                # Verify current status
                Book.status == BookStatus.AVAILABLE,
                # Verify catalogue snapshot
                Book.accession_no == audit.accession_no,
                Book.book_name == audit.book_name,
                Book.author == audit.author,
                Book.publisher == audit.publisher,
                Book.category_id == book.category_id,
                # Verify category snapshot
                exists().where(
                    BookCategory.id == Book.category_id,
                    BookCategory.name == audit.category_name,
                ),
                # Verify absence of dependencies
                ~exists().where(Transaction.book_id == Book.id),
                ~exists().where(BookStatusHistory.book_id == Book.id),
                ~exists().where(BookDiscardRequest.book_id == Book.id),
                # Revalidate authorization
                exists().where(
                    User.id == deleted_by,
                    User.role == "Admin",
                    User.status == "Active",
                ),
            )
            .execution_options(synchronize_session=False)
        )

        result = db.session.execute(statement)

        if result.rowcount != 1:

            db.session.rollback()

            return False, (
                "Book details, dependencies or authorization "
                "have changed. Please refresh and try again."
            )
        # 10. Save deletion audit

        db.session.add(audit)

        # 11. Atomic commit

        db.session.commit()

    except Exception:

        db.session.rollback()

        logger.exception(
            "Error while permanently deleting book. book_id=%s",
            book_id,
        )

        return False, "Database error occurred."

    # 12. Log successful deletion

    logger.info(
        "Book permanently deleted. " "book_id=%s, accession_no=%s, deleted_by=%s",
        book_id,
        accession_no,
        deleted_by,
    )

    # 13. Notify connected clients

    try:

        notify_dashboard_update(include_members=True)

    except Exception:

        logger.exception("Dashboard notification failed after book deletion.")

    try:

        notify_books_update()

    except Exception:

        logger.exception("Books notification failed after book deletion.")

    return True, "Book permanently deleted successfully."
