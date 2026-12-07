from django.urls import path

from . import views

app_name = 'expenses'

urlpatterns = [
    path('expense/', views.dashboard, name='dashboard'),
    path('add/', views.expense_create, name='create'),
    path('export/', views.expense_export, name='export'),
    path('<int:pk>/', views.expense_detail, name='detail'),
    path('<int:pk>/edit/', views.expense_update, name='update'),
    path('<int:pk>/delete/', views.expense_delete, name='delete'),
]
