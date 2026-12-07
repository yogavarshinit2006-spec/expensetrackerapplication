from django.core.validators import MinValueValidator
from django.db import models
from django.utils import timezone


class Expense(models.Model):
    class Category(models.TextChoices):
        FOOD = 'food', 'Food & dining'
        TRANSPORT = 'transport', 'Transport'
        HOUSING = 'housing', 'Housing'
        UTILITIES = 'utilities', 'Utilities'
        HEALTH = 'health', 'Health'
        SHOPPING = 'shopping', 'Shopping'
        ENTERTAINMENT = 'entertainment', 'Entertainment'
        EDUCATION = 'education', 'Education'
        TRAVEL = 'travel', 'Travel'
        OTHER = 'other', 'Other'

    class PaymentMethod(models.TextChoices):
        CARD = 'card', 'Card'
        CASH = 'cash', 'Cash'
        BANK_TRANSFER = 'bank_transfer', 'Bank transfer'
        DIGITAL_WALLET = 'digital_wallet', 'Digital wallet'
        OTHER = 'other', 'Other'

    title = models.CharField(max_length=120)
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    category = models.CharField(max_length=20, choices=Category.choices)
    date = models.DateField(default=timezone.localdate)
    merchant = models.CharField(max_length=120, blank=True)
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CARD,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ('-date', '-created_at')

    def __str__(self):
        return f'{self.title} - {self.amount}'
