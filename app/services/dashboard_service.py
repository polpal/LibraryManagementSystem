from datetime import date

from app.models import Book, Member, Transaction, User


def get_staff_dashboard_data(role):

    today = date.today()

    dashboard_data = {
        "is_member": False,
        "total_books": Book.query.count(),
        "available_books": Book.query.filter_by(status="Available").count(),
        "issued_books": Book.query.filter_by(status="Issued").count(),
        "total_members": Member.query.count(),
        "active_members": Member.query.filter_by(status="Active").count(),
        "overdue_books": Transaction.query.filter(
            Transaction.due_date < today,
            Transaction.return_date.is_(None),
        ).count(),
        "recent_transactions": (
            Transaction.query.order_by(Transaction.id.desc()).limit(5).all()
        ),
    }

    if role == "Admin":
        dashboard_data["total_users"] = User.query.count()

    return dashboard_data


def get_member_dashboard_data(member_id):

    today = date.today()

    dashboard_data = {
        "is_member": True,
        "total_books": Book.query.count(),
        "available_books": Book.query.filter_by(status="Available").count(),
        "my_issued_books": 0,
        "my_overdue_books": 0,
        "recent_transactions": [],
    }

    if member_id is None:
        return dashboard_data

    dashboard_data["my_issued_books"] = Transaction.query.filter(
        Transaction.member_id == member_id,
        Transaction.return_date.is_(None),
    ).count()

    dashboard_data["my_overdue_books"] = Transaction.query.filter(
        Transaction.member_id == member_id,
        Transaction.return_date.is_(None),
        Transaction.due_date < today,
    ).count()

    dashboard_data["recent_transactions"] = (
        Transaction.query.filter(Transaction.member_id == member_id)
        .order_by(Transaction.id.desc())
        .limit(5)
        .all()
    )

    return dashboard_data


def get_dashboard_data(user):

    if user.role == "Member":

        member_id = user.member.id if user.member is not None else None

        return get_member_dashboard_data(member_id)

    if user.role in ("Admin", "Librarian"):

        return get_staff_dashboard_data(user.role)

    raise PermissionError("Unauthorized dashboard access")
