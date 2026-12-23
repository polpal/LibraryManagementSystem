from datetime import date, datetime, timedelta, timezone

from app import create_app

from app.models import (
    db,
    User,
    Book,
    BookCategory,
    BookDiscardRequest,
)

from app.constants.book_status import BookStatus

from app.services.discard_report_service import (
    get_discard_register,
)

# Create isolated test application.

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


def initialize_test_data():

    users = {}

    user_details = (
        ("admin", "Admin"),
        ("librarian", "Librarian"),
    )

    for serial, (username, role) in enumerate(
        user_details,
        start=1,
    ):

        user = User(
            username=username,
            role=role,
            status="Active",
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

    # Dates below are stored in UTC.
    #
    # 18:30 UTC = 00:00 IST on the following day.

    test_records = (
        (
            "TEST0001",
            BookStatus.DAMAGED,
            "Approved",
            datetime(2026, 12, 19, 18, 29, 59),
        ),
        (
            "TEST0002",
            BookStatus.LOST,
            "Approved",
            datetime(2026, 12, 19, 18, 30, 0),
        ),
        (
            "TEST0003",
            BookStatus.WITHDRAWN,
            "Approved",
            datetime(2026, 12, 20, 18, 29, 59),
        ),
        (
            "TEST0004",
            BookStatus.DAMAGED,
            "Approved",
            datetime(2026, 12, 20, 18, 30, 0),
        ),
        (
            "TEST0005",
            BookStatus.LOST,
            "Pending",
            None,
        ),
        (
            "TEST0006",
            BookStatus.WITHDRAWN,
            "Rejected",
            datetime(2026, 12, 20, 10, 0, 0),
        ),
    )

    for serial, (
        accession_no,
        previous_status,
        request_status,
        reviewed_at,
    ) in enumerate(test_records, start=1):

        book = Book(
            accession_no=accession_no,
            serial_no=serial,
            book_name=f"Test Book {serial}",
            author="Test Author",
            publisher="Test Publisher",
            category_id=category.id,
            status=(
                BookStatus.DISCARDED
                if request_status == "Approved"
                else previous_status
            ),
        )

        db.session.add(book)
        db.session.flush()

        discard_request = BookDiscardRequest(
            book_id=book.id,
            previous_status=previous_status,
            reason=f"Test discard reason {serial}",
            status=request_status,
            requested_by=users["librarian"].id,
            requested_at=datetime(
                2026,
                12,
                18,
                10,
                0,
                0,
                tzinfo=timezone.utc,
            ),
            reviewed_by=(users["admin"].id if request_status != "Pending" else None),
            reviewed_at=(
                reviewed_at.replace(tzinfo=timezone.utc) if reviewed_at else None
            ),
            review_remarks=(
                "Test review remarks" if request_status != "Pending" else None
            ),
            authority_reference=(
                f"AUTH/2026/{serial:03d}" if request_status == "Approved" else None
            ),
        )

        db.session.add(discard_request)

    db.session.commit()

    # Remove previously loaded ORM objects.
    db.session.remove()


def get_accession_numbers(records):

    return [record.book.accession_no for record in records]


def run_tests():

    # Test 1: Empty register.

    records = get_discard_register()

    check(
        records == [],
        "Empty discard register handled correctly",
    )

    # Generate isolated test records.

    initialize_test_data()

    # Test 2: Approved records included.

    records = get_discard_register()

    check(
        len(records) == 4 and all(r.status == "Approved" for r in records),
        "All approved discard requests included",
    )

    # Test 3: Pending records excluded.

    check(
        "TEST0005" not in get_accession_numbers(records),
        "Pending discard requests excluded",
    )

    # Test 4: Rejected records excluded.

    check(
        "TEST0006" not in get_accession_numbers(records),
        "Rejected discard requests excluded",
    )

    # Test 5: Relationship loading.

    # Detach objects to verify eager loading.
    db.session.expunge_all()

    check(
        all(
            r.book.book_name.startswith("Test Book")
            and r.requester.username == "librarian"
            and r.reviewer.username == "admin"
            for r in records
        ),
        "Book, requester and reviewer relationships loaded",
    )

    # Test 6: Start date filtering.

    records = get_discard_register(
        start_date=date(2026, 12, 20),
    )

    check(
        set(get_accession_numbers(records)) == {"TEST0002", "TEST0003", "TEST0004"},
        "Start date filtering correct",
    )

    # Test 7: End date filtering.

    records = get_discard_register(
        end_date=date(2026, 12, 20),
    )

    check(
        set(get_accession_numbers(records)) == {"TEST0001", "TEST0002", "TEST0003"},
        "End date filtering correct",
    )

    # Test 8: IST midnight boundary.

    records = get_discard_register(
        start_date=date(2026, 12, 20),
        end_date=date(2026, 12, 20),
    )

    check(
        get_accession_numbers(records) == ["TEST0003", "TEST0002"],
        "IST midnight boundary filtering correct",
    )

    # Test 9: Invalid date range.

    try:

        get_discard_register(
            start_date=date(2026, 12, 25),
            end_date=date(2026, 12, 20),
        )

    except ValueError:

        check(True, "Invalid date range rejected")

    else:

        check(False, "Invalid date range rejected")

    # Test 10: Accession number filtering.

    records = get_discard_register(
        accession_no="TEST0002",
    )

    check(
        get_accession_numbers(records) == ["TEST0002"],
        "Accession number filtering correct",
    )

    # Test 11: Previous status filtering.

    records = get_discard_register(
        previous_status=BookStatus.DAMAGED,
    )

    check(
        set(get_accession_numbers(records)) == {"TEST0001", "TEST0004"},
        "Previous status filtering correct",
    )

    # Test 12: Invalid previous status.

    try:

        get_discard_register(
            previous_status=BookStatus.AVAILABLE,
        )

    except ValueError:

        check(True, "Invalid previous status rejected")

    else:

        check(False, "Invalid previous status rejected")

    # Test 13: Combined filters.

    records = get_discard_register(
        start_date=date(2026, 12, 20),
        end_date=date(2026, 12, 20),
        accession_no="TEST0002",
        previous_status=BookStatus.LOST,
    )

    check(
        get_accession_numbers(records) == ["TEST0002"],
        "Combined filters working correctly",
    )

    # Test 14: Latest approval first.

    records = get_discard_register()

    check(
        get_accession_numbers(records)
        == [
            "TEST0004",
            "TEST0003",
            "TEST0002",
            "TEST0001",
        ],
        "Latest approval first ordering correct",
    )

    # Test 15: Record counts and session integrity.

    check(
        Book.query.count() == 6
        and BookDiscardRequest.query.count() == 6
        and not db.session.new
        and not db.session.dirty
        and not db.session.deleted,
        "Record counts preserved and session clean",
    )

    # Test 16: Unknown accession number.

    records = get_discard_register(
        accession_no="UNKNOWN",
    )

    check(
        records == [],
        "Unknown accession number returns empty result",
    )

    # Test 17: Accession number whitespace.

    records = get_discard_register(
        accession_no="  TEST0002  ",
    )

    check(
        get_accession_numbers(records) == ["TEST0002"],
        "Accession number whitespace handled",
    )

    # Test 18: Authority reference retrieval.

    records = get_discard_register(
        accession_no="TEST0002",
    )

    check(
        len(records) == 1 and records[0].authority_reference == "AUTH/2026/002",
        "Authority reference retrieved correctly",
    )

    print("\nAll discard report service tests passed.")


if __name__ == "__main__":

    with app.app_context():

        # Safety check before creating test tables.

        if (
            not app.testing
            or db.engine.url.get_backend_name() != "sqlite"
            or db.engine.url.database != ":memory:"
        ):
            raise RuntimeError("Tests must run on an in-memory SQLite database.")

        db.create_all()

        try:

            run_tests()

        finally:

            db.session.remove()
            db.engine.dispose()
