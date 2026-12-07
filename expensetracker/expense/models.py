from django.core.validators import MinValueValidator
from django.db import models
from django.urls import reverse


class Expense(models.Model):
    class Category(models.TextChoices):
        FOOD = "Food", "Food"
        TRANSPORT = "Transport", "Transport"
        SHOPPING = "Shopping", "Shopping"
        RENT = "Rent", "Rent"
        BILLS = "Bills", "Bills"
        HEALTH = "Health", "Health"
        ENTERTAINMENT = "Entertainment", "Entertainment"
        OTHER = "Other", "Other"

    class PaymentMethod(models.TextChoices):
        CASH = "cash", "Cash"
        CARD = "card", "Card"
        BANK_TRANSFER = "bank_transfer", "Bank transfer"
        DIGITAL_WALLET = "digital_wallet", "Digital wallet"
        OTHER = "other", "Other"

    title = models.CharField(max_length=120)
    category = models.CharField(max_length=20, choices=Category.choices)
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    date = models.DateField()
    payment_method = models.CharField(
        max_length=20,
        choices=PaymentMethod.choices,
        default=PaymentMethod.CARD,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.title} - {self.amount}"

    def get_absolute_url(self):
        return reverse("expense:dashboard")
