from django.core.validators import MinValueValidator
from django.db import models


class Budget(models.Model):
    """A spending limit for one category in a specific month."""

    CATEGORY_CHOICES = [
        ("Food", "Food"),
        ("Transport", "Transport"),
        ("Shopping", "Shopping"),
        ("Rent", "Rent"),
        ("Bills", "Bills"),
        ("Health", "Health"),
        ("Entertainment", "Entertainment"),
        ("Other", "Other"),
    ]

    MONTH_CHOICES = [(month, str(month)) for month in range(1, 13)]

    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES)
    month = models.PositiveSmallIntegerField(choices=MONTH_CHOICES)
    year = models.PositiveSmallIntegerField()
    amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-year", "-month", "category"]
        constraints = [
            models.UniqueConstraint(
                fields=["category", "month", "year"],
                name="unique_budget_category_month_year",
            )
        ]

    def __str__(self):
        return f"{self.category} budget - {self.month}/{self.year}"
