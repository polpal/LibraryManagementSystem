from app import create_app
from app.models import db, Menu, RoleMenu
from sqlalchemy import func, inspect

app = create_app()


with app.app_context():

    print("=" * 55)
    print("ROLE MENU DATABASE VERIFICATION")
    print("=" * 55)

    # Check total records
    print("\n1. TOTAL RECORDS")

    print("Total menus:", Menu.query.count())
    print("Total role assignments:", RoleMenu.query.count())

    # Check role-wise assignment counts
    print("\n2. ROLE-WISE ASSIGNMENTS")

    role_counts = (
        db.session.query(
            RoleMenu.role_name,
            func.count(RoleMenu.id),
        )
        .group_by(RoleMenu.role_name)
        .order_by(RoleMenu.role_name)
        .all()
    )

    for role, count in role_counts:
        print(f"{role}: {count}")

    # Check duplicate assignments
    print("\n3. DUPLICATE ROLE-MENU ASSIGNMENTS")

    duplicates = (
        db.session.query(
            RoleMenu.role_name,
            RoleMenu.menu_id,
            func.count(RoleMenu.id),
        )
        .group_by(
            RoleMenu.role_name,
            RoleMenu.menu_id,
        )
        .having(func.count(RoleMenu.id) > 1)
        .all()
    )

    if duplicates:

        for duplicate in duplicates:
            print(duplicate)

    else:
        print("PASS: No duplicate assignments found.")

    # Inspect database structure
    inspector = inspect(db.engine)

    print("\n4. UNIQUE CONSTRAINTS")

    constraints = inspector.get_unique_constraints("role_menus")

    if constraints:

        for constraint in constraints:
            print(constraint)

    else:
        print("No unique constraints found.")

    print("\n5. DATABASE INDEXES")

    indexes = inspector.get_indexes("role_menus")

    if indexes:

        for index in indexes:
            print(index)

    else:
        print("No indexes found.")

    print("\n6. FOREIGN KEY CONSTRAINTS")

    foreign_keys = inspector.get_foreign_keys("role_menus")

    for foreign_key in foreign_keys:
        print(foreign_key)

    print("\n" + "=" * 55)
    print("VERIFICATION COMPLETED")
    print("=" * 55)
