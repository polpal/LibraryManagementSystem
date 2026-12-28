from html.parser import HTMLParser
from unittest.mock import patch

from flask import session as flask_session
from flask.testing import FlaskClient
from flask_login import login_user
from flask_wtf.csrf import generate_csrf
from sqlalchemy import text

from app import create_app

from app.models import (
    db,
    User,
    Member,
    Book,
    Transaction,
    BookStatusHistory,
    BookDiscardRequest,
    BookDeletionAudit,
)

from app.utils.session_manager import (
    generate_session_token,
    activate_session,
)

from test_book_deletion_service import (
    initialize_test_data,
    get_sequences,
    check,
)

app = create_app(
    {
        "TESTING": True,
        "SECRET_KEY": "isolated-route-testing-secret-key",
        "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
        "WTF_CSRF_ENABLED": True,
        "MAIL_SUPPRESS_SEND": True,
    }
)


class IsolatedClient(FlaskClient):
    def open(self, *args, **kwargs):
        # Give every HTTP request its own Flask g and database session.
        with self.application.app_context():
            return super().open(*args, **kwargs)


app.test_client_class = IsolatedClient


# =============================================
# HTML PARSER
# =============================================


class PageParser(HTMLParser):

    def __init__(self):

        super().__init__()

        self.inputs = {}
        self.links = set()

    def handle_starttag(self, tag, attrs):

        attributes = dict(attrs)

        if tag == "input":

            name = attributes.get("name")

            if name:

                self.inputs[name] = attributes.get(
                    "value",
                    "",
                )

        if tag == "a":

            href = attributes.get("href")

            if href:

                self.links.add(href)


def parse_page(response):

    parser = PageParser()

    parser.feed(response.get_data(as_text=True))

    return parser


# =============================================
# AUTHENTICATION HELPERS
# =============================================


def create_authenticated_client(user_id):
    client = app.test_client()
    with app.app_context():
        user = db.session.get(User, user_id)
        token = generate_session_token()
        assert activate_session(user, token)
        with app.test_request_context("/", environ_base=client.environ_base):
            assert login_user(user)
            flask_session["active_session_token"] = token
            browser_session = dict(flask_session)
    with client.session_transaction() as session:
        session.update(browser_session)
    return client


def create_csrf_token(client):
    with app.app_context():
        with app.test_request_context():
            token = generate_csrf()
            session_token = flask_session["csrf_token"]
    with client.session_transaction() as session:
        session["csrf_token"] = session_token
    return token


# =============================================
# REQUEST HELPERS
# =============================================


def deletion_url(book_id):

    return f"/books/delete/{book_id}"


def valid_form_data(client, book_id):

    book = db.session.get(Book, book_id)

    return {
        "csrf_token": create_csrf_token(client),
        "expected_serial_no": book.serial_no,
        "reason": "Erroneous catalogue entry",
        "confirm_deletion": "y",
    }


def post_deletion(client, book_id, data):

    return client.post(
        deletion_url(book_id),
        data=data,
        follow_redirects=False,
    )


def assert_book_preserved(book_id):

    db.session.expire_all()

    assert db.session.get(Book, book_id) is not None

    assert (
        BookDeletionAudit.query.filter_by(
            original_book_id=book_id,
        ).count()
        == 0
    )


# =============================================
# ROUTE REGRESSION TESTS
# =============================================


def run_tests():

    users, books = initialize_test_data()
    member_record = Member.query.filter_by(member_no="TESTMEM001").one()
    member_record.user_id = users["member"]
    db.session.commit()

    eligible_id = books["eligible"]

    initial_book_count = Book.query.count()

    initial_transaction_count = Transaction.query.count()

    initial_history_count = BookStatusHistory.query.count()

    initial_discard_count = BookDiscardRequest.query.count()

    initial_sequences = get_sequences()

    anonymous = app.test_client()

    admin = create_authenticated_client(users["admin"])

    librarian = create_authenticated_client(users["librarian"])

    member = create_authenticated_client(users["member"])

    # -----------------------------------------
    # AUTHENTICATION
    # -----------------------------------------

    response = anonymous.get(deletion_url(eligible_id))

    check(
        response.status_code == 302,
        "Unauthenticated GET redirects",
    )

    response = post_deletion(
        anonymous,
        eligible_id,
        valid_form_data(anonymous, eligible_id),
    )

    check(
        response.status_code == 302,
        "Unauthenticated POST redirects",
    )

    assert_book_preserved(eligible_id)

    # -----------------------------------------
    # ROLE AUTHORIZATION
    # -----------------------------------------

    for client, role in (
        (librarian, "Librarian"),
        (member, "Member"),
    ):

        response = client.get(deletion_url(eligible_id))

        check(
            response.status_code == 403,
            f"{role} GET blocked",
            f"HTTP {response.status_code}; Location={response.headers.get('Location')}",
        )

        response = post_deletion(
            client,
            eligible_id,
            valid_form_data(client, eligible_id),
        )

        check(
            response.status_code == 403,
            f"{role} POST blocked",
            f"HTTP {response.status_code}; Location={response.headers.get('Location')}",
        )

        assert_book_preserved(eligible_id)

    # -----------------------------------------
    # ADMIN GET REQUESTS
    # -----------------------------------------

    response = admin.get(deletion_url(eligible_id))

    check(
        response.status_code == 200,
        "Admin can open eligible deletion page",
    )

    parser = parse_page(response)

    check(
        "csrf_token" in parser.inputs,
        "Confirmation page contains CSRF token",
    )

    check(
        parser.inputs.get("expected_serial_no")
        == db.session.get(Book, eligible_id).serial_no,
        "Confirmation page contains correct book identity",
    )

    check(
        "confirm_deletion" in parser.inputs,
        "Confirmation checkbox is present",
    )

    assert_book_preserved(eligible_id)

    response = admin.get(deletion_url(999999))

    check(
        response.status_code == 404,
        "Unknown book returns 404",
    )

    # -----------------------------------------
    # INELIGIBLE BOOKS
    # -----------------------------------------

    ineligible_books = (
        "issued",
        "damaged",
        "lost",
        "withdrawn",
        "discarded",
        "returned",
        "lifecycle",
        "discard_pending",
        "discard_rejected",
        "inconsistent",
    )

    for key in ineligible_books:

        book_id = books[key]

        response = admin.get(deletion_url(book_id))

        check(
            response.status_code == 302,
            f"Ineligible GET blocked: {key}",
        )

        response = post_deletion(
            admin,
            book_id,
            valid_form_data(admin, book_id),
        )

        check(
            response.status_code == 302,
            f"Ineligible POST blocked: {key}",
        )

        assert_book_preserved(book_id)

    # -----------------------------------------
    # CSRF PROTECTION
    # -----------------------------------------

    data = valid_form_data(admin, eligible_id)

    data.pop("csrf_token")

    response = post_deletion(
        admin,
        eligible_id,
        data,
    )

    check(
        response.status_code == 400,
        "Missing CSRF token blocked",
    )

    assert_book_preserved(eligible_id)

    data = valid_form_data(admin, eligible_id)

    data["csrf_token"] = "INVALID-TOKEN"

    response = post_deletion(
        admin,
        eligible_id,
        data,
    )

    check(
        response.status_code == 400,
        "Invalid CSRF token blocked",
    )

    assert_book_preserved(eligible_id)

    # -----------------------------------------
    # FORM VALIDATION
    # -----------------------------------------

    for reason, description in (
        ("", "Empty reason"),
        ("   ", "Whitespace-only reason"),
        ("X" * 501, "Reason exceeds 500 characters"),
    ):

        data = valid_form_data(admin, eligible_id)

        data["reason"] = reason

        response = post_deletion(
            admin,
            eligible_id,
            data,
        )

        check(
            response.status_code == 200,
            f"{description} rejected",
        )

        assert_book_preserved(eligible_id)

    data = valid_form_data(admin, eligible_id)

    data.pop("confirm_deletion")

    response = post_deletion(
        admin,
        eligible_id,
        data,
    )

    check(
        response.status_code == 200,
        "Missing confirmation rejected",
    )

    assert_book_preserved(eligible_id)

    # -----------------------------------------
    # BOOK IDENTITY PROTECTION
    # -----------------------------------------

    data = valid_form_data(admin, eligible_id)

    data.pop("expected_serial_no")

    response = post_deletion(
        admin,
        eligible_id,
        data,
    )

    check(
        response.status_code == 302,
        "Missing serial number rejected",
    )

    assert_book_preserved(eligible_id)

    data = valid_form_data(admin, eligible_id)

    data["expected_serial_no"] = "WRONG-SERIAL"

    response = post_deletion(
        admin,
        eligible_id,
        data,
    )

    check(
        response.status_code == 302,
        "Incorrect serial number rejected",
    )

    assert_book_preserved(eligible_id)

    # -----------------------------------------
    # BOOKS TABLE BUTTON VISIBILITY
    # -----------------------------------------

    eligible_keys = (
        "eligible",
        "rollback",
        "notification",
        "concurrency",
    )

    expected_delete_links = {deletion_url(books[key]) for key in eligible_keys}

    for path in (
        "/books",
        "/books?partial=1",
        "/books?status=Available",
        "/books?status=Available&partial=1",
    ):

        response = admin.get(path)

        check(
            response.status_code == 200,
            f"Admin Books page loads: {path}",
        )

        parser = parse_page(response)

        actual_delete_links = {
            link for link in parser.links if link.startswith("/books/delete/")
        }

        check(
            actual_delete_links == expected_delete_links,
            f"Correct Admin deletion links: {path}",
        )

    for client, role in (
        (librarian, "Librarian"),
        (member, "Member"),
    ):

        for path in (
            "/books",
            "/books?partial=1",
        ):

            response = client.get(path)

            check(
                response.status_code == 200,
                f"{role} Books page loads: {path}",
                f"HTTP {response.status_code}; Location={response.headers.get('Location')}",
            )

            parser = parse_page(response)

            delete_links = {
                link for link in parser.links if link.startswith("/books/delete/")
            }

            check(
                not delete_links,
                f"{role} deletion links hidden: {path}",
            )

    # -----------------------------------------
    # SUCCESSFUL DELETION
    # -----------------------------------------

    book = db.session.get(Book, eligible_id)

    original_accession = book.accession_no
    original_serial = book.serial_no
    original_name = book.book_name
    original_author = book.author
    original_publisher = book.publisher
    original_category = book.category.name
    original_status = book.status

    # Use the actual CSRF token and serial number
    # rendered by the confirmation page.

    response = admin.get(deletion_url(eligible_id))

    parser = parse_page(response)

    data = {
        "csrf_token": parser.inputs["csrf_token"],
        "expected_serial_no": parser.inputs["expected_serial_no"],
        "reason": "Erroneous catalogue entry",
        "confirm_deletion": "y",
    }

    response = post_deletion(
        admin,
        eligible_id,
        data,
    )

    check(
        response.status_code == 302,
        "Valid deletion POST redirects",
    )

    db.session.expire_all()

    check(
        db.session.get(Book, eligible_id) is None,
        "Book permanently deleted through HTTP route",
    )

    # -----------------------------------------
    # AUDIT VERIFICATION
    # -----------------------------------------

    audit = BookDeletionAudit.query.filter_by(
        original_book_id=eligible_id,
    ).one()

    check(
        audit.accession_no == original_accession,
        "Audit accession number preserved",
    )

    check(
        audit.serial_no == original_serial,
        "Audit serial number preserved",
    )

    check(
        audit.book_name == original_name,
        "Audit book name preserved",
    )

    check(
        audit.author == original_author,
        "Audit author preserved",
    )

    check(
        audit.publisher == original_publisher,
        "Audit publisher preserved",
    )

    check(
        audit.category_name == original_category,
        "Audit category preserved",
    )

    check(
        audit.previous_status == original_status,
        "Audit previous status preserved",
    )

    check(
        audit.reason == "Erroneous catalogue entry",
        "Audit deletion reason preserved",
    )

    check(
        audit.deleted_by == users["admin"],
        "Audit identifies correct Admin",
    )

    check(
        audit.deleted_at is not None,
        "Audit deletion timestamp recorded",
    )

    # -----------------------------------------
    # DUPLICATE REQUEST
    # -----------------------------------------

    response = post_deletion(
        admin,
        eligible_id,
        data,
    )

    check(
        response.status_code == 404,
        "Duplicate deletion request blocked",
    )

    check(
        BookDeletionAudit.query.count() == 1,
        "Exactly one deletion audit created",
    )

    # -----------------------------------------
    # TABLE REFRESH AFTER DELETION
    # -----------------------------------------

    response = admin.get("/books?partial=1")

    parser = parse_page(response)

    check(
        response.status_code == 200,
        "Partial table refresh succeeds after deletion",
    )

    check(
        deletion_url(eligible_id) not in parser.links,
        "Deleted book action removed from partial table",
    )

    # -----------------------------------------
    # FINAL DATABASE CONSISTENCY
    # -----------------------------------------

    check(
        Book.query.count() == initial_book_count - 1,
        "Final book count is correct",
    )

    check(
        Transaction.query.count() == initial_transaction_count,
        "All borrowing transactions preserved",
    )

    check(
        BookStatusHistory.query.count() == initial_history_count,
        "All lifecycle history preserved",
    )

    check(
        BookDiscardRequest.query.count() == initial_discard_count,
        "All discard request history preserved",
    )

    check(
        get_sequences() == initial_sequences,
        "Number sequences remain unchanged",
    )

    check(
        db.session.execute(text("PRAGMA foreign_key_check")).fetchall() == [],
        "No foreign key integrity violations",
    )

    print()
    print("All book deletion route tests passed!")


# =============================================
# TEST ENTRY POINT
# =============================================


if __name__ == "__main__":

    with app.app_context():

        assert (
            db.engine.url.database == ":memory:"
        ), "Unsafe test database configuration!"

        db.create_all()

        check(
            db.session.execute(text("PRAGMA foreign_keys")).scalar() == 1,
            "Isolated database and foreign key enforcement",
        )

        check(
            app.config["WTF_CSRF_ENABLED"] is True,
            "CSRF protection enabled",
        )

        with (
            patch("app.services.book_deletion_service." "notify_dashboard_update"),
            patch("app.services.book_deletion_service." "notify_books_update"),
        ):

            run_tests()
