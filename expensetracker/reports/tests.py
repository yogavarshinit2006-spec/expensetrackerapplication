from datetime import date
from decimal import Decimal
<<<<<<< HEAD
from io import BytesIO
from unittest.mock import patch
from xml.etree import ElementTree
from zipfile import ZipFile

from django.db import models
from django.test import TestCase
from django.urls import reverse

from .views import TransactionSource, _create_pdf, _create_xlsx


class SampleExpense(models.Model):
    date = models.DateField()
    description = models.CharField(max_length=100)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    category = models.CharField(max_length=30)

    class Meta:
        app_label = "reports"
        db_table = "reports_test_expense"


class SampleIncome(models.Model):
    date = models.DateField()
    amount = models.DecimalField(max_digits=10, decimal_places=2)

    class Meta:
        app_label = "reports"
        db_table = "reports_test_income"


class ReportsPageTests(TestCase):
    def test_report_pages_render_without_transaction_apps(self):
        for route_name in (
            "reports:dashboard",
            "reports:expense_report",
            "reports:monthly_report",
            "reports:category_report",
        ):
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name))
                self.assertEqual(response.status_code, 200)

    def test_dashboard_exports_pdf_and_excel(self):
        for export_format, expected_type, signature in (
            ("pdf", "application/pdf", b"%PDF-1.4"),
            (
                "xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                b"PK",
            ),
        ):
            with self.subTest(format=export_format):
                response = self.client.get(
                    reverse("reports:download_report", args=("dashboard",)),
                    {"format": export_format},
                )
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response["Content-Type"], expected_type)
                self.assertTrue(response.content.startswith(signature))

    def test_each_report_can_be_downloaded_without_source_data(self):
        test_cases = (
            ("reports:expense_report", {"format": "pdf"}, "application/pdf"),
            (
                "reports:monthly_report",
                {"month": "1", "year": "2026", "format": "xlsx"},
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            ),
            ("reports:category_report", {"category": "", "format": "pdf"}, "application/pdf"),
        )
        for route_name, query, expected_type in test_cases:
            with self.subTest(route=route_name):
                response = self.client.get(reverse(route_name), query)
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response["Content-Type"], expected_type)

    def test_exports_are_valid_container_formats(self):
        pdf = _create_pdf("Test report", [["Column"], ["value"]])
        xlsx = _create_xlsx([["Column"], ["value"]])
        self.assertIn(b"%%EOF", pdf)
        self.assertTrue(xlsx.startswith(b"PK\x03\x04"))
        with ZipFile(BytesIO(xlsx)) as workbook:
            self.assertIsNone(workbook.testzip())
            self.assertIn("xl/worksheets/sheet1.xml", workbook.namelist())
            ElementTree.fromstring(workbook.read("xl/workbook.xml"))
            ElementTree.fromstring(workbook.read("xl/worksheets/sheet1.xml"))


class ReportsWithTransactionSourcesTests(TestCase):
    def setUp(self):
        self.expense_source = TransactionSource(
            model=SampleExpense,
            amount_field="amount",
            date_field="date",
            description_field="description",
            category_field="category",
        )
        self.income_source = TransactionSource(
            model=SampleIncome,
            amount_field="amount",
            date_field="date",
        )
        self.source_patch = patch(
            "reports.views._sources",
            return_value=(self.expense_source, "", self.income_source, ""),
        )
        self.source_patch.start()
        self.addCleanup(self.source_patch.stop)

    def test_expense_filters_apply_date_category_and_description(self):
        matching = SampleExpense.objects.create(
            date=date(2026, 3, 10),
            description="Coffee with team",
            category="Food",
            amount=Decimal("8.50"),
        )
        SampleExpense.objects.create(
            date=date(2026, 3, 10),
            description="Coffee machine",
            category="Home",
            amount=Decimal("40.00"),
        )
        SampleExpense.objects.create(
            date=date(2026, 4, 10),
            description="Coffee outside date range",
            category="Food",
            amount=Decimal("6.00"),
        )

        response = self.client.get(
            reverse("reports:expense_report"),
            {
                "start_date": "2026-03-01",
                "end_date": "2026-03-31",
                "category": "Food",
                "search": "team",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual([entry["description"] for entry in response.context["entries"]], [matching.description])

    def test_category_report_totals_selected_category(self):
        SampleExpense.objects.create(
            date=date(2026, 3, 10),
            description="Lunch",
            category="Food",
            amount=Decimal("12.00"),
        )
        SampleExpense.objects.create(
            date=date(2026, 3, 11),
            description="Dinner",
            category="Food",
            amount=Decimal("18.00"),
        )
        SampleExpense.objects.create(
            date=date(2026, 3, 12),
            description="Bus",
            category="Travel",
            amount=Decimal("4.00"),
        )

        response = self.client.get(reverse("reports:category_report"), {"category": "Food"})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["count"], 2)
        self.assertEqual(response.context["total"], Decimal("30.00"))

    def test_monthly_report_aggregates_expenses_and_income(self):
        SampleExpense.objects.create(
            date=date(2026, 3, 10),
            description="Lunch",
            category="Food",
            amount=Decimal("12.00"),
        )
        SampleIncome.objects.create(date=date(2026, 3, 20), amount=Decimal("100.00"))
        SampleIncome.objects.create(date=date(2026, 4, 20), amount=Decimal("50.00"))

        response = self.client.get(
            reverse("reports:monthly_report"),
            {"month": "3", "year": "2026"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["total_expenses"], Decimal("12.00"))
        self.assertEqual(response.context["total_income"], Decimal("100.00"))
        self.assertEqual(response.context["balance"], Decimal("88.00"))
=======

from django.test import TestCase
from django.urls import reverse

from .models import Category, Expense, Income


class ReportViewsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.food = Category.objects.create(name='Food')
        cls.travel = Category.objects.create(name='Travel')
        Expense.objects.create(
            description='Market groceries',
            amount=Decimal('25.50'),
            date=date(2025, 3, 5),
            category=cls.food,
        )
        Expense.objects.create(
            description='Bus fare',
            amount=Decimal('10.00'),
            date=date(2025, 3, 8),
            category=cls.travel,
        )
        Expense.objects.create(
            description='Coffee',
            amount=Decimal('4.00'),
            date=date(2025, 4, 2),
            category=cls.food,
        )
        Income.objects.create(amount=Decimal('100.00'), date=date(2025, 3, 5), description='Pay')

    def test_dashboard_totals_and_balance(self):
        response = self.client.get(reverse('reports:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_expense'], Decimal('39.50'))
        self.assertEqual(response.context['total_income'], Decimal('100.00'))
        self.assertEqual(response.context['balance'], Decimal('60.50'))

    def test_expense_filters_combine(self):
        response = self.client.get(reverse('reports:expense_report'), {
            'start_date': '2025-03-01',
            'end_date': '2025-03-31',
            'category': self.food.pk,
            'search': 'market',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['result_count'], 1)
        self.assertEqual(response.context['total'], Decimal('25.50'))
        self.assertContains(response, 'Market groceries')
        self.assertNotContains(response, 'Bus fare')

    def test_invalid_date_range_shows_no_results(self):
        response = self.client.get(reverse('reports:expense_report'), {
            'start_date': '2025-04-01',
            'end_date': '2025-03-01',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['result_count'], 0)
        self.assertTrue(response.context['form'].errors)

    def test_expense_pagination_preserves_filters_and_advances_page(self):
        for index in range(24):
            Expense.objects.create(
                description=f'Extra expense {index}',
                amount=Decimal('1.00'),
                date=date(2025, 3, 10),
                category=self.food,
            )

        response = self.client.get(reverse('reports:expense_report'), {
            'category': self.food.pk,
            'page': 1,
        })

        self.assertEqual(response.status_code, 200)
        self.assertIn(f'category={self.food.pk}', response.context['next_page_url'])
        self.assertIn('page=2', response.context['next_page_url'])

    def test_monthly_report_groups_expense_and_income_by_day(self):
        response = self.client.get(reverse('reports:monthly_report'), {'month': 3, 'year': 2025})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total_expense'], Decimal('35.50'))
        self.assertEqual(response.context['total_income'], Decimal('100.00'))
        self.assertEqual(len(response.context['rows']), 2)

    def test_category_report_has_selected_category_total(self):
        response = self.client.get(reverse('reports:category_report'), {'category': self.food.pk})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context['total'], Decimal('29.50'))
        self.assertEqual(response.context['result_count'], 2)

    def test_exports_are_downloads(self):
        response = self.client.get(reverse('reports:expense_report'), {'format': 'xlsx'})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response['Content-Type'],
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        )

        response = self.client.get(reverse('reports:category_report'), {
            'category': self.food.pk,
            'format': 'pdf',
        })
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['Content-Type'], 'application/pdf')
>>>>>>> eeadab6 (report module completed)
