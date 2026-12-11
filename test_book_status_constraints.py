import sqlite3

from app.constants.book_status import BookStatus

connection = sqlite3.connect("instance/library.db")

try:

    book_id = connection.execute("SELECT id FROM book ORDER BY id LIMIT 1").fetchone()[
        0
    ]

    original_status = connection.execute(
        "SELECT status FROM book WHERE id = ?",
        (book_id,),
    ).fetchone()[0]

    print("Testing book ID:", book_id)
    print("Original status:", original_status)
    print()

    test_cases = [
        *[(status, True) for status in BookStatus.ALL],
        ("Invalid", False),
        ("Deleted", False),
        ("available", False),
        ("", False),
        (None, False),
    ]

    for status, expected_valid in test_cases:

        try:

            connection.execute(
                "UPDATE book SET status = ? WHERE id = ?",
                (status, book_id),
            )

            actual_valid = True

        except sqlite3.IntegrityError:

            actual_valid = False

        finally:

            connection.rollback()

        assert (
            actual_valid == expected_valid
        ), f"Unexpected result for status: {status!r}"

        print(f"PASS: {status!r}")

    final_status = connection.execute(
        "SELECT status FROM book WHERE id = ?",
        (book_id,),
    ).fetchone()[0]

    assert final_status == original_status

    print()
    print("Original status preserved:", final_status)
    print("All book status constraint tests passed!")

finally:

    connection.rollback()
    connection.close()
