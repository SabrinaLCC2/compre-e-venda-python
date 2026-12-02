# Compre & Venda — Marketplace em Python

Projeto demonstrativo de compra e venda de produtos desenvolvido com Python, Flask, SQLite, HTML e CSS.

## Funcionalidades
- Catálogo de produtos com pesquisa e filtro por categoria.
- Página de detalhes do produto.
- Cadastro de vendedor e anúncio de produto.
- Carrinho de compras.
- Finalização simulada e registro de pedido no banco.
- Baixa automática do estoque após o pedido.

## Requisitos
- Python 3.10 ou superior.
- VS Code (recomendado).

## Como executar no Windows (PowerShell)

1. Extraia o arquivo ZIP e abra a pasta `Compre_e_Venda_Python` no VS Code.
2. Abra o terminal na pasta do projeto.
3. Crie um ambiente virtual:

   ```powershell
   python -m venv .venv
   ```

4. Ative o ambiente:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   ```

   Se o PowerShell bloquear a ativação, execute `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` e tente novamente.

5. Instale as dependências:

   ```powershell
   pip install -r requirements.txt
   ```

6. Inicie o sistema:

   ```powershell
   python app.py
   ```

7. Abra no navegador: http://127.0.0.1:5000

O banco `loja.db` será criado automaticamente na primeira execução, com vendedores e produtos de exemplo.

## Estrutura do projeto

```text
Compre_e_Venda_Python/
├── app.py
├── loja.db                 # criado automaticamente ao executar
├── requirements.txt
├── README.md
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── produto.html
│   ├── vender.html
│   ├── carrinho.html
│   ├── confirmacao.html
│   └── sobre.html
└── static/
    └── css/
        └── style.css
```

## Modelo de dados (visão geral)

- **Vendedores** (1) —— (N) **Produtos**
- **Pedidos** (1) —— (N) **Itens_pedido**
- **Produtos** (1) —— (N) **Itens_pedido**

`itens_pedido` registra o produto, a quantidade e o preço unitário praticado no pedido.

## Diagrama de visão geral

```mermaid
flowchart TD
    U[Usuário] --> W[Site Flask]
    W --> C[Catálogo e pesquisa]
    W --> V[Cadastro de produto]
    W --> K[Carrinho]
    K --> P[Finalização simulada]
    C --> DB[(Banco SQLite)]
    V --> DB
    P --> DB
```

## Observações importantes
- Os dados iniciais são fictícios e servem para testes.
- O checkout registra o pedido, mas não realiza cobrança.
- Esta versão não possui login, autenticação, painel administrativo ou integração com gateway de pagamento.
- Antes de publicar na internet, configure uma chave secreta segura, desative `debug`, implemente autenticação, validação e proteção contra abuso.
