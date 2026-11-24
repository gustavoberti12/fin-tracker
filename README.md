# FinTracker

Aplicação web para organizar receitas, despesas e categorias, acompanhar o saldo
mensal e consultar relatórios financeiros com exportação CSV.

## Requisitos

- Python 3.10+
- Dependências listadas em `requirements.txt`
- MySQL opcional; SQLite é usado por padrão para desenvolvimento

## Executar localmente

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Abra `http://127.0.0.1:8000/` e crie uma conta. Use `DEBUG=true` para servir os
arquivos estáticos no servidor de desenvolvimento. Defina `SECRET_KEY` como
uma variável de ambiente estável para qualquer instalação persistente.

Para usar MySQL, configure `DATABASE_ENGINE=mysql` e as variáveis
`DATABASE_NAME`, `DATABASE_USER`, `DATABASE_PASSWORD`, `DATABASE_HOST` e
`DATABASE_PORT`.

## Testes

```bash
python manage.py test finance
```
