from flask import Blueprint, render_template, request, redirect, url_for, flash

from ..models import Book, BookCategory
from app.models.book_discard_request import BookDiscardRequest
from .. import db
from ..forms.book_form import BookForm
from flask_login import login_required, current_user
from app.utils.decorators import role_required
from app.utils.notification_manager import notify_dashboard_update
from app.services.number_sequence_service import get_next_number
from sqlalchemy.exc import SQLAlchemyError
from app.utils.logger import logger
from app.forms.book_status_form import BookStatusForm
from app.constants.book_status import BookStatus

from app.services.book_status_service import (
    get_allowed_manual_statuses,
    is_valid_status_transition,
)

from app.services.book_lifecycle_service import (
    change_book_status,
)
from app.forms.book_deletion_form import BookDeletionForm

from app.services.book_deletion_service import (
    delete_book_permanently,
    get_deletable_book_ids,
)

book_bp = Blueprint("book", __name__)


@book_bp.route("/books")
@login_required
@role_required("Admin", "Librarian", "Member")
def books():

    status = request.args.get("status", "").strip()

    partial = request.args.get("partial") == "1"

    valid_statuses = (
        BookStatus.AVAILABLE,
        BookStatus.ISSUED,
        BookStatus.DAMAGED,
        BookStatus.LOST,
        BookStatus.WITHDRAWN,
        BookStatus.DISCARDED,
    )

    query = Book.query

    if status:

        if status not in valid_statuses:

            if partial:
                return "Invalid book status filter.", 400

            flash("Invalid book status filter.", "warning")

            return redirect(url_for("book.books"))

        query = query.filter_by(status=status)

    books = query.all()

    # Discard request information
    pending_discard_book_ids = set()
    discard_eligible_statuses = set()
    deletable_book_ids = set()

    # Only staff members require discard information
    if current_user.role in ("Admin", "Librarian"):

        # Retrieve all books having pending discard requests
        statement = db.select(BookDiscardRequest.book_id).where(
            BookDiscardRequest.status == "Pending"
        )

        pending_discard_book_ids = set(db.session.execute(statement).scalars().all())

        # Determine eligible statuses using existing business rules
        discard_eligible_statuses = {
            book_status
            for book_status in valid_statuses
            if is_valid_status_transition(
                book_status,
                BookStatus.DISCARDED,
            )
        }
    if current_user.role == "Admin":
        deletable_book_ids = get_deletable_book_ids()
    template_name = "books/_book_rows.html" if partial else "books.html"

    return render_template(
        template_name,
        books=books,
        selected_status=status,
        get_allowed_manual_statuses=get_allowed_manual_statuses,
        pending_discard_book_ids=pending_discard_book_ids,
        discard_eligible_statuses=discard_eligible_statuses,
        deletable_book_ids=deletable_book_ids,
    )


@book_bp.route("/add-book", methods=["GET", "POST"])
@login_required
@role_required("Admin", "Librarian")
def add_book():

    if request.method == "POST":

        accession_no = request.form.get("accession_no")
        book_name = request.form.get("book_name")
        author = request.form.get("author")
        publisher = request.form.get("publisher")
        category_id = request.form.get("category_id")
        existing_book = Book.query.filter_by(accession_no=accession_no).first()

        if existing_book:
            flash("Accession Number already exists.", "danger")
            return redirect(url_for("book.add_book"))

        try:

            serial_no = str(get_next_number("BOOK_SERIAL"))

            new_book = Book(
                accession_no=accession_no,
                serial_no=serial_no,
                book_name=book_name,
                author=author,
                publisher=publisher,
                category_id=category_id,
                status="Available",
            )

            db.session.add(new_book)
            db.session.commit()

        except (SQLAlchemyError, ValueError):

            db.session.rollback()

            logger.exception("Failed to add book: %s", accession_no)

            flash("Unable to add book. Please try again.", "danger")

            return redirect(url_for("book.add_book"))

        # Notify all connected dashboards
        notify_dashboard_update(include_members=True)

        flash("Book added successfully.", "success")

        return redirect(url_for("book.books"))
    categories = BookCategory.query.filter_by(status="Active").all()
    return render_template("add_book.html", categories=categories)


@book_bp.route("/books/edit/<int:book_id>", methods=["GET", "POST"])
@login_required
@role_required("Admin", "Librarian")
def edit_book(book_id):

    book = Book.query.get_or_404(book_id)

    form = BookForm(book_id=book.id, obj=book)
    form.category_id.choices = [
        (category.id, category.name)
        for category in BookCategory.query.filter_by(status="Active").all()
    ]
    if form.validate_on_submit():

        book.accession_no = form.accession_no.data.strip()
        book.book_name = form.book_name.data.strip()
        book.author = form.author.data.strip()
        book.category_id = form.category_id.data
        book.publisher = form.publisher.data.strip()

        db.session.commit()

        # Notify connected staff dashboards
        notify_dashboard_update()

        flash("Book updated successfully.", "success")

        return redirect(url_for("book.books"))

    return render_template("edit_book.html", form=form, book=book)


@book_bp.route(
    "/books/change-status/<int:book_id>",
    methods=["GET", "POST"],
)
@login_required
@role_required("Admin", "Librarian")
def change_status(book_id):

    book = db.get_or_404(Book, book_id)

    allowed_statuses = get_allowed_manual_statuses(book.status)

    if not allowed_statuses:

        flash(
            "Manual status change is not permitted " "for this book.",
            "warning",
        )

        return redirect(url_for("book.books"))

    form = BookStatusForm()

    form.new_status.choices = [("", "Select New Status")] + [
        (status, status) for status in allowed_statuses
    ]

    if form.validate_on_submit():

        success, message = change_book_status(
            book_id=book.id,
            new_status=form.new_status.data,
            reason=form.reason.data,
            changed_by=current_user.id,
        )

        if success:

            flash(message, "success")

        else:

            flash(message, "danger")

        return redirect(url_for("book.books"))

    return render_template(
        "change_book_status.html",
        form=form,
        book=book,
    )


@book_bp.route(
    "/books/delete/<int:book_id>",
    methods=["GET", "POST"],
)
@login_required
@role_required("Admin")
def delete_book(book_id):

    book = db.get_or_404(Book, book_id)

    form = BookDeletionForm()

    # Reject stale confirmation forms

    if request.method == "POST":

        if form.expected_serial_no.data != book.serial_no:

            flash(
                "Book identity has changed. " "Please refresh and try again.",
                "danger",
            )

            return redirect(url_for("book.books"))

    # Check deletion eligibility

    if book.id not in get_deletable_book_ids(book.id):

        flash(
            "This book is not eligible for permanent deletion. "
            "Only Available books without any historical "
            "records can be permanently deleted.",
            "warning",
        )

        return redirect(url_for("book.books"))

    # Populate original book identity only on GET

    if request.method == "GET":

        form.expected_serial_no.data = book.serial_no

    # Process validated deletion request

    if form.validate_on_submit():

        success, message = delete_book_permanently(
            book_id=book_id,
            reason=form.reason.data,
            deleted_by=current_user.id,
            expected_serial_no=form.expected_serial_no.data,
        )

        flash(
            message,
            "success" if success else "danger",
        )

        return redirect(url_for("book.books"))

    return render_template(
        "delete_book.html",
        form=form,
        book=book,
    )
