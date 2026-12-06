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
        return cleaned_data


class MonthlyReportForm(forms.Form):
    month = forms.TypedChoiceField(
        choices=[(month, date(2000, month, 1).strftime("%B")) for month in range(1, 13)],
        coerce=int,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    year = forms.IntegerField(
        min_value=2000,
        max_value=9999,
        widget=forms.NumberInput(attrs={"class": "form-control"}),
    )


class CategoryReportForm(forms.Form):
    category = forms.ChoiceField(
        required=False,
        choices=(),
        widget=forms.Select(attrs={"class": "form-select"}),
    )

    def __init__(self, *args, categories=(), **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["category"].choices = [("", "Choose a category"), *categories]
