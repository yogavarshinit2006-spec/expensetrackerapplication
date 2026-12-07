from django import forms

from .models import Expense


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = ("title", "category", "amount", "date", "payment_method", "notes")
        widgets = {
            "title": forms.TextInput(attrs={"placeholder": "e.g. Weekly groceries"}),
            "amount": forms.NumberInput(attrs={"step": "0.01", "min": "0.01", "placeholder": "0.00"}),
            "date": forms.DateInput(attrs={"type": "date"}),
            "notes": forms.Textarea(attrs={"rows": 4, "placeholder": "Add expense details"}),
        }


class ExpenseFilterForm(forms.Form):
    q = forms.CharField(required=False, label="Search", max_length=120)
    category = forms.ChoiceField(
        required=False,
        choices=[("", "All categories")] + list(Expense.Category.choices),
    )
    date_from = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )
    date_to = forms.DateField(
        required=False,
        widget=forms.DateInput(attrs={"type": "date"}),
    )

    def clean(self):
        cleaned_data = super().clean()
        date_from = cleaned_data.get("date_from")
        date_to = cleaned_data.get("date_to")
        if date_from and date_to and date_from > date_to:
            self.add_error("date_to", "End date must be on or after the start date.")
        return cleaned_data
