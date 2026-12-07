from django.urls import path

from . import views

app_name = "expense"

urlpatterns = [
    path("expense/", views.dashboard, name="dashboard"),
    path("expense/add/", views.expense_create, name="create"),
    path("expense/<int:pk>/edit/", views.expense_update, name="edit"),
    path("expense/<int:pk>/delete/", views.expense_delete, name="delete"),
    path("expense/export/", views.expense_export, name="export"),
]
