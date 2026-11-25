import unicodedata

from django import forms
from django.contrib.auth import get_user_model
from django.contrib.auth.forms import (
    PasswordChangeForm as DjangoPasswordChangeForm,
    PasswordResetForm,
    SetPasswordForm as DjangoSetPasswordForm,
    UserCreationForm,
)
from .models import Category, Transaction

User = get_user_model()


def normalize_category_name(value):
    normalized = unicodedata.normalize("NFKD", value)
    without_accents = "".join(
        character for character in normalized
        if not unicodedata.combining(character)
    )
    return without_accents.casefold()



class RegisterForm(UserCreationForm):
    full_name = forms.CharField(max_length=150, label="Nome completo")
    email = forms.EmailField(required=True, label="E-mail")
    password1 = forms.CharField(
        label="Senha",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "autocomplete": "new-password",
            }
        ),
        help_text=(
            "A senha deve ter pelo menos 8 caracteres, não ser muito semelhante "
            "aos seus dados pessoais, não ser uma senha comum e não conter "
            "apenas números."
        ),
    )
    password2 = forms.CharField(
        label="Confirme a senha",
        strip=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control",
                "autocomplete": "new-password",
            }
        ),
        help_text="Digite novamente a mesma senha para confirmação.",
    )

    error_messages = {
        **UserCreationForm.error_messages,
        "password_mismatch": "As senhas não coincidem.",
    }

    privacy_acknowledged = forms.BooleanField(
        required=True,
        label="Li e estou ciente da Política de Privacidade.",
        widget=forms.CheckboxInput(
            attrs={"class": "form-check-input"}
        ),
        error_messages={
            "required": "É necessário confirmar a ciência da Política de Privacidade."
        },
    )

    adult_confirmation = forms.BooleanField(
        required=True,
        label="Declaro possuir 18 anos ou mais.",
        widget=forms.CheckboxInput(
            attrs={"class": "form-check-input"}
        ),
        error_messages={
            "required": "A participação nos testes é restrita a maiores de 18 anos."
        },
    )

    fictional_data_confirmation = forms.BooleanField(
        required=True,
        label="Comprometo-me a utilizar apenas dados financeiros fictícios.",
        widget=forms.CheckboxInput(
            attrs={"class": "form-check-input"}
        ),
        error_messages={
            "required": "É necessário confirmar a utilização de dados fictícios."
        },
    )

    class Meta:
        model = User
        fields = ["full_name", "email", "password1", "password2"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields.pop("username", None)
        self.fields["full_name"].widget.attrs.update({"class": "form-control"})
        self.fields["email"].widget.attrs.update({"class": "form-control"})

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Este e-mail já está cadastrado.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        full_name = self.cleaned_data["full_name"].strip()
        first_name, _, last_name = full_name.partition(" ")
        username_base = self.cleaned_data["email"].split("@", 1)[0][:140]
        username = username_base
        suffix = 1
        while User.objects.filter(username=username).exists():
            username = f"{username_base}{suffix}"
            suffix += 1

        user.username = username
        user.first_name = first_name
        user.last_name = last_name
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
            self.save_m2m()
        return user


class EmailLoginForm(forms.Form):
    email = forms.EmailField(label="E-mail")
    password = forms.CharField(label="Senha", widget=forms.PasswordInput)

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].widget.attrs.update({"class": "form-control"})
        self.fields["password"].widget.attrs.update({"class": "form-control"})

    def clean(self):
        cleaned_data = super().clean()
        email = cleaned_data.get("email", "").strip().lower()
        password = cleaned_data.get("password")
        user = User.objects.filter(email__iexact=email).first()

        if user is None or not user.check_password(password or "") or not user.is_active:
            raise forms.ValidationError("E-mail ou senha inválidos.")

        self.user = user
        return cleaned_data

    def get_user(self):
        return self.user


class PasswordResetRequestForm(PasswordResetForm):
    email = forms.EmailField(
        label="E-mail",
        max_length=254,
        widget=forms.EmailInput(
            attrs={
                "class": "form-control",
                "autocomplete": "email",
            }
        ),
    )


class ProfilePasswordChangeForm(DjangoPasswordChangeForm):
    error_messages = {
        **DjangoPasswordChangeForm.error_messages,
        "password_mismatch": "As senhas não coincidem.",
        "password_incorrect": "A senha atual está incorreta. Informe-a novamente.",
    }

    def validate_passwords(
        self,
        password1_field_name="password1",
        password2_field_name="password2",
    ):
        password1 = self.cleaned_data.get(password1_field_name)
        password2 = self.cleaned_data.get(password2_field_name)

        if password1 and password2 and password1 != password2:
            self.add_error(
                None,
                forms.ValidationError(
                    self.error_messages["password_mismatch"],
                    code="password_mismatch",
                ),
            )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["old_password"].label = "Senha atual"
        self.fields["new_password1"].label = "Nova senha"
        self.fields["new_password2"].label = "Confirme a nova senha"

        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"

        self.fields["old_password"].widget.attrs["autocomplete"] = "current-password"
        self.fields["new_password1"].widget.attrs["autocomplete"] = "new-password"
        self.fields["new_password2"].widget.attrs["autocomplete"] = "new-password"


class PasswordResetConfirmForm(DjangoSetPasswordForm):
    error_messages = {
        **DjangoSetPasswordForm.error_messages,
        "password_mismatch": "As senhas não coincidem.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["new_password1"].label = "Nova senha"
        self.fields["new_password2"].label = "Confirme a nova senha"

        for field in self.fields.values():
            field.widget.attrs["class"] = "form-control"
            field.widget.attrs["autocomplete"] = "new-password"


class ProfileForm(forms.ModelForm):
    full_name = forms.CharField(max_length=150, label="Nome completo")

    class Meta:
        model = User
        fields = ["full_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["full_name"].initial = self.instance.get_full_name()
        self.fields["full_name"].widget.attrs.update({"class": "form-control"})
        self.fields["email"].widget.attrs.update({"class": "form-control"})

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exclude(pk=self.instance.pk).exists():
            raise forms.ValidationError("Este e-mail já está cadastrado.")
        return email

    def save(self, commit=True):
        user = super().save(commit=False)
        full_name = self.cleaned_data["full_name"].strip()
        user.first_name, _, user.last_name = full_name.partition(" ")
        user.email = self.cleaned_data["email"]
        if commit:
            user.save()
        return user


class CategoryForm(forms.ModelForm):
    def __init__(self, *args, user=None, **kwargs):
        super().__init__(*args, **kwargs)
        self.user = user

    class Meta:
        model = Category
        fields = ["name", "type", "color"]
        labels = {
            "name": "Nome",
            "type": "Tipo",
            "color": "Cor",
        }
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "type": forms.Select(attrs={"class": "form-select"}),
            "color": forms.TextInput(attrs={
                "class": "form-control category-color-input",
                "type": "color",
            }),
        }

    def clean_name(self):
        name = self.cleaned_data["name"].strip()
        existing_categories = Category.objects.filter(user=self.user).exclude(
            pk=self.instance.pk
        ) if self.user else []
        normalized_name = normalize_category_name(name)
        if any(
            normalize_category_name(category.name) == normalized_name
            for category in existing_categories
        ):
            raise forms.ValidationError("Já existe uma categoria com este nome.")
        return name



class CategorySelect(forms.Select):
    def __init__(self, *args, **kwargs):
        self.category_types = {}
        super().__init__(*args, **kwargs)

    def create_option(
        self, name, value, label, selected, index,
        subindex=None, attrs=None
    ):
        option = super().create_option(
            name, value, label, selected, index,
            subindex=subindex, attrs=attrs
        )

        if value is not None:
            category_type = self.category_types.get(str(value))
            if category_type:
                option["attrs"]["data-type"] = category_type

        return option


class TransactionForm(forms.ModelForm):
    def __init__(self, *args, **kwargs):
        user = kwargs.pop("user", None)
        super().__init__(*args, **kwargs)

        self.fields["category"].empty_label = "- Selecione uma opção -"

        if user is not None:
            categories = Category.objects.filter(user=user)
        else:
            categories = Category.objects.none()

        self.fields["category"].queryset = categories

        self.fields["category"].widget.category_types = {
            str(category.pk): category.type
            for category in categories
        }

    class Meta:
        model = Transaction
        fields = ["type", "category", "amount", "description", "date"]
        labels = {
            "type": "Tipo",
            "category": "Categoria",
            "amount": "Valor",
            "description": "Descrição",
            "date": "Data",
        }
        widgets = {
            "type": forms.Select(attrs={"class": "form-select"}),
            "category": CategorySelect(attrs={"class": "form-select"}),
            "amount": forms.NumberInput(
                attrs={"class": "form-control", "step": "0.01"}
            ),
            "description": forms.TextInput(attrs={"class": "form-control"}),
            "date": forms.DateInput(
                attrs={"class": "form-control", "type": "date"}
            ),
        }

    def clean(self):
        cleaned_data = super().clean()

        transaction_type = cleaned_data.get("type")
        category = cleaned_data.get("category")

        if (
            transaction_type
            and category
            and category.type != transaction_type
        ):
            self.add_error(
                "category",
                "A categoria selecionada não corresponde ao tipo "
                "da transação."
            )

        return cleaned_data

    def clean_amount(self):
        amount = self.cleaned_data["amount"]

        if amount <= 0:
            raise forms.ValidationError(
                "O valor deve ser maior que zero."
            )

        return amount
