from flask import (
    Blueprint,
    render_template,
    redirect,
    url_for,
    flash,
)

from flask_login import (
    login_required,
    current_user,
)

from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.models import (
    db,
    Book,
    BookDiscardRequest,
)

from app.forms.book_discard_form import (
    BookDiscardRequestForm,
    BookDiscardApprovalForm,
    BookDiscardRejectionForm,
)

from app.services.book_discard_service import (
    request_book_discard,
    approve_discard_request,
    reject_discard_request,
)

from app.services.book_status_service import (
    is_valid_status_transition,
)

from app.constants.book_status import BookStatus

from app.utils.decorators import role_required

book_discard_bp = Blueprint(
    "book_discard",
    __name__,
)


# --------------------------------------------------
# Request Book Discard
# --------------------------------------------------


@book_discard_bp.route(
    "/books/discard-request/<int:book_id>",
    methods=["GET", "POST"],
)
@login_required
@role_required("Admin", "Librarian")
def request_discard(book_id):

    book = db.get_or_404(Book, book_id)

    if not is_valid_status_transition(
        book.status,
        BookStatus.DISCARDED,
    ):

        flash(
            "Book is not eligible for discard.",
            "warning",
        )

        return redirect(url_for("book.books"))

    form = BookDiscardRequestForm()

    if form.validate_on_submit():

        success, message = request_book_discard(
            book_id=book.id,
            reason=form.reason.data,
            requested_by=current_user.id,
        )

        if success:

            flash(message, "success")

            return redirect(url_for("book_discard.discard_requests"))

        flash(message, "danger")

        return redirect(url_for("book.books"))

    return render_template(
        "book_discard/request_discard.html",
        form=form,
        book=book,
    )


# --------------------------------------------------
# Discard Request List
# --------------------------------------------------


@book_discard_bp.route(
    "/books/discard-requests",
    methods=["GET"],
)
@login_required
@role_required("Admin", "Librarian")
def discard_requests():

    statement = (
        select(BookDiscardRequest)
        .options(
            joinedload(BookDiscardRequest.book),
            joinedload(BookDiscardRequest.requester),
            joinedload(BookDiscardRequest.reviewer),
        )
        .order_by(
            BookDiscardRequest.requested_at.desc(),
            BookDiscardRequest.id.desc(),
        )
    )

    requests = db.session.execute(statement).scalars().all()

    approval_form = BookDiscardApprovalForm()

    rejection_form = BookDiscardRejectionForm()

    return render_template(
        "book_discard/discard_requests.html",
        discard_requests=requests,
        approval_form=approval_form,
        rejection_form=rejection_form,
    )


# --------------------------------------------------
# Approve Discard Request
# --------------------------------------------------


@book_discard_bp.route(
    "/books/discard-approve/<int:request_id>",
    methods=["POST"],
)
@login_required
@role_required("Admin")
def approve_discard(request_id):

    form = BookDiscardApprovalForm()

    if form.validate_on_submit():

        success, message = approve_discard_request(
            request_id=request_id,
            reviewed_by=current_user.id,
            authority_reference=form.authority_reference.data,
        )

        if success:

            flash(message, "success")

        else:

            flash(message, "danger")

    else:

        for errors in form.errors.values():

            for error in errors:

                flash(error, "danger")

    return redirect(url_for("book_discard.discard_requests"))


# --------------------------------------------------
# Reject Discard Request
# --------------------------------------------------


@book_discard_bp.route(
    "/books/discard-reject/<int:request_id>",
    methods=["POST"],
)
@login_required
@role_required("Admin")
def reject_discard(request_id):

    form = BookDiscardRejectionForm()

    if form.validate_on_submit():

        success, message = reject_discard_request(
            request_id=request_id,
            reviewed_by=current_user.id,
            review_remarks=form.remarks.data,
        )

        if success:

            flash(message, "success")

        else:

            flash(message, "danger")

    else:

        for errors in form.errors.values():

            for error in errors:

                flash(error, "danger")

    return redirect(url_for("book_discard.discard_requests"))
