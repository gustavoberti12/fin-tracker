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
