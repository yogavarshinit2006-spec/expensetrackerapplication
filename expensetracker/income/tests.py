from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Income


class IncomeViewsTests(TestCase):
    def setUp(self):
        self.income = Income.objects.create(
            title="Monthly salary",
            source="Acme Studio",
            category=Income.Category.SALARY,
            amount=Decimal("2500.00"),
            date=date.today(),
            payment_method=Income.PaymentMethod.BANK_TRANSFER,
        )

    def test_dashboard_shows_income_summary_and_transactions(self):
        response = self.client.get(reverse("income:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Monthly salary")
        self.assertEqual(response.context["all_time_total"], Decimal("2500.00"))
        self.assertEqual(response.context["income_count"], 1)

    def test_dashboard_filters_by_search_and_category(self):
        response = self.client.get(
            reverse("income:dashboard"),
            {"q": "Acme", "category": Income.Category.SALARY},
        )
        self.assertContains(response, "Monthly salary")

        response = self.client.get(
            reverse("income:dashboard"),
            {"category": Income.Category.GIFT},
        )
        self.assertNotContains(response, "Monthly salary")
        self.assertContains(response, "No matching income")

    def test_create_and_update_income(self):
        create_response = self.client.post(
            reverse("income:create"),
            {
                "title": "Design project",
                "source": "Client",
                "category": Income.Category.FREELANCE,
                "amount": "450.50",
                "date": "2026-10-12",
                "payment_method": Income.PaymentMethod.DIGITAL_WALLET,
                "notes": "First milestone",
            },
        )
        self.assertRedirects(create_response, reverse("income:dashboard"))
        created = Income.objects.get(title="Design project")
        self.assertEqual(created.amount, Decimal("450.50"))

        update_response = self.client.post(
            reverse("income:edit", args=[created.pk]),
            {
                "title": "Design milestone",
                "source": "Client",
                "category": Income.Category.FREELANCE,
                "amount": "500.00",
                "date": "2026-10-12",
                "payment_method": Income.PaymentMethod.DIGITAL_WALLET,
                "notes": "Updated amount",
            },
        )
        self.assertRedirects(update_response, reverse("income:dashboard"))
        created.refresh_from_db()
        self.assertEqual(created.title, "Design milestone")
        self.assertEqual(created.amount, Decimal("500.00"))

    def test_amount_must_be_positive(self):
        response = self.client.post(
            reverse("income:create"),
            {
                "title": "Invalid income",
                "source": "",
                "category": Income.Category.OTHER,
                "amount": "0",
                "date": "2026-10-12",
                "payment_method": Income.PaymentMethod.CASH,
                "notes": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Income.objects.filter(title="Invalid income").exists())
        self.assertContains(response, "Ensure this value is greater than or equal to 0.01.")

    def test_delete_requires_post_and_removes_record(self):
        delete_url = reverse("income:delete", args=[self.income.pk])
        self.assertEqual(self.client.get(delete_url).status_code, 200)
        self.assertTrue(Income.objects.filter(pk=self.income.pk).exists())
        response = self.client.post(delete_url)
        self.assertRedirects(response, reverse("income:dashboard"))
        self.assertFalse(Income.objects.filter(pk=self.income.pk).exists())

    def test_csv_export_respects_filters(self):
        Income.objects.create(
            title="One-off gift",
            category=Income.Category.GIFT,
            amount=Decimal("75.00"),
            date=date.today(),
        )
        response = self.client.get(
            reverse("income:export"),
            {"category": Income.Category.SALARY},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "text/csv; charset=utf-8")
        self.assertContains(response, "Monthly salary")
        self.assertNotContains(response, "One-off gift")

    def test_dashboard_paginates_income_history(self):
        for index in range(10):
            Income.objects.create(
                title=f"Extra income {index}",
                category=Income.Category.OTHER,
                amount=Decimal("10.00"),
                date=date.today(),
            )

        first_page = self.client.get(reverse("income:dashboard"))
        second_page = self.client.get(reverse("income:dashboard"), {"page": 2})

        self.assertEqual(first_page.context["page_obj"].paginator.count, 11)
        self.assertEqual(len(first_page.context["incomes"]), 10)
        self.assertEqual(len(second_page.context["incomes"]), 1)

    def test_invalid_export_filters_return_bad_request(self):
        response = self.client.get(reverse("income:export"), {"date_from": "not-a-date"})
        self.assertEqual(response.status_code, 400)
