from django.contrib.auth import views as auth_views
from django.contrib.auth.views import PasswordResetConfirmView, PasswordResetView
from django.contrib import admin
from django.urls import path
from django.conf import settings
from django.http import Http404
from finances import views
from finances.forms import PasswordResetConfirmForm, PasswordResetRequestForm

def development_only(view):
    def wrapped_view(request, *args, **kwargs):
        if not settings.DEBUG:
            raise Http404
        return view(request, *args, **kwargs)

    return wrapped_view

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", views.home, name="home"),
    path("register/", views.register, name="register"),
    path("privacy/", views.privacy_policy, name="privacy_policy"),
    path("transactions/", views.transaction_list, name="transaction_list"),
    path("transactions/export/csv/", views.transaction_export_csv, name="transaction_export_csv"),
    path("reports/export/csv/", views.report_export_csv, name="report_export_csv"),
    path("categories/new/", views.category_create, name="category_create"),
    path("categories/", views.category_list, name="category_list"),
    path("reports/", views.reports, name="reports"),
    path("accounts/login/", views.login_view, name="login"),
    path("profile/", views.profile, name="profile"),
    path("profile/password/", views.password_change, name="profile_password_change"),
    path(
        "accounts/password_reset/",
        development_only(
            PasswordResetView.as_view(form_class=PasswordResetRequestForm)
        ),
        name="password_reset",
    ),
    path(
        "accounts/reset/<uidb64>/<token>/",
        development_only(
            PasswordResetConfirmView.as_view(form_class=PasswordResetConfirmForm)
        ),
        name="password_reset_confirm_legacy",
    ),
    path(
        "r/<uidb64>/<token>/",
        development_only(
            PasswordResetConfirmView.as_view(form_class=PasswordResetConfirmForm)
        ),
        name="password_reset_confirm_short",
    ),
    path("transactions/new/", views.transaction_create, name="transaction_create"),
    path("transactions/<int:pk>/edit/", views.transaction_update, name="transaction_update"),
    path("transactions/<int:pk>/delete/", views.transaction_delete, name="transaction_delete"),
    path("accounts/logout/", auth_views.LogoutView.as_view(), name="logout"),
    path(
        "accounts/password_reset/done/",
        development_only(auth_views.PasswordResetDoneView.as_view()),
        name="password_reset_done",
    ),
    path(
        "accounts/reset/done/",
        development_only(auth_views.PasswordResetCompleteView.as_view()),
        name="password_reset_complete",
    ),
    path("categories/<int:pk>/edit/", views.category_update, name="category_update"),
    path("categories/<int:pk>/delete/", views.category_delete, name="category_delete"),
]