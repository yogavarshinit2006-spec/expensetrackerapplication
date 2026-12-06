from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("expenses/", views.expense_report, name="expense_report"),
    path("monthly/", views.monthly_report, name="monthly_report"),
    path("category/", views.category_report, name="category_report"),
    path("download/<slug:report_type>/", views.download_report, name="download_report"),
]
