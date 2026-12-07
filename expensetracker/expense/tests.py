from datetime import date
from decimal import Decimal

from django.test import TestCase
from django.urls import reverse

from .models import Expense


class ExpenseViewsTests(TestCase):
    def setUp(self):
        self.expense = Expense.objects.create(
            title="Weekly groceries",
            category=Expense.Category.FOOD,
            amount=Decimal("85.50"),
            date=date.today(),
            payment_method=Expense.PaymentMethod.CARD,
        )

    def test_dashboard_shows_summary(self):
        response = self.client.get(reverse("expense:dashboard"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Weekly groceries")
        self.assertEqual(response.context["all_time_total"], Decimal("85.50"))

    def test_create_update_and_delete_expense(self):
        create_response = self.client.post(
            reverse("expense:create"),
            {
                "title": "Train pass",
                "category": Expense.Category.TRANSPORT,
                "amount": "45.00",
                "date": "2026-10-12",
                "payment_method": Expense.PaymentMethod.DIGITAL_WALLET,
                "notes": "Monthly pass",
            },
        )
        self.assertRedirects(create_response, reverse("expense:dashboard"))
        expense = Expense.objects.get(title="Train pass")

        update_response = self.client.post(
            reverse("expense:edit", args=[expense.pk]),
            {
                "title": "Updated train pass",
                "category": Expense.Category.TRANSPORT,
                "amount": "50.00",
                "date": "2026-10-12",
                "payment_method": Expense.PaymentMethod.CARD,
                "notes": "",
            },
        )
        self.assertRedirects(update_response, reverse("expense:dashboard"))
        expense.refresh_from_db()
        self.assertEqual(expense.amount, Decimal("50.00"))

        delete_response = self.client.post(reverse("expense:delete", args=[expense.pk]))
        self.assertRedirects(delete_response, reverse("expense:dashboard"))
        self.assertFalse(Expense.objects.filter(pk=expense.pk).exists())

    def test_amount_must_be_positive(self):
        response = self.client.post(
            reverse("expense:create"),
            {
                "title": "Invalid expense",
                "category": Expense.Category.OTHER,
                "amount": "0",
                "date": "2026-10-12",
                "payment_method": Expense.PaymentMethod.CASH,
                "notes": "",
            },
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(Expense.objects.filter(title="Invalid expense").exists())

    def test_csv_export(self):
        response = self.client.get(
            reverse("expense:export"),
            {"category": Expense.Category.FOOD},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Weekly groceries")
