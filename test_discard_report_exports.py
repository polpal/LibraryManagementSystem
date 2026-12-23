import csv

from datetime import date
from io import StringIO
from pathlib import Path

from openpyxl import load_workbook

from app.models import (
    db,
    Book,
    BookDiscardRequest,
)

from app.services.discard_report_service import (
    DISCARD_REPORT_HEADERS,
    get_discard_register,
    generate_discard_report_csv,
    generate_discard_report_excel,
    generate_discard_report_pdf,
)

from test_discard_report_service import (
    app,
    check,
    initialize_test_data,
)


def prepare_multilingual_data():
    """Add multilingual content to isolated test records."""

    bengali_book = Book.query.filter_by(accession_no="TEST0001").one()

    bengali_book.book_name = "বাংলা সাহিত্যের ইতিহাস"
    bengali_book.author = "সুকুমার সেন"

    hindi_book = Book.query.filter_by(accession_no="TEST0002").one()

    hindi_book.book_name = "हिन्दी साहित्य का इतिहास"
    hindi_book.author = "रामचंद्र शुक्ल"

    english_book = Book.query.filter_by(accession_no="TEST0003").one()

    english_book.book_name = "Library & Information Science"

    formula_book = Book.query.filter_by(accession_no="TEST0004").one()

    formula_book.author = "=1+1"

    long_reason_request = BookDiscardRequest.query.filter_by(
        book_id=english_book.id,
        status="Approved",
    ).one()

    long_reason_request.reason = (
        "The book has suffered extensive physical damage. "
        "Several pages are missing, the binding is broken, "
        "and restoration is not economically feasible. "
    ) * 10

    long_reason_request.review_remarks = (
        "Discard approved after physical verification "
        "and examination by the competent authority. "
    ) * 5

    db.session.commit()
    db.session.remove()


def test_csv_export(records):

    csv_data = generate_discard_report_csv(records)

    rows = list(csv.reader(StringIO(csv_data)))

    check(
        rows[0] == list(DISCARD_REPORT_HEADERS),
        "CSV column headings correct",
    )

    check(
        len(rows) == 5,
        "CSV contains four approved records",
    )

    check(
        all(len(row) == 12 for row in rows),
        "CSV contains twelve columns",
    )

    records_by_accession = {row[1]: row for row in rows[1:]}

    check(
        records_by_accession["TEST0001"][2] == "বাংলা সাহিত্যের ইতিহাস",
        "CSV Bengali text preserved",
    )

    check(
        records_by_accession["TEST0002"][2] == "हिन्दी साहित्य का इतिहास",
        "CSV Hindi text preserved",
    )

    check(
        records_by_accession["TEST0004"][3] == "'=1+1",
        "CSV formula injection prevented",
    )

    check(
        records_by_accession["TEST0002"][9] == "20-12-2026 00:00:00",
        "CSV approval timestamp converted to IST",
    )

    check(
        records_by_accession["TEST0002"][10] == "AUTH/2026/002",
        "CSV authority reference preserved",
    )

    empty_rows = list(csv.reader(StringIO(generate_discard_report_csv([]))))

    check(
        empty_rows == [list(DISCARD_REPORT_HEADERS)],
        "Empty CSV contains correct headings",
    )


def test_excel_export(records):

    excel_file = generate_discard_report_excel(records)

    workbook = load_workbook(excel_file)

    try:

        worksheet = workbook.active

        check(
            worksheet.title == "Discard Register",
            "Excel worksheet name correct",
        )

        check(
            worksheet["A1"].value == "LIBRARY DISCARD REGISTER",
            "Excel report title correct",
        )

        check(
            worksheet["A2"].value == "Total Discarded Books: 4",
            "Excel summary correct",
        )

        check(
            [cell.value for cell in worksheet[4]] == list(DISCARD_REPORT_HEADERS),
            "Excel column headings correct",
        )

        check(
            worksheet.max_row == 8 and worksheet.max_column == 12,
            "Excel record and column counts correct",
        )

        records_by_accession = {
            row[1].value: row for row in worksheet.iter_rows(min_row=5)
        }

        check(
            records_by_accession["TEST0001"][2].value == "বাংলা সাহিত্যের ইতিহাস",
            "Excel Bengali text preserved",
        )

        check(
            records_by_accession["TEST0002"][2].value == "हिन्दी साहित्य का इतिहास",
            "Excel Hindi text preserved",
        )

        formula_cell = records_by_accession["TEST0004"][3]

        check(
            formula_cell.value == "=1+1" and formula_cell.data_type == "s",
            "Excel formula injection prevented",
        )

        check(
            worksheet.freeze_panes == "C5",
            "Excel freeze panes correct",
        )

        check(
            worksheet.auto_filter.ref == "A4:L8",
            "Excel auto filter range correct",
        )

        check(
            worksheet.page_setup.orientation == "landscape",
            "Excel print orientation correct",
        )

        check(
            str(worksheet.page_setup.paperSize) == str(worksheet.PAPERSIZE_A3),
            "Excel A3 print size correct",
            message=(
                f"Expected {worksheet.PAPERSIZE_A3!r}, "
                f"got {worksheet.page_setup.paperSize!r}"
            ),
        )

    finally:

        workbook.close()

    empty_workbook = load_workbook(generate_discard_report_excel([]))

    try:

        check(
            empty_workbook.active["A2"].value == "Total Discarded Books: 0"
            and empty_workbook.active.max_row == 4,
            "Empty Excel report generated correctly",
        )

    finally:

        empty_workbook.close()


def test_pdf_export(records):

    pdf_file = generate_discard_report_pdf(records)

    pdf_data = pdf_file.getvalue()

    check(
        pdf_data.startswith(b"%PDF-"),
        "Populated PDF signature correct",
    )

    check(
        pdf_data.rstrip().endswith(b"%%EOF"),
        "Populated PDF end marker present",
    )

    check(
        len(pdf_data) > 1000,
        "Populated multilingual PDF generated",
    )

    empty_pdf = generate_discard_report_pdf([])

    check(
        empty_pdf.getvalue().startswith(b"%PDF-"),
        "Empty PDF generated correctly",
    )

    filtered_records = get_discard_register(
        start_date=date(2026, 12, 20),
        end_date=date(2026, 12, 20),
    )

    filtered_pdf = generate_discard_report_pdf(
        filtered_records,
        start_date=date(2026, 12, 20),
        end_date=date(2026, 12, 20),
    )

    check(
        len(filtered_records) == 2 and filtered_pdf.getvalue().startswith(b"%PDF-"),
        "Filtered PDF generated correctly",
    )

    # Generate enough rows to exercise pagination.

    multipage_pdf = generate_discard_report_pdf(records * 30)

    check(
        multipage_pdf.getvalue().startswith(b"%PDF-"),
        "Large PDF generated without layout errors",
    )

    # Save sample PDFs for visual inspection.

    output_directory = Path("instance") / "test_exports"

    output_directory.mkdir(
        parents=True,
        exist_ok=True,
    )

    (output_directory / "discard_multilingual.pdf").write_bytes(pdf_data)

    (output_directory / "discard_filtered.pdf").write_bytes(filtered_pdf.getvalue())

    (output_directory / "discard_multipage.pdf").write_bytes(multipage_pdf.getvalue())

    print(f"\nSample PDFs saved to: {output_directory}")


def run_tests():

    initialize_test_data()

    prepare_multilingual_data()

    records = get_discard_register()

    print("\n--- CSV EXPORT TESTS ---\n")

    test_csv_export(records)

    print("\n--- EXCEL EXPORT TESTS ---\n")

    test_excel_export(records)

    print("\n--- PDF EXPORT TESTS ---\n")

    test_pdf_export(records)

    print("\n--- DATABASE INTEGRITY TESTS ---\n")

    check(
        Book.query.count() == 6 and BookDiscardRequest.query.count() == 6,
        "Database record counts preserved",
    )

    check(
        not db.session.new and not db.session.dirty and not db.session.deleted,
        "Export operations leave session clean",
    )

    print("\nAll discard report export tests passed.")


if __name__ == "__main__":

    with app.app_context():

        if (
            not app.testing
            or db.engine.url.get_backend_name() != "sqlite"
            or db.engine.url.database != ":memory:"
        ):

            raise RuntimeError("Tests must run on an in-memory SQLite database.")

        db.create_all()

        try:

            run_tests()

        finally:

            db.session.remove()
            db.engine.dispose()
