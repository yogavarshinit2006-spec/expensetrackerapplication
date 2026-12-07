from django.core.validators import MinValueValidator
from django.db import migrations, models


class Migration(migrations.Migration):
    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="Expense",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("title", models.CharField(max_length=120)),
                ("category", models.CharField(choices=[("Food", "Food"), ("Transport", "Transport"), ("Shopping", "Shopping"), ("Rent", "Rent"), ("Bills", "Bills"), ("Health", "Health"), ("Entertainment", "Entertainment"), ("Other", "Other")], max_length=20)),
                ("amount", models.DecimalField(decimal_places=2, max_digits=12, validators=[MinValueValidator(0.01)])),
                ("date", models.DateField()),
                ("payment_method", models.CharField(choices=[("cash", "Cash"), ("card", "Card"), ("bank_transfer", "Bank transfer"), ("digital_wallet", "Digital wallet"), ("other", "Other")], default="card", max_length=20)),
                ("notes", models.TextField(blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
            ],
            options={"ordering": ["-date", "-created_at"]},
        ),
    ]
