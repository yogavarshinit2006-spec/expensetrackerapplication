from django.test import TestCase
from django.urls import reverse

from .forms import BudgetForm
from .models import Budget


class BudgetFormTests(TestCase):
    # Budget amounts must be greater than zero before a record can be saved.
    def test_form_rejects_zero_amount(self):
        form = BudgetForm(
            {
                "category": "Food",
                "month": "1",
                "year": "2026",
                "amount": "0",
                "notes": "",
            }
        )

        self.assertFalse(form.is_valid())
        self.assertIn("amount", form.errors)

    def test_form_accepts_valid_budget(self):
        form = BudgetForm(
            {
                "category": "Food",
                "month": "1",
                "year": "2026",
                "amount": "125.50",
                "notes": "Groceries",
            }
        )

        self.assertTrue(form.is_valid(), form.errors)


class BudgetPageTests(TestCase):
    # Pages remain usable until the separate expense app is integrated.
    def setUp(self):
        self.food_budget = Budget.objects.create(
            category="Food", month=1, year=2025, amount="200.00"
        )
        Budget.objects.create(
            category="Transport", month=2, year=2025, amount="80.00"
        )

    def test_dashboard_renders_and_explains_missing_expense_integration(self):
        response = self.client.get(reverse("budget:dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Expense data is not connected yet")

    def test_list_filters_by_month_year_and_category_search(self):
        response = self.client.get(
            reverse("budget:budget_list"),
            {"month": "1", "year": "2025", "q": "food"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Food")
        self.assertNotContains(response, "Transport")

    def test_delete_requires_confirmation_post(self):
        delete_url = reverse("budget:budget_delete", args=[self.food_budget.pk])

        response = self.client.get(delete_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Are you sure you want to delete this budget?")
        self.assertTrue(Budget.objects.filter(pk=self.food_budget.pk).exists())

        response = self.client.post(delete_url)
        self.assertEqual(response.status_code, 302)
        self.assertFalse(Budget.objects.filter(pk=self.food_budget.pk).exists())
