from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User

from .models import Category, Transaction


class RegistrationForm(UserCreationForm):
    email = forms.EmailField(label="E-mail", required=True)

    class Meta:
        model = User
        fields = ("username", "email")
        labels = {"username": "Nome de usuário"}


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ("name", "kind")
        labels = {"name": "Nome", "kind": "Tipo"}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.owner = user

    def clean_name(self):
        return self.cleaned_data["name"].strip()

    def clean(self):
        cleaned_data = super().clean()
        name = cleaned_data.get("name")
        kind = cleaned_data.get("kind")
        if name and kind:
            duplicate = Category.objects.filter(
                owner=self.instance.owner, kind=kind, name__iexact=name
            ).exclude(pk=self.instance.pk)
            if duplicate.exists():
                self.add_error(
                    "name", "Você já possui uma categoria com este nome e tipo."
                )
        if (
            self.instance.pk
            and kind != self.instance.kind
            and self.instance.transactions.exists()
        ):
            self.add_error("kind", "Não é possível alterar o tipo de uma categoria já utilizada.")
        return cleaned_data


class TransactionForm(forms.ModelForm):
    class Meta:
        model = Transaction
        fields = ("kind", "category", "amount", "date", "description")
        widgets = {
            "date": forms.DateInput(attrs={"type": "date"}),
            "amount": forms.NumberInput(attrs={"min": "0.01", "step": "0.01"}),
        }
        labels = {
            "kind": "Tipo",
            "category": "Categoria",
            "amount": "Valor (R$)",
            "date": "Data",
            "description": "Descrição",
        }

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user
        self.instance.owner = user
        self.fields["category"].queryset = Category.objects.filter(owner=user)
        self.fields["category"].required = False

    def clean(self):
        cleaned_data = super().clean()
        category = cleaned_data.get("category")
        kind = cleaned_data.get("kind")
        if category and kind and category.kind != kind:
            self.add_error("category", "Escolha uma categoria do mesmo tipo.")
        return cleaned_data
