from django.urls import path

from . import views

urlpatterns = [
    path("", views.dashboard, name="dashboard"),
    path("cadastro/", views.register, name="register"),
    path("movimentacoes/", views.transaction_list, name="transaction_list"),
    path("movimentacoes/nova/", views.transaction_create, name="transaction_create"),
    path(
        "movimentacoes/<int:pk>/editar/",
        views.transaction_update,
        name="transaction_update",
    ),
    path(
        "movimentacoes/<int:pk>/excluir/",
        views.transaction_delete,
        name="transaction_delete",
    ),
    path("categorias/", views.category_list, name="category_list"),
    path("categorias/nova/", views.category_create, name="category_create"),
    path("categorias/<int:pk>/editar/", views.category_update, name="category_update"),
    path(
        "categorias/<int:pk>/excluir/",
        views.category_delete,
        name="category_delete",
    ),
    path("relatorios/", views.report, name="report"),
    path(
        "relatorios/exportar.csv",
        views.export_transactions,
        name="export_transactions",
    ),
]
