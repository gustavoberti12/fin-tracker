from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models


class Category(models.Model):
    class Kind(models.TextChoices):
        INCOME = "income", "Receita"
        EXPENSE = "expense", "Despesa"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    name = models.CharField("nome", max_length=80)
    kind = models.CharField("tipo", max_length=10, choices=Kind.choices)

    class Meta:
        ordering = ["kind", "name"]
        constraints = [
            models.UniqueConstraint(
                fields=["owner", "name", "kind"], name="unique_owner_category_kind"
            )
        ]
        verbose_name = "categoria"
        verbose_name_plural = "categorias"

    def __str__(self):
        return f"{self.name} ({self.get_kind_display()})"


class Transaction(models.Model):
    class Kind(models.TextChoices):
        INCOME = "income", "Receita"
        EXPENSE = "expense", "Despesa"

    owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transactions",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.SET_NULL,
        related_name="transactions",
        null=True,
        blank=True,
        verbose_name="categoria",
    )
    kind = models.CharField("tipo", max_length=10, choices=Kind.choices)
    amount = models.DecimalField(
        "valor",
        max_digits=12,
        decimal_places=2,
        validators=[MinValueValidator(0.01)],
    )
    date = models.DateField("data")
    description = models.CharField("descrição", max_length=255)
    created_at = models.DateTimeField("criada em", auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]
        verbose_name = "movimentação"
        verbose_name_plural = "movimentações"

    def clean(self):
        if self.category_id and self.category:
            if self.category.owner_id != self.owner_id:
                raise ValidationError(
                    {"category": "Selecione uma categoria pertencente a você."}
                )
            if self.category.kind != self.kind:
                raise ValidationError(
                    {"category": "A categoria deve ter o mesmo tipo da movimentação."}
                )

    def __str__(self):
        return f"{self.get_kind_display()}: {self.description} — {self.amount}"
