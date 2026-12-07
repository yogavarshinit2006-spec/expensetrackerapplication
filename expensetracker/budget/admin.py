from django.contrib import admin

from .models import Budget


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    # Keep the most useful budget fields visible in the admin list.
    list_display = ("category", "month", "year", "amount", "created_at")
    list_filter = ("category", "month", "year")
    search_fields = ("category", "notes")
