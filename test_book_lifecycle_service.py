from datetime import date, timedelta
from unittest.mock import patch

from sqlalchemy import text

from app import create_app
from app.models import (
    db,
    User,
    Member,
    Book,
    BookCategory,
    Transaction,
    BookStatusHistory,
)

from app.constants.book_status import BookStatus
from app.services.book_lifecycle_service import change_book_status

app = create_app(
    {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False,
        "MAIL_SUPPRESS_SEND": True,
    }
)


def initialize_test_data():

    users = {}

    user_details = [
        ("admin", "Admin", "Active"),
        ("librarian", "Librarian", "Active"),
        ("member", "Member", "Active"),
        ("inactive_admin", "Admin", "Inactive"),
    ]

    for index, (username, role, status) in enumerate(
        user_details,
        start=1,
    ):

        user = User(
            username=username,
            role=role,
            status=status,
            email=f"{username}@example.com",
            phone=f"900000000{index}",
        )

        user.set_password("TestPassword123")

        db.session.add(user)
        users[username] = user

    db.session.flush()

    member = Member(
        member_no="TESTMEM001",
        name="Test Member",
        phone=users["member"].phone,
        email=users["member"].email,
        status="Active",
        user_id=users["member"].id,
    )

    category = BookCategory(
        name="Test Category",
        status="Active",
    )

    db.session.add_all([member, category])
    db.session.flush()

    books = {}

    for serial, status in enumerate(
        BookStatus.ALL,
        start=1,
    ):

        book = Book(
            accession_no=f"TEST{serial:04d}",
            serial_no=serial,
            book_name=f"Test Book - {status}",
            author="Test Author",
            publisher="Test Publisher",
            category_id=category.id,
            status=status,
        )

        db.session.add(book)
        books[status] = book

    db.session.commit()

    return users, member, books


def run_tests():

    users, member, books = initialize_test_data()

    admin_id = users["admin"].id
    librarian_id = users["librarian"].id

    book = books[BookStatus.AVAILABLE]

    passed = 0

    def expect_success(book, target, reason, user_id):

        old_status = book.status

        history_count = BookStatusHistory.query.count()

        success, message = change_book_status(
            book.id,
            target,
            reason,
            user_id,
        )

        assert success, message

        db.session.refresh(book)

        assert book.status == target

        assert BookStatusHistory.query.count() == history_count + 1

        history = (
            BookStatusHistory.query.filter_by(
                book_id=book.id,
            )
            .order_by(BookStatusHistory.id.desc())
            .first()
        )

        assert history.old_status == old_status
        assert history.new_status == target
        assert history.reason == reason.strip()
        assert history.changed_by == user_id
        assert history.changed_at is not None

    def expect_failure(
        book_id,
        target,
        reason,
        user_id,
        expected_message,
    ):

        existing_book = db.session.get(Book, book_id)

        original_status = existing_book.status if existing_book else None

        history_count = BookStatusHistory.query.count()

        success, message = change_book_status(
            book_id,
            target,
            reason,
            user_id,
        )

        assert not success, message
        assert message == expected_message, message

        if existing_book:

            db.session.refresh(existing_book)

            assert existing_book.status == original_status

        assert BookStatusHistory.query.count() == history_count

    # Tests 1-5: Valid manual transitions.

    transitions = [
        (BookStatus.DAMAGED, "Pages torn", librarian_id),
        (BookStatus.AVAILABLE, "Book repaired", admin_id),
        (BookStatus.LOST, "Book missing", librarian_id),
        (BookStatus.WITHDRAWN, "Removed from collection", admin_id),
        (BookStatus.AVAILABLE, "Book recovered", admin_id),
    ]

    for target, reason, user_id in transitions:

        old_status = book.status

        expect_success(book, target, reason, user_id)

        print(f"PASS: {old_status} -> {target}")

        passed += 1

    # Tests 6-8: Invalid manual transitions.

    invalid_transitions = [
        (book, BookStatus.ISSUED),
        (books[BookStatus.ISSUED], BookStatus.DAMAGED),
        (books[BookStatus.DAMAGED], BookStatus.DISCARDED),
    ]

    for test_book, target in invalid_transitions:

        expect_failure(
            test_book.id,
            target,
            "Test reason",
            admin_id,
            "Invalid book status transition.",
        )

        print(f"PASS: Reject {test_book.status} -> {target}")

        passed += 1

    # Tests 9-10: Missing reasons.

    for reason in ("", "   "):

        expect_failure(
            book.id,
            BookStatus.DAMAGED,
            reason,
            admin_id,
            "Reason is required.",
        )

        print(f"PASS: Reject empty reason {reason!r}")

        passed += 1

    # Tests 11-13: Unauthorized users.

    unauthorized_users = [
        (users["member"].id, "Member"),
        (users["inactive_admin"].id, "Inactive Admin"),
        (999999, "Non-existent user"),
    ]

    for user_id, description in unauthorized_users:

        expect_failure(
            book.id,
            BookStatus.DAMAGED,
            "Test reason",
            user_id,
            "You are not authorized to change book status.",
        )

        print(f"PASS: Reject {description}")

        passed += 1

    # Test 14: Non-existent book.

    expect_failure(
        999999,
        BookStatus.DAMAGED,
        "Test reason",
        admin_id,
        "Book not found.",
    )

    print("PASS: Reject non-existent book")

    passed += 1

    # Test 15: Active borrowing transaction.
    # Deliberately create inconsistent test data to verify
    # the service's additional circulation safeguard.

    transaction = Transaction(
        transaction_no=100001,
        book_id=book.id,
        member_id=member.id,
        issue_date=date.today(),
        due_date=date.today() + timedelta(days=14),
        transaction_type="Issue",
    )

    db.session.add(transaction)
    db.session.commit()

    expect_failure(
        book.id,
        BookStatus.DAMAGED,
        "Pages torn",
        admin_id,
        "Book has an active borrowing transaction.",
    )

    print("PASS: Reject book with active borrowing transaction")

    passed += 1

    # Remove deliberately inconsistent test data.

    db.session.delete(transaction)
    db.session.commit()

    # Test 16: Audit history accuracy.

    assert BookStatusHistory.query.count() == 5

    print("PASS: Audit history accuracy")

    passed += 1

    # Test 17: Atomic rollback.
    # Force SQLite to reject the history insertion.

    db.session.execute(text("""
            CREATE TRIGGER reject_test_history
            BEFORE INSERT ON book_status_history
            BEGIN
                SELECT RAISE(
                    ABORT,
                    'Forced history insertion failure'
                );
            END;
        """))

    db.session.commit()

    try:

        expect_failure(
            book.id,
            BookStatus.DAMAGED,
            "Test rollback",
            admin_id,
            "Database error occurred.",
        )

        print("PASS: Book status rolled back on history failure")

        passed += 1

    finally:

        db.session.rollback()

        db.session.execute(text("DROP TRIGGER reject_test_history"))

        db.session.commit()

    # Test 18: Notification failure after commit.

    with patch(
        "app.services.book_lifecycle_service.notify_dashboard_update",
        side_effect=RuntimeError("Forced notification failure"),
    ):

        expect_success(
            book,
            BookStatus.DAMAGED,
            "Notification failure test",
            admin_id,
        )

    print("PASS: Committed status preserved on notification failure")

    passed += 1

    print()
    print(f"Total tests passed: {passed}")
    print("All book lifecycle service tests passed!")


if __name__ == "__main__":

    with app.app_context():

        assert db.engine.url.database == ":memory:"

        db.create_all()

        with patch("app.services.book_lifecycle_service.notify_dashboard_update"):

            run_tests()
