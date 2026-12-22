from sqlalchemy.exc import IntegrityError

from app import create_app
from app.models import db, RoleMenu

app = create_app()


with app.app_context():

    print("=" * 60)
    print("ROLE MENU CONSTRAINT TEST")
    print("=" * 60)

    def get_assignments():

        return db.session.execute(
            db.select(
                RoleMenu.id,
                RoleMenu.role_name,
                RoleMenu.menu_id,
            ).order_by(RoleMenu.id)
        ).all()

    # Capture original database records
    original_records = get_assignments()

    original_count = len(original_records)

    print("\nOriginal record count:", original_count)

    if not original_records:
        raise RuntimeError("No role-menu assignments available for testing.")

    existing = original_records[0]

    print("\nSelected assignment:")
    print("Role:", existing.role_name)
    print("Menu ID:", existing.menu_id)

    # Test 1: Attempt duplicate insertion
    print("\nTEST 1: Duplicate assignment rejection")

    try:

        duplicate = RoleMenu(
            role_name=existing.role_name,
            menu_id=existing.menu_id,
        )

        db.session.add(duplicate)

        db.session.flush()

        raise AssertionError("FAIL: Database accepted duplicate assignment.")

    except IntegrityError as error:

        error_message = str(error.orig)

        if (
            "UNIQUE constraint failed" not in error_message
            or "role_menus.role_name" not in error_message
            or "role_menus.menu_id" not in error_message
        ):
            raise

        print("PASS: Duplicate assignment rejected.")
        print("Database message:", error_message)

    finally:

        db.session.rollback()

    # Test 2: Verify record count
    print("\nTEST 2: Record count after rollback")

    final_records = get_assignments()

    final_count = len(final_records)

    print("Final record count:", final_count)

    if final_count != original_count:
        raise AssertionError("FAIL: Record count changed.")

    print("PASS: Record count unchanged.")

    # Test 3: Verify original data
    print("\nTEST 3: Original data integrity")

    if original_records != final_records:
        raise AssertionError("FAIL: Original assignments changed.")

    print("PASS: All original assignments preserved.")

    # Test 4: Verify session usability
    print("\nTEST 4: Session usability after rollback")

    db.session.execute(db.select(1)).scalar_one()

    print("PASS: Database session is usable.")

    print("\n" + "=" * 60)
    print("ALL ROLE MENU CONSTRAINT TESTS PASSED")
    print("=" * 60)
