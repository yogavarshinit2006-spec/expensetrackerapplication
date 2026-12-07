import csv
from datetime import timedelta
from decimal import Decimal
from io import StringIO

from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Expense


class ExpenseModuleTests(TestCase):
    def create_expense(self, **overrides):
        data = {
            'title': 'Market groceries',
            'amount': Decimal('125.50'),
            'category': Expense.Category.FOOD,
            'date': timezone.localdate(),
            'merchant': 'Green Market',
            'payment_method': Expense.PaymentMethod.CARD,
            'notes': 'Weekly shop',
        }
        data.update(overrides)
        return Expense.objects.create(**data)

    def test_dashboard_is_available_without_login(self):
        response = self.client.get(reverse('expenses:dashboard'))

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Your expense list is a blank canvas')

    def test_create_expense(self):
        response = self.client.post(reverse('expenses:create'), {
            'title': 'Coffee',
            'amount': '4.25',
            'category': Expense.Category.FOOD,
            'date': timezone.localdate().isoformat(),
            'merchant': 'Cafe',
            'payment_method': Expense.PaymentMethod.CASH,
            'notes': '',
        })

        self.assertEqual(Expense.objects.count(), 1)
        self.assertRedirects(response, reverse('expenses:detail', args=[1]))

    def test_rejects_non_positive_amount(self):
        response = self.client.post(reverse('expenses:create'), {
            'title': 'Invalid spend',
            'amount': '0',
            'category': Expense.Category.FOOD,
            'date': timezone.localdate().isoformat(),
            'merchant': '',
            'payment_method': Expense.PaymentMethod.CARD,
            'notes': '',
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(Expense.objects.count(), 0)
        self.assertContains(response, 'Ensure this value is greater than or equal to 0.01.')

    def test_search_and_date_filters(self):
        today = timezone.localdate()
        match = self.create_expense()
        self.create_expense(
            title='Bus fare',
            category=Expense.Category.TRANSPORT,
            date=today - timedelta(days=4),
        )

        response = self.client.get(reverse('expenses:dashboard'), {
            'q': 'Green Market',
            'category': Expense.Category.FOOD,
            'date_from': today.isoformat(),
            'date_to': today.isoformat(),
        })

        self.assertEqual(response.status_code, 200)
        self.assertEqual(list(response.context['page_obj'].object_list), [match])

    def test_invalid_date_range_is_reported_and_not_applied(self):
        today = timezone.localdate()
        self.create_expense()

        response = self.client.get(reverse('expenses:dashboard'), {
            'date_from': (today + timedelta(days=1)).isoformat(),
            'date_to': today.isoformat(),
        })

        self.assertEqual(response.context['page_obj'].paginator.count, 1)
        self.assertContains(response, 'End date must be on or after the start date.')

    def test_csv_export_applies_filters_and_escapes_formula_text(self):
        unsafe = self.create_expense(title='=SUM(A1:A2)')
        self.create_expense(title='Unmatched', category=Expense.Category.OTHER)

        response = self.client.get(reverse('expenses:export'), {'category': Expense.Category.FOOD})
        rows = list(csv.reader(StringIO(response.content.decode('utf-8-sig'))))

        self.assertEqual(response['Content-Type'], 'text/csv; charset=utf-8')
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1][1], "'=SUM(A1:A2)")
        self.assertEqual(rows[1][5], str(unsafe.amount))

    def test_update_and_delete_expense(self):
        expense = self.create_expense()
        self.assertEqual(self.client.get(reverse('expenses:detail', args=[expense.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('expenses:update', args=[expense.pk])).status_code, 200)
        self.assertEqual(self.client.get(reverse('expenses:delete', args=[expense.pk])).status_code, 200)

        response = self.client.post(reverse('expenses:update', args=[expense.pk]), {
            'title': 'Updated groceries',
            'amount': '150.00',
            'category': Expense.Category.FOOD,
            'date': expense.date.isoformat(),
            'merchant': expense.merchant,
            'payment_method': Expense.PaymentMethod.CARD,
            'notes': expense.notes,
        })

        self.assertRedirects(response, reverse('expenses:detail', args=[expense.pk]))
        expense.refresh_from_db()
        self.assertEqual(expense.title, 'Updated groceries')
        self.assertEqual(expense.amount, Decimal('150.00'))

        response = self.client.post(reverse('expenses:delete', args=[expense.pk]))
        self.assertRedirects(response, reverse('expenses:dashboard'))
        self.assertFalse(Expense.objects.filter(pk=expense.pk).exists())
