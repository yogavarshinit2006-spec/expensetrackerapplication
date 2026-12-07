from django.urls import path

from . import views

app_name = "income"

urlpatterns = [
    path("income/", views.dashboard, name="dashboard"),
    path("add/", views.income_create, name="create"),
    path("<int:pk>/edit/", views.income_update, name="edit"),
    path("<int:pk>/delete/", views.income_delete, name="delete"),
    path("export/", views.income_export, name="export"),
]
