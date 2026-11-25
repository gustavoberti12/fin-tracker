
# 💰 FinTracker — Sistema de Gestão Financeira Pessoal

![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?style=for-the-badge&logo=django&logoColor=white)
![MySQL](https://img.shields.io/badge/MySQL-4479A1?style=for-the-badge&logo=mysql&logoColor=white)
![HTML5](https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white)
![CSS3](https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white)
![JavaScript](https://img.shields.io/badge/JavaScript-F7DF1E?style=for-the-badge&logo=javascript&logoColor=black)

## 📖 Sobre o projeto

O FinTracker é uma aplicação web de gestão financeira pessoal, desenvolvida como Trabalho de Conclusão de Curso (TCC) do curso de Engenharia de Software.

O sistema foi desenvolvido com o objetivo de facilitar o controle de receitas e despesas, proporcionando ao usuário uma visão organizada de sua situação financeira por meio de indicadores, gráficos e relatórios.

A aplicação busca centralizar informações financeiras em um ambiente intuitivo, contribuindo para a organização do orçamento pessoal, o acompanhamento de gastos e a tomada de decisões.

## 🎯 Objetivos

- Facilitar o gerenciamento das finanças pessoais.
- Centralizar o registro de receitas e despesas.
- Permitir a categorização das movimentações financeiras.
- Disponibilizar informações financeiras por meio de gráficos e indicadores.
- Auxiliar no planejamento e controle do orçamento pessoal.
- Aplicar conceitos e boas práticas de Engenharia de Software.

## 🚀 Funcionalidades

### Gerenciamento de usuários

- Cadastro de usuários.
- Autenticação por e-mail e senha.
- Edição de informações do perfil.
- Alteração e recuperação de senha.
- Controle de acesso aos dados individuais.

### Gerenciamento de transações

- Cadastro de receitas e despesas.
- Listagem de movimentações financeiras.
- Edição e exclusão de transações.
- Filtros por período e tipo de movimentação.
- Paginação dos registros.
- Exportação de transações em formato CSV.

### Gerenciamento de categorias

- Criação de categorias personalizadas.
- Identificação das categorias por cores.
- Classificação por receita ou despesa.
- Filtragem de categorias conforme o tipo de transação.
- Validação de categorias duplicadas.
- Proteção contra exclusão de categorias vinculadas a transações.

### Dashboard financeiro

- Visualização do saldo financeiro.
- Total de receitas.
- Total de despesas.
- Gráficos de distribuição de despesas por categoria.
- Comparativo mensal de movimentações financeiras.
- Indicadores financeiros consolidados.

### Relatórios

- Consulta de informações financeiras por período.
- Seleção de intervalos personalizados de datas.
- Análise de receitas e despesas.
- Comparação de movimentações financeiras.
- Exportação de relatórios em formato CSV.

## 🛠️ Tecnologias utilizadas

| Tecnologia | Finalidade |
|---|---|
| Python | Linguagem de programação |
| Django | Framework de desenvolvimento web |
| MySQL | Banco de dados relacional |
| HTML5 | Estruturação das interfaces |
| CSS3 | Estilização das interfaces |
| JavaScript | Interatividade e comportamento das interfaces |
| Git | Controle de versão |
| GitHub | Hospedagem e versionamento do código-fonte |

## 🏗️ Arquitetura do sistema

O projeto utiliza o padrão MVT (Model-View-Template), adotado pelo framework Django.

- **Model:** responsável pela estrutura e manipulação dos dados.
- **View:** responsável pelo processamento das requisições e pelas regras de negócio.
- **Template:** responsável pela apresentação das informações ao usuário.

O sistema também utiliza formulários do Django para validação e tratamento dos dados inseridos pelos usuários.

## 📂 Estrutura do projeto

Principais arquivos e diretórios da aplicação:

```text
fin-tracker/
├── config/
│   ├── settings.py
│   └── urls.py
├── finances/
│   ├── migrations/
│   ├── models.py
│   ├── forms.py
│   ├── views.py
│   └── tests.py
├── templates/
├── static/
├── manage.py
├── requirements.txt
├── .gitignore
└── README.md
```

## ⚙️ Instalação e execução

### Pré-requisitos

Antes de executar o projeto, é necessário possuir:

- Python
- Git
- MySQL
- Pip

### 1. Clonar o repositório

```bash
git clone https://github.com/gustavoberti12/fin-tracker.git
```

### 2. Acessar a pasta do projeto

```bash
cd fin-tracker
```

### 3. Criar um ambiente virtual

```bash
python -m venv .venv
```

### 4. Ativar o ambiente virtual

No Windows (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

No Linux ou macOS:

```bash
source .venv/bin/activate
```

### 5. Instalar as dependências

```bash
pip install -r requirements.txt
```

### 6. Configurar o ambiente e o banco de dados

Crie um banco de dados MySQL para o projeto, por exemplo, `fintracker`, e um usuário com permissão para acessá-lo.

Na raiz do projeto, ao lado de `manage.py`, crie um arquivo chamado `.env` com as seguintes variáveis:

```dotenv
DJANGO_SECRET_KEY=substitua_por_uma_chave_local
MYSQL_DATABASE=fintracker
MYSQL_USER=seu_usuario_mysql
MYSQL_PASSWORD=sua_senha_mysql
```

Substitua os valores de exemplo pelas suas configurações locais. Não publique o arquivo `.env` nem compartilhe suas credenciais.

As variáveis abaixo são opcionais. Se não forem definidas, o projeto utiliza estes valores padrão:

```dotenv
DJANGO_DEBUG=False
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
```

Para desenvolvimento local, é possível definir `DJANGO_DEBUG=True`. Não utilize essa configuração em produção.


### 7. Executar as migrações

```bash
python manage.py migrate
```

### 8. Iniciar o servidor

```bash
python manage.py runserver
```

Acesse a aplicação pelo navegador:

http://127.0.0.1:8000/

## 🧪 Testes automatizados

O projeto possui testes automatizados desenvolvidos utilizando as ferramentas de testes do Django, com o objetivo de validar funcionalidades, regras de negócio e mecanismos de controle de acesso.

Entre os principais cenários testados estão:

- Autenticação de usuários.
- Cadastro e atualização de informações pessoais.
- Alteração e recuperação de senha.
- Cadastro, edição e exclusão de transações.
- Isolamento dos dados entre usuários.
- Validação de valores financeiros.
- Validação de categorias duplicadas.
- Compatibilidade entre categorias e tipos de transação.
- Cálculos financeiros do dashboard.
- Geração de relatórios.
- Exportação de dados em CSV.

Para executar os testes:

```bash
python manage.py test finances
```

Para reutilizar o banco de dados de testes:

```bash
python manage.py test finances --keepdb
```
Por padrão, o Django executa os testes em um banco separado, com o prefixo `test_` seguido do nome do banco configurado em `MYSQL_DATABASE`. Por exemplo, para `fintracker`, o banco de testes será `test_fintracker`. O usuário MySQL configurado no `.env` precisa ter as permissões necessárias para criar e utilizar esse banco de testes. A opção `--keepdb` preserva o banco de testes entre execuções, mas não elimina a necessidade dessas permissões. Não utilize um banco com dados reais como banco de testes.


## 🔒 Segurança e integridade dos dados

O FinTracker utiliza recursos do Django para proteção e validação das informações, incluindo:

- Autenticação de usuários.
- Armazenamento de senhas por meio de hash.
- Controle de acesso às funcionalidades.
- Isolamento das informações financeiras por usuário.
- Validação de formulários no servidor.
- Proteção contra acesso indevido às transações de outros usuários.
- Validação das regras de negócio.

## 📚 Contexto acadêmico

Este projeto foi desenvolvido como parte do Trabalho de Conclusão de Curso em Engenharia de Software, envolvendo atividades de:

- Levantamento e análise de requisitos.
- Especificação de casos de uso.
- Modelagem de dados.
- Prototipação de interfaces.
- Desenvolvimento de software.
- Controle de versão.
- Testes e validação do sistema.

## 👨‍💻 Autor

**Gustavo Berti de Oliveira**

- Curso: Engenharia de Software
- Instituição: Centro Universitário da Grande Dourados (UNIGRAN)
- Ano: 2026
- GitHub: [gustavoberti12](https://github.com/gustavoberti12)

---

Projeto desenvolvido para fins acadêmicos como Trabalho de Conclusão de Curso (TCC).
