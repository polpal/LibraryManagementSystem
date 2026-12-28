from datetime import date, timedelta
from unittest.mock import patch

from sqlalchemy import text

from app import create_app

from app.models import (
    db,
    User,
    Book,
    BookCategory,
    Member,
    Transaction,
    BookStatusHistory,
    BookDiscardRequest,
    BookDeletionAudit,
    NumberSequence,
)

from app.constants.book_status import BookStatus

from app.services.book_deletion_service import (
    delete_book_permanently as deletion_service,
)

app = create_app(
    {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False,
        "MAIL_SUPPRESS_SEND": True,
    }
)


def check(condition, description, message=""):

    assert condition, f"{description}: {message}"

    print(f"PASS: {description}")


def delete_book_permanently(book_id, reason, deleted_by):

    book = db.session.get(Book, book_id)

    expected_serial_no = book.serial_no if book else "UNKNOWN"

    return deletion_service(
        book_id=book_id,
        reason=reason,
        deleted_by=deleted_by,
        expected_serial_no=expected_serial_no,
    )


def initialize_test_data():

    users = {}

    user_details = (
        ("admin", "Admin", "Active"),
        ("librarian", "Librarian", "Active"),
        ("member", "Member", "Active"),
        ("inactive_admin", "Admin", "Inactive"),
    )

    for serial, (username, role, status) in enumerate(
        user_details,
        start=1,
    ):

        user = User(
            username=username,
            role=role,
            status=status,
            email=f"{username}@example.com",
            phone=f"900000000{serial}",
        )

        user.set_password("TestPassword123")

        db.session.add(user)

        users[username] = user

    category = BookCategory(
        name="Test Category",
        status="Active",
    )

    member = Member(
        member_no="TESTMEM001",
        name="Test Member",
        phone="8000000001",
        email="testmember@example.com",
        status="Active",
    )

    db.session.add_all([category, member])

    db.session.flush()

    books = {}

    book_details = (
        ("eligible", BookStatus.AVAILABLE),
        ("issued", BookStatus.ISSUED),
        ("damaged", BookStatus.DAMAGED),
        ("lost", BookStatus.LOST),
        ("withdrawn", BookStatus.WITHDRAWN),
        ("discarded", BookStatus.DISCARDED),
        ("returned", BookStatus.AVAILABLE),
        ("lifecycle", BookStatus.AVAILABLE),
        ("discard_pending", BookStatus.AVAILABLE),
        ("discard_rejected", BookStatus.AVAILABLE),
        ("rollback", BookStatus.AVAILABLE),
        ("notification", BookStatus.AVAILABLE),
        ("concurrency", BookStatus.AVAILABLE),
        ("inconsistent", BookStatus.AVAILABLE),
    )

    for serial, (key, status) in enumerate(
        book_details,
        start=1,
    ):

        book = Book(
            accession_no=f"TEST{serial:04d}",
            serial_no=str(serial),
            book_name=f"Test Book - {key}",
            author="Test Author",
            publisher="Test Publisher",
            category_id=category.id,
            status=status,
        )

        db.session.add(book)

        books[key] = book

    db.session.flush()

    today = date.today()

    returned_transaction = Transaction(
        transaction_no=1,
        book_id=books["returned"].id,
        member_id=member.id,
        issue_date=today - timedelta(days=10),
        due_date=today + timedelta(days=5),
        return_date=today,
        transaction_type="Issue",
    )

    # Deliberately inconsistent test record:
    # Available book with an active transaction.

    active_transaction = Transaction(
        transaction_no=2,
        book_id=books["inconsistent"].id,
        member_id=member.id,
        issue_date=today,
        due_date=today + timedelta(days=15),
        return_date=None,
        transaction_type="Issue",
    )

    lifecycle_history = BookStatusHistory(
        book_id=books["lifecycle"].id,
        old_status=BookStatus.DAMAGED,
        new_status=BookStatus.AVAILABLE,
        reason="Book repaired",
        changed_by=users["admin"].id,
    )

    pending_request = BookDiscardRequest(
        book_id=books["discard_pending"].id,
        previous_status=BookStatus.DAMAGED,
        reason="Pending discard request",
        status="Pending",
        requested_by=users["librarian"].id,
    )

    rejected_request = BookDiscardRequest(
        book_id=books["discard_rejected"].id,
        previous_status=BookStatus.DAMAGED,
        reason="Previous discard request",
        status="Rejected",
        requested_by=users["librarian"].id,
        reviewed_by=users["admin"].id,
        review_remarks="Request rejected",
    )

    book_sequence = NumberSequence(
        sequence_name="BOOK_SERIAL",
        last_number=100,
    )

    transaction_sequence = NumberSequence(
        sequence_name="TRANSACTION_NO",
        last_number=200,
    )

    db.session.add_all(
        [
            returned_transaction,
            active_transaction,
            lifecycle_history,
            pending_request,
            rejected_request,
            book_sequence,
            transaction_sequence,
        ]
    )

    db.session.commit()

    user_ids = {key: user.id for key, user in users.items()}

    book_ids = {key: book.id for key, book in books.items()}

    return user_ids, book_ids


def get_sequences():

    return {
        sequence.sequence_name: sequence.last_number
        for sequence in NumberSequence.query.all()
    }


def run_tests():

    users, books = initialize_test_data()

    admin_id = users["admin"]

    initial_book_count = Book.query.count()

    initial_sequences = get_sequences()

    initial_transaction_count = Transaction.query.count()

    initial_history_count = BookStatusHistory.query.count()

    initial_discard_count = BookDiscardRequest.query.count()

    # -----------------------------------------
    # AUTHORIZATION TESTS
    # -----------------------------------------

    for role in (
        "librarian",
        "member",
        "inactive_admin",
    ):

        success, message = delete_book_permanently(
            books["eligible"],
            "Unauthorized deletion attempt",
            users[role],
        )

        check(
            not success and "authorized" in message.lower(),
            f"Deletion blocked for {role}",
            message,
        )

    success, message = delete_book_permanently(
        books["eligible"],
        "Invalid user",
        999999,
    )

    check(
        not success,
        "Nonexistent user blocked",
        message,
    )

    # -----------------------------------------
    # BOOK VALIDATION TESTS
    # -----------------------------------------

    success, message = delete_book_permanently(
        999999,
        "Invalid book",
        admin_id,
    )

    check(
        not success and "not found" in message.lower(),
        "Nonexistent book blocked",
        message,
    )

    for key in (
        "issued",
        "damaged",
        "lost",
        "withdrawn",
        "discarded",
    ):

        success, message = delete_book_permanently(
            books[key],
            "Invalid status",
            admin_id,
        )

        check(
            not success and "available" in message.lower(),
            f"Deletion blocked for {key} book",
            message,
        )

    for reason in (None, "", "   "):

        success, message = delete_book_permanently(
            books["eligible"],
            reason,
            admin_id,
        )

        check(
            not success and "reason" in message.lower(),
            f"Empty deletion reason blocked: {reason!r}",
            message,
        )

        # -----------------------------------------
    # BOOK IDENTITY PROTECTION TESTS
    # -----------------------------------------

    for serial_no in (None, "", "   "):

        success, message = deletion_service(
            book_id=books["eligible"],
            reason="Test missing serial number",
            deleted_by=admin_id,
            expected_serial_no=serial_no,
        )

        check(
            not success and "serial number" in message.lower(),
            f"Missing serial number blocked: {serial_no!r}",
            message,
        )

    success, message = deletion_service(
        book_id=books["eligible"],
        reason="Test incorrect serial number",
        deleted_by=admin_id,
        expected_serial_no="INVALID-SERIAL",
    )

    check(
        not success and "identity" in message.lower(),
        "Incorrect book identity blocked",
        message,
    )

    check(
        db.session.get(Book, books["eligible"]) is not None
        and BookDeletionAudit.query.count() == 0,
        "Identity validation preserves book and audit integrity",
    )

    # -----------------------------------------
    # HISTORY PROTECTION TESTS
    # -----------------------------------------

    success, message = delete_book_permanently(
        books["returned"],
        "Delete returned book",
        admin_id,
    )

    check(
        not success and "borrowing" in message.lower(),
        "Returned transaction history protected",
        message,
    )

    success, message = delete_book_permanently(
        books["inconsistent"],
        "Delete inconsistent book",
        admin_id,
    )

    check(
        not success and "borrowing" in message.lower(),
        "Active transaction history protected",
        message,
    )

    success, message = delete_book_permanently(
        books["lifecycle"],
        "Delete restored book",
        admin_id,
    )

    check(
        not success and "lifecycle" in message.lower(),
        "Lifecycle history protected",
        message,
    )

    for key in (
        "discard_pending",
        "discard_rejected",
    ):

        success, message = delete_book_permanently(
            books[key],
            "Delete book with discard history",
            admin_id,
        )

        check(
            not success and "discard" in message.lower(),
            f"Discard history protected: {key}",
            message,
        )

    check(
        Book.query.count() == initial_book_count
        and BookDeletionAudit.query.count() == 0,
        "Rejected attempts preserve all books",
    )

    # -----------------------------------------
    # SUCCESSFUL DELETION
    # -----------------------------------------

    book_id = books["eligible"]

    book = db.session.get(Book, book_id)

    expected_snapshot = {
        "original_book_id": book.id,
        "accession_no": book.accession_no,
        "serial_no": book.serial_no,
        "book_name": book.book_name,
        "author": book.author,
        "publisher": book.publisher,
        "category_name": book.category.name,
        "previous_status": book.status,
        "reason": "Erroneous catalogue entry",
        "deleted_by": admin_id,
    }

    success, message = delete_book_permanently(
        book_id,
        "  Erroneous catalogue entry  ",
        admin_id,
    )

    check(
        success,
        "Eligible book permanently deleted",
        message,
    )

    check(
        db.session.get(Book, book_id) is None,
        "Book removed from catalogue",
    )

    audit = BookDeletionAudit.query.filter_by(
        original_book_id=book_id,
    ).one_or_none()

    check(
        audit is not None,
        "Deletion audit record created",
    )

    check(
        all(
            getattr(audit, field) == value for field, value in expected_snapshot.items()
        )
        and audit.deleted_at is not None,
        "Deletion audit snapshot is accurate",
    )

    check(
        get_sequences() == initial_sequences,
        "All number sequences preserved",
    )

    success, message = delete_book_permanently(
        book_id,
        "Repeated deletion",
        admin_id,
    )

    check(
        not success and BookDeletionAudit.query.count() == 1,
        "Repeated deletion blocked",
        message,
    )

    # -----------------------------------------
    # ATOMIC ROLLBACK TEST
    # -----------------------------------------

    rollback_book_id = books["rollback"]

    audit_count = BookDeletionAudit.query.count()

    original_add = db.session.add

    def simulate_audit_failure(instance, *args, **kwargs):

        if isinstance(instance, BookDeletionAudit):

            raise RuntimeError("Simulated audit insertion failure")

        return original_add(instance, *args, **kwargs)

    with patch.object(
        db.session,
        "add",
        side_effect=simulate_audit_failure,
    ):

        success, message = delete_book_permanently(
            rollback_book_id,
            "Test atomic rollback",
            admin_id,
        )

    db.session.expire_all()

    check(
        not success
        and db.session.get(Book, rollback_book_id) is not None
        and BookDeletionAudit.query.count() == audit_count,
        "Audit failure rolls back book deletion",
        message,
    )

    # -----------------------------------------
    # COMMIT FAILURE TEST
    # -----------------------------------------

    with patch.object(
        db.session,
        "commit",
        side_effect=RuntimeError("Simulated commit failure"),
    ):

        success, message = delete_book_permanently(
            rollback_book_id,
            "Test commit failure",
            admin_id,
        )

    db.session.expire_all()

    check(
        not success
        and db.session.get(Book, rollback_book_id) is not None
        and BookDeletionAudit.query.count() == audit_count,
        "Commit failure rolls back all changes",
        message,
    )

    success, message = delete_book_permanently(
        rollback_book_id,
        "Successful deletion after rollback",
        admin_id,
    )

    check(
        success and db.session.get(Book, rollback_book_id) is None,
        "Deletion succeeds after rollback",
        message,
    )

    # -----------------------------------------
    # NOTIFICATION FAILURE TEST
    # -----------------------------------------

    notification_book_id = books["notification"]

    with (
        patch(
            "app.services.book_deletion_service." "notify_dashboard_update",
            side_effect=RuntimeError("Simulated dashboard notification failure"),
        ),
        patch(
            "app.services.book_deletion_service." "notify_books_update",
            side_effect=RuntimeError("Simulated books notification failure"),
        ),
    ):

        success, message = delete_book_permanently(
            notification_book_id,
            "Test notification failure",
            admin_id,
        )

    check(
        success and db.session.get(Book, notification_book_id) is None,
        "Notification failure does not undo deletion",
        message,
    )

    check(
        BookDeletionAudit.query.filter_by(
            original_book_id=notification_book_id,
        ).count()
        == 1,
        "Audit preserved despite notification failure",
    )

    # -----------------------------------------
    # FINAL CONSISTENCY
    # -----------------------------------------

    check(
        Book.query.count() == initial_book_count - 3,
        "Final book count is correct",
    )

    check(
        BookDeletionAudit.query.count() == 3,
        "Final deletion audit count is correct",
    )

    check(
        Transaction.query.count() == initial_transaction_count,
        "All borrowing transactions preserved",
    )

    check(
        BookStatusHistory.query.count() == initial_history_count,
        "All lifecycle history preserved",
    )

    check(
        BookDiscardRequest.query.count() == initial_discard_count,
        "All discard request history preserved",
    )

    check(
        get_sequences() == initial_sequences,
        "Number sequences remain unchanged",
    )

    check(
        db.session.execute(text("PRAGMA foreign_key_check")).fetchall() == [],
        "No foreign key integrity violations",
    )

    print()
    print("All book deletion service tests passed!")


if __name__ == "__main__":

    with app.app_context():

        assert (
            db.engine.url.database == ":memory:"
        ), "Unsafe test database configuration!"

        db.create_all()

        assert db.session.execute(text("PRAGMA foreign_keys")).scalar() == 1

        print("PASS: Isolated database and foreign key enforcement")

        with (
            patch("app.services.book_deletion_service." "notify_dashboard_update"),
            patch("app.services.book_deletion_service." "notify_books_update"),
        ):

            run_tests()
