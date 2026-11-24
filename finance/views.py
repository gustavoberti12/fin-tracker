import csv
from datetime import date
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db.models import Sum
from django.http import HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import CategoryForm, RegistrationForm, TransactionForm
from .models import Category, Transaction


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard")
    form = RegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        return redirect("dashboard")
    return render(request, "finance/register.html", {"form": form})


def parse_date(value):
    try:
        return date.fromisoformat(value) if value else None
    except (TypeError, ValueError):
        return None


def filtered_transactions(request):
    transactions = Transaction.objects.filter(owner=request.user).select_related(
        "category"
    )
    start = parse_date(request.GET.get("start"))
    end = parse_date(request.GET.get("end"))
    kind = request.GET.get("kind")
    category_id = request.GET.get("category")
    if start:
        transactions = transactions.filter(date__gte=start)
    if end:
        transactions = transactions.filter(date__lte=end)
    if start and end and start > end:
        transactions = transactions.none()
    if kind in Transaction.Kind.values:
        transactions = transactions.filter(kind=kind)
    if category_id and category_id.isdigit():
        transactions = transactions.filter(category_id=category_id)
    return transactions, start, end


@login_required
def dashboard(request):
    today = timezone.localdate()
    month_transactions = Transaction.objects.filter(
        owner=request.user, date__year=today.year, date__month=today.month
    )
    income = month_transactions.filter(kind=Transaction.Kind.INCOME).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")
    expenses = month_transactions.filter(kind=Transaction.Kind.EXPENSE).aggregate(
        total=Sum("amount")
    )["total"] or Decimal("0.00")
    expense_categories = (
        month_transactions.filter(kind=Transaction.Kind.EXPENSE, category__isnull=False)
        .values("category__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")[:5]
    )
    maximum = max((item["total"] for item in expense_categories), default=Decimal("0"))
    for item in expense_categories:
        item["percent"] = int(item["total"] * 100 / maximum) if maximum else 0
    return render(
        request,
        "finance/dashboard.html",
        {
            "today": today,
            "income": income,
            "expenses": expenses,
            "balance": income - expenses,
            "expense_categories": expense_categories,
            "recent_transactions": Transaction.objects.filter(owner=request.user)
            .select_related("category")[:5],
        },
    )


@login_required
def transaction_list(request):
    transactions, start, end = filtered_transactions(request)
    return render(
        request,
        "finance/transaction_list.html",
        {
            "transactions": transactions,
            "categories": Category.objects.filter(owner=request.user),
            "start": start,
            "end": end,
            "kind": request.GET.get("kind", ""),
            "category_id": request.GET.get("category", ""),
        },
    )


@login_required
def transaction_create(request):
    form = TransactionForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Movimentação cadastrada.")
        return redirect("transaction_list")
    return render(
        request,
        "finance/transaction_form.html",
        {"form": form, "title": "Nova movimentação"},
    )


@login_required
def transaction_update(request, pk):
    transaction = get_object_or_404(Transaction, pk=pk, owner=request.user)
    form = TransactionForm(request.POST or None, instance=transaction, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Movimentação atualizada.")
        return redirect("transaction_list")
    return render(
        request,
        "finance/transaction_form.html",
        {"form": form, "title": "Editar movimentação"},
    )


@login_required
def transaction_delete(request, pk):
    transaction = get_object_or_404(Transaction, pk=pk, owner=request.user)
    if request.method == "POST":
        transaction.delete()
        messages.success(request, "Movimentação excluída.")
        return redirect("transaction_list")
    return render(
        request,
        "finance/transaction_confirm_delete.html",
        {"transaction": transaction},
    )


@login_required
def category_list(request):
    return render(
        request,
        "finance/category_list.html",
        {"categories": Category.objects.filter(owner=request.user)},
    )


@login_required
def category_create(request):
    form = CategoryForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Categoria cadastrada.")
        return redirect("category_list")
    return render(
        request,
        "finance/category_form.html",
        {"form": form, "title": "Nova categoria"},
    )


@login_required
def category_update(request, pk):
    category = get_object_or_404(Category, pk=pk, owner=request.user)
    form = CategoryForm(request.POST or None, instance=category, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Categoria atualizada.")
        return redirect("category_list")
    return render(
        request,
        "finance/category_form.html",
        {"form": form, "title": "Editar categoria"},
    )


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk, owner=request.user)
    if request.method == "POST":
        category.delete()
        messages.success(request, "Categoria excluída.")
        return redirect("category_list")
    return render(
        request, "finance/category_confirm_delete.html", {"category": category}
    )


@login_required
def report(request):
    transactions, start, end = filtered_transactions(request)
    if not start:
        start = date(timezone.localdate().year, timezone.localdate().month, 1)
        transactions = transactions.filter(date__gte=start)
    if not end:
        end = timezone.localdate()
        transactions = transactions.filter(date__lte=end)
    totals = transactions.values("kind").annotate(total=Sum("amount"))
    income = next(
        (item["total"] for item in totals if item["kind"] == Transaction.Kind.INCOME),
        Decimal("0.00"),
    )
    expenses = next(
        (item["total"] for item in totals if item["kind"] == Transaction.Kind.EXPENSE),
        Decimal("0.00"),
    )
    by_category = (
        transactions.filter(category__isnull=False)
        .values("category__name", "kind")
        .annotate(total=Sum("amount"))
        .order_by("category__name")
    )
    return render(
        request,
        "finance/report.html",
        {
            "transactions": transactions,
            "categories": Category.objects.filter(owner=request.user),
            "start": start,
            "end": end,
            "kind": request.GET.get("kind", ""),
            "category_id": request.GET.get("category", ""),
            "income": income,
            "expenses": expenses,
            "balance": income - expenses,
            "by_category": by_category,
        },
    )


def safe_csv_cell(value):
    value = str(value or "")
    if value.lstrip(" \t\r\n")[:1] in ("=", "+", "-", "@"):
        return f"'{value}"
    return value


@login_required
def export_transactions(request):
    transactions, _, _ = filtered_transactions(request)
    response = HttpResponse(content_type="text/csv; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="fin-tracker.csv"'
    response.write("\ufeff")
    writer = csv.writer(response)
    writer.writerow(["Data", "Tipo", "Categoria", "Descrição", "Valor (R$)"])
    for transaction in transactions:
        writer.writerow(
            [
                transaction.date.isoformat(),
                transaction.get_kind_display(),
                safe_csv_cell(transaction.category.name if transaction.category else ""),
                safe_csv_cell(transaction.description),
                transaction.amount,
            ]
        )
    return response
