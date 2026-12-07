from datetime import date

from app import create_app
from app.models import Transaction, Member
from app.services.report_service import (
    get_issued_books_report,
    get_overdue_books_report,
    get_report_summary,
    get_filtered_report,
)


def test_member_reports():

    today = date.today()

    start_date = date(2000, 1, 1)
    end_date = today

    report_types = [
        "issued",
        "overdue",
        "returned",
        "history",
    ]

    members = Member.query.all()

    print("\n" + "=" * 50)
    print("MEMBER REPORT SERVICE TESTS")
    print("=" * 50)

    assert members, "No members available for testing."

    for member in members:

        print(f"\nTesting member: {member.member_no}")

        issued_books = get_issued_books_report(member_id=member.id)

        overdue_books = get_overdue_books_report(member_id=member.id)

        summary = get_report_summary(member_id=member.id)

        # Independently retrieve the member's transactions.
        member_transactions = Transaction.query.filter_by(member_id=member.id).all()

        expected_issued = [
            transaction
            for transaction in member_transactions
            if transaction.return_date is None
        ]

        expected_overdue = [
            transaction
            for transaction in expected_issued
            if transaction.due_date < today
        ]

        expected_issued_today = [
            transaction
            for transaction in member_transactions
            if transaction.issue_date == today
        ]

        # Verify issued and overdue report accuracy.
        assert {t.id for t in issued_books} == {
            t.id for t in expected_issued
        }, "Member issued report is incorrect."

        assert {t.id for t in overdue_books} == {
            t.id for t in expected_overdue
        }, "Member overdue report is incorrect."

        # Verify summary counts.
        assert summary["total_issued"] == len(expected_issued)

        assert summary["total_overdue"] == len(expected_overdue)

        assert summary["issued_today"] == len(expected_issued_today)

        print("Summary counts: PASS")

        # Verify all filtered report types.
        for report_type in report_types:

            all_records = get_filtered_report(
                report_type,
                start_date,
                end_date,
            )

            member_records = get_filtered_report(
                report_type,
                start_date,
                end_date,
                member_id=member.id,
            )

            expected_ids = {
                transaction.id
                for transaction in all_records
                if transaction.member_id == member.id
            }

            actual_ids = {transaction.id for transaction in member_records}

            assert (
                actual_ids == expected_ids
            ), f"Member {report_type} report is incorrect."

            print(
                f"{report_type.capitalize()} report: "
                f"{len(member_records)} records - PASS"
            )

    print("\nAll member report service tests passed!")


def main():
    app = create_app()

    with app.app_context():

        # Get report data.
        issued_books = get_issued_books_report()
        overdue_books = get_overdue_books_report()
        summary = get_report_summary()

        issued_ids = {transaction.transaction_no for transaction in issued_books}

        # Check that overdue records belong to issued records.
        assert all(
            transaction.transaction_no in issued_ids for transaction in overdue_books
        ), "Overdue report contains a transaction missing from issued report."

        # Check that every issued book is still unreturned.
        assert all(
            transaction.return_date is None for transaction in issued_books
        ), "Issued report contains a returned book."

        # Check that every overdue book is unreturned and past its due date.
        assert all(
            transaction.return_date is None and transaction.due_date < date.today()
            for transaction in overdue_books
        ), "Overdue report contains an invalid transaction."

        # Check summary counts.
        assert summary["total_issued"] == len(
            issued_books
        ), "Summary issued count does not match issued report."

        assert summary["total_overdue"] == len(
            overdue_books
        ), "Summary overdue count does not match overdue report."

        # Independently verify today's issue count.
        expected_issued_today = Transaction.query.filter(
            Transaction.issue_date == date.today()
        ).count()

        assert (
            summary["issued_today"] == expected_issued_today
        ), "Summary issued-today count is incorrect."

        print("All report service tests passed!")
        print(f"Currently issued books: {summary['total_issued']}")
        print(f"Overdue books: {summary['total_overdue']}")
        print(f"Books issued today: {summary['issued_today']}")
        test_member_reports()


if __name__ == "__main__":
    main()
