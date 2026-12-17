from sqlalchemy import text
from sqlalchemy.exc import IntegrityError

from app import create_app
from app.models import db

app = create_app(
    {
        "TESTING": True,
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
    }
)


def expect_integrity_error(description, statement, params=None):

    try:

        with db.session.begin_nested():

            db.session.execute(
                text(statement),
                params or {},
            )

    except IntegrityError:

        print(f"PASS: {description}")

    else:

        raise AssertionError(f"FAIL: {description}")


def insert_discard_request(
    book_id,
    requested_by,
    status="Pending",
):

    db.session.execute(
        text("""
            INSERT INTO book_discard_requests (
                book_id,
                previous_status,
                reason,
                status,
                requested_by,
                requested_at
            )
            VALUES (
                :book_id,
                'Damaged',
                'Test discard request',
                :status,
                :requested_by,
                CURRENT_TIMESTAMP
            )
            """),
        {
            "book_id": book_id,
            "requested_by": requested_by,
            "status": status,
        },
    )


with app.app_context():

    # Safety check: never run against the actual database.

    assert db.engine.url.database == ":memory:"

    db.create_all()

    foreign_keys = db.session.execute(text("PRAGMA foreign_keys")).scalar()

    assert foreign_keys == 1

    print("PASS: Isolated database and foreign key enforcement")

    # Temporarily disable foreign keys to create minimal
    # test records without depending on other model fields.

    db.session.rollback()

    # Test invalid book reference.

    expect_integrity_error(
        "Invalid book foreign key rejected",
        """
        INSERT INTO book_discard_requests (
            book_id,
            previous_status,
            reason,
            status,
            requested_by,
            requested_at
        )
        VALUES (
            999999,
            'Damaged',
            'Invalid reference test',
            'Pending',
            999999,
            CURRENT_TIMESTAMP
        )
        """,
    )

    db.session.rollback()

    # Use a dedicated SQLite connection for testing
    # status and partial unique index constraints.

    with db.engine.connect() as connection:

        connection.exec_driver_sql("PRAGMA foreign_keys = OFF")

        try:

            connection.exec_driver_sql("""
                INSERT INTO book_discard_requests (
                    book_id,
                    previous_status,
                    reason,
                    status,
                    requested_by,
                    requested_at
                )
                VALUES (
                    1,
                    'Damaged',
                    'First request',
                    'Pending',
                    1,
                    CURRENT_TIMESTAMP
                )
                """)

            print("PASS: First pending request accepted")

            try:

                connection.exec_driver_sql("""
                    INSERT INTO book_discard_requests (
                        book_id,
                        previous_status,
                        reason,
                        status,
                        requested_by,
                        requested_at
                    )
                    VALUES (
                        1,
                        'Damaged',
                        'Duplicate request',
                        'Pending',
                        1,
                        CURRENT_TIMESTAMP
                    )
                    """)

            except IntegrityError:

                print("PASS: Duplicate pending request rejected")

            else:

                raise AssertionError("Duplicate pending request was accepted")

            connection.exec_driver_sql("""
                UPDATE book_discard_requests
                SET status = 'Rejected'
                WHERE book_id = 1
                """)

            connection.exec_driver_sql("""
                INSERT INTO book_discard_requests (
                    book_id,
                    previous_status,
                    reason,
                    status,
                    requested_by,
                    requested_at
                )
                VALUES (
                    1,
                    'Damaged',
                    'New request',
                    'Pending',
                    1,
                    CURRENT_TIMESTAMP
                )
                """)

            print("PASS: New request after rejection accepted")

            try:

                connection.exec_driver_sql("""
                    UPDATE book_discard_requests
                    SET status = 'InvalidStatus'
                    WHERE book_id = 1
                    """)

            except IntegrityError:

                print("PASS: Invalid request status rejected")

            else:

                raise AssertionError("Invalid request status was accepted")

        finally:

            connection.rollback()

            connection.exec_driver_sql("PRAGMA foreign_keys = ON")

    print("\nAll discard constraint tests passed!")
