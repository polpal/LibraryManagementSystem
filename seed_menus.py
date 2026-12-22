from app import create_app
from app.models import db, Menu, RoleMenu

app = create_app()


with app.app_context():

    menus = [
        {
            "name": "Dashboard",
            "endpoint": "dashboard.dashboard",
            "active_prefix": "dashboard",
            "icon": "bi-speedometer2",
            "order": 1,
            "roles": ["Admin", "Librarian", "Member"],
        },
        {
            "name": "Books",
            "endpoint": "book.books",
            "active_prefix": "book",
            "icon": "bi-book",
            "order": 2,
            "roles": ["Admin", "Librarian", "Member"],
        },
        {
            "name": "Members",
            "endpoint": "member.members",
            "active_prefix": "member",
            "icon": "bi-people",
            "order": 3,
            "roles": ["Admin", "Librarian"],
        },
        {
            "name": "Issued Books",
            "endpoint": "transaction.issued_books",
            "active_prefix": "transaction.issued_books",
            "icon": "bi-journal-check",
            "order": 4,
            "roles": ["Admin", "Librarian"],
        },
        {
            "name": "Issue Book",
            "endpoint": "transaction.issue_book",
            "active_prefix": "transaction.issue_book",
            "icon": "bi-journal-plus",
            "order": 5,
            "roles": ["Admin", "Librarian"],
        },
        {
            "name": "Discard Requests",
            "endpoint": "book_discard.discard_requests",
            "active_prefix": "book_discard",
            "icon": "bi-file-earmark-x",
            "order": 6,
            "roles": ["Admin", "Librarian"],
        },
        {
            "name": "Users",
            "endpoint": "user.users",
            "active_prefix": "user",
            "icon": "bi-person-gear",
            "order": 7,
            "roles": ["Admin"],
        },
        {
            "name": "Categories",
            "endpoint": "book_category.list_categories",
            "active_prefix": "book_category",
            "icon": "bi-tags",
            "order": 8,
            "roles": ["Admin", "Librarian"],
        },
        {
            "name": "Settings",
            "endpoint": "settings.settings_page",
            "active_prefix": "settings",
            "icon": "bi-gear",
            "order": 9,
            "roles": ["Admin", "Librarian"],
        },
        {
            "name": "Reports",
            "endpoint": "report.reports",
            "active_prefix": "report",
            "icon": "bi-file-earmark-bar-graph",
            "order": 10,
            "roles": ["Admin", "Librarian", "Member"],
        },
        {
            "name": "My Books",
            "endpoint": "member.my_books",
            "active_prefix": "member.my_books",
            "icon": "bi-book",
            "order": 3,
            "roles": ["Member"],
        },
    ]

    # Synchronization counters
    menus_created = 0
    menus_updated = 0
    assignments_created = 0
    assignments_removed = 0

    try:

        for menu_data in menus:

            # Find existing menu
            menu = Menu.query.filter_by(menu_name=menu_data["name"]).first()

            if not menu:

                # Create new menu
                menu = Menu(
                    menu_name=menu_data["name"],
                    endpoint=menu_data["endpoint"],
                    active_prefix=menu_data["active_prefix"],
                    icon=menu_data["icon"],
                    display_order=menu_data["order"],
                    is_active=True,
                )

                db.session.add(menu)
                db.session.flush()

                menus_created += 1

                print(f"Created menu: {menu.menu_name}")

            else:

                # Update existing menu configuration
                menu.endpoint = menu_data["endpoint"]
                menu.icon = menu_data["icon"]
                menu.display_order = menu_data["order"]
                menu.active_prefix = menu_data["active_prefix"]

                # Preserve existing active/inactive status

                if db.session.is_modified(menu):

                    menus_updated += 1

                    print(f"Updated menu: {menu.menu_name}")

            # Roles defined in seed configuration
            desired_roles = set(menu_data["roles"])

            # Retrieve existing role assignments
            existing_assignments = RoleMenu.query.filter_by(menu_id=menu.id).all()

            existing_roles = {
                assignment.role_name for assignment in existing_assignments
            }

            # Identify missing and obsolete roles
            roles_to_add = desired_roles - existing_roles

            roles_to_remove = existing_roles - desired_roles

            # Add missing role assignments
            for role in sorted(roles_to_add):

                db.session.add(
                    RoleMenu(
                        role_name=role,
                        menu_id=menu.id,
                    )
                )

                assignments_created += 1

                print(f"Added role: {role} -> {menu.menu_name}")

            # Remove obsolete role assignments
            for assignment in existing_assignments:

                if assignment.role_name in roles_to_remove:

                    print(
                        f"Removed role: {assignment.role_name} " f"-> {menu.menu_name}"
                    )

                    db.session.delete(assignment)

                    assignments_removed += 1

        # Commit all changes together
        db.session.commit()

        print("\n" + "=" * 50)
        print("MENU SYNCHRONIZATION SUMMARY")
        print("=" * 50)

        print(f"Menus created            : {menus_created}")
        print(f"Menus updated            : {menus_updated}")
        print(f"Role assignments created : {assignments_created}")
        print(f"Role assignments removed : {assignments_removed}")

        print("=" * 50)
        print("Menus synchronized successfully.")

    except Exception as error:

        db.session.rollback()

        print("\nMenu synchronization failed.")
        print(f"Error: {error}")

        raise
