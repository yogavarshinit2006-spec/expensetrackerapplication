from django import forms

from .models import Expense


class ExpenseForm(forms.ModelForm):
    class Meta:
        model = Expense
        fields = (
            'title',
            'amount',
            'category',
            'date',
            'merchant',
            'payment_method',
            'notes',
        )
        widgets = {
            'title': forms.TextInput(attrs={'placeholder': 'e.g. Weekly groceries'}),
            'amount': forms.NumberInput(attrs={'placeholder': '0.00', 'step': '0.01', 'min': '0.01'}),
            'date': forms.DateInput(attrs={'type': 'date'}),
            'merchant': forms.TextInput(attrs={'placeholder': 'Where did you spend?'}),
            'notes': forms.Textarea(attrs={'rows': 4, 'placeholder': 'Add any helpful details...'}),
        }


class ExpenseFilterForm(forms.Form):
    q = forms.CharField(required=False, label='Search')
    category = forms.ChoiceField(
        required=False,
        choices=[('', 'All categories'), *Expense.Category.choices],
    )
    date_from = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))
    date_to = forms.DateField(required=False, widget=forms.DateInput(attrs={'type': 'date'}))

    def clean(self):
        cleaned_data = super().clean()
        start = cleaned_data.get('date_from')
        end = cleaned_data.get('date_to')
        if start and end and start > end:
            self.add_error('date_to', 'End date must be on or after the start date.')
        return cleaned_data
