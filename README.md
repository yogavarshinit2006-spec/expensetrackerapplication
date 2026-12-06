# Expense Tracker Management

## Reports application

The read-only reports module is available at `/reports/` and includes an
overview, expense list, monthly summary, and category total. Each report can be
downloaded as PDF or Excel (`.xlsx`).

The reports app does not create or own expense and income transactions. It
looks for `Expense` in the installed `expense` app and `Income` in the installed
`income` app. Both models should have an `amount` (or `total_amount`) field and
a `date`, `expense_date`, `income_date`, or `transaction_date` field. Expense
reports also use a `category` field when present; description search uses
`description`, `title`, or `notes` when present. Until those source models are
available, pages display an explanatory empty state rather than inventing
transaction data.

The project settings currently use SQLite. The reports app uses Django's ORM and
does not require a database-specific package; configure the project database
separately if deploying with MySQL.

To run the project from the `expensetracker` directory:

```powershell
python manage.py migrate
python manage.py runserver
```

Run the reports tests with:

```powershell
python manage.py test reports
```