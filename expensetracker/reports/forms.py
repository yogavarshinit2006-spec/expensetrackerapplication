<<<<<<< HEAD
from datetime import date

from django import forms


class ExpenseFilterForm(forms.Form):
    start_date = forms.DateField(
        required=False,
        label="From",
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
    )
    end_date = forms.DateField(
        required=False,
        label="To",
        widget=forms.DateInput(attrs={"type": "date", "class": "form-control"}),
    )
    category = forms.ChoiceField(
        required=False,
        choices=(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    search = forms.CharField(
        required=False,
        label="Description",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "Search descriptions",
            }
        ),
    )

    def __init__(self, *args, categories=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].choices = [("", "All categories"), *categories]

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get("start_date")
        end_date = cleaned_data.get("end_date")
        if start_date and end_date and start_date > end_date:
            self.add_error("end_date", "The end date must be on or after the start date.")
=======
from django import forms

from .models import Category


class ExpenseFilterForm(forms.Form):
    """Optional filters for the expense list and its downloads."""

    start_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    end_date = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={'type': 'date'}),
    )
    category = forms.ModelChoiceField(
        queryset=Category.objects.none(),
        required=False,
        empty_label='All categories',
    )
    search = forms.CharField(
        required=False,
        max_length=200,
        label='Description',
        widget=forms.TextInput(attrs={'placeholder': 'Search description'}),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.all()
        for field in self.fields.values():
            widget = field.widget
            css_class = 'form-select' if isinstance(widget, forms.Select) else 'form-control'
            widget.attrs['class'] = css_class

    def clean(self):
        cleaned_data = super().clean()
        start_date = cleaned_data.get('start_date')
        end_date = cleaned_data.get('end_date')
        if start_date and end_date and start_date > end_date:
            self.add_error('end_date', 'End date must be on or after start date.')
>>>>>>> eeadab6 (report module completed)
        return cleaned_data


class MonthlyReportForm(forms.Form):
<<<<<<< HEAD
    month = forms.TypedChoiceField(
        choices=[(month, date(2000, month, 1).strftime("%B")) for month in range(1, 13)],
        coerce=int,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    year = forms.IntegerField(
        min_value=2000,
        max_value=9999,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
=======
    """Select the month and year displayed in the monthly report."""

    MONTHS = (
        (1, 'January'), (2, 'February'), (3, 'March'), (4, 'April'),
        (5, 'May'), (6, 'June'), (7, 'July'), (8, 'August'),
        (9, 'September'), (10, 'October'), (11, 'November'), (12, 'December'),
    )

    month = forms.TypedChoiceField(
        choices=MONTHS,
        coerce=int,
        widget=forms.Select(attrs={'class': 'form-select'}),
    )
    year = forms.IntegerField(
        min_value=1900,
        max_value=9999,
        widget=forms.NumberInput(attrs={
            'min': 1900,
            'max': 9999,
            'class': 'form-control',
        }),
>>>>>>> eeadab6 (report module completed)
    )


class CategoryReportForm(forms.Form):
<<<<<<< HEAD
    category = forms.ChoiceField(
        required=False,
        choices=(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, categories=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].choices = [("", "Choose a category"), *categories]
=======
    """Choose a category for its expense report."""

    category = forms.ModelChoiceField(
        queryset=Category.objects.none(),
        empty_label='Choose a category',
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields['category'].queryset = Category.objects.all()
        self.fields['category'].widget.attrs['class'] = 'form-select'
>>>>>>> eeadab6 (report module completed)
