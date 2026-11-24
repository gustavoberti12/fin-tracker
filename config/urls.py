from django.contrib import admin
from django.urls import path, include
from finances import views

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("transactions/", views.transaction_list, name="transaction_list"),
    path("transactions/export/csv/", views.transaction_export_csv, name="transaction_export_csv"),
    path("reports/export/csv/", views.report_export_csv, name="report_export_csv"),
    path("categories/new/", views.category_create, name="category_create"),
    path("categories/", views.category_list, name="category_list"),
    path("reports/", views.reports, name="reports"),
    path("accounts/login/", views.login_view, name="login"),
    path("profile/", views.profile, name="profile"),
    path("profile/password/", views.password_change, name="profile_password_change"),
    path("transactions/new/", views.transaction_create, name="transaction_create"),
    path("transactions/<int:pk>/edit/", views.transaction_update, name="transaction_update"),
    path("transactions/<int:pk>/delete/", views.transaction_delete, name="transaction_delete"),
    path("accounts/", include("django.contrib.auth.urls")),
    path("categories/<int:pk>/edit/", views.category_update, name="category_update"),
    path("categories/<int:pk>/delete/", views.category_delete, name="category_delete"),
]