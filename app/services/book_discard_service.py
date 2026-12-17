from datetime import datetime, timezone

from sqlalchemy import select, update

from sqlalchemy.exc import IntegrityError

from app.constants.book_status import BookStatus

from app.models import (
    db,
    Book,
    User,
    Transaction,
    BookDiscardRequest,
    BookStatusHistory,
)

from app.utils.notification_manager import (
    notify_dashboard_update,
    notify_books_update,
)

from app.services.book_status_service import (
    is_valid_status_transition,
)

from app.utils.logger import logger


def request_book_discard(book_id, reason, requested_by):

    try:

        user = db.session.get(User, requested_by)

        if (
            not user
            or user.status != "Active"
            or user.role not in ("Admin", "Librarian")
        ):
            return False, "You are not authorized to request book discard."

        book = db.session.get(Book, book_id)

        if not book:
            return False, "Book not found."

        if not is_valid_status_transition(
            book.status,
            BookStatus.DISCARDED,
        ):
            return False, "Book is not eligible for discard."

        reason = (reason or "").strip()

        if not reason:
            return False, "Discard reason is required."

        active_transaction = Transaction.query.filter_by(
            book_id=book_id,
            return_date=None,
        ).first()

        if active_transaction:
            return False, "Book has an active borrowing transaction."

        statement = select(BookDiscardRequest).where(
            BookDiscardRequest.book_id == book_id,
            BookDiscardRequest.status == "Pending",
        )

        existing_request = db.session.execute(statement).scalar_one_or_none()

        if existing_request:
            return False, "A pending discard request already exists."

        discard_request = BookDiscardRequest(
            book_id=book_id,
            previous_status=book.status,
            reason=reason,
            status="Pending",
            requested_by=requested_by,
        )

        db.session.add(discard_request)

        db.session.commit()

    except IntegrityError:

        db.session.rollback()

        logger.exception(
            "Discard request integrity error. book_id=%s",
            book_id,
        )

        return False, "Discard request could not be saved due to a database constraint."

    except Exception:

        db.session.rollback()

        logger.exception(
            "Error creating discard request. book_id=%s",
            book_id,
        )

        return False, "Database error occurred."

    logger.info(
        "Book discard requested. book_id=%s, requested_by=%s",
        book_id,
        requested_by,
    )

    return True, "Book discard request submitted successfully."


def approve_discard_request(
    request_id,
    reviewed_by,
    authority_reference,
    review_remarks=None,
):

    try:

        admin = db.session.get(User, reviewed_by)

        if not admin or admin.status != "Active" or admin.role != "Admin":
            return False, "Only an active Admin can approve discard requests."

        discard_request = db.session.get(
            BookDiscardRequest,
            request_id,
        )

        if not discard_request:
            return False, "Discard request not found."

        if discard_request.status != "Pending":
            return False, "Discard request has already been reviewed."

        if discard_request.requested_by == reviewed_by:
            return False, "You cannot approve your own discard request."

        authority_reference = (authority_reference or "").strip()

        review_remarks = (review_remarks or "").strip()

        if not authority_reference:
            return False, "Authority reference is required."

        if len(authority_reference) > 255:
            return False, "Authority reference is too long."

        book = db.session.get(
            Book,
            discard_request.book_id,
        )

        if not book:
            return False, "Book not found."

        book_id = book.id

        old_status = book.status

        if old_status != discard_request.previous_status:
            return False, "Book status has changed since the request was submitted."

        if not is_valid_status_transition(
            old_status,
            BookStatus.DISCARDED,
        ):
            return False, "Book is no longer eligible for discard."

        active_transaction = Transaction.query.filter_by(
            book_id=book_id,
            return_date=None,
        ).first()

        if active_transaction:
            return False, "Book has an active borrowing transaction."

        # Atomically approve the pending request.

        request_statement = (
            update(BookDiscardRequest)
            .where(
                BookDiscardRequest.id == request_id,
                BookDiscardRequest.status == "Pending",
            )
            .values(
                status="Approved",
                reviewed_by=reviewed_by,
                reviewed_at=datetime.now(timezone.utc),
                review_remarks=review_remarks or None,
                authority_reference=authority_reference,
            )
        )

        request_result = db.session.execute(request_statement)

        if request_result.rowcount != 1:

            db.session.rollback()

            return False, "Discard request has already been processed."

        # Atomically update the book status.

        book_statement = (
            update(Book)
            .where(
                Book.id == book_id,
                Book.status == old_status,
            )
            .values(
                status=BookStatus.DISCARDED,
            )
        )

        book_result = db.session.execute(book_statement)

        if book_result.rowcount != 1:

            db.session.rollback()

            return False, "Book status has changed. Please refresh and try again."

        # Create permanent lifecycle audit history.

        history = BookStatusHistory(
            book_id=book_id,
            old_status=old_status,
            new_status=BookStatus.DISCARDED,
            reason=(
                f"Discard request #{request_id} approved. "
                f"Reason: {discard_request.reason}. "
                f"Authority reference: {authority_reference}"
            ),
            changed_by=reviewed_by,
        )

        db.session.add(history)

        # Commit all three operations together.

        db.session.commit()

    except Exception:

        db.session.rollback()

        logger.exception(
            "Error approving discard request. request_id=%s",
            request_id,
        )

        return False, "Database error occurred."

    logger.info(
        "Discard request approved. request_id=%s, " "book_id=%s, reviewed_by=%s",
        request_id,
        book_id,
        reviewed_by,
    )

    # Notifications must occur after successful commit.

    try:

        notify_dashboard_update(include_members=True)

    except Exception:

        logger.exception("Dashboard notification failed after discard approval.")

    try:

        notify_books_update()

    except Exception:

        logger.exception("Books notification failed after discard approval.")

    return True, "Discard request approved successfully."


def reject_discard_request(
    request_id,
    reviewed_by,
    review_remarks,
):

    try:

        admin = db.session.get(User, reviewed_by)

        if not admin or admin.status != "Active" or admin.role != "Admin":
            return False, "Only an active Admin can reject discard requests."

        discard_request = db.session.get(
            BookDiscardRequest,
            request_id,
        )

        if not discard_request:
            return False, "Discard request not found."

        if discard_request.status != "Pending":
            return False, "Discard request has already been reviewed."

        review_remarks = (review_remarks or "").strip()

        if not review_remarks:
            return False, "Rejection reason is required."

        statement = (
            update(BookDiscardRequest)
            .where(
                BookDiscardRequest.id == request_id,
                BookDiscardRequest.status == "Pending",
            )
            .values(
                status="Rejected",
                reviewed_by=reviewed_by,
                reviewed_at=datetime.now(timezone.utc),
                review_remarks=review_remarks,
                authority_reference=None,
            )
        )

        result = db.session.execute(statement)

        if result.rowcount != 1:

            db.session.rollback()

            return False, "Discard request has already been processed."

        db.session.commit()

    except Exception:

        db.session.rollback()

        logger.exception(
            "Error rejecting discard request. request_id=%s",
            request_id,
        )

        return False, "Database error occurred."

    logger.info(
        "Discard request rejected. request_id=%s, reviewed_by=%s",
        request_id,
        reviewed_by,
    )

    return True, "Discard request rejected successfully."
