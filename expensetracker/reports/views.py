<<<<<<< HEAD
"""Read-only reports over transaction models owned by the other applications."""

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from io import BytesIO
from zipfile import ZIP_DEFLATED, ZipFile
from xml.etree import ElementTree

from django.apps import apps
from django.core.exceptions import FieldDoesNotExist
from django.core.paginator import Paginator
from django.db.models import Sum
from django.http import Http404, HttpResponse
from django.shortcuts import render
from django.utils import timezone

from .forms import CategoryReportForm, ExpenseFilterForm, MonthlyReportForm


@dataclass(frozen=True)
class TransactionSource:
    model: type
    amount_field: str
    date_field: str
    description_field: str | None = None
    category_field: str | None = None


def _find_field(model, candidates):
    for candidate in candidates:
        try:
            return model._meta.get_field(candidate)
        except FieldDoesNotExist:
            continue
    return None


def _get_source(app_label, model_name, *, include_category=False):
    """Find a source model only when its owning app is installed and has the expected fields."""
    if not apps.is_installed(app_label):
        return None, f"The {app_label} app is not installed yet."

    try:
        model = apps.get_model(app_label, model_name)
    except LookupError:
        return None, f"The {app_label}.{model_name} model is not available yet."

    amount = _find_field(model, ("amount", "total_amount"))
    date_field = _find_field(
        model,
        ("date", "expense_date", "income_date", "transaction_date"),
    )
    if amount is None or date_field is None:
        return (
            None,
            f"The {app_label}.{model_name} model needs an amount and date field "
            "to appear in reports.",
        )

    description = _find_field(model, ("description", "title", "notes"))
    category = _find_field(model, ("category",)) if include_category else None
    return (
        TransactionSource(
            model=model,
            amount_field=amount.name,
            date_field=date_field.name,
            description_field=description.name if description else None,
            category_field=category.name if category else None,
        ),
        "",
    )


def _sources():
    expense, expense_message = _get_source("expense", "Expense", include_category=True)
    income, income_message = _get_source("income", "Income")
    return expense, expense_message, income, income_message


def _total(source, queryset=None):
    if source is None:
        return Decimal("0")
    queryset = queryset if queryset is not None else source.model.objects.all()
    value = queryset.aggregate(total=Sum(source.amount_field))["total"]
    return value if value is not None else Decimal("0")


def _count(source, queryset=None):
    if source is None:
        return 0
    queryset = queryset if queryset is not None else source.model.objects.all()
    return queryset.count()


def _category_label(source, value):
    if value is None:
        return ""
    field = source.model._meta.get_field(source.category_field)
    if field.is_relation:
        related = field.related_model.objects.filter(pk=value).first()
        if related is None:
            return str(value)
        for candidate in ("name", "title", "label"):
            if hasattr(related, candidate):
                return str(getattr(related, candidate))
        return str(related)

    for choice_value, label in field.choices or ():
        if str(choice_value) == str(value):
            return str(label)
    return str(value)


def _category_choices(source):
    if source is None or source.category_field is None:
        return []

    field = source.model._meta.get_field(source.category_field)
    values = (
        source.model.objects.order_by()
        .values_list(field.attname, flat=True)
        .distinct()
    )
    return [
        (str(value), _category_label(source, value))
        for value in values
        if value is not None
    ]


def _filtered_expenses(source, cleaned_data):
    queryset = source.model.objects.all()
    date_field = source.model._meta.get_field(source.date_field)
    date_lookup = (
        f"{source.date_field}__date"
        if date_field.get_internal_type() == "DateTimeField"
        else source.date_field
    )
    if cleaned_data.get("start_date"):
        queryset = queryset.filter(
            **{f"{date_lookup}__gte": cleaned_data["start_date"]}
        )
    if cleaned_data.get("end_date"):
        queryset = queryset.filter(
            **{f"{date_lookup}__lte": cleaned_data["end_date"]}
        )
    if cleaned_data.get("category") and source.category_field:
        field = source.model._meta.get_field(source.category_field)
        category_value = cleaned_data["category"]
        if field.is_relation:
            category_value = int(category_value)
        queryset = queryset.filter(**{field.attname: category_value})
    if cleaned_data.get("search") and source.description_field:
        queryset = queryset.filter(
            **{f"{source.description_field}__icontains": cleaned_data["search"]}
        )
    return queryset.order_by(f"-{source.date_field}")


def _entry(source, item):
    category = ""
    if source.category_field:
        field = source.model._meta.get_field(source.category_field)
        category = _category_label(source, getattr(item, field.attname))

    description = (
        getattr(item, source.description_field, "")
        if source.description_field
        else ""
    )
    return {
        "date": getattr(item, source.date_field),
        "description": description,
        "category": category,
        "amount": getattr(item, source.amount_field),
    }


def _export_response(request, title, headers, rows, filename):
    export_format = request.GET.get("format")
    if export_format not in {"pdf", "xlsx"}:
        return None

    if export_format == "xlsx":
        content = _create_xlsx([headers, *rows])
        content_type = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        extension = "xlsx"
    else:
        content = _create_pdf(title, [headers, *rows])
        content_type = "application/pdf"
        extension = "pdf"

    response = HttpResponse(content, content_type=content_type)
    response["Content-Disposition"] = f'attachment; filename="{filename}.{extension}"'
    return response


def _excel_column(number):
    result = ""
    while number:
        number, remainder = divmod(number - 1, 26)
        result = chr(65 + remainder) + result
    return result


def _create_xlsx(rows):
    """Create a small valid XLSX workbook without requiring an export package."""
    namespace = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    relationships = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
    ElementTree.register_namespace("", namespace)
    ElementTree.register_namespace("r", relationships)

    worksheet = ElementTree.Element(f"{{{namespace}}}worksheet")
    sheet_data = ElementTree.SubElement(worksheet, f"{{{namespace}}}sheetData")
    for row_number, values in enumerate(rows, start=1):
        row_element = ElementTree.SubElement(
            sheet_data,
            f"{{{namespace}}}row",
            {"r": str(row_number)},
        )
        for column_number, value in enumerate(values, start=1):
            cell = ElementTree.SubElement(
                row_element,
                f"{{{namespace}}}c",
                {"r": f"{_excel_column(column_number)}{row_number}"},
            )
            if isinstance(value, (int, float, Decimal)) and not isinstance(value, bool):
                ElementTree.SubElement(cell, f"{{{namespace}}}v").text = str(value)
            else:
                cell.set("t", "inlineStr")
                inline = ElementTree.SubElement(cell, f"{{{namespace}}}is")
                ElementTree.SubElement(inline, f"{{{namespace}}}t").text = str(value or "")

    workbook = ElementTree.Element(f"{{{namespace}}}workbook")
    sheets = ElementTree.SubElement(workbook, f"{{{namespace}}}sheets")
    ElementTree.SubElement(
        sheets,
        f"{{{namespace}}}sheet",
        {"name": "Report", "sheetId": "1", f"{{{relationships}}}id": "rId1"},
    )

    package_files = {
        "[Content_Types].xml": (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            "</Types>"
        ),
        "_rels/.rels": (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>"
        ),
        "xl/_rels/workbook.xml.rels": (
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            "</Relationships>"
        ),
        "xl/workbook.xml": ElementTree.tostring(
            workbook,
            encoding="utf-8",
            xml_declaration=True,
        ),
        "xl/worksheets/sheet1.xml": ElementTree.tostring(
            worksheet,
            encoding="utf-8",
            xml_declaration=True,
        ),
    }
    buffer = BytesIO()
    with ZipFile(buffer, "w", ZIP_DEFLATED) as workbook_file:
        for name, content in package_files.items():
            workbook_file.writestr(name, content)
    return buffer.getvalue()


def _pdf_text(value):
    text = str(value or "")
    text = "".join(character if character.isprintable() else " " for character in text)
    text = text.encode("ascii", "replace").decode("ascii")
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def _create_pdf(title, rows):
    """Create a plain, printable multi-page PDF using only the standard library."""
    lines = [title, ""]
    lines.extend(" | ".join(str(value) for value in row) for row in rows)
    page_lines = [lines[index : index + 48] for index in range(0, len(lines), 48)] or [[]]

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"",  # Filled with the page tree after the page object numbers are known.
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
    ]
    page_references = []
    for page_number, page in enumerate(page_lines):
        page_object_number = 4 + page_number * 2
        content_object_number = page_object_number + 1
        page_references.append(f"{page_object_number} 0 R")

        commands = ["BT", "/F1 9 Tf", "48 750 Td", "12 TL"]
        for line in page:
            commands.append(f"({_pdf_text(line[:150])}) Tj")
            commands.append("T*")
        commands.append("ET")
        stream = "\n".join(commands).encode("ascii")
        objects.append(
            (
                f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
                f"/Resources << /Font << /F1 3 0 R >> >> "
                f"/Contents {content_object_number} 0 R >>"
            ).encode("ascii")
        )
        objects.append(
            f"<< /Length {len(stream)} >>\nstream\n".encode("ascii")
            + stream
            + b"\nendstream"
        )

    objects[1] = (
        f"<< /Type /Pages /Kids [{' '.join(page_references)}] "
        f"/Count {len(page_references)} >>"
    ).encode("ascii")

    output = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for object_number, content in enumerate(objects, start=1):
        offsets.append(len(output))
        output.extend(f"{object_number} 0 obj\n".encode("ascii"))
        output.extend(content)
        output.extend(b"\nendobj\n")

    xref_offset = len(output)
    output.extend(f"xref\n0 {len(offsets)}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for offset in offsets[1:]:
        output.extend(f"{offset:010d} 00000 n \n".encode("ascii"))
    output.extend(
        (
            f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\n"
            f"startxref\n{xref_offset}\n%%EOF"
        ).encode("ascii")
    )
    return bytes(output)


def dashboard(request):
    expense, expense_message, income, income_message = _sources()
    total_expenses = _total(expense)
    total_income = _total(income)
    balance = total_income - total_expenses
    rows = [
        ["Total expenses", total_expenses],
        ["Total income", total_income],
        ["Balance", balance],
    ]
    if expense_message:
        rows.append(["Expense data status", expense_message])
    if income_message:
        rows.append(["Income data status", income_message])
    exported = _export_response(
        request,
        "Reports dashboard",
        ["Summary", "Amount"],
        rows,
        "reports-dashboard",
    )
    if exported:
        return exported

    return render(
        request,
        "reports/dashboard.html",
        {
            "total_expenses": total_expenses,
            "total_income": total_income,
            "balance": balance,
            "expense_message": expense_message,
            "income_message": income_message,
            "expense_count": _count(expense),
            "income_count": _count(income),
        },
    )


def expense_report(request):
    expense, expense_message, _, _ = _sources()
    categories = _category_choices(expense)
    form = ExpenseFilterForm(request.GET or None, categories=categories)
    queryset = expense.model.objects.none() if expense else []
    entries = []

    if form.is_valid() and expense:
        queryset = _filtered_expenses(expense, form.cleaned_data)
        if request.GET.get("format") in {"pdf", "xlsx"}:
            export_rows = []
            for item in queryset:
                entry = _entry(expense, item)
                export_rows.append(
                    [
                        entry["date"],
                        entry["description"],
                        entry["category"],
                        entry["amount"],
                    ]
                )
            exported = _export_response(
                request,
                "All expenses report",
                ["Date", "Description", "Category", "Amount"],
                export_rows,
                "expenses-report",
            )
            if exported:
                return exported

        page = Paginator(queryset, 25).get_page(request.GET.get("page"))
        entries = [_entry(expense, item) for item in page.object_list]
    else:
        page = None
        if form.is_valid():
            exported = _export_response(
                request,
                "All expenses report",
                ["Date", "Description", "Category", "Amount"],
                [["Data unavailable", expense_message, "", ""]],
                "expenses-report",
            )
            if exported:
                return exported

    return render(
        request,
        "reports/expense_report.html",
        {
            "form": form,
            "entries": entries,
            "page": page,
            "expense_message": expense_message,
        },
    )
=======
from calendar import month_name
from decimal import Decimal
from io import BytesIO
from xml.sax.saxutils import escape

from django.core.paginator import Paginator
from django.db.models import Sum
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import render
from django.utils import timezone
from django.utils.text import slugify

from .forms import CategoryReportForm, ExpenseFilterForm, MonthlyReportForm
from .models import Expense, Income


ZERO = Decimal('0.00')


def _money_total(queryset, field='amount'):
    """Return a Decimal total, including zero when there are no records."""
    return queryset.aggregate(total=Sum(field))['total'] or ZERO


def _export_response(request, title, summaries, headers, rows):
    """Build a PDF or Excel response for the current report data."""
    export_format = request.GET.get('format', '').lower()
    if export_format not in ('pdf', 'xlsx'):
        return HttpResponseBadRequest('Choose a supported export format: pdf or xlsx.')

    filename = slugify(title) or 'report'
    if export_format == 'xlsx':
        from openpyxl import Workbook
        from openpyxl.styles import Font, PatternFill

        workbook = Workbook()
        sheet = workbook.active
        sheet.title = 'Report'
        sheet.append([title])
        sheet['A1'].font = Font(bold=True, size=16, color='FFFFFF')
        sheet['A1'].fill = PatternFill('solid', fgColor='243B53')
        for label, value in summaries:
            sheet.append([label, value])
        sheet.append([])
        sheet.append(headers)
        header_row = sheet.max_row
        for cell in sheet[header_row]:
            cell.font = Font(bold=True, color='FFFFFF')
            cell.fill = PatternFill('solid', fgColor='167D78')
        for row in rows:
            sheet.append(list(row))
        sheet.freeze_panes = f'A{header_row + 1}'
        sheet.auto_filter.ref = f'A{header_row}:{chr(64 + len(headers))}{sheet.max_row}'
        for column in sheet.columns:
            width = max(len(str(cell.value or '')) for cell in column)
            sheet.column_dimensions[column[0].column_letter].width = min(width + 3, 42)

        output = BytesIO()
        workbook.save(output)
        response = HttpResponse(
            output.getvalue(),
            content_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )
        response['Content-Disposition'] = f'attachment; filename="{filename}.xlsx"'
        return response

    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

    output = BytesIO()
    document = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        rightMargin=32,
        leftMargin=32,
        topMargin=32,
        bottomMargin=32,
    )
    styles = getSampleStyleSheet()
    content = [Paragraph(escape(str(title)), styles['Title']), Spacer(1, 12)]
    if summaries:
        summary_table = Table([[label, value] for label, value in summaries])
        summary_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (0, -1), colors.HexColor('#e8f4f3')),
            ('TEXTCOLOR', (0, 0), (-1, -1), colors.HexColor('#243b53')),
            ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#d9e2ec')),
            ('PADDING', (0, 0), (-1, -1), 7),
        ]))
        content.extend([summary_table, Spacer(1, 14)])
    table_data = [headers] + [[str(value) for value in row] for row in rows]
    report_table = Table(table_data, repeatRows=1)
    report_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#167d78')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('GRID', (0, 0), (-1, -1), 0.4, colors.HexColor('#d9e2ec')),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor('#f5f8fa')]),
        ('PADDING', (0, 0), (-1, -1), 6),
    ]))
    content.append(report_table)
    document.build(content)
    response = HttpResponse(output.getvalue(), content_type='application/pdf')
    response['Content-Disposition'] = f'attachment; filename="{filename}.pdf"'
    return response


def dashboard(request):
    expenses = Expense.objects.select_related('category').all()
    income = Income.objects.all()
    total_expense = _money_total(expenses)
    total_income = _money_total(income)
    balance = total_income - total_expense
    summaries = [
        ('Total expense', total_expense),
        ('Total income', total_income),
        ('Balance', balance),
    ]
    if 'format' in request.GET:
        return _export_response(
            request,
            'Reports dashboard',
            summaries,
            ('Metric', 'Amount'),
            summaries,
        )
    context = {
        'total_expense': total_expense,
        'total_income': total_income,
        'balance': balance,
        'recent_expenses': expenses[:5],
        'recent_income': income[:5],
    }
    return render(request, 'reports/dashboard.html', context)


def _filtered_expenses(form):
    expenses = Expense.objects.select_related('category').all()
    if not form.is_valid():
        return expenses.none()
    data = form.cleaned_data
    if data.get('start_date'):
        expenses = expenses.filter(date__gte=data['start_date'])
    if data.get('end_date'):
        expenses = expenses.filter(date__lte=data['end_date'])
    if data.get('category'):
        expenses = expenses.filter(category=data['category'])
    if data.get('search'):
        expenses = expenses.filter(description__icontains=data['search'])
    return expenses


def expense_report(request):
    form = ExpenseFilterForm(request.GET or None)
    expenses = _filtered_expenses(form)
    total = _money_total(expenses)
    if 'format' in request.GET:
        if not form.is_valid():
            return HttpResponseBadRequest('Correct the filters before downloading this report.')
        return _export_response(
            request,
            'All expenses report',
            [('Matching expenses', expenses.count()), ('Total amount', total)],
            ('Date', 'Description', 'Category', 'Amount'),
            [
                (expense.date, expense.description, expense.category.name, expense.amount)
                for expense in expenses
            ],
        )
    page = Paginator(expenses, 25).get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)
    if page.has_previous():
        query_params['page'] = page.previous_page_number()
        previous_page_url = f'{request.path}?{query_params.urlencode()}'
    else:
        previous_page_url = ''
    if page.has_next():
        query_params['page'] = page.next_page_number()
        next_page_url = f'{request.path}?{query_params.urlencode()}'
    else:
        next_page_url = ''
    return render(request, 'reports/expense_report.html', {
        'form': form,
        'page_obj': page,
        'total': total,
        'result_count': expenses.count(),
        'previous_page_url': previous_page_url,
        'next_page_url': next_page_url,
    })


def _monthly_data(month, year):
    """Combine expense and income totals by day for the selected month."""
    expenses = (
        Expense.objects.filter(date__year=year, date__month=month)
        .values('date')
        .annotate(total=Sum('amount'))
    )
    incomes = (
        Income.objects.filter(date__year=year, date__month=month)
        .values('date')
        .annotate(total=Sum('amount'))
    )
    daily = {}
    for row in expenses:
        daily[row['date']] = {'expense': row['total'] or ZERO, 'income': ZERO}
    for row in incomes:
        daily.setdefault(row['date'], {'expense': ZERO, 'income': ZERO})['income'] = row['total'] or ZERO
    rows = [
        (day, values['expense'], values['income'], values['income'] - values['expense'])
        for day, values in sorted(daily.items())
    ]
    return rows
>>>>>>> eeadab6 (report module completed)


def monthly_report(request):
    today = timezone.localdate()
<<<<<<< HEAD
    defaults = {"month": today.month, "year": today.year}
    expense, expense_message, income, income_message = _sources()
    form = MonthlyReportForm(request.GET or None, initial=defaults)

    expense_queryset = expense.model.objects.none() if expense else None
    income_queryset = income.model.objects.none() if income else None
    if form.is_valid():
        if expense:
            filters = {
                f"{expense.date_field}__year": form.cleaned_data["year"],
                f"{expense.date_field}__month": form.cleaned_data["month"],
            }
            expense_queryset = expense.model.objects.filter(**filters)
        if income:
            income_queryset = income.model.objects.filter(
                **{
                    f"{income.date_field}__year": form.cleaned_data["year"],
                    f"{income.date_field}__month": form.cleaned_data["month"],
                }
            )

    total_expenses = _total(expense, expense_queryset)
    total_income = _total(income, income_queryset)
    balance = total_income - total_expenses
    selected_month = (
        date(form.cleaned_data["year"], form.cleaned_data["month"], 1)
        if form.is_valid()
        else today.replace(day=1)
    )
    period_label = selected_month.strftime("%B %Y")
    if form.is_valid():
        exported = _export_response(
            request,
            "Monthly report",
            ["Month", "Total expenses", "Total income", "Balance"],
            [[period_label, total_expenses, total_income, balance]],
            "monthly-report",
        )
        if exported:
            return exported

    return render(
        request,
        "reports/monthly_report.html",
        {
            "form": form,
            "period_label": period_label,
            "total_expenses": total_expenses,
            "total_income": total_income,
            "balance": balance,
            "expense_message": expense_message,
            "income_message": income_message,
        },
    )


def category_report(request):
    expense, expense_message, _, _ = _sources()
    categories = _category_choices(expense)
    form = CategoryReportForm(request.GET or None, categories=categories)
    total = Decimal("0")
    count = 0
    result_category = ""

    if form.is_valid() and expense and form.cleaned_data.get("category"):
        field = expense.model._meta.get_field(expense.category_field)
        category_value = form.cleaned_data["category"]
        if field.is_relation:
            category_value = int(category_value)
        queryset = expense.model.objects.filter(**{field.attname: category_value})
        total = _total(expense, queryset)
        count = _count(expense, queryset)
        result_category = _category_label(expense, category_value)

    rows = [[result_category or "Selected category", count, total]]
    if form.is_valid() and (result_category or expense is None):
        exported = _export_response(
            request,
            "Category report",
            ["Category", "Transactions", "Total"],
            rows,
            "category-report",
        )
        if exported:
            return exported

    return render(
        request,
        "reports/category_report.html",
        {
            "form": form,
            "result_category": result_category,
            "total": total,
            "count": count,
            "expense_message": expense_message,
        },
    )


def download_report(request, report_type):
    if report_type != "dashboard":
        raise Http404("Unknown report type.")

    request_format = request.GET.get("format")
    if request_format not in {"pdf", "xlsx"}:
        raise Http404("Choose PDF or Excel format.")

    return dashboard(request)
=======
    form = MonthlyReportForm(request.GET or None, initial={
        'month': today.month,
        'year': today.year,
    })
    if form.is_bound:
        valid = form.is_valid()
    else:
        valid = form.is_valid()
    month = form.cleaned_data['month'] if valid else today.month
    year = form.cleaned_data['year'] if valid else today.year
    if 'format' in request.GET and not valid:
        return HttpResponseBadRequest('Choose a valid month and year before downloading this report.')
    rows = _monthly_data(month, year) if valid or not form.is_bound else []
    total_expense = sum((row[1] for row in rows), ZERO)
    total_income = sum((row[2] for row in rows), ZERO)
    summaries = [
        ('Month', f'{month_name[month]} {year}'),
        ('Total expense', total_expense),
        ('Total income', total_income),
        ('Balance', total_income - total_expense),
    ]
    if 'format' in request.GET and valid:
        return _export_response(
            request,
            f'Monthly report {month_name[month]} {year}',
            summaries,
            ('Date', 'Expense', 'Income', 'Balance'),
            rows,
        )
    return render(request, 'reports/monthly_report.html', {
        'form': form,
        'report_month': month_name[month],
        'report_year': year,
        'rows': rows,
        'total_expense': total_expense,
        'total_income': total_income,
        'balance': total_income - total_expense,
    })


def category_report(request):
    form = CategoryReportForm(request.GET or None)
    valid = form.is_valid() if form.is_bound else False
    category = form.cleaned_data['category'] if valid else None
    expenses = (
        Expense.objects.filter(category=category).select_related('category')
        if category else Expense.objects.none()
    )
    total = _money_total(expenses)
    if 'format' in request.GET:
        if not valid:
            return HttpResponseBadRequest('Choose a valid category before downloading.')
        return _export_response(
            request,
            f'{category.name} category report',
            [('Category', category.name), ('Total amount', total), ('Expenses', expenses.count())],
            ('Date', 'Description', 'Amount'),
            [(expense.date, expense.description, expense.amount) for expense in expenses],
        )
    return render(request, 'reports/category_report.html', {
        'form': form,
        'category': category,
        'expenses': expenses,
        'total': total,
        'result_count': expenses.count(),
    })
>>>>>>> eeadab6 (report module completed)
