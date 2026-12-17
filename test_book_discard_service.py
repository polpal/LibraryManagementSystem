from unittest.mock import patch

from sqlalchemy import text

from app import create_app

from app.models import (
    db,
    User,
    Book,
    BookCategory,
    BookDiscardRequest,
    BookStatusHistory,
)

from app.constants.book_status import BookStatus

from app.services.book_discard_service import (
    request_book_discard,
    approve_discard_request,
    reject_discard_request,
)

from app.services.book_lifecycle_service import (
    change_book_status,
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

    users = {}

    user_details = (
        ("admin", "Admin", "Active"),
        ("librarian", "Librarian", "Active"),
        ("member", "Member", "Active"),
        ("inactive", "Librarian", "Inactive"),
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

    db.session.add(category)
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

    return users, books


def get_pending_request(book_id):

    return BookDiscardRequest.query.filter_by(
        book_id=book_id,
        status="Pending",
    ).one_or_none()


def check(condition, description, message=""):

    assert condition, f"{description}: {message}"

    print(f"PASS: {description}")


def run_tests():

    users, books = initialize_test_data()

    admin = users["admin"]
    librarian = users["librarian"]
    member = users["member"]
    inactive = users["inactive"]

    damaged = books[BookStatus.DAMAGED]
    lost = books[BookStatus.LOST]
    withdrawn = books[BookStatus.WITHDRAWN]

    # Test 1: Member cannot submit a discard request.

    success, message = request_book_discard(
        damaged.id,
        "Damaged beyond repair",
        member.id,
    )

    check(
        not success,
        "Member discard request blocked",
        message,
    )

    # Test 2: Inactive user cannot submit a request.

    success, message = request_book_discard(
        damaged.id,
        "Damaged beyond repair",
        inactive.id,
    )

    check(
        not success,
        "Inactive user request blocked",
        message,
    )

    # Tests 3-5: Ineligible book statuses.

    for status in (
        BookStatus.AVAILABLE,
        BookStatus.ISSUED,
        BookStatus.DISCARDED,
    ):

        success, message = request_book_discard(
            books[status].id,
            "Test discard request",
            librarian.id,
        )

        check(
            not success,
            f"Discard request blocked for {status} book",
            message,
        )

    # Test 6: Empty reason rejected.

    success, message = request_book_discard(
        damaged.id,
        "   ",
        librarian.id,
    )

    check(
        not success,
        "Empty discard reason blocked",
        message,
    )

    # Test 7: Direct manual discard prohibited.

    success, message = change_book_status(
        damaged.id,
        BookStatus.DISCARDED,
        "Direct discard attempt",
        admin.id,
    )

    check(
        not success and damaged.status == BookStatus.DAMAGED,
        "Direct manual discard blocked",
        message,
    )

    # Test 8: Valid discard request.

    success, message = request_book_discard(
        damaged.id,
        "Damaged beyond repair",
        librarian.id,
    )

    check(
        success,
        "Valid discard request accepted",
        message,
    )

    pending = get_pending_request(damaged.id)

    check(
        pending is not None
        and pending.previous_status == BookStatus.DAMAGED
        and damaged.status == BookStatus.DAMAGED,
        "Pending request preserves book status",
    )

    request_id = pending.id

    # Test 9: Duplicate pending request.

    success, message = request_book_discard(
        damaged.id,
        "Duplicate request",
        librarian.id,
    )

    check(
        not success,
        "Duplicate pending request blocked",
        message,
    )

    # Test 10: Librarian cannot approve.

    success, message = approve_discard_request(
        request_id,
        librarian.id,
        "AUTH-001",
    )

    check(
        not success,
        "Librarian approval blocked",
        message,
    )

    # Test 11: Missing authority reference.

    success, message = approve_discard_request(
        request_id,
        admin.id,
        "",
    )

    check(
        not success,
        "Approval without authority reference blocked",
        message,
    )

    # Test 12: Valid Admin approval.

    success, message = approve_discard_request(
        request_id,
        admin.id,
        "AUTH-001",
        "Approved for discard",
    )

    check(
        success,
        "Admin approval accepted",
        message,
    )

    approved = db.session.get(
        BookDiscardRequest,
        request_id,
    )

    check(
        approved.status == "Approved"
        and approved.reviewed_by == admin.id
        and approved.reviewed_at is not None
        and approved.authority_reference == "AUTH-001",
        "Approval details recorded correctly",
    )

    check(
        damaged.status == BookStatus.DISCARDED,
        "Book status changed to Discarded",
    )

    # Test 13: Lifecycle audit history.

    history = BookStatusHistory.query.filter_by(
        book_id=damaged.id,
        old_status=BookStatus.DAMAGED,
        new_status=BookStatus.DISCARDED,
        changed_by=admin.id,
    ).one_or_none()

    check(
        history is not None and "AUTH-001" in history.reason,
        "Discard lifecycle audit history created",
    )

    # Test 14: Duplicate approval.

    success, message = approve_discard_request(
        request_id,
        admin.id,
        "AUTH-002",
    )

    check(
        not success,
        "Duplicate approval blocked",
        message,
    )

    # Test 15: Admin self-approval prohibited.

    success, message = request_book_discard(
        lost.id,
        "Book reported lost",
        admin.id,
    )

    assert success, message

    own_request = get_pending_request(lost.id)

    success, message = approve_discard_request(
        own_request.id,
        admin.id,
        "AUTH-003",
    )

    check(
        not success,
        "Admin self-approval blocked",
        message,
    )

    # Test 16: Rejection without remarks.

    success, message = reject_discard_request(
        own_request.id,
        admin.id,
        "",
    )

    check(
        not success,
        "Rejection without remarks blocked",
        message,
    )

    # Test 17: Valid rejection.

    success, message = reject_discard_request(
        own_request.id,
        admin.id,
        "Further investigation required",
    )

    check(
        success
        and own_request.status == "Rejected"
        and own_request.reviewed_by == admin.id
        and own_request.reviewed_at is not None,
        "Discard rejection recorded",
        message,
    )

    check(
        lost.status == BookStatus.LOST,
        "Rejection preserves book status",
    )

    check(
        BookStatusHistory.query.filter_by(book_id=lost.id).count() == 0,
        "Rejection does not create lifecycle history",
    )

    # Test 18: New request after rejection.

    success, message = request_book_discard(
        lost.id,
        "Investigation completed",
        librarian.id,
    )

    check(
        success,
        "New request after rejection accepted",
        message,
    )

    # Test 19: Stale pending request.

    success, message = request_book_discard(
        withdrawn.id,
        "Withdrawn from collection",
        librarian.id,
    )

    assert success, message

    stale_request = get_pending_request(withdrawn.id)

    # Simulate restoration of the withdrawn book.

    success, message = change_book_status(
        withdrawn.id,
        BookStatus.AVAILABLE,
        "Book restored to collection",
        librarian.id,
    )

    assert success, message

    success, message = approve_discard_request(
        stale_request.id,
        admin.id,
        "AUTH-004",
    )

    check(
        not success
        and stale_request.status == "Pending"
        and withdrawn.status == BookStatus.AVAILABLE,
        "Stale discard approval blocked",
        message,
    )

    # Test 20: Atomic rollback.

    rollback_request = get_pending_request(lost.id)

    rollback_request_id = rollback_request.id

    history_count = BookStatusHistory.query.count()

    # Simulate a database failure during commit.

    with patch.object(
        db.session,
        "commit",
        side_effect=RuntimeError("Simulated commit failure"),
    ):

        success, message = approve_discard_request(
            rollback_request_id,
            admin.id,
            "AUTH-005",
        )

    db.session.expire_all()

    rollback_request = db.session.get(
        BookDiscardRequest,
        rollback_request_id,
    )

    check(
        not success
        and rollback_request.status == "Pending"
        and rollback_request.reviewed_by is None
        and rollback_request.authority_reference is None
        and lost.status == BookStatus.LOST
        and BookStatusHistory.query.count() == history_count,
        "Failed approval rolls back all changes",
        message,
    )

    # Test 21: Successful approval after rollback.

    success, message = approve_discard_request(
        rollback_request_id,
        admin.id,
        "AUTH-006",
    )

    check(
        success
        and lost.status == BookStatus.DISCARDED
        and rollback_request.status == "Approved",
        "Approval succeeds after rollback",
        message,
    )

    # Test 22: Final consistency.

    approved_requests = BookDiscardRequest.query.filter_by(
        status="Approved",
    ).all()

    check(
        len(approved_requests) == 2
        and all(item.book.status == BookStatus.DISCARDED for item in approved_requests),
        "Approved discard requests match book statuses",
    )

    print()
    print("All discard service tests passed!")


if __name__ == "__main__":

    with app.app_context():

        assert db.engine.url.database == ":memory:"

        db.create_all()

        assert db.session.execute(text("PRAGMA foreign_keys")).scalar() == 1

        print("PASS: Isolated database and foreign key enforcement")

        with (
            patch("app.services.book_discard_service.notify_dashboard_update"),
            patch("app.services.book_discard_service.notify_books_update"),
            patch("app.services.book_lifecycle_service.notify_dashboard_update"),
            patch("app.services.book_lifecycle_service.notify_books_update"),
        ):

            run_tests()
