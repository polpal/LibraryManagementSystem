from datetime import date, timedelta

from app.models import db, Book, Member, Transaction
from app.services.settings_service import get_int_setting
from app.utils.logger import logger
from app.utils.notification_manager import notify_dashboard_update
from app.constants.book_status import BookStatus
from app.services.book_status_service import (
    is_valid_status_transition,
)


def issue_book_to_member(member_id, book_id):
    logger.info(
        f"Issue request received. " f"member_id={member_id}, " f"book_id={book_id}"
    )
    member = Member.query.get(member_id)

    if not member:
        logger.warning(f"Issue failed. Member not found. " f"member_id={member_id}")
        return False, "Member not found."

    book = Book.query.get(book_id)

    if not book:
        logger.warning(f"Issue failed. Book not found. " f"book_id={book_id}")
        return False, "Book not found."

    if not is_valid_status_transition(
        book.status,
        BookStatus.ISSUED,
    ):
        logger.warning(f"Issue failed. Book is not available. " f"book_id={book_id}")
        return False, "Book is not available."

    existing_transaction = Transaction.query.filter_by(
        member_id=member.id, return_date=None
    ).first()

    if existing_transaction:
        logger.warning(
            f"Issue failed. "
            f"Member already has an active transaction. "
            f"member_no={member.member_no}"
        )
        return False, "This member already has a book issued."

    last_transaction = Transaction.query.order_by(
        Transaction.transaction_no.desc()
    ).first()

    if last_transaction:
        transaction_no = last_transaction.transaction_no + 1
    else:
        transaction_no = 100001

    loan_days = get_int_setting("LOAN_DAYS", 30)

    issue_date = date.today()

    due_date = issue_date + timedelta(days=loan_days)

    transaction = Transaction(
        transaction_no=transaction_no,
        book_id=book.id,
        member_id=member.id,
        issue_date=issue_date,
        due_date=due_date,
        transaction_type="Issue",
    )

    book.status = BookStatus.ISSUED

    try:
        db.session.add(transaction)
        db.session.commit()
        logger.info(
            f"Book issued successfully. "
            f"transaction_no={transaction_no}, "
            f"member_no={member.member_no}, "
            f"accession_no={book.accession_no}"
        )

    except Exception as e:

        db.session.rollback()

        logger.exception("Error while issuing book")
        return False, "Database error occurred."
    notify_dashboard_update(include_members=True)
    return True, "Book issued successfully."


def return_book(transaction_no):
    logger.info(f"Return request received. " f"transaction_no={transaction_no}")
    transaction = Transaction.query.filter_by(transaction_no=transaction_no).first()

    if not transaction:
        logger.warning(
            f"Return failed. "
            f"Transaction not found. "
            f"transaction_no={transaction_no}"
        )

        return False, "Transaction not found."

    if transaction.return_date is not None:
        logger.warning(
            f"Return failed. "
            f"Book already returned. "
            f"transaction_no={transaction_no}"
        )
        return False, "This book has already been returned."

    if (
        not is_valid_status_transition(
            transaction.book.status,
            BookStatus.AVAILABLE,
        )
        or transaction.book.status != BookStatus.ISSUED
    ):

        logger.warning(
            f"Return failed. Invalid book status. "
            f"transaction_no={transaction_no}, "
            f"status={transaction.book.status}"
        )

        return False, "Book is not currently issued."

    try:
        transaction.return_date = date.today()

        transaction.book.status = BookStatus.AVAILABLE

        db.session.commit()
        logger.info(
            f"Book returned successfully. "
            f"transaction_no={transaction_no}, "
            f"member_no={transaction.member.member_no}, "
            f"accession_no={transaction.book.accession_no}"
        )
    except Exception:

        db.session.rollback()
        logger.exception("Database error during return_book")
        return False, "Database error occurred."

    notify_dashboard_update(include_members=True)

    return True, "Book returned successfully."


def reissue_book(transaction_no):

    previous_transaction = Transaction.query.filter_by(
        transaction_no=transaction_no
    ).first()

    if not previous_transaction:
        logger.warning(
            f"Reissue failed. "
            f"Transaction not found. "
            f"transaction_no={transaction_no}"
        )
        return False, "Previous transaction not found."

    if previous_transaction.return_date is not None:
        logger.warning(
            f"Reissue failed. "
            f"Book already returned. "
            f"transaction_no={transaction_no}"
        )
        return False, "This book has already been returned."
    member = previous_transaction.member
    book = previous_transaction.book

    if not member:
        logger.warning(
            f"Reissue failed. Member not found. " f"transaction_no={transaction_no}"
        )
        return False, "Member not found."

    if not book:
        logger.warning(
            f"Reissue failed. Book not found. " f"transaction_no={transaction_no}"
        )
        return False, "Book not found."

    if book.status != BookStatus.ISSUED:
        logger.warning(
            f"Reissue failed. "
            f"Book is not currently issued. "
            f"transaction_no={transaction_no}"
        )

        return False, "Book is not currently issued."

    max_reissue_count = get_int_setting("MAX_REISSUE_COUNT", 2)

    reissue_count = Transaction.query.filter_by(
        member_id=member.id,
        book_id=book.id,
        transaction_type="Reissue",
    ).count()

    if reissue_count >= max_reissue_count:
        logger.warning(
            f"Reissue failed. Maximum reissue count reached. "
            f"member_no={member.member_no}, "
            f"accession_no={book.accession_no}, "
            f"reissue_count={reissue_count}"
        )
        return False, "Maximum reissue limit reached."

    last_transaction = Transaction.query.order_by(
        Transaction.transaction_no.desc()
    ).first()

    if last_transaction:
        transaction_no = last_transaction.transaction_no + 1
    else:
        transaction_no = 100001

    loan_days = get_int_setting("REISSUE_LOAN_DAYS", 30)

    issue_date = date.today()

    due_date = issue_date + timedelta(days=loan_days)

    transaction = Transaction(
        transaction_no=transaction_no,
        book_id=book.id,
        member_id=member.id,
        issue_date=issue_date,
        due_date=due_date,
        transaction_type="Reissue",
    )

    try:
        previous_transaction.return_date = issue_date
        db.session.add(transaction)
        db.session.commit()
        logger.info(
            f"Book reissued successfully. "
            f"transaction_no={transaction_no}, "
            f"member_no={member.member_no}, "
            f"accession_no={book.accession_no}"
        )

    except Exception:
        db.session.rollback()
        logger.exception("Database error during reissue_book")
        return False, "Database error occurred."

    notify_dashboard_update(user_id=member.user_id)

    return True, "Book reissued successfully."
