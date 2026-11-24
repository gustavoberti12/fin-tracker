from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

from finances.models import Category


class Command(BaseCommand):
    help = "Cria categorias financeiras padrão para um utilizador."

    DEFAULT_CATEGORIES = [
        ("Salário", "income", "#198754"),
        ("Freelance", "income", "#0d6efd"),
        ("Alimentação", "expense", "#dc3545"),
        ("Transporte", "expense", "#fd7e14"),
        ("Moradia", "expense", "#6f42c1"),
        ("Lazer", "expense", "#d63384"),
    ]

    def add_arguments(self, parser):
        parser.add_argument(
            "--email",
            help="E-mail do utilizador que receberá as categorias.",
        )

    def handle(self, *args, **options):
        user_model = get_user_model()
        email = options.get("email")

        if email:
            user = user_model.objects.filter(email__iexact=email).first()
        else:
            user = user_model.objects.order_by("id").first()

        if user is None:
            raise CommandError(
                "Nenhum utilizador encontrado. Crie uma conta ou use --email."
            )

        created_count = 0
        for name, category_type, color in self.DEFAULT_CATEGORIES:
            _, created = Category.objects.get_or_create(
                user=user,
                name=name,
                defaults={"type": category_type, "color": color},
            )
            created_count += int(created)

        self.stdout.write(
            self.style.SUCCESS(
                f"{created_count} categorias criadas para {user.email or user.username}."
            )
        )
