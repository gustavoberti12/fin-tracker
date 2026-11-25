from django.conf import settings
from django.db import models


class Category(models.Model):
    TYPE_CHOICES = [
        ("income", "Receita"),
        ("expense", "Despesa"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories"
    )
    name = models.CharField(max_length=100)
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default="expense")
    color = models.CharField(max_length=20, default="#4CAF50")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]
        unique_together = ("user", "name")

    def __str__(self):
        return f"{self.name} ({self.get_type_display()})"


class Transaction(models.Model):
    TYPE_CHOICES = [
        ("income", "Receita"),
        ("expense", "Despesa"),
    ]

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="transactions"
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="transactions"
    )
    type = models.CharField(max_length=10, choices=TYPE_CHOICES, default="expense")
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    description = models.CharField(max_length=255, blank=True)
    date = models.DateField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.description or self.category.name} - {self.amount}"



class PrivacyAcknowledgment(models.Model):
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="privacy_acknowledgments",
    )

    policy_version = models.CharField(max_length=20)

    privacy_acknowledged = models.BooleanField(default=False)

    adult_confirmation = models.BooleanField(default=False)

    fictional_data_confirmation = models.BooleanField(default=False)

    acknowledged_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Registro de ciência da privacidade"
        verbose_name_plural = "Registros de ciência da privacidade"
        constraints = [
            models.UniqueConstraint(
                fields=["user", "policy_version"],
                name="unique_user_privacy_version",
            )
        ]

    def __str__(self):
        return f"Usuário {self.user_id} - Versão {self.policy_version}"
