from app import create_app
from app.models import User
from app.services.dashboard_service import get_dashboard_data

app = create_app()


with app.app_context():

    roles = ["Admin", "Librarian", "Member"]

    for role in roles:

        print("\n" + "=" * 50)
        print(f"Testing dashboard for role: {role}")
        print("=" * 50)

        user = User.query.filter_by(
            role=role,
            status="Active",
        ).first()

        if user is None:
            print(f"No active {role} user found.")
            continue

        dashboard_data = get_dashboard_data(user)

        for key, value in dashboard_data.items():

            if key == "recent_transactions":
                print(f"{key}: {len(value)} records")
            else:
                print(f"{key}: {value}")
