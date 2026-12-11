# Sistema Financeiro Web

Projeto pessoal de um sistema financeiro web desenvolvido com Python, Flask e MySQL. A proposta é reunir ferramentas de gestão financeira e administrativa em uma única aplicação.

O projeto ainda está em desenvolvimento, com foco na construção da estrutura do sistema, gerenciamento de usuários e controle de acesso.

## Tecnologias

- Python e Flask
- MySQL
- HTML, CSS e JavaScript

## Funcionalidades

### Implementadas / em desenvolvimento

- Autenticação e gerenciamento de sessões.
- Cadastro, edição e gerenciamento de usuários.
- Gerenciamento de cargos e permissões de acesso.
- Controle de acesso a páginas e ações.
- Configurações personalizadas do sistema.

### Planejadas

- **Gestão financeira:** despesas, contas a receber, parcelas, juros, baixas, recibos, cobranças e fluxo de caixa.
- **Relatórios:** dashboards com indicadores e gráficos de barras, linhas e pizza.
- **Gestão operacional:** cadastro de clientes, notificações automáticas e registro de logs.
- **Integrações:** APIs externas, WhatsApp e recursos de inteligência artificial.

## Como executar

Clone o repositório:

```bash
git clone https://github.com/rodrigoanunziato/sistema-financeiro-python.git
cd sistema-financeiro-python
```

Crie e ative um ambiente virtual:

```bash
python -m venv venv
venv\Scripts\activate
```

Instale as dependências:

```bash
pip install -r requirements.txt
```

Configure a conexão com o MySQL e execute a aplicação:

```bash
python run.py
```

Acesse `http://127.0.0.1:5000` no navegador.

*Os comandos de ativação acima são para Windows. Em Linux ou macOS, utilize `source venv/bin/activate`.*

## Objetivo

Desenvolver uma aplicação modular, com organização de código, integração com banco de dados e possibilidade de expansão para diferentes áreas da gestão financeira.

## Autor

**Rodrigo Anunziato**

[GitHub](https://github.com/rodrigoanunziato)
