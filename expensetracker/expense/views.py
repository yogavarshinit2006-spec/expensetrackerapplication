import csv
from decimal import Decimal

from django.contrib import messages
from django.db.models import Q, Sum
from django.http import HttpResponse, HttpResponseBadRequest
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import ExpenseFilterForm, ExpenseForm
from .models import Expense


def _filtered_expenses(params):
    form = ExpenseFilterForm(params)
    expenses = Expense.objects.all()
    if not form.is_valid():
        return expenses.none(), form

    filters = form.cleaned_data
    if filters["q"]:
        search = filters["q"]
        expenses = expenses.filter(
            Q(title__icontains=search)
            | Q(notes__icontains=search)
        )
    if filters["category"]:
        expenses = expenses.filter(category=filters["category"])
    if filters["date_from"]:
        expenses = expenses.filter(date__gte=filters["date_from"])
    if filters["date_to"]:
        expenses = expenses.filter(date__lte=filters["date_to"])
    return expenses, form


def dashboard(request):
    expenses, filter_form = _filtered_expenses(request.GET)
    page_obj = Paginator(expenses, 10).get_page(request.GET.get("page"))
    today = timezone.localdate()
    monthly_total = Expense.objects.filter(
        date__year=today.year,
        date__month=today.month,
    ).aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    all_time_total = Expense.objects.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")

    return render(
        request,
        "expense/dashboard.html",
        {
            "expenses": page_obj.object_list,
            "page_obj": page_obj,
            "filter_form": filter_form,
            "monthly_total": monthly_total,
            "all_time_total": all_time_total,
            "expense_count": Expense.objects.count(),
            "month_label": today.strftime("%B %Y"),
            "today": today,
        },
    )


def expense_create(request):
    form = ExpenseForm(request.POST or None, initial={"date": timezone.localdate()})
    if request.method == "POST" and form.is_valid():
        expense = form.save()
        messages.success(request, f"{expense.title} was added to your expenses.")
        return redirect("expense:dashboard")
    return render(request, "expense/expense_form.html", {"form": form, "page_title": "Add expense"})


def expense_update(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    form = ExpenseForm(request.POST or None, instance=expense)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, f"{expense.title} was updated.")
        return redirect("expense:dashboard")
    return render(
        request,
        "expense/expense_form.html",
        {"form": form, "page_title": "Edit expense", "expense": expense},
    )


def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == "POST":
        expense.delete()
        messages.success(request, "Expense was deleted.")
        return redirect("expense:dashboard")
    return render(request, "expense/expense_confirm_delete.html", {"expense": expense})


def expense_export(request):
    expenses, filter_form = _filtered_expenses(request.GET)
    if not filter_form.is_valid():
        return HttpResponseBadRequest("Invalid expense filters.")

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="expense-transactions.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["Title", "Category", "Amount", "Date", "Payment method", "Notes"])
    for expense in expenses:
        writer.writerow([
            expense.title,
            expense.get_category_display(),
            expense.amount,
            expense.date.isoformat(),
            expense.get_payment_method_display(),
            expense.notes,
        ])
    return response
