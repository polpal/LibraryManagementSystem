from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required, current_user
from datetime import datetime, date, timedelta
from app.forms import IssueBookForm
from app.forms.reissue_form import ReissueForm
from flask import abort

from ..models import Book, Member, Transaction
from app.services.settings_service import get_int_setting
from ..services.transaction_service import (
    issue_book_to_member,
    return_book,
    reissue_book,
)
from app.utils.decorators import role_required

transaction_bp = Blueprint("transaction", __name__)


@transaction_bp.route("/issued-books")
@login_required
@role_required("Admin", "Librarian", "Member")
def issued_books():

    query = Transaction.query.filter_by(return_date=None)

    if current_user.role == "Member":

        member = Member.query.filter_by(user_id=current_user.id).first()

        if not member:
            abort(403)

        query = query.filter_by(member_id=member.id)

    transactions = query.all()

    return render_template(
        "issued_books.html",
        transactions=transactions,
    )


@transaction_bp.route("/transactions")
@login_required
@role_required("Admin", "Librarian")
def transactions():

    transactions = Transaction.query.order_by(Transaction.transaction_no.desc()).all()

    active_member_ids = {
        transaction.member_id
        for transaction in transactions
        if transaction.return_date is None
    }

    return render_template(
        "transactions.html",
        transactions=transactions,
        active_member_ids=active_member_ids,
    )


@transaction_bp.route("/issue", methods=["GET", "POST"])
@login_required
@role_required("Admin", "Librarian")
def issue_book():

    form = IssueBookForm()

    books = Book.query.filter_by(status="Available").all()

    members = Member.query.filter_by(status="Active").all()

    form.member_id.choices = [
        (member.id, f"{member.member_no} - {member.name}") for member in members
    ]

    form.book_id.choices = [
        (book.id, f"{book.accession_no} - {book.book_name}") for book in books
    ]

    if form.validate_on_submit():

        success, message = issue_book_to_member(form.member_id.data, form.book_id.data)

        if success:
            flash(message, "success")

            return redirect(url_for("transaction.issued_books"))

        flash(message, "danger")
    loan_days = get_int_setting("LOAN_DAYS", 30)

    due_date = date.today() + timedelta(days=loan_days)
    return render_template(
        "issue_book.html", form=form, today=date.today(), due_date=due_date
    )


@transaction_bp.route("/return/<int:transaction_no>")
@login_required
@role_required("Admin", "Librarian")
def return_book_route(transaction_no):

    success, message = return_book(transaction_no)

    if not success:
        return message, 400

    return redirect(url_for("transaction.issued_books"))


@transaction_bp.route("/reissue/<int:transaction_no>", methods=["GET", "POST"])
@login_required
@role_required("Admin", "Librarian")
def reissue_book_route(transaction_no):

    transaction = Transaction.query.filter_by(transaction_no=transaction_no).first()

    if not transaction:
        return "Transaction not found.", 404

    if transaction.return_date is not None:
        flash("Only active issued books can be renewed.", "danger")
        return redirect(url_for("transaction.issued_books"))

    form = ReissueForm()

    if form.validate_on_submit():

        success, message = reissue_book(transaction_no)

        if not success:
            flash(message, "danger")
            return redirect(url_for("transaction.issued_books"))

        flash(message, "success")

        return redirect(url_for("transaction.issued_books"))

    today = date.today()

    loan_days = get_int_setting("REISSUE_LOAN_DAYS", 30)

    due_date = today + timedelta(days=loan_days)

    return render_template(
        "reissue_book.html",
        transaction=transaction,
        form=form,
        today=today,
        due_date=due_date,
    )
