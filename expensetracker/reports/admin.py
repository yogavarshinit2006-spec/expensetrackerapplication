<<<<<<< HEAD
"""There are no report-owned database models to register in the admin."""
=======
from django.contrib import admin
from .models import Category, Expense, Income


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    search_fields = ('name',)


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ('description', 'amount', 'date', 'category')
    list_filter = ('date', 'category')
    search_fields = ('description', 'category__name')
    date_hierarchy = 'date'


@admin.register(Income)
class IncomeAdmin(admin.ModelAdmin):
    list_display = ('description', 'amount', 'date')
    list_filter = ('date',)
    search_fields = ('description',)
    date_hierarchy = 'date'
>>>>>>> eeadab6 (report module completed)
