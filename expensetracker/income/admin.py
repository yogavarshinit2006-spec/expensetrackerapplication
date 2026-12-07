from django.contrib import admin
from .models import Income


@admin.register(Income)
class IncomeAdmin(admin.ModelAdmin):
    list_display = ("title", "source", "category", "amount", "date", "payment_method")
    list_filter = ("category", "payment_method", "date")
    search_fields = ("title", "source", "notes")
    date_hierarchy = "date"
