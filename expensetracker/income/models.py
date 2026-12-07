from django.db import models
from django.core.validators import MinValueValidator
from django.urls import reverse


class Income(models.Model):
    class Category(models.TextChoices):
        SALARY = "salary", "Salary"
        FREELANCE = "freelance", "Freelance"
        BUSINESS = "business", "Business"
        INVESTMENT = "investment", "Investment"
        GIFT = "gift", "Gift"
        OTHER = "other", "Other"

    class PaymentMethod(models.TextChoices):
        BANK_TRANSFER = "bank_transfer", "Bank transfer"
        CASH = "cash", "Cash"
        CARD = "card", "Card"
        DIGITAL_WALLET = "digital_wallet", "Digital wallet"
        OTHER = "other", "Other"

    title = models.CharField(max_length=120)
    source = models.CharField(max_length=120, blank=True)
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
        default=PaymentMethod.BANK_TRANSFER,
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        verbose_name_plural = "incomes"

    def __str__(self):
        return f"{self.title} - {self.amount}"

    def get_absolute_url(self):
        return reverse("income:dashboard")
