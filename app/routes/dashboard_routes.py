from flask import Blueprint, render_template, abort
from flask_login import login_required, current_user

from app.utils.decorators import admin_required
from app.services.dashboard_service import get_dashboard_data

dashboard_bp = Blueprint(
    "dashboard",
    __name__,
    url_prefix="/dashboard",
)


@dashboard_bp.route("/")
@login_required
def dashboard():

    try:
        dashboard_data = get_dashboard_data(current_user)

    except PermissionError:
        abort(403)

    return render_template(
        "dashboard/dashboard.html",
        **dashboard_data,
    )


@dashboard_bp.route("/admin-test")
@login_required
@admin_required
def admin_test():

    return "Admin Access Granted"
