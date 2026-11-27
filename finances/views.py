from calendar import monthrange
import csv
from datetime import date, datetime, timedelta

from django.contrib.auth import login, update_session_auth_hash
from django.contrib.auth.decorators import login_required
from django.db import IntegrityError
from django.db import transaction
from django.db.models import Sum
from django.db.models.deletion import ProtectedError
from django.contrib import messages
from django.core.paginator import Paginator
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils.http import url_has_allowed_host_and_scheme
from django.http import HttpResponse
from django.views.decorators.http import require_POST
from django.conf import settings

from .forms import (
    CategoryForm,
    EmailLoginForm,
    ProfileForm,
    ProfilePasswordChangeForm,
    RegisterForm,
    TransactionForm,
)
from .models import Category, Transaction
from .models import PrivacyAcknowledgment


def selected_period(request):
    today = date.today()
    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))
        if not 1 <= month <= 12:
            raise ValueError
    except (TypeError, ValueError):
        year = today.year
        month = today.month
    return year, month


def selected_report_dates(request):
    today = date.today()
    selected_year, selected_month = selected_period(request)
    has_custom_range = "start_date" in request.GET or "end_date" in request.GET
    if has_custom_range:
        default_start = date(selected_year, selected_month, 1)
        default_end = date(
            selected_year,
            selected_month,
            monthrange(selected_year, selected_month)[1],
        )
    else:
        default_start = date(selected_year, 1, 1)
        default_end = today if selected_year == today.year else date(
            selected_year,
            selected_month,
            monthrange(selected_year, selected_month)[1],
        )

    try:
        start_date = datetime.strptime(
            request.GET.get("start_date", default_start.isoformat()),
            "%Y-%m-%d",
        ).date()
        end_date = datetime.strptime(
            request.GET.get("end_date", default_end.isoformat()),
            "%Y-%m-%d",
        ).date()
    except ValueError:
        start_date = default_start
        end_date = default_end

    if start_date > end_date:
        start_date, end_date = end_date, start_date

    return selected_year, selected_month, start_date, end_date


@login_required
def home(request):
    selected_year, selected_month = selected_period(request)

    categories = Category.objects.filter(user=request.user)
    transactions = Transaction.objects.filter(
        user=request.user,
        date__year=selected_year,
        date__month=selected_month
    ).order_by("-date")

    total_income = sum(
        t.amount for t in transactions
        if t.type == "income"
    )

    total_expense = sum(
        t.amount for t in transactions
        if t.type == "expense"
    )

    balance = total_income - total_expense

    category_chart_rows = list(
        transactions.filter(type="expense")
        .values("category__name", "category__color")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    expense_total = float(total_expense)
    for row in category_chart_rows:
        row["total"] = float(row["total"])
        row["percentage"] = round(
            (row["total"] / expense_total * 100) if expense_total else 0,
            1,
        )

    monthly_chart_rows = []
    selected_period_index = selected_year * 12 + selected_month - 1
    for offset in range(5, -1, -1):
        period = selected_period_index - offset
        year, month_index = divmod(period, 12)
        month = month_index + 1
        monthly_transactions = Transaction.objects.filter(
            user=request.user,
            date__year=year,
            date__month=month,
        )
        monthly_chart_rows.append({
            "label": f"{month:02d}/{year}",
            "income": float(
                monthly_transactions.filter(type="income")
                .aggregate(total=Sum("amount"))["total"] or 0
            ),
            "expense": float(
                monthly_transactions.filter(type="expense")
                .aggregate(total=Sum("amount"))["total"] or 0
            ),
        })

    return render(request, "home.html", {
        "title": "Dashboard",
        "display_name": request.user.get_full_name() or request.user.username,
        "categories": categories,
        "transactions": transactions,
        "total_income": float(total_income),
        "total_expense": float(total_expense),
        "balance": float(balance),
        "selected_year": selected_year,
        "selected_month": selected_month,
        "selected_period": f"{selected_month:02d}/{selected_year}",
        "transaction_count": transactions.count(),
        "chart_income": float(total_income),
        "chart_expense": float(total_expense),
        "category_chart_rows": category_chart_rows,
        "monthly_chart_rows": monthly_chart_rows,
    })


def register(request):
    if request.method == "POST":
        form = RegisterForm(request.POST)
        if form.is_valid():
            with transaction.atomic():
                user = form.save()
                PrivacyAcknowledgment.objects.create(
                    user=user,
                    policy_version="1.0",
                    privacy_acknowledged=form.cleaned_data["privacy_acknowledged"],
                    adult_confirmation=form.cleaned_data["adult_confirmation"],
                    fictional_data_confirmation=form.cleaned_data["fictional_data_confirmation"],
                )

            login(request, user)
            return redirect("home")
    else:
        form = RegisterForm()

    return render(request, "registration/register.html", {"form": form})


def login_view(request):
    form = EmailLoginForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.get_user()
        user.backend = "django.contrib.auth.backends.ModelBackend"
        login(request, user)
        return redirect(request.GET.get("next") or "home")

    return render(request, "registration/login.html", {
        "form": form,
        "password_reset_enabled": settings.DEBUG,
    })


@login_required
def profile(request):
    form = ProfileForm(request.POST or None, instance=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect("profile")

    return render(request, "profile.html", {"form": form})


@login_required
def password_change(request):
    form = ProfilePasswordChangeForm(request.user, request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        update_session_auth_hash(request, user)
        return redirect("profile")

    return render(request, "password_change.html", {"form": form})


@login_required
def transaction_list(request):
    selected_year, selected_month = selected_period(request)
    selected_type = request.GET.get("type", "")

    transactions = Transaction.objects.filter(
        user=request.user,
        date__year=selected_year,
        date__month=selected_month,
    ).select_related("category").order_by("-date", "-created_at")

    if selected_type in {"income", "expense"}:
        transactions = transactions.filter(type=selected_type)

    paginator = Paginator(transactions, 10)
    transactions_page = paginator.get_page(request.GET.get("page"))

    return render(request, "transactions.html", {
        "transactions": transactions_page,
        "page_obj": transactions_page,
        "selected_year": selected_year,
        "selected_month": selected_month,
        "selected_type": selected_type,
        "list_query": request.GET.urlencode(),
    })


@login_required
def transaction_export_csv(request):
    selected_year, selected_month = selected_period(request)
    selected_type = request.GET.get("type", "")

    transactions = Transaction.objects.filter(
        user=request.user,
        date__year=selected_year,
        date__month=selected_month,
    ).select_related("category").order_by("-date", "-created_at")

    if selected_type in {"income", "expense"}:
        transactions = transactions.filter(type=selected_type)

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = (
        f'attachment; filename="fintracker-{selected_year}-{selected_month:02d}.csv"'
    )
    response.write("\ufeff")
    writer = csv.writer(
        response,
        delimiter=";",
        lineterminator="\r\n",
    )
    writer.writerow(["Data", "Descrição", "Categoria", "Tipo", "Valor"])
    for transaction in transactions:
        writer.writerow([
            transaction.date.strftime("%d/%m/%Y"),
            transaction.description or "-",
            transaction.category.name,
            transaction.get_type_display(),
            f"R$ {transaction.amount:.2f}".replace(".", ","),
        ])

    return response


@login_required
def report_export_csv(request):
    selected_year, selected_month, start_date, end_date = selected_report_dates(request)
    transactions = Transaction.objects.filter(
        user=request.user,
        date__range=(start_date, end_date),
    ).select_related("category").order_by("-date", "-created_at")

    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = (
        f'attachment; filename="fintracker-relatorio-{selected_year}-{selected_month:02d}.csv"'
    )
    response.write("\ufeff")
    writer = csv.writer(
        response,
        delimiter=";",
        lineterminator="\r\n",
    )
    writer.writerow(["Data", "Descrição", "Categoria", "Tipo", "Valor"])
    for transaction in transactions:
        writer.writerow([
            transaction.date.strftime("%d/%m/%Y"),
            transaction.description or "-",
            transaction.category.name,
            transaction.get_type_display(),
            f"R$ {transaction.amount:.2f}".replace(".", ","),
        ])

    return response


@login_required
def category_list(request):
    categories = Category.objects.filter(user=request.user)
    return render(request, "categories.html", {"categories": categories})


@login_required
def reports(request):
    selected_year, selected_month, start_date, end_date = selected_report_dates(request)

    period_transactions = Transaction.objects.filter(
        user=request.user,
        date__range=(start_date, end_date),
    )

    total_income = float(
        period_transactions.filter(type="income")
        .aggregate(total=Sum("amount"))["total"] or 0
    )
    total_expense = float(
        period_transactions.filter(type="expense")
        .aggregate(total=Sum("amount"))["total"] or 0
    )
    total_saved = total_income - total_expense

    category_rows = list(
        period_transactions.filter(type="expense")
        .values("category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    for row in category_rows:
        row["total"] = float(row["total"])
        row["percentage"] = round(
            (row["total"] / total_expense * 100) if total_expense else 0,
            1,
        )

    period_days = (end_date - start_date).days + 1
    use_daily_granularity = period_days <= 31
    period_rows = []
    month_names = [
        "Jan", "Fev", "Mar", "Abr", "Mai", "Jun",
        "Jul", "Ago", "Set", "Out", "Nov", "Dez",
    ]
    if use_daily_granularity:
        current_day = start_date
        while current_day <= end_date:
            bucket_transactions = period_transactions.filter(date=current_day)
            label = current_day.strftime("%d/%m")
            current_day += timedelta(days=1)
            income = float(
                bucket_transactions.filter(type="income")
                .aggregate(total=Sum("amount"))["total"] or 0
            )
            expense = float(
                bucket_transactions.filter(type="expense")
                .aggregate(total=Sum("amount"))["total"] or 0
            )
            period_rows.append({
                "label": label,
                "income": income,
                "expense": expense,
                "net_balance": income - expense,
            })
    else:
        current_month = date(start_date.year, start_date.month, 1)
        last_month = date(end_date.year, end_date.month, 1)
        while current_month <= last_month:
            month_start = current_month
            if current_month.month == 12:
                next_month = date(current_month.year + 1, 1, 1)
            else:
                next_month = date(current_month.year, current_month.month + 1, 1)
            month_end = next_month - timedelta(days=1)
            bucket_start = max(start_date, month_start)
            bucket_end = min(end_date, month_end)
            bucket_transactions = period_transactions.filter(
                date__range=(bucket_start, bucket_end)
            )
            income = float(
                bucket_transactions.filter(type="income")
                .aggregate(total=Sum("amount"))["total"] or 0
            )
            expense = float(
                bucket_transactions.filter(type="expense")
                .aggregate(total=Sum("amount"))["total"] or 0
            )
            period_rows.append({
                "label": f"{month_names[current_month.month - 1]} {current_month.year}",
                "income": income,
                "expense": expense,
                "net_balance": income - expense,
            })
            current_month = next_month

    aggregation_label = "diário" if use_daily_granularity else "mensal"
    analysis_title = (
        "Análise de Entradas x Saídas Diária"
        if use_daily_granularity
        else "Análise de Entradas x Saídas Mensal"
    )
    analysis_description = (
        "Valores diários no período selecionado."
        if use_daily_granularity
        else "Valores mensais no período selecionado."
    )
    balance_title = (
        "Evolução Temporal do Saldo Diário (Líquido)"
        if use_daily_granularity
        else "Evolução Temporal do Saldo Mensal (Líquido)"
    )
    balance_description = (
        "Receitas menos despesas em cada dia do período analisado."
        if use_daily_granularity
        else "Receitas menos despesas em cada mês do período analisado."
    )
    comparison_title = (
        "Entradas vs Saídas diárias"
        if use_daily_granularity
        else "Entradas vs Saídas mensais"
    )

    return render(request, "reports.html", {
        "category_rows": category_rows,
        "monthly_rows": period_rows,
        "aggregation_label": aggregation_label,
        "analysis_title": analysis_title,
        "analysis_description": analysis_description,
        "balance_title": balance_title,
        "balance_description": balance_description,
        "comparison_title": comparison_title,
        "total_saved": total_saved,
        "total_income": total_income,
        "total_expense": total_expense,
        "selected_year": selected_year,
        "selected_month": selected_month,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "start_date_display": start_date.strftime("%d/%m/%Y"),
        "end_date_display": end_date.strftime("%d/%m/%Y"),
    })


@login_required
def category_create(request):
    if request.method == "POST":
        form = CategoryForm(request.POST, user=request.user)
        if form.is_valid():
            category = form.save(commit=False)
            category.user = request.user
            try:
                category.save()
            except IntegrityError:
                form.add_error("name", "Já existe uma categoria com este nome.")
            else:
                return redirect("home")
    else:
        form = CategoryForm(user=request.user)

    return render(request, "category_form.html", {"form": form})


@login_required
def transaction_create(request):
    form = TransactionForm(
        request.POST or None,
        user=request.user
    )

    if request.method == "POST" and form.is_valid():
        transaction = form.save(commit=False)
        transaction.user = request.user
        transaction.save()
        return redirect("home")

    return render(request, "transaction_form.html", {"form": form})


@login_required
def transaction_update(request, pk):
    transaction = get_object_or_404(
        Transaction,
        pk=pk,
        user=request.user
    )

    return_url = request.POST.get("next") or request.GET.get("next")
    if not (
        return_url
        and url_has_allowed_host_and_scheme(
            return_url,
            allowed_hosts={request.get_host()},
            require_https=request.is_secure(),
        )
    ):
        return_url = reverse("transaction_list")

    form = TransactionForm(
        request.POST or None,
        instance=transaction,
        user=request.user
    )

    if request.method == "POST" and form.is_valid():
        form.save()
        return redirect(return_url)

    return render(
        request,
        "transaction_form.html",
        {"form": form, "return_url": return_url}
    )


@login_required
@require_POST
def transaction_delete(request, pk):
    transaction = get_object_or_404(Transaction, pk=pk, user=request.user)
    transaction.delete()
    return_url = request.POST.get("next")
    if return_url and url_has_allowed_host_and_scheme(
        return_url,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(return_url)
    return redirect("transaction_list")

@login_required
def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)

    if request.method == "POST":
        form = CategoryForm(request.POST, instance=category, user=request.user)
        if form.is_valid():
            form.save()
            return redirect("home")
    else:
        form = CategoryForm(instance=category, user=request.user)

    return render(request, "category_form.html", {"form": form})

@login_required
@require_POST
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    try:
        category.delete()
    except ProtectedError:
        messages.error(
            request,
            "Não é possível excluir esta categoria porque existem transações associadas.",
        )
    return redirect("category_list")


def privacy_policy(request):
    return render(request, "privacy_policy.html")