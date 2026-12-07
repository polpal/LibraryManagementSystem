from datetime import date

from flask import (
    Blueprint,
    render_template,
    request,
    flash,
    Response,
    redirect,
    url_for,
    send_file,
    abort,
)

from flask_login import login_required, current_user

from app.utils.decorators import role_required

from app.services.report_service import (
    get_issued_books_report,
    get_overdue_books_report,
    get_report_summary,
    get_filtered_report,
    generate_report_csv,
    generate_report_excel,
    generate_report_pdf,
)

report_bp = Blueprint("report", __name__, url_prefix="/reports")


def _get_report_member_id():
    """Determine the permitted report scope for the current user."""

    if not current_user.is_authenticated:
        abort(401)

    if current_user.role in ("Admin", "Librarian"):
        return None

    if current_user.role == "Member":

        if current_user.member is None:
            abort(403)

        return current_user.member.id

    abort(403)


@report_bp.route("/")
@login_required
@role_required("Admin", "Librarian", "Member")
def reports():

    member_id = _get_report_member_id()

    today = date.today()

    default_start_date = today.replace(day=1)

    report_type = request.args.get("report_type", "issued")
    start_date_value = request.args.get("start_date")
    end_date_value = request.args.get("end_date")

    try:

        start_date = (
            date.fromisoformat(start_date_value)
            if start_date_value
            else default_start_date
        )

        end_date = date.fromisoformat(end_date_value) if end_date_value else today

        if start_date > end_date:
            raise ValueError("Start date cannot be later than end date.")

        report_data = get_filtered_report(
            report_type,
            start_date,
            end_date,
            member_id=member_id,
        )

    except ValueError as error:

        flash(str(error), "danger")

        report_type = "issued"
        start_date = default_start_date
        end_date = today

        report_data = get_filtered_report(
            report_type,
            start_date,
            end_date,
            member_id=member_id,
        )

    # Retrieve summary according to the permitted report scope.
    summary = get_report_summary(member_id=member_id)

    issued_books = get_issued_books_report(member_id=member_id)

    overdue_books = get_overdue_books_report(member_id=member_id)

    return render_template(
        "reports/reports.html",
        issued_books=issued_books,
        overdue_books=overdue_books,
        summary=summary,
        report_data=report_data,
        report_type=report_type,
        start_date=start_date,
        end_date=end_date,
    )


@report_bp.route("/export/csv")
@login_required
@role_required("Admin", "Librarian", "Member")
def export_report_csv():
    member_id = _get_report_member_id()
    today = date.today()

    default_start_date = today.replace(day=1)

    report_type = request.args.get("report_type", "issued")
    start_date_value = request.args.get("start_date")
    end_date_value = request.args.get("end_date")

    try:

        start_date = (
            date.fromisoformat(start_date_value)
            if start_date_value
            else default_start_date
        )

        end_date = date.fromisoformat(end_date_value) if end_date_value else today

        if start_date > end_date:
            raise ValueError("Start date cannot be later than end date.")

        report_data = get_filtered_report(
            report_type,
            start_date,
            end_date,
            member_id=member_id,
        )

    except ValueError as error:

        flash(str(error), "danger")

        return redirect(url_for("report.reports"))

    csv_data = generate_report_csv(report_data)

    filename = f"{report_type}_report_{today.isoformat()}.csv"

    return Response(
        "\ufeff" + csv_data,
        mimetype="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"},
    )


@report_bp.route("/export/excel")
@login_required
@role_required("Admin", "Librarian", "Member")
def export_report_excel():
    member_id = _get_report_member_id()
    today = date.today()

    default_start_date = today.replace(day=1)

    report_type = request.args.get("report_type", "issued")
    start_date_value = request.args.get("start_date")
    end_date_value = request.args.get("end_date")

    try:

        start_date = (
            date.fromisoformat(start_date_value)
            if start_date_value
            else default_start_date
        )

        end_date = date.fromisoformat(end_date_value) if end_date_value else today

        if start_date > end_date:
            raise ValueError("Start date cannot be later than end date.")

        report_data = get_filtered_report(
            report_type,
            start_date,
            end_date,
            member_id=member_id,
        )

    except ValueError as error:

        flash(str(error), "danger")

        return redirect(url_for("report.reports"))

    excel_file = generate_report_excel(report_data)

    filename = f"{report_type}_report_{today.isoformat()}.xlsx"

    return send_file(
        excel_file,
        as_attachment=True,
        download_name=filename,
        mimetype=(
            "application/vnd.openxmlformats-officedocument." "spreadsheetml.sheet"
        ),
    )


@report_bp.route("/export/pdf")
@login_required
@role_required("Admin", "Librarian", "Member")
def export_report_pdf():
    member_id = _get_report_member_id()
    today = date.today()

    default_start_date = today.replace(day=1)

    report_type = request.args.get("report_type", "issued")
    start_date_value = request.args.get("start_date")
    end_date_value = request.args.get("end_date")

    try:

        start_date = (
            date.fromisoformat(start_date_value)
            if start_date_value
            else default_start_date
        )

        end_date = date.fromisoformat(end_date_value) if end_date_value else today

        if start_date > end_date:
            raise ValueError("Start date cannot be later than end date.")

        report_data = get_filtered_report(
            report_type,
            start_date,
            end_date,
            member_id=member_id,
        )

    except ValueError as error:

        flash(str(error), "danger")

        return redirect(url_for("report.reports"))

    pdf_file = generate_report_pdf(
        report_data,
        report_type,
        start_date,
        end_date,
    )

    filename = f"{report_type}_report_{today.isoformat()}.pdf"

    return send_file(
        pdf_file,
        as_attachment=True,
        download_name=filename,
        mimetype="application/pdf",
    )
