from django import forms

from .models import Budget


class BudgetForm(forms.ModelForm):
    """Budget form with beginner-friendly choices and Bootstrap styling."""

    month = forms.TypedChoiceField(
        choices=[(month, f"{month:02d}") for month in range(1, 13)],
        coerce=int,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    year = forms.TypedChoiceField(
        choices=[(year, year) for year in range(2023, 2031)],
        coerce=int,
        widget=forms.Select(attrs={"class": "form-select"}),
    )
    amount = forms.DecimalField(
        min_value=0.01,
        max_digits=12,
        decimal_places=2,
        widget=forms.NumberInput(
            attrs={"class": "form-control", "min": "0.01", "step": "0.01"}
        ),
    )

    class Meta:
        model = Budget
        fields = ["category", "month", "year", "amount", "notes"]
        widgets = {
            "category": forms.Select(attrs={"class": "form-select"}),
            "notes": forms.Textarea(
                attrs={"class": "form-control", "rows": 4, "placeholder": "Optional notes"}
            ),
        }
