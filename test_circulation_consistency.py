import sqlite3

connection = sqlite3.connect("instance/library.db")

checks = {
    "Issued books without active transactions": """
        SELECT b.id, b.accession_no
        FROM book AS b
        WHERE b.status = 'Issued'
        AND NOT EXISTS (
            SELECT 1
            FROM "transaction" AS t
            WHERE t.book_id = b.id
            AND t.return_date IS NULL
        )
    """,
    "Non-issued books with active transactions": """
        SELECT b.id, b.accession_no, b.status
        FROM book AS b
        WHERE b.status != 'Issued'
        AND EXISTS (
            SELECT 1
            FROM "transaction" AS t
            WHERE t.book_id = b.id
            AND t.return_date IS NULL
        )
    """,
    "Books with multiple active transactions": """
        SELECT book_id, COUNT(*)
        FROM "transaction"
        WHERE return_date IS NULL
        GROUP BY book_id
        HAVING COUNT(*) > 1
    """,
    "Members with multiple active transactions": """
        SELECT member_id, COUNT(*)
        FROM "transaction"
        WHERE return_date IS NULL
        GROUP BY member_id
        HAVING COUNT(*) > 1
    """,
}

failed = 0

try:

    for description, query in checks.items():

        results = connection.execute(query).fetchall()

        if results:
            print(f"FAIL: {description}")
            print("Records:", results)
            failed += 1
        else:
            print(f"PASS: {description}")

    print()

    assert failed == 0, f"{failed} circulation consistency checks failed."

    print("All circulation consistency checks passed!")

finally:
    connection.close()
