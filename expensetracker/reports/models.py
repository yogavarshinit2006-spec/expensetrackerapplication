<<<<<<< HEAD
"""Reports read transaction data owned by the expense and income applications."""
=======
from django.db import models
from django.core.validators import MinValueValidator
from django.utils import timezone


class Category(models.Model):
    """A simple expense category used to group report records."""

    name = models.CharField(max_length=80, unique=True)

    class Meta:
        ordering = ('name',)
        verbose_name_plural = 'categories'

    def __str__(self):
        return self.name


class Expense(models.Model):
    """Expense records used by the reports screens."""

    description = models.CharField(max_length=200)
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    date = models.DateField(default=timezone.localdate)
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name='expenses',
    )

    class Meta:
        ordering = ('-date', '-id')

    def __str__(self):
        return self.description


class Income(models.Model):
    """Income records used for dashboard and monthly totals."""

    description = models.CharField(max_length=200, blank=True)
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    date = models.DateField(default=timezone.localdate)

    class Meta:
        ordering = ('-date', '-id')
        verbose_name_plural = 'income records'

    def __str__(self):
        return self.description or f'Income on {self.date}'
>>>>>>> eeadab6 (report module completed)
