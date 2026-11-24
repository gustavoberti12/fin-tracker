from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Transaction


class FinanceViewsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="ana")
        self.other_user = User.objects.create_user(username="bia")
        self.income_category = Category.objects.create(
            owner=self.user, name="Salário", kind=Category.Kind.INCOME
        )
        self.expense_category = Category.objects.create(
            owner=self.user, name="Moradia", kind=Category.Kind.EXPENSE
        )
        self.client.force_login(self.user)

    def create_transaction(self, **overrides):
        values = {
            "owner": self.user,
            "category": self.expense_category,
            "kind": Transaction.Kind.EXPENSE,
            "amount": Decimal("25.50"),
            "date": timezone.localdate(),
            "description": "Conta de luz",
        }
        values.update(overrides)
        return Transaction.objects.create(**values)

    def test_registration_creates_account_and_logs_user_in(self):
        self.client.logout()
        response = self.client.post(
            reverse("register"),
            {
                "username": "carla",
                "email": "carla@example.com",
                "password1": "Strong-pass-420!",
                "password2": "Strong-pass-420!",
            },
        )

        self.assertRedirects(response, reverse("dashboard"))
        user = User.objects.get(username="carla")
        self.assertEqual(int(self.client.session["_auth_user_id"]), user.pk)

    def test_dashboard_summarizes_only_current_users_monthly_transactions(self):
        self.create_transaction()
        self.create_transaction(
            category=self.income_category,
            kind=Transaction.Kind.INCOME,
            amount=Decimal("100.00"),
            description="Salário",
        )
        Transaction.objects.create(
            owner=self.other_user,
            kind=Transaction.Kind.INCOME,
            amount=Decimal("900.00"),
            date=timezone.localdate(),
            description="Privado",
        )

        response = self.client.get(reverse("dashboard"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["income"], Decimal("100.00"))
        self.assertEqual(response.context["expenses"], Decimal("25.50"))
        self.assertEqual(response.context["balance"], Decimal("74.50"))
        self.assertEqual(len(response.context["recent_transactions"]), 2)

    def test_transaction_list_filters_by_date_and_kind(self):
        today = timezone.localdate()
        self.create_transaction(date=today, description="Hoje")
        self.create_transaction(
            date=date(today.year, today.month, max(1, today.day - 1)),
            description="Ontem",
        )
        response = self.client.get(
            reverse("transaction_list"),
            {"start": today.isoformat(), "end": today.isoformat(), "kind": "expense"},
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            [item.description for item in response.context["transactions"]], ["Hoje"]
        )

    def test_transaction_create_rejects_another_users_category_and_negative_amount(self):
        foreign_category = Category.objects.create(
            owner=self.other_user, name="Privada", kind=Category.Kind.EXPENSE
        )
        url = reverse("transaction_create")
        base_data = {
            "kind": "expense",
            "amount": "10.00",
            "date": timezone.localdate().isoformat(),
            "description": "Teste",
        }

        foreign_response = self.client.post(
            url, {**base_data, "category": foreign_category.pk}
        )
        negative_response = self.client.post(
            url, {**base_data, "category": self.expense_category.pk, "amount": "-1.00"}
        )

        self.assertEqual(foreign_response.status_code, 200)
        self.assertEqual(negative_response.status_code, 200)
        self.assertFalse(Transaction.objects.exists())

    def test_users_cannot_edit_or_delete_another_users_transaction(self):
        transaction = self.create_transaction()
        self.client.force_login(self.other_user)

        self.assertEqual(
            self.client.get(
                reverse("transaction_update", args=[transaction.pk])
            ).status_code,
            404,
        )
        self.assertEqual(
            self.client.post(
                reverse("transaction_delete", args=[transaction.pk])
            ).status_code,
            404,
        )
        self.assertTrue(Transaction.objects.filter(pk=transaction.pk).exists())

    def test_report_and_csv_use_selected_period_and_escape_formula_cells(self):
        today = timezone.localdate()
        self.create_transaction(description="=SUM(A1:A2)", date=today)
        self.create_transaction(
            description="Out of range",
            date=date(today.year - 1, today.month, min(today.day, 28)),
        )
        params = {"start": today.isoformat(), "end": today.isoformat()}

        report_response = self.client.get(reverse("report"), params)
        csv_response = self.client.get(reverse("export_transactions"), params)

        self.assertEqual(report_response.status_code, 200)
        self.assertEqual(report_response.context["expenses"], Decimal("25.50"))
        self.assertContains(csv_response, "'=SUM(A1:A2)")
        self.assertNotContains(csv_response, "Out of range")

    def test_category_create_is_private_and_category_kind_cannot_change_when_used(self):
        response = self.client.post(
            reverse("category_create"), {"name": "Transporte", "kind": "expense"}
        )
        self.assertRedirects(response, reverse("category_list"))
        self.assertTrue(
            Category.objects.filter(
                owner=self.user, name="Transporte", kind=Category.Kind.EXPENSE
            ).exists()
        )

        self.create_transaction()
        update_response = self.client.post(
            reverse("category_update", args=[self.expense_category.pk]),
            {"name": "Moradia", "kind": "income"},
        )
        self.assertEqual(update_response.status_code, 200)
        self.expense_category.refresh_from_db()
        self.assertEqual(self.expense_category.kind, Category.Kind.EXPENSE)

    def test_private_views_redirect_anonymous_visitors(self):
        self.client.logout()
        response = self.client.get(reverse("transaction_list"))
        self.assertRedirects(
            response, f"{reverse('login')}?next={reverse('transaction_list')}"
        )
