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


def expect_integrity_error(sql, description):

    try:
        db.session.execute(text(sql))
        db.session.commit()

    except IntegrityError:
        db.session.rollback()
        print(f"PASS: {description}")

    else:
        raise AssertionError(f"FAIL: {description}")


with app.app_context():

    # Ensure database isolation.
    assert db.engine.url.database == ":memory:"

    print("PASS: Test database isolation")

    # Verify foreign key enforcement.
    enabled = db.session.execute(text("PRAGMA foreign_keys")).scalar()

    assert enabled == 1

    print("PASS: Foreign key enforcement enabled")

    # Create parent table.
    db.session.execute(text("""
            CREATE TABLE test_parent (
                id INTEGER PRIMARY KEY
            )
        """))

    # Create child table.
    db.session.execute(text("""
            CREATE TABLE test_child (
                id INTEGER PRIMARY KEY,
                parent_id INTEGER NOT NULL,
                FOREIGN KEY (parent_id)
                    REFERENCES test_parent(id)
                    ON DELETE RESTRICT
            )
        """))

    db.session.commit()

    # Reject invalid foreign key reference.
    expect_integrity_error(
        "INSERT INTO test_child VALUES (1, 999)",
        "Invalid foreign key reference rejected",
    )

    # Insert valid parent and child records.
    db.session.execute(text("INSERT INTO test_parent VALUES (1)"))

    db.session.execute(text("INSERT INTO test_child VALUES (1, 1)"))

    db.session.commit()

    print("PASS: Valid foreign key reference accepted")

    # Reject deletion of referenced parent.
    expect_integrity_error(
        "DELETE FROM test_parent WHERE id = 1",
        "Referenced parent deletion rejected",
    )

    # Verify valid deletion order.
    db.session.execute(text("DELETE FROM test_child WHERE id = 1"))

    db.session.execute(text("DELETE FROM test_parent WHERE id = 1"))

    db.session.commit()

    print("PASS: Valid deletion order accepted")

    print("\nAll foreign key enforcement tests passed!")
