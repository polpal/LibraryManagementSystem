import csv
from io import StringIO, BytesIO
from datetime import datetime, time, timedelta, timezone

from sqlalchemy.orm import joinedload

from app.models.book import Book
from app.models.book_discard_request import BookDiscardRequest
from openpyxl import Workbook
from openpyxl.styles import (
    Font,
    PatternFill,
    Alignment,
    Border,
    Side,
)
from openpyxl.utils import get_column_letter
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A3, landscape
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import mm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
)

from app.services.report_service import (
    get_multilingual_font,
)

from app.vendor.banglapdf import (
    BanglaParagraph,
    bangla_style,
)

# Indian Standard Time.
IST = timezone(timedelta(hours=5, minutes=30))

DISCARD_REPORT_HEADERS = (
    "Serial No.",
    "Accession No.",
    "Book Name",
    "Author",
    "Previous Status",
    "Reason for Discard",
    "Requested By",
    "Request Date (IST)",
    "Approved By",
    "Approval Date (IST)",
    "Authority Reference",
    "Review Remarks",
)


def _get_discard_report_query():
    """Return approved discard requests with related records."""

    return BookDiscardRequest.query.options(
        joinedload(BookDiscardRequest.book),
        joinedload(BookDiscardRequest.requester),
        joinedload(BookDiscardRequest.reviewer),
    ).filter(BookDiscardRequest.status == "Approved")


def get_discard_register(
    start_date=None,
    end_date=None,
    accession_no=None,
    previous_status=None,
):
    """Return approved discard records with optional filters."""

    query = _get_discard_report_query()

    # Validate date range.
    if start_date and end_date and start_date > end_date:
        raise ValueError("Start date cannot be after end date.")

    # Filter by approval date.
    if start_date:

        start_datetime = (
            datetime.combine(
                start_date,
                time.min,
                tzinfo=IST,
            )
            .astimezone(timezone.utc)
            .replace(tzinfo=None)
        )

        query = query.filter(BookDiscardRequest.reviewed_at >= start_datetime)

    if end_date:

        end_datetime = (
            datetime.combine(
                end_date + timedelta(days=1),
                time.min,
                tzinfo=IST,
            )
            .astimezone(timezone.utc)
            .replace(tzinfo=None)
        )

        query = query.filter(BookDiscardRequest.reviewed_at < end_datetime)

    # Filter by accession number.
    if accession_no and accession_no.strip():

        query = query.filter(
            BookDiscardRequest.book.has(Book.accession_no == accession_no.strip())
        )

    # Filter by previous book status.
    if previous_status:

        if previous_status not in (
            "Damaged",
            "Lost",
            "Withdrawn",
        ):
            raise ValueError("Invalid previous book status.")

        query = query.filter(BookDiscardRequest.previous_status == previous_status)

    # Show latest approvals first.
    return query.order_by(
        BookDiscardRequest.reviewed_at.desc(),
        BookDiscardRequest.id.desc(),
    ).all()


def format_discard_datetime(value):
    """Convert a stored UTC datetime to formatted IST."""

    if value is None:
        return "-"

    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)

    return value.astimezone(IST).strftime("%d-%m-%Y %H:%M:%S")


def get_discard_report_rows(report_data):
    """Prepare common rows for discard register exports."""

    rows = []

    for record in report_data:

        rows.append(
            (
                record.book.serial_no,
                record.book.accession_no,
                record.book.book_name,
                record.book.author or "-",
                record.previous_status,
                record.reason,
                record.requester.username,
                format_discard_datetime(record.requested_at),
                (record.reviewer.username if record.reviewer else "-"),
                format_discard_datetime(record.reviewed_at),
                record.authority_reference or "-",
                record.review_remarks or "-",
            )
        )

    return rows


def _safe_csv_value(value):
    """Prevent spreadsheet formula injection in text cells."""

    if isinstance(value, str):

        if value.lstrip().startswith(("=", "+", "-", "@")) and value != "-":

            return "'" + value

        if value.startswith(("\t", "\r", "\n")):
            return "'" + value

    return value


def generate_discard_report_csv(report_data):
    """Generate discard register CSV content."""

    output = StringIO(newline="")

    writer = csv.writer(output)

    writer.writerow(DISCARD_REPORT_HEADERS)

    for row in get_discard_report_rows(report_data):

        writer.writerow([_safe_csv_value(value) for value in row])

    return output.getvalue()


def generate_discard_report_excel(report_data):
    """Generate a formatted discard register Excel workbook."""

    workbook = Workbook()

    worksheet = workbook.active
    worksheet.title = "Discard Register"

    headers = DISCARD_REPORT_HEADERS
    rows = get_discard_report_rows(report_data)

    total_columns = len(headers)

    # Report title.
    worksheet.merge_cells(
        start_row=1,
        start_column=1,
        end_row=1,
        end_column=total_columns,
    )

    title_cell = worksheet.cell(
        row=1,
        column=1,
        value="LIBRARY DISCARD REGISTER",
    )

    title_cell.font = Font(
        size=16,
        bold=True,
        color="FFFFFF",
    )

    title_cell.fill = PatternFill(
        fill_type="solid",
        fgColor="212529",
    )

    title_cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
    )

    worksheet.row_dimensions[1].height = 32

    # Report summary.
    worksheet.merge_cells(
        start_row=2,
        start_column=1,
        end_row=2,
        end_column=total_columns,
    )

    summary_cell = worksheet.cell(
        row=2,
        column=1,
        value=f"Total Discarded Books: {len(rows)}",
    )

    summary_cell.font = Font(
        bold=True,
        size=11,
    )

    summary_cell.alignment = Alignment(
        horizontal="center",
        vertical="center",
    )

    worksheet.row_dimensions[2].height = 24

    # Common cell border.
    thin_side = Side(
        style="thin",
        color="D1D5DB",
    )

    cell_border = Border(
        left=thin_side,
        right=thin_side,
        top=thin_side,
        bottom=thin_side,
    )

    # Column headings.
    header_row = 4

    for column_index, header in enumerate(
        headers,
        start=1,
    ):

        cell = worksheet.cell(
            row=header_row,
            column=column_index,
            value=header,
        )

        cell.font = Font(
            bold=True,
            color="FFFFFF",
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="343A40",
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

        cell.border = cell_border

    worksheet.row_dimensions[header_row].height = 30

    # Report data.
    for row_index, row in enumerate(
        rows,
        start=header_row + 1,
    ):

        for column_index, value in enumerate(
            row,
            start=1,
        ):

            cell = worksheet.cell(
                row=row_index,
                column=column_index,
                value=value,
            )

            # Store text explicitly as text.
            # Prevent spreadsheet formula injection.
            if isinstance(value, str):
                cell.data_type = "s"

            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )

            cell.border = cell_border

            # Alternate row background.
            if row_index % 2 == 0:

                cell.fill = PatternFill(
                    fill_type="solid",
                    fgColor="F2F2F2",
                )

        worksheet.row_dimensions[row_index].height = 45

    # Column widths.
    column_widths = (
        12,  # Serial No.
        18,  # Accession No.
        35,  # Book Name
        25,  # Author
        18,  # Previous Status
        45,  # Reason
        20,  # Requested By
        24,  # Request Date
        20,  # Approved By
        24,  # Approval Date
        30,  # Authority Reference
        40,  # Review Remarks
    )

    for column_index, width in enumerate(
        column_widths,
        start=1,
    ):

        column_letter = get_column_letter(column_index)

        worksheet.column_dimensions[column_letter].width = width

    # Keep headings and book identifiers visible.
    worksheet.freeze_panes = "C5"

    # Enable Excel column filters.
    last_column = get_column_letter(total_columns)

    worksheet.auto_filter.ref = (
        f"A{header_row}:" f"{last_column}{header_row + len(rows)}"
    )

    # Print settings.
    worksheet.page_setup.orientation = "landscape"
    worksheet.page_setup.paperSize = worksheet.PAPERSIZE_A3

    worksheet.page_setup.fitToWidth = 1
    worksheet.page_setup.fitToHeight = 0

    worksheet.sheet_properties.pageSetUpPr.fitToPage = True

    worksheet.print_title_rows = "1:4"

    # Save workbook in memory.
    output = BytesIO()

    workbook.save(output)

    output.seek(0)

    return output


def _create_discard_pdf_paragraph(value, base_style):
    """Create a paragraph using the appropriate multilingual font."""

    cell_text = str(value)

    cell_font = get_multilingual_font(cell_text)

    if cell_font == "Bangla":

        return BanglaParagraph(
            cell_text,
            bangla_style(
                fontSize=base_style.fontSize,
                leading=base_style.leading,
                textColor=base_style.textColor,
                alignment=base_style.alignment,
            ),
        )

    cell_style = ParagraphStyle(
        "DiscardMultilingualCell",
        parent=base_style,
        fontName=cell_font,
        shaping=1,
    )

    return Paragraph(
        escape(cell_text),
        cell_style,
    )


def generate_discard_report_pdf(
    report_data,
    start_date=None,
    end_date=None,
    accession_no=None,
    previous_status=None,
):
    """Generate a multilingual discard register PDF."""

    output = BytesIO()

    page_size = landscape(A3)

    document = SimpleDocTemplate(
        output,
        pagesize=page_size,
        leftMargin=12 * mm,
        rightMargin=12 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
        title="Library Discard Register",
    )

    elements = []

    rows = get_discard_report_rows(report_data)

    # -------------------------------------------------
    # Report styles
    # -------------------------------------------------

    title_style = ParagraphStyle(
        "DiscardTitle",
        fontName="NotoSans",
        fontSize=20,
        leading=26,
        alignment=1,
        textColor=colors.HexColor("#212529"),
    )

    information_style = ParagraphStyle(
        "DiscardInformation",
        fontName="NotoSans",
        fontSize=10,
        leading=15,
        alignment=1,
    )

    header_style = ParagraphStyle(
        "DiscardHeader",
        fontName="NotoSans",
        fontSize=8,
        leading=11,
        alignment=1,
        textColor=colors.white,
    )

    body_style = ParagraphStyle(
        "DiscardBody",
        fontName="NotoSans",
        fontSize=8,
        leading=11,
        alignment=1,
        wordWrap="CJK",
    )

    left_style = ParagraphStyle(
        "DiscardBodyLeft",
        parent=body_style,
        alignment=0,
    )

    # -------------------------------------------------
    # Report title
    # -------------------------------------------------

    elements.append(
        Paragraph(
            "LIBRARY DISCARD REGISTER",
            title_style,
        )
    )

    elements.append(Spacer(1, 4 * mm))

    # -------------------------------------------------
    # Applied filters
    # -------------------------------------------------

    if start_date and end_date:

        approval_period = (
            f"{start_date.strftime('%d-%m-%Y')} " f"to {end_date.strftime('%d-%m-%Y')}"
        )

    elif start_date:

        approval_period = f"From {start_date.strftime('%d-%m-%Y')}"

    elif end_date:

        approval_period = f"Up to {end_date.strftime('%d-%m-%Y')}"

    else:

        approval_period = "All Dates"

    filter_information = f"Approval Period (IST): {approval_period}"

    elements.append(
        Paragraph(
            filter_information,
            information_style,
        )
    )

    elements.append(
        _create_discard_pdf_paragraph(
            f"Accession No.: {accession_no or 'All'}",
            information_style,
        )
    )

    elements.append(
        Paragraph(
            f"Previous Status: " f"{escape(previous_status or 'All')}",
            information_style,
        )
    )

    elements.append(
        Paragraph(
            f"Total Discarded Books: {len(rows)}",
            information_style,
        )
    )

    elements.append(Spacer(1, 6 * mm))

    # -------------------------------------------------
    # Table headings
    # -------------------------------------------------

    headers = DISCARD_REPORT_HEADERS

    table_data = [[Paragraph(header, header_style) for header in headers]]

    # -------------------------------------------------
    # Table records
    # -------------------------------------------------

    if rows:

        for row in rows:

            formatted_row = []

            for index, value in enumerate(row):

                cell_style = left_style if index in (2, 3, 5, 10, 11) else body_style

                formatted_row.append(
                    _create_discard_pdf_paragraph(
                        value,
                        cell_style,
                    )
                )

            table_data.append(formatted_row)

    else:

        table_data.append(
            [
                Paragraph(
                    "No approved discard records found.",
                    body_style,
                )
            ]
            + [""] * (len(headers) - 1)
        )

    # -------------------------------------------------
    # Column widths
    # -------------------------------------------------

    available_width = document.width - 12

    column_ratios = (
        0.045,  # Serial No.
        0.070,  # Accession No.
        0.120,  # Book Name
        0.090,  # Author
        0.065,  # Previous Status
        0.130,  # Reason for Discard
        0.070,  # Requested By
        0.090,  # Request Date
        0.070,  # Approved By
        0.090,  # Approval Date
        0.080,  # Authority Reference
        0.080,  # Review Remarks
    )

    total_ratio = sum(column_ratios)

    column_widths = [available_width * ratio / total_ratio for ratio in column_ratios]

    # -------------------------------------------------
    # Create table
    # -------------------------------------------------

    report_table = Table(
        table_data,
        colWidths=column_widths,
        repeatRows=1,
        hAlign="CENTER",
        splitInRow=1,
    )

    table_commands = [
        (
            "BACKGROUND",
            (0, 0),
            (-1, 0),
            colors.HexColor("#343A40"),
        ),
        (
            "GRID",
            (0, 0),
            (-1, -1),
            0.4,
            colors.HexColor("#ADB5BD"),
        ),
        (
            "VALIGN",
            (0, 0),
            (-1, -1),
            "TOP",
        ),
        (
            "LEFTPADDING",
            (0, 0),
            (-1, -1),
            4,
        ),
        (
            "RIGHTPADDING",
            (0, 0),
            (-1, -1),
            4,
        ),
        (
            "TOPPADDING",
            (0, 0),
            (-1, -1),
            6,
        ),
        (
            "BOTTOMPADDING",
            (0, 0),
            (-1, -1),
            6,
        ),
        (
            "ROWBACKGROUNDS",
            (0, 1),
            (-1, -1),
            [
                colors.white,
                colors.HexColor("#F2F2F2"),
            ],
        ),
    ]

    if not rows:

        table_commands.append(("SPAN", (0, 1), (-1, 1)))

    report_table.setStyle(TableStyle(table_commands))

    elements.append(report_table)

    # -------------------------------------------------
    # Page footer
    # -------------------------------------------------

    def add_page_footer(canvas, document):

        canvas.saveState()

        canvas.setFont("NotoSans", 8)

        canvas.setFillColor(colors.HexColor("#6C757D"))

        canvas.drawString(
            12 * mm,
            8 * mm,
            "Library Management System",
        )

        canvas.drawCentredString(
            page_size[0] / 2,
            8 * mm,
            "All timestamps are in IST",
        )

        canvas.drawRightString(
            page_size[0] - 12 * mm,
            8 * mm,
            f"Page {document.page}",
        )

        canvas.restoreState()

    # -------------------------------------------------
    # Generate PDF
    # -------------------------------------------------

    document.build(
        elements,
        onFirstPage=add_page_footer,
        onLaterPages=add_page_footer,
    )

    output.seek(0)

    return output
