from flask import Blueprint, render_template, abort, jsonify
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


@dashboard_bp.route("/refresh")
@login_required
def refresh_dashboard():

    try:
        dashboard_data = get_dashboard_data(current_user)

    except PermissionError:
        abort(403)

    response = jsonify(
        {
            "statistics": render_template(
                "dashboard/_statistics.html",
                **dashboard_data,
            ),
            "recent_activity": render_template(
                "dashboard/_recent_activity.html",
                **dashboard_data,
            ),
        }
    )

    response.headers["Cache-Control"] = "no-store"

    return response


@dashboard_bp.route("/admin-test")
@login_required
@admin_required
def admin_test():

    return "Admin Access Granted"
