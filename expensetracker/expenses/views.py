import csv
from decimal import Decimal

from django.contrib import messages
from django.core.paginator import Paginator
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone

from .forms import ExpenseFilterForm, ExpenseForm
from .models import Expense


def _filtered_expenses(request):
    form = ExpenseFilterForm(request.GET or None)
    expenses = Expense.objects.all()
    if form.is_valid():
        filters = form.cleaned_data
        if filters.get('q'):
            expenses = expenses.filter(
                title__icontains=filters['q']
            ) | expenses.filter(merchant__icontains=filters['q']) | expenses.filter(
                notes__icontains=filters['q']
            )
        if filters.get('category'):
            expenses = expenses.filter(category=filters['category'])
        if filters.get('date_from'):
            expenses = expenses.filter(date__gte=filters['date_from'])
        if filters.get('date_to'):
            expenses = expenses.filter(date__lte=filters['date_to'])
    return form, expenses.distinct()


def dashboard(request):
    filter_form, expenses = _filtered_expenses(request)
    today = timezone.localdate()
    month_start = today.replace(day=1)
    month_expenses = Expense.objects.filter(date__gte=month_start, date__lte=today)

    paginator = Paginator(expenses, 10)
    page_obj = paginator.get_page(request.GET.get('page'))
    query_params = request.GET.copy()
    query_params.pop('page', None)

    context = {
        'filter_form': filter_form,
        'page_obj': page_obj,
        'pagination_query': query_params.urlencode(),
        'total_expenses': Expense.objects.count(),
        'month_total': month_expenses.aggregate(total=Sum('amount'))['total'] or Decimal('0.00'),
        'month_count': month_expenses.count(),
        'top_category': month_expenses.values('category').annotate(
            total=Sum('amount'),
        ).order_by('-total').first(),
    }
    if context['top_category']:
        category_key = context['top_category']['category']
        context['top_category']['label'] = Expense.Category(category_key).label
    return render(request, 'expenses/dashboard.html', context)


def expense_create(request):
    if request.method == 'POST':
        form = ExpenseForm(request.POST)
        if form.is_valid():
            expense = form.save()
            messages.success(request, f'"{expense.title}" was added.')
            return redirect('expenses:detail', pk=expense.pk)
    else:
        form = ExpenseForm(initial={'date': timezone.localdate()})
    return render(request, 'expenses/expense_form.html', {'form': form, 'page_title': 'Add expense'})


def expense_detail(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    return render(request, 'expenses/expense_detail.html', {'expense': expense})


def expense_update(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == 'POST':
        form = ExpenseForm(request.POST, instance=expense)
        if form.is_valid():
            expense = form.save()
            messages.success(request, f'"{expense.title}" was updated.')
            return redirect('expenses:detail', pk=expense.pk)
    else:
        form = ExpenseForm(instance=expense)
    return render(request, 'expenses/expense_form.html', {
        'form': form,
        'expense': expense,
        'page_title': 'Edit expense',
    })


def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk)
    if request.method == 'POST':
        title = expense.title
        expense.delete()
        messages.success(request, f'"{title}" was deleted.')
        return redirect('expenses:dashboard')
    return render(request, 'expenses/expense_confirm_delete.html', {'expense': expense})


def expense_export(request):
    filter_form, expenses = _filtered_expenses(request)
    if not filter_form.is_valid():
        messages.error(request, 'Please correct the filters before exporting.')
        return redirect(f"{reverse('expenses:dashboard')}?{request.GET.urlencode()}")
    response = HttpResponse(content_type='text/csv; charset=utf-8')
    response['Content-Disposition'] = 'attachment; filename="expenses.csv"'
    response.write('\ufeff')
    writer = csv.writer(response)
    writer.writerow(('Date', 'Title', 'Category', 'Merchant', 'Payment method', 'Amount', 'Notes'))
    for expense in expenses:
        values = (
            expense.date.isoformat(),
            expense.title,
            expense.get_category_display(),
            expense.merchant,
            expense.get_payment_method_display(),
            expense.amount,
            expense.notes,
        )
        writer.writerow(tuple(_spreadsheet_safe(value) for value in values))
    return response


def _spreadsheet_safe(value):
    value = str(value)
    if value.lstrip(' \t\r\n').startswith(('=', '+', '-', '@')):
        return "'" + value
    return value
