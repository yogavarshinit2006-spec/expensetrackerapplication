import calendar
from datetime import date
from decimal import Decimal

from django.apps import apps
from django.contrib import messages
from django.db.models import Sum
from django.shortcuts import get_object_or_404, redirect, render

from .forms import BudgetForm
from .models import Budget


def _expense_model():
    """Return Expense when the other team's app is installed, otherwise None."""
    try:
        return apps.get_model("expense", "Expense")
    except LookupError:
        return None


def _filters(request, queryset):
    """Apply optional month, year, and category search query parameters."""
    month_value = request.GET.get("month", "")
    year_value = request.GET.get("year", "")
    category_search = request.GET.get("q", "").strip()

    try:
        month = int(month_value) if month_value else None
        if month is not None and not 1 <= month <= 12:
            month = None
    except ValueError:
        month = None

    try:
        year = int(year_value) if year_value else None
        if year is not None and not 2023 <= year <= 2030:
            year = None
    except ValueError:
        year = None

    if month:
        queryset = queryset.filter(month=month)
    if year:
        queryset = queryset.filter(year=year)
    if category_search:
        queryset = queryset.filter(category__icontains=category_search)
    return queryset, month, year, category_search


def _attach_spending(budgets):
    """Attach spend, remaining balance, use percentage, and alert status."""
    budgets = list(budgets)
    expense_model = _expense_model()
    if not expense_model:
        for budget in budgets:
            budget.spending_available = False
            budget.spent_amount = budget.remaining_amount = budget.used_percent = None
            budget.status_key = "unavailable"
            budget.status_label = "Spend data unavailable"
            budget.alert_message = ""
        return budgets, False

    totals = {}
    if budgets:
        earliest = min(date(b.year, b.month, 1) for b in budgets)
        latest = max(
            date(b.year + (b.month == 12), 1 if b.month == 12 else b.month + 1, 1)
            for b in budgets
        )
        category_names = {budget.category for budget in budgets}
        grouped = (
            expense_model.objects.filter(
                category__in=category_names,
                date__gte=earliest,
                date__lt=latest,
            )
            .values("category", "date__month", "date__year")
            .annotate(total=Sum("amount"))
        )
        totals = {
            (row["category"], row["date__month"], row["date__year"]): row["total"] or Decimal("0")
            for row in grouped
        }

    for budget in budgets:
        spent = totals.get((budget.category, budget.month, budget.year), Decimal("0"))
        budget.spending_available = True
        budget.spent_amount = spent
        budget.remaining_amount = budget.amount - spent
        budget.used_percent = spent * Decimal("100") / budget.amount
        if spent > budget.amount:
            budget.status_key = "over"
            budget.status_label = "Over Budget"
            budget.alert_message = "You have exceeded your budget!"
        elif budget.used_percent >= 80:
            budget.status_key = "near"
            budget.status_label = "Near Limit"
            budget.alert_message = "You are near your budget limit"
        else:
            budget.status_key = "under"
            budget.status_label = "Under Budget"
            budget.alert_message = ""
    return budgets, True


def _month_year(request):
    """Use selected month/year, or the current month when none was selected."""
    today = date.today()
    try:
        month = int(request.GET.get("month", today.month))
        if not 1 <= month <= 12:
            month = today.month
    except (TypeError, ValueError):
        month = today.month
    try:
        year = int(request.GET.get("year", today.year))
        if not 2023 <= year <= 2030:
            year = today.year
    except (TypeError, ValueError):
        year = today.year
    return month, year


def dashboard(request):
    """Show the selected month's budget totals, alerts, and chart."""
    month, year = _month_year(request)
    budgets, spending_available = _attach_spending(
        Budget.objects.filter(month=month, year=year)
    )
    budget_total = sum((budget.amount for budget in budgets), Decimal("0"))
    spent_total = (
        sum((budget.spent_amount for budget in budgets), Decimal("0"))
        if spending_available
        else None
    )
    remaining_total = budget_total - spent_total if spent_total is not None else None
    used_percent = (
        spent_total * Decimal("100") / budget_total
        if spent_total is not None and budget_total
        else Decimal("0") if spent_total is not None else None
    )

    return render(
        request,
        "budget/dashboard.html",
        {
            "budgets": budgets,
            "month": month,
            "year": year,
            "months": range(1, 13),
            "years": range(2023, 2031),
            "month_name": calendar.month_name[month],
            "budget_total": budget_total,
            "spent_total": spent_total,
            "remaining_total": remaining_total,
            "used_percent": used_percent,
            "spending_available": spending_available,
            "chart_labels": [budget.category for budget in budgets],
            "chart_budgets": [float(budget.amount) for budget in budgets],
            "chart_spending": (
                [float(budget.spent_amount) for budget in budgets]
                if spending_available
                else []
            ),
        },
    )


def budget_list(request):
    """List budgets with optional date filters and category search."""
    queryset, month, year, search_query = _filters(request, Budget.objects.all())
    budgets, spending_available = _attach_spending(queryset)
    return render(
        request,
        "budget/budget_list.html",
        {
            "budgets": budgets,
            "month": month,
            "year": year,
            "search_query": search_query,
            "years": range(2023, 2031),
            "months": range(1, 13),
            "spending_available": spending_available,
        },
    )


def budget_create(request):
    """Create a budget after validating its form fields."""
    form = BudgetForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Budget created successfully.")
        return redirect("budget:budget_list")
    return render(request, "budget/budget_form.html", {"form": form, "is_edit": False})


def budget_edit(request, pk):
    """Update an existing budget using the same form as creation."""
    budget = get_object_or_404(Budget, pk=pk)
    form = BudgetForm(request.POST or None, instance=budget)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Budget updated successfully.")
        return redirect("budget:budget_detail", pk=budget.pk)
    return render(
        request,
        "budget/budget_form.html",
        {"form": form, "is_edit": True, "budget": budget},
    )


def budget_delete(request, pk):
    """Delete a budget only after the user confirms with a POST request."""
    budget = get_object_or_404(Budget, pk=pk)
    if request.method == "POST":
        budget.delete()
        messages.success(request, "Budget deleted successfully.")
        return redirect("budget:budget_list")
    return render(request, "budget/budget_confirm_delete.html", {"budget": budget})


def budget_detail(request, pk):
    """Show one budget and its expenses in the matching category and month."""
    budget = get_object_or_404(Budget, pk=pk)
    budgets, spending_available = _attach_spending([budget])
    budget = budgets[0]
    expenses = []
    if spending_available:
        expense_model = _expense_model()
        expenses = expense_model.objects.filter(
            category=budget.category,
            date__month=budget.month,
            date__year=budget.year,
        ).order_by("-date")
    return render(
        request,
        "budget/budget_detail.html",
        {
            "budget": budget,
            "expenses": expenses,
            "spending_available": spending_available,
        },
    )


def budget_comparison(request):
    """Compare category budgets with actual spending for one month."""
    month, year = _month_year(request)
    budgets, spending_available = _attach_spending(
        Budget.objects.filter(month=month, year=year)
    )
    chart_labels = [budget.category for budget in budgets]
    chart_budgets = [float(budget.amount) for budget in budgets]
    chart_spending = (
        [float(budget.spent_amount) for budget in budgets]
        if spending_available
        else []
    )
    return render(
        request,
        "budget/budget_comparison.html",
        {
            "budgets": budgets,
            "month": month,
            "year": year,
            "months": range(1, 13),
            "years": range(2023, 2031),
            "month_name": calendar.month_name[month],
            "spending_available": spending_available,
            "chart_labels": chart_labels,
            "chart_budgets": chart_budgets,
            "chart_spending": chart_spending,
        },
    )
