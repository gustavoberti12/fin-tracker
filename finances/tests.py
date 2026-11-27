from datetime import date
from urllib.parse import quote, urlsplit

from django.contrib.auth import get_user_model, urls
from django.core import mail
from django.template import response
from django.http import response
from django.test import TestCase, override_settings
from django.urls import reverse

from .models import Category, Transaction


User = get_user_model()


class FinancesFlowTests(TestCase):
	def setUp(self):
		self.user = User.objects.create_user(
			username="ana",
			email="ana@example.com",
			password="SenhaSegura!123",
			first_name="Ana",
		)
		self.other_user = User.objects.create_user(
			username="bruno",
			email="bruno@example.com",
			password="SenhaSegura!123",
		)
		self.category = Category.objects.create(
			user=self.user,
			name="Salário",
			type="income",
		)
		self.expense_category = Category.objects.create(
			user=self.user,
			name="Alimentação",
			type="expense",
		)


	def test_login_uses_email_and_redirects_to_dashboard(self):
		response = self.client.post(reverse("login"), {
			"email": "ANA@EXAMPLE.COM",
			"password": "SenhaSegura!123",
		})

		self.assertRedirects(response, reverse("home"))


	def test_profile_updates_full_name_and_email(self):
		self.client.force_login(self.user)

		response = self.client.post(reverse("profile"), {
			"full_name": "Ana Silva",
			"email": "ana.silva@example.com",
		})

		self.assertRedirects(response, reverse("profile"))
		self.user.refresh_from_db()
		self.assertEqual(self.user.get_full_name(), "Ana Silva")
		self.assertEqual(self.user.email, "ana.silva@example.com")


	def test_password_change_keeps_user_logged_in(self):
		self.client.force_login(self.user)

		response = self.client.post(reverse("profile_password_change"), {
			"old_password": "SenhaSegura!123",
			"new_password1": "NovaSenha!456",
			"new_password2": "NovaSenha!456",
		})

		self.assertRedirects(response, reverse("profile"))
		self.assertEqual(self.client.get(reverse("home")).status_code, 200)
		self.user.refresh_from_db()
		self.assertTrue(self.user.check_password("NovaSenha!456"))


	def test_password_change_shows_mismatched_password_error(self):
		self.client.force_login(self.user)

		response = self.client.post(reverse("profile_password_change"), {
			"old_password": "SenhaSegura!123",
			"new_password1": "NovaSenha!456",
			"new_password2": "OutraSenha!789",
		})

		self.assertEqual(response.status_code, 200)
		errors = response.context["form"].non_field_errors().as_data()
		self.assertIn("password_mismatch", [error.code for error in errors])
		self.assertContains(response, "As senhas não coincidem.")
		html = response.content.decode()
		self.assertLess(
			html.index("As senhas não coincidem."),
			html.index('id="id_old_password"'),
		)


	def test_password_change_fields_use_auth_form_style(self):
		self.client.force_login(self.user)

		response = self.client.get(reverse("profile_password_change"))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'name="old_password"')
		self.assertContains(response, 'name="new_password1"')
		self.assertContains(response, 'name="new_password2"')
		self.assertEqual(
			response.content.decode().count('class="form-control"'),
			3,
		)
		self.assertContains(response, "Senha atual")
		self.assertContains(response, "Nova senha")
		self.assertContains(response, "Confirme a nova senha")


	@override_settings(
		DEBUG=True,
		EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    )
	def test_password_reset_sends_email(self):
		response = self.client.post(reverse("password_reset"), {
			"email": self.user.email,
		})

		self.assertRedirects(response, reverse("password_reset_done"))
		self.assertEqual(len(mail.outbox), 1)
		self.assertIn("Redefinição de senha", mail.outbox[0].subject)


	@override_settings(DEBUG=True)
	def test_password_reset_email_input_uses_auth_form_style(self):
		response = self.client.get(reverse("password_reset"))

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'id="id_email"')
		self.assertContains(response, 'class="form-control"')


	@override_settings(
		DEBUG=True,
		EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    )
	def test_password_reset_link_can_be_opened_and_used(self):
		self.client.post(reverse("password_reset"), {
			"email": self.user.email,
		})
		reset_link = next(
			line.strip()
			for line in mail.outbox[0].body.splitlines()
			if "/r/" in line
		)

		response = self.client.get(urlsplit(reset_link).path)
		self.assertEqual(response.status_code, 302)
		set_password_path = urlsplit(response["Location"]).path

		response = self.client.get(set_password_path)
		self.assertContains(response, "Definir nova senha")
		self.assertContains(response, "class=\"form-control\"")
		self.assertContains(response, "Nova senha")
		self.assertContains(response, "Confirme a nova senha")
		self.assertEqual(
			response.content.decode().count('class="form-control"'),
			2,
		)

		response = self.client.post(set_password_path, {
			"new_password1": "NovaSenha!789",
			"new_password2": "NovaSenha!789",
		})
		self.assertRedirects(response, reverse("password_reset_complete"))
		self.user.refresh_from_db()
		self.assertTrue(self.user.check_password("NovaSenha!789"))


	@override_settings(
		DEBUG=True,
		EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend",
    )
	def test_password_reset_shows_mismatched_password_error(self):
		self.client.post(reverse("password_reset"), {
			"email": self.user.email,
		})
		reset_link = next(
			line.strip()
			for line in mail.outbox[0].body.splitlines()
			if "/r/" in line
		)
		response = self.client.get(urlsplit(reset_link).path)
		set_password_path = urlsplit(response["Location"]).path
		self.client.get(set_password_path)

		response = self.client.post(set_password_path, {
			"new_password1": "NovaSenha!789",
			"new_password2": "OutraSenha!654",
		})

		self.assertEqual(response.status_code, 200)
		errors = response.context["form"].errors.as_data()["new_password2"]
		self.assertIn("password_mismatch", [error.code for error in errors])
		self.assertContains(response, "As senhas não coincidem.")

	@override_settings(DEBUG=False)
	def test_password_reset_is_disabled_in_production(self):
		urls = [
            reverse("password_reset"),
            reverse("password_reset_done"),
            reverse("password_reset_confirm_legacy", args=["abc", "abc"]),
            reverse("password_reset_confirm_short", args=["abc", "abc"]),
            reverse("password_reset_complete"),
        ]

		for url in urls:
			with self.subTest(url=url):
				response = self.client.get(url)
				self.assertEqual(response.status_code, 404)

		response = self.client.post(
            reverse("password_reset"),
            {"email": self.user.email},
        )
		self.assertEqual(response.status_code, 404)

		response = self.client.get(reverse("login"))
		self.assertEqual(response.status_code, 200)
		self.assertNotContains(response, "Esqueci a senha")

	def test_registration_uses_correct_template(self):
		response = self.client.get(reverse("register"))

		self.assertEqual(response.status_code, 200)
		self.assertTemplateUsed(response, "registration/register.html")
		self.assertTemplateNotUsed(response, "registration/login.html")

	def test_registration_rejects_duplicate_email(self):
		response = self.client.post(reverse("register"), {
            "full_name": "Outra Ana",
            "email": "ANA@example.com",
            "password1": "OutraSenha!123",
            "password2": "OutraSenha!123",
            "privacy_acknowledged": "on",
            "adult_confirmation": "on",
            "fictional_data_confirmation": "on",
        })

		self.assertEqual(response.status_code, 200)
		self.assertContains(
            response,
            "Este e-mail já está cadastrado."
        )

	def test_registration_requires_privacy_confirmations(self):
		valid_data = {
            "full_name": "Maria Teste",
            "email": "maria@example.com",
            "password1": "SenhaSegura!789",
            "password2": "SenhaSegura!789",
            "privacy_acknowledged": "on",
            "adult_confirmation": "on",
            "fictional_data_confirmation": "on",
        }

		required_fields = [
            "privacy_acknowledged",
            "adult_confirmation",
            "fictional_data_confirmation",
        ]

		for field in required_fields:
			with self.subTest(field=field):
				data = valid_data.copy()
				data.pop(field)

				response = self.client.post(
                    reverse("register"),
                    data
                )

				self.assertEqual(response.status_code, 200)
				self.assertIn(
                    field,
                    response.context["form"].errors
                )
				self.assertFalse(
                    User.objects.filter(
                        email="maria@example.com"
                    ).exists()
                )

	
	def test_registration_with_privacy_confirmations(self):
		response = self.client.post(reverse("register"), {
            "full_name": "Maria Teste",
            "email": "maria@example.com",
            "password1": "SenhaSegura!789",
            "password2": "SenhaSegura!789",
            "privacy_acknowledged": "on",
            "adult_confirmation": "on",
            "fictional_data_confirmation": "on",
        })

		self.assertRedirects(response, reverse("home"))

		user = User.objects.get(email="maria@example.com")
		acknowledgments = user.privacy_acknowledgments.all()

		self.assertEqual(acknowledgments.count(), 1)

		acknowledgment = acknowledgments.get()
		self.assertEqual(acknowledgment.policy_version, "1.0")
		self.assertTrue(acknowledgment.privacy_acknowledged)
		self.assertTrue(acknowledgment.adult_confirmation)
		self.assertTrue(acknowledgment.fictional_data_confirmation)
		self.assertIsNotNone(acknowledgment.acknowledged_at)

	def test_dashboard_only_shows_current_user_transactions(self):
		Transaction.objects.create(
			user=self.user,
			category=self.category,
			type="income",
			amount="2500.00",
			description="Salário de setembro",
			date=date(2026, 9, 10),
		)
		other_category = Category.objects.create(
			user=self.other_user,
			name="Privada",
			type="expense",
		)
		Transaction.objects.create(
			user=self.other_user,
			category=other_category,
			type="expense",
			amount="100.00",
			description="Despesa privada",
			date=date(2026, 9, 10),
		)
		self.client.force_login(self.user)

		response = self.client.get(reverse("home"), {"year": 2026, "month": 9})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "Salário de setembro")
		self.assertNotContains(response, "Despesa privada")

		
	def test_dashboard_calculates_income_expense_and_balance(self):
		self.client.force_login(self.user)

		today = date.today()

		Transaction.objects.create(
			user=self.user,
			category=self.category,
			type="income",
			amount="1000.00",
			description="Salário do mês",
			date=today,
		)

		Transaction.objects.create(
			user=self.user,
			category=self.expense_category,
			type="expense",
			amount="250.00",
			description="Mercado",
			date=today,
		)

		Transaction.objects.create(
			user=self.user,
			category=self.expense_category,
			type="expense",
			amount="150.00",
			description="Almoço",
			date=today,
		)

		response = self.client.get(reverse("home"))

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context["total_income"], 1000.0)
		self.assertEqual(response.context["total_expense"], 400.0)
		self.assertEqual(response.context["balance"], 600.0)


	def test_user_cannot_access_another_users_transaction(self):
		other_category = Category.objects.create(
			user=self.other_user,
			name="Categoria privada",
			type="expense",
		)
		transaction = Transaction.objects.create(
			user=self.other_user,
			category=other_category,
			type="expense",
			amount="100.00",
			description="Transação privada",
			date=date(2026, 9, 10),
		)
		self.client.force_login(self.user)

		edit_response = self.client.get(
			reverse("transaction_update", args=[transaction.pk])
		)
		delete_response = self.client.post(
			reverse("transaction_delete", args=[transaction.pk])
		)

		self.assertEqual(edit_response.status_code, 404)
		self.assertEqual(delete_response.status_code, 404)
		self.assertTrue(Transaction.objects.filter(pk=transaction.pk).exists())


	def test_transaction_creation_belongs_to_logged_user(self):
		self.client.force_login(self.user)

		response = self.client.post(reverse("transaction_create"), {
			"type": "expense",
			"category": self.expense_category.pk,
			"amount": "35.50",
			"description": "Almoço",
			"date": "2026-09-12",
		})

		self.assertRedirects(response, reverse("home"))
		transaction = Transaction.objects.get(description="Almoço")
		self.assertEqual(transaction.user, self.user)

	
	def test_user_can_update_own_transaction(self):
		self.client.force_login(self.user)

		transaction = Transaction.objects.create(
			user=self.user,
			category=self.expense_category,
			type="expense",
			amount="35.50",
			description="Almoço",
			date=date(2026, 9, 12),
		)

		response = self.client.post(
			reverse("transaction_update", args=[transaction.pk]),
			{
				"type": "expense",
				"category": self.expense_category.pk,
				"amount": "50.00",
				"description": "Almoço de domingo",
				"date": "2026-09-12",
			},
		)

		self.assertRedirects(response, reverse("transaction_list"))

		transaction.refresh_from_db()

		self.assertEqual(transaction.description, "Almoço de domingo")
		self.assertEqual(transaction.amount, 50.00)
		self.assertEqual(transaction.type, "expense")
		self.assertEqual(transaction.category, self.expense_category)


	def test_user_can_update_transaction_and_keep_list_filters(self):
		self.client.force_login(self.user)
		transaction = Transaction.objects.create(
			user=self.user,
			category=self.expense_category,
			type="expense",
			amount="35.50",
			description="Almoço",
			date=date(2026, 9, 12),
		)
		list_query = "?year=2026&month=9&type=expense&page=2"
		return_url = f"{reverse('transaction_list')}{list_query}"

		edit_response = self.client.get(
			f"{reverse('transaction_update', args=[transaction.pk])}"
			f"?next={quote(return_url, safe='')}"
		)
		self.assertEqual(edit_response.status_code, 200)
		self.assertContains(
			edit_response,
			f'href="{return_url.replace("&", "&amp;")}"',
		)

		response = self.client.post(
			f"{reverse('transaction_update', args=[transaction.pk])}"
			f"?next={quote(return_url, safe='')}",
			{
				"next": return_url,
				"type": "expense",
				"category": self.expense_category.pk,
				"amount": "50.00",
				"description": "Almoço filtrado",
				"date": "2026-09-12",
			},
		)

		self.assertRedirects(
			response,
			return_url,
		)

	
	def test_user_can_delete_own_transaction(self):
		self.client.force_login(self.user)

		transaction = Transaction.objects.create(
			user=self.user,
			category=self.expense_category,
			type="expense",
			amount="35.50",
			description="Almoço",
			date=date(2026, 9, 12),
		)

		response = self.client.post(
			reverse("transaction_delete", args=[transaction.pk])
		)

		self.assertRedirects(response, reverse("transaction_list"))

		self.assertFalse(
			Transaction.objects.filter(pk=transaction.pk).exists()
		)


	def test_duplicate_category_is_rejected(self):
		self.client.force_login(self.user)

		response = self.client.post(reverse("category_create"), {
			"name": "SALÁRIO",
			"type": "income",
			"color": "#4CAF50",
		})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "Já existe uma categoria com este nome.")

	def test_accented_duplicate_category_is_rejected(self):
		Category.objects.create(
			user=self.user,
			name="Moradia",
			type="expense",
		)
		self.client.force_login(self.user)

		response = self.client.post(reverse("category_create"), {
			"name": "morádia",
			"type": "expense",
			"color": "#4CAF50",
		})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "Já existe uma categoria com este nome.")

	
	def test_transaction_rejects_category_with_different_type(self):
		self.client.force_login(self.user)

		response = self.client.post(reverse("transaction_create"), {
			"type": "expense",
			"category": self.category.pk,  # Categoria Salário: income
			"amount": "100.00",
			"description": "Teste de categoria incompatível",
			"date": "2026-09-12",
		})

		self.assertEqual(response.status_code, 200)
		self.assertContains(
			response,
			"A categoria selecionada não corresponde ao tipo"
		)
		self.assertFalse(
			Transaction.objects.filter(
				description="Teste de categoria incompatível"
			).exists()
		)


	def test_non_positive_transaction_amount_is_rejected(self):
		self.client.force_login(self.user)

		response = self.client.post(reverse("transaction_create"), {
			"type": "expense",
			"category": self.expense_category.pk,
			"amount": "0",
			"description": "Valor inválido",
			"date": "2026-09-12",
		})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, "O valor deve ser maior que zero.")
		self.assertFalse(Transaction.objects.filter(description="Valor inválido").exists())


	def test_reports_accept_custom_date_range(self):
		self.client.force_login(self.user)

		response = self.client.get(reverse("reports"), {
			"start_date": "2026-01-01",
			"end_date": "2026-09-30",
		})

		self.assertEqual(response.status_code, 200)
		self.assertContains(response, 'value="2026-01-01"')
		self.assertContains(response, 'value="2026-09-30"')

	
	def test_reports_calculate_totals_for_custom_date_range(self):
		self.client.force_login(self.user)

		Transaction.objects.create(
			user=self.user,
			category=self.category,
			type="income",
			amount="1000.00",
			description="Salário",
			date=date(2026, 9, 5),
		)

		Transaction.objects.create(
			user=self.user,
			category=self.expense_category,
			type="expense",
			amount="300.00",
			description="Mercado",
			date=date(2026, 9, 10),
		)

		# Esta transação está fora do período selecionado.
		Transaction.objects.create(
			user=self.user,
			category=self.category,
			type="income",
			amount="500.00",
			description="Receita de agosto",
			date=date(2026, 8, 15),
		)

		response = self.client.get(
			reverse("reports"),
			{
				"start_date": "2026-09-01",
				"end_date": "2026-09-30",
			},
		)

		self.assertEqual(response.status_code, 200)
		self.assertEqual(response.context["total_income"], 1000.0)
		self.assertEqual(response.context["total_expense"], 300.0)
		self.assertEqual(response.context["total_saved"], 700.0)


	def test_reports_use_daily_granularity_for_periods_up_to_31_days(self):
		self.client.force_login(self.user)

		response = self.client.get(
			reverse("reports"),
			{
				"start_date": "2026-09-01",
				"end_date": "2026-09-30",
			},
		)

		self.assertEqual(response.status_code, 200)
		self.assertEqual(len(response.context["monthly_rows"]), 30)
		self.assertEqual(response.context["aggregation_label"], "diário")
		self.assertContains(response, "Análise de Entradas x Saídas Diária")
		self.assertContains(response, "Evolução Temporal do Saldo Diário (Líquido)")


	def test_reports_use_monthly_granularity_for_periods_over_31_days(self):
		self.client.force_login(self.user)

		response = self.client.get(
			reverse("reports"),
			{
				"start_date": "2026-01-01",
				"end_date": "2026-09-30",
			},
		)

		self.assertEqual(response.status_code, 200)
		self.assertEqual(len(response.context["monthly_rows"]), 9)
		self.assertEqual(response.context["aggregation_label"], "mensal")
		self.assertContains(response, "Análise de Entradas x Saídas Mensal")
		self.assertContains(response, "Evolução Temporal do Saldo Mensal (Líquido)")


	
	def test_transaction_csv_export_contains_filtered_data(self):
		Transaction.objects.create(
			user=self.user,
			category=self.expense_category,
			type="expense",
			amount="42.75",
			description="Compra do mês",
			date=date(2026, 9, 15),
		)

		Transaction.objects.create(
			user=self.user,
			category=self.category,
			type="income",
			amount="1000.00",
			description="Salário do mês",
			date=date(2026, 9, 5),
		)

		# Mesmo tipo, mas fora do mês selecionado.
		Transaction.objects.create(
			user=self.user,
			category=self.expense_category,
			type="expense",
			amount="25.00",
			description="Compra de agosto",
			date=date(2026, 8, 15),
		)

		self.client.force_login(self.user)

		response = self.client.get(reverse("transaction_export_csv"), {
			"year": 2026,
			"month": 9,
			"type": "expense",
		})

		content = response.content.decode("utf-8-sig")

		self.assertEqual(response.status_code, 200)
		self.assertEqual(
			response["Content-Type"],
			"text/csv; charset=utf-8",
		)

		self.assertIn("Descrição", content)
		self.assertIn("Compra do mês", content)
		self.assertIn("Data;Descrição;Categoria;Tipo;Valor", content)
		self.assertIn("15/09/2026;Compra do mês;Alimentação;Despesa;R$ 42,75", content)

		self.assertNotIn("Salário do mês", content)
		self.assertNotIn("Compra de agosto", content)


	def test_transaction_csv_export_uses_hyphen_for_empty_description(self):
		Transaction.objects.create(
			user=self.user,
			category=self.expense_category,
			type="expense",
			amount="18.50",
			description="",
			date=date(2026, 9, 20),
		)
		self.client.force_login(self.user)

		response = self.client.get(reverse("transaction_export_csv"), {
			"year": 2026,
			"month": 9,
			"type": "expense",
		})

		content = response.content.decode("utf-8-sig")
		self.assertIn("20/09/2026;-;Alimentação;Despesa;R$ 18,50", content)


	def test_invalid_period_filters_use_safe_defaults(self):
		self.client.force_login(self.user)
		invalid_query = {"year": "abc", "month": "99"}

		for url in ["home", "transaction_list", "reports", "transaction_export_csv"]:
			response = self.client.get(reverse(url), invalid_query)
			self.assertEqual(response.status_code, 200, url)


	def test_category_with_transactions_cannot_be_deleted(self):
		Transaction.objects.create(
			user=self.user,
			category=self.category,
			type="income",
			amount="100.00",
			date=date(2026, 9, 1),
		)
		self.client.force_login(self.user)

		response = self.client.post(
			reverse("category_delete", args=[self.category.pk])
		)

		self.assertRedirects(response, reverse("category_list"))
		self.assertTrue(Category.objects.filter(pk=self.category.pk).exists())


	def test_user_cannot_delete_another_users_category(self):
		from django.contrib.auth import get_user_model

		other_user = get_user_model().objects.create_user(
			username="category_test_user",
			password="test-password",
		)
		self.client.force_login(other_user)

		response = self.client.post(
			reverse("category_delete", args=[self.category.pk])
		)

		self.assertEqual(response.status_code, 404)
		self.assertTrue(
			Category.objects.filter(pk=self.category.pk).exists()
		)