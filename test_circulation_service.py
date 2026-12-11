from unittest.mock import patch

from app import create_app
from app.models import (
    db,
    User,
    Member,
    Book,
    BookCategory,
    Transaction,
    SystemSetting,
)

from app.constants.book_status import BookStatus

from app.services.transaction_service import (
    issue_book_to_member,
    return_book,
    reissue_book,
)

app = create_app(
    {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": False,
        "MAIL_SUPPRESS_SEND": True,
    }
)


def initialize_test_data():

    user = User(
        username="test_member",
        role="Member",
        status="Active",
        email="member@example.com",
        phone="9000000001",
    )

    user.set_password("TestPassword123")

    db.session.add(user)
    db.session.flush()

    member = Member(
        member_no="TESTMEM001",
        name="Test Member",
        phone="9000000001",
        email="member@example.com",
        status="Active",
        user_id=user.id,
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

    extra_book = Book(
        accession_no="TEST0007",
        serial_no=7,
        book_name="Second Available Book",
        author="Test Author",
        publisher="Test Publisher",
        category_id=category.id,
        status=BookStatus.AVAILABLE,
    )

    db.session.add(extra_book)

    settings = {
        "LOAN_DAYS": "14",
        "REISSUE_LOAN_DAYS": "7",
        "MAX_REISSUE_COUNT": "2",
        "FINE_PER_DAY": "1",
    }

    for key, value in settings.items():

        db.session.add(
            SystemSetting(
                setting_key=key,
                setting_value=value,
            )
        )

    db.session.commit()

    return member, books, extra_book


def get_active_transaction(book_id):

    return Transaction.query.filter_by(
        book_id=book_id,
        return_date=None,
    ).first()


def run_tests():

    member, books, extra_book = initialize_test_data()

    available_book = books[BookStatus.AVAILABLE]

    passed = 0

    # Test 1: Reject unavailable book statuses.

    for status in (
        BookStatus.ISSUED,
        BookStatus.DAMAGED,
        BookStatus.LOST,
        BookStatus.WITHDRAWN,
        BookStatus.DISCARDED,
    ):

        book = books[status]

        success, message = issue_book_to_member(
            member.id,
            book.id,
        )

        assert not success, message
        assert book.status == status
        assert get_active_transaction(book.id) is None

        print(f"PASS: Cannot issue {status} book")

        passed += 1

    # Restore the synthetic Issued test record.
    # It was created only to test issue rejection.

    books[BookStatus.ISSUED].status = BookStatus.AVAILABLE
    db.session.commit()

    # Test 2: Issue an Available book.

    success, message = issue_book_to_member(
        member.id,
        available_book.id,
    )

    assert success, message
    assert available_book.status == BookStatus.ISSUED

    transaction = get_active_transaction(available_book.id)

    assert transaction is not None
    assert transaction.member_id == member.id

    original_transaction_no = transaction.transaction_no

    print("PASS: Issue Available book")

    passed += 1

    # Test 3: Reject a second active loan.

    success, message = issue_book_to_member(
        member.id,
        extra_book.id,
    )

    assert not success, message
    assert extra_book.status == BookStatus.AVAILABLE
    assert get_active_transaction(extra_book.id) is None

    print("PASS: Reject second active loan")

    passed += 1

    # Test 4: Reissue the book.

    success, message = reissue_book(original_transaction_no)

    assert success, message
    assert available_book.status == BookStatus.ISSUED

    old_transaction = Transaction.query.filter_by(
        transaction_no=original_transaction_no
    ).first()

    assert old_transaction.return_date is not None

    new_transaction = get_active_transaction(available_book.id)

    assert new_transaction is not None
    assert new_transaction.transaction_type == "Reissue"

    assert new_transaction.transaction_no != original_transaction_no

    new_transaction_no = new_transaction.transaction_no

    print("PASS: Reissue Issued book")

    passed += 1

    # Test 5: Return the book.

    success, message = return_book(new_transaction_no)

    assert success, message
    assert available_book.status == BookStatus.AVAILABLE

    assert get_active_transaction(available_book.id) is None

    print("PASS: Return Issued book")

    passed += 1

    # Test 6: Reject duplicate return.

    success, message = return_book(new_transaction_no)

    assert not success, message
    assert available_book.status == BookStatus.AVAILABLE

    print("PASS: Reject duplicate return")

    passed += 1

    # Test 7: Verify final database consistency.

    assert Transaction.query.filter_by(return_date=None).count() == 0

    assert Book.query.filter_by(status=BookStatus.ISSUED).count() == 0

    assert Transaction.query.count() == 2

    print("PASS: Final circulation consistency")

    passed += 1

    print()
    print(f"Total tests passed: {passed}")
    print("All circulation service tests passed!")


if __name__ == "__main__":

    with app.app_context():

        assert db.engine.url.database == ":memory:"

        db.create_all()

        with patch("app.services.transaction_service.notify_dashboard_update"):
            run_tests()
