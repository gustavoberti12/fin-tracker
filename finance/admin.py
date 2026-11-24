from django.contrib import admin

# Register your models here.
from django.contrib import admin

from .models import Category, Transaction


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "kind", "owner")
    list_filter = ("kind",)
    search_fields = ("name", "owner__username")


@admin.register(Transaction)
class TransactionAdmin(admin.ModelAdmin):
    list_display = ("description", "kind", "amount", "date", "category", "owner")
    list_filter = ("kind", "date")
    search_fields = ("description", "owner__username")
