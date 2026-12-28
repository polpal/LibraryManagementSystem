import sqlite3

from concurrent.futures import ThreadPoolExecutor
from datetime import date, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from unittest.mock import patch

from sqlalchemy import delete, text, update
from sqlalchemy.engine import URL
from sqlalchemy.sql.dml import Delete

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
)

from app.constants.book_status import BookStatus

from app.services.book_deletion_service import (
    delete_book_permanently,
)


def check(condition, description, message=""):

    assert condition, f"{description}: {message}"

    print(f"PASS: {description}")


def initialize_test_data():

    admin = User(
        username="admin",
        role="Admin",
        status="Active",
        email="admin@example.com",
        phone="9000000001",
    )

    admin.set_password("TestPassword123")

    librarian = User(
        username="librarian",
        role="Librarian",
        status="Active",
        email="librarian@example.com",
        phone="9000000002",
    )

    librarian.set_password("TestPassword123")

    category = BookCategory(
        name="Original Category",
        status="Active",
    )

    second_category = BookCategory(
        name="Second Category",
        status="Active",
    )

    member = Member(
        member_no="TESTMEM001",
        name="Test Member",
        phone="8000000001",
        email="member@example.com",
        status="Active",
    )

    db.session.add_all(
        [
            admin,
            librarian,
            category,
            second_category,
            member,
        ]
    )

    db.session.commit()

    return {
        "admin_id": admin.id,
        "librarian_id": librarian.id,
        "category_id": category.id,
        "second_category_id": second_category.id,
        "member_id": member.id,
    }


def create_test_book(serial_no, category_id):

    book = Book(
        accession_no=f"TEST-{serial_no}",
        serial_no=str(serial_no),
        book_name="Original Book Title",
        author="Original Author",
        publisher="Original Publisher",
        category_id=category_id,
        status=BookStatus.AVAILABLE,
    )

    db.session.add(book)

    db.session.commit()

    return book.id


def execute_concurrent_change(
    app,
    statement,
):

    with app.app_context():

        try:

            db.session.execute(statement)

            db.session.commit()

        except Exception:

            db.session.rollback()

            raise


def test_concurrent_change(
    app,
    book_id,
    serial_no,
    admin_id,
    statement,
    description,
):

    audit_count = BookDeletionAudit.query.count()

    original_execute = db.session.execute

    modification_committed = False

    def intercepted_execute(
        sql_statement,
        *args,
        **kwargs,
    ):

        nonlocal modification_committed

        if (
            isinstance(sql_statement, Delete)
            and sql_statement.table.name == Book.__tablename__
            and not modification_committed
        ):

            with ThreadPoolExecutor(max_workers=1) as executor:

                future = executor.submit(
                    execute_concurrent_change,
                    app,
                    statement,
                )

                future.result(timeout=15)

            modification_committed = True

        return original_execute(
            sql_statement,
            *args,
            **kwargs,
        )

    with patch.object(
        db.session,
        "execute",
        side_effect=intercepted_execute,
    ):

        success, message = delete_book_permanently(
            book_id=book_id,
            reason="Concurrent deletion test",
            deleted_by=admin_id,
            expected_serial_no=str(serial_no),
        )

    db.session.expire_all()

    check(
        modification_committed
        and not success
        and "have changed" in message.lower()
        and db.session.get(Book, book_id) is not None
        and BookDeletionAudit.query.count() == audit_count,
        description,
        message,
    )


def test_stale_book_identity(data):

    original_book_id = create_test_book(
        100,
        data["category_id"],
    )

    success, message = delete_book_permanently(
        book_id=original_book_id,
        reason="Remove original test book",
        deleted_by=data["admin_id"],
        expected_serial_no="100",
    )

    assert success, message

    # Explicitly reproduce primary key reuse.

    replacement = Book(
        id=original_book_id,
        accession_no="TEST-101",
        serial_no="101",
        book_name="Replacement Book",
        category_id=data["category_id"],
        status=BookStatus.AVAILABLE,
    )

    db.session.add(replacement)

    db.session.commit()

    audit_count = BookDeletionAudit.query.count()

    success, message = delete_book_permanently(
        book_id=original_book_id,
        reason="Stale browser request",
        deleted_by=data["admin_id"],
        expected_serial_no="100",
    )

    check(
        not success
        and "identity" in message.lower()
        and db.session.get(
            Book,
            original_book_id,
        ).serial_no
        == "101"
        and BookDeletionAudit.query.count() == audit_count,
        "Stale deletion request cannot delete replacement book",
        message,
    )


def test_simultaneous_deletion(app, data):

    book_id = create_test_book(
        500,
        data["category_id"],
    )

    audit_count = BookDeletionAudit.query.count()

    barrier = Barrier(2)

    def attempt_deletion():

        with app.app_context():

            barrier.wait(timeout=10)

            return delete_book_permanently(
                book_id=book_id,
                reason="Simultaneous deletion test",
                deleted_by=data["admin_id"],
                expected_serial_no="500",
            )

    with ThreadPoolExecutor(max_workers=2) as executor:

        futures = [executor.submit(attempt_deletion) for _ in range(2)]

        results = [future.result(timeout=20) for future in futures]

    db.session.expire_all()

    successful_deletions = sum(success for success, message in results)

    check(
        successful_deletions == 1
        and db.session.get(Book, book_id) is None
        and BookDeletionAudit.query.count() == audit_count + 1,
        "Simultaneous requests produce exactly one deletion and audit",
        str(results),
    )


def run_tests(app):

    data = initialize_test_data()

    admin_id = data["admin_id"]

    category_id = data["category_id"]

    # 1. Stale book identity

    test_stale_book_identity(data)

    # 2. Concurrent catalogue modifications

    field_changes = (
        ("book_name", "Modified Book Title"),
        ("accession_no", "MODIFIED-ACCESSION"),
        ("author", "Modified Author"),
        ("publisher", "Modified Publisher"),
        ("author", None),
        ("publisher", None),
        ("category_id", data["second_category_id"]),
        ("status", BookStatus.DAMAGED),
    )

    for serial_no, (field, value) in enumerate(
        field_changes,
        start=200,
    ):

        book_id = create_test_book(
            serial_no,
            category_id,
        )

        statement = update(Book).where(Book.id == book_id).values({field: value})

        test_concurrent_change(
            app,
            book_id,
            serial_no,
            admin_id,
            statement,
            f"Concurrent modification blocked: {field}={value!r}",
        )

    # 3. Concurrent category name modification

    book_id = create_test_book(
        300,
        category_id,
    )

    statement = (
        update(BookCategory)
        .where(BookCategory.id == category_id)
        .values(name="Renamed Category")
    )

    test_concurrent_change(
        app,
        book_id,
        300,
        admin_id,
        statement,
        "Concurrent category rename blocks deletion",
    )

    # 4. Concurrent borrowing transaction

    book_id = create_test_book(
        301,
        category_id,
    )

    today = date.today()

    statement = Transaction.__table__.insert().values(
        transaction_no=1,
        book_id=book_id,
        member_id=data["member_id"],
        issue_date=today - timedelta(days=5),
        due_date=today + timedelta(days=10),
        return_date=today,
        transaction_type="Issue",
    )

    test_concurrent_change(
        app,
        book_id,
        301,
        admin_id,
        statement,
        "Concurrent borrowing history blocks deletion",
    )

    # 5. Concurrent lifecycle history

    book_id = create_test_book(
        302,
        category_id,
    )

    statement = BookStatusHistory.__table__.insert().values(
        book_id=book_id,
        old_status=BookStatus.DAMAGED,
        new_status=BookStatus.AVAILABLE,
        reason="Concurrent lifecycle history",
        changed_by=admin_id,
    )

    test_concurrent_change(
        app,
        book_id,
        302,
        admin_id,
        statement,
        "Concurrent lifecycle history blocks deletion",
    )

    # 6. Concurrent discard request

    book_id = create_test_book(
        303,
        category_id,
    )

    statement = BookDiscardRequest.__table__.insert().values(
        book_id=book_id,
        previous_status=BookStatus.DAMAGED,
        reason="Concurrent discard history",
        status="Pending",
        requested_by=data["librarian_id"],
    )

    test_concurrent_change(
        app,
        book_id,
        303,
        admin_id,
        statement,
        "Concurrent discard history blocks deletion",
    )

    # 7. Concurrent authorization changes

    authorization_changes = (
        ("role", "Librarian"),
        ("status", "Inactive"),
    )

    for serial_no, (field, value) in enumerate(
        authorization_changes,
        start=400,
    ):

        book_id = create_test_book(
            serial_no,
            category_id,
        )

        statement = update(User).where(User.id == admin_id).values({field: value})

        test_concurrent_change(
            app,
            book_id,
            serial_no,
            admin_id,
            statement,
            f"Concurrent authorization change blocked: {field}",
        )

        # Restore Admin authorization for the next test.

        db.session.execute(
            update(User)
            .where(User.id == admin_id)
            .values(
                role="Admin",
                status="Active",
            )
        )

        db.session.commit()

    # 8. Simultaneous deletion requests

    test_simultaneous_deletion(app, data)

    # 9. Final integrity checks

    check(
        BookDeletionAudit.query.count() == 2,
        "Only successful deletions created audit records",
    )

    check(
        db.session.execute(text("PRAGMA foreign_key_check")).fetchall() == [],
        "No foreign key integrity violations",
    )

    print()
    print("All book deletion concurrency tests passed!")


if __name__ == "__main__":

    with TemporaryDirectory() as temp_dir:

        database_path = (Path(temp_dir) / "concurrency_test.db").resolve()

        app = create_app(
            {
                "TESTING": True,
                "SQLALCHEMY_DATABASE_URI": URL.create(
                    "sqlite",
                    database=str(database_path),
                ),
                "SQLALCHEMY_ENGINE_OPTIONS": {
                    "connect_args": {
                        "timeout": 5,
                        "autocommit": (sqlite3.LEGACY_TRANSACTION_CONTROL),
                    }
                },
                "WTF_CSRF_ENABLED": False,
                "MAIL_SUPPRESS_SEND": True,
            }
        )

        with app.app_context():

            assert (
                Path(db.engine.url.database).resolve() == database_path
            ), "Unsafe database configuration!"

            try:

                db.create_all()

                check(
                    db.session.execute(text("PRAGMA foreign_keys")).scalar() == 1,
                    "Temporary database and foreign key enforcement",
                )

                with (
                    patch(
                        "app.services.book_deletion_service." "notify_dashboard_update"
                    ),
                    patch("app.services.book_deletion_service." "notify_books_update"),
                ):

                    run_tests(app)

            finally:

                db.session.remove()

                db.engine.dispose()

    print("Temporary concurrency database removed.")
