import csv
from decimal import Decimal

from django.contrib import messages
from django.db.models import Q, Sum
from django.core.paginator import Paginator
from django.http import HttpResponse, HttpResponseBadRequest
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_POST

from .forms import IncomeFilterForm, IncomeForm
from .models import Income


def _filtered_incomes(params):
    form = IncomeFilterForm(params)
    incomes = Income.objects.all()
    if not form.is_valid():
        return incomes.none(), form
    filters = form.cleaned_data
    if filters["q"]:
        search = filters["q"]
        incomes = incomes.filter(
            Q(title__icontains=search)
            | Q(source__icontains=search)
            | Q(notes__icontains=search)
        )
    if filters["category"]:
        incomes = incomes.filter(category=filters["category"])
    if filters["date_from"]:
        incomes = incomes.filter(date__gte=filters["date_from"])
    if filters["date_to"]:
        incomes = incomes.filter(date__lte=filters["date_to"])
    return incomes, form


def dashboard(request):
    incomes, filter_form = _filtered_incomes(request.GET)
    page_obj = Paginator(incomes, 10).get_page(request.GET.get("page"))
    today = timezone.localdate()
    monthly_total = Income.objects.filter(date__year=today.year, date__month=today.month).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")
    all_time_total = Income.objects.aggregate(total=Sum("amount"))["total"] or Decimal("0.00")
    context = {
        "incomes": page_obj.object_list,
        "page_obj": page_obj,
        "filter_form": filter_form,
        "monthly_total": monthly_total,
        "all_time_total": all_time_total,
        "income_count": Income.objects.count(),
        "month_label": today.strftime("%B %Y"),
        "today": today,
    }
    return render(request, "income/dashboard.html", context)


def income_create(request):
    form = IncomeForm(request.POST or None, initial={"date": timezone.localdate()})
    if request.method == "POST" and form.is_valid():
        income = form.save()
        messages.success(request, f"{income.title} was added to your income.")
        return redirect("income:dashboard")
    return render(request, "income/income_form.html", {"form": form, "page_title": "Add income"})


def income_update(request, pk):
    income = get_object_or_404(Income, pk=pk)
    form = IncomeForm(request.POST or None, instance=income)
    if request.method == "POST" and form.is_valid():
        income = form.save()
        messages.success(request, f"{income.title} was updated.")
        return redirect("income:dashboard")
    return render(
        request,
        "income/income_form.html",
        {"form": form, "page_title": "Edit income", "income": income},
    )


def income_delete(request, pk):
    income = get_object_or_404(Income, pk=pk)
    if request.method == "POST":
        title = income.title
        income.delete()
        messages.success(request, f"{title} was deleted.")
        return redirect("income:dashboard")
    return render(request, "income/income_confirm_delete.html", {"income": income})


def income_export(request):
    incomes, filter_form = _filtered_incomes(request.GET)
    if not filter_form.is_valid():
        return HttpResponseBadRequest("Invalid income filters.")
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="income-transactions.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["Title", "Source", "Category", "Amount", "Date", "Payment method", "Notes"])
    for income in incomes:
        writer.writerow(
            [
                income.title,
                income.source,
                income.get_category_display(),
                income.amount,
                income.date.isoformat(),
                income.get_payment_method_display(),
                income.notes,
            ]
        )
    return response
