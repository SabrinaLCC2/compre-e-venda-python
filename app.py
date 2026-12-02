from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
from pathlib import Path

app = Flask(__name__)
app.secret_key = "troque-esta-chave-em-producao"
DB_PATH = Path(__file__).with_name("loja.db")

def conectar():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def inicializar_banco():
    with conectar() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS vendedores (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            telefone TEXT
        );
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            descricao TEXT,
            preco REAL NOT NULL CHECK(preco >= 0),
            categoria TEXT NOT NULL,
            estoque INTEGER NOT NULL DEFAULT 1 CHECK(estoque >= 0),
            imagem TEXT,
            vendedor_id INTEGER NOT NULL,
            FOREIGN KEY (vendedor_id) REFERENCES vendedores(id)
        );
        CREATE TABLE IF NOT EXISTS pedidos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            comprador TEXT NOT NULL,
            email TEXT NOT NULL,
            total REAL NOT NULL,
            data_pedido TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        CREATE TABLE IF NOT EXISTS itens_pedido (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            pedido_id INTEGER NOT NULL,
            produto_id INTEGER NOT NULL,
            quantidade INTEGER NOT NULL,
            preco_unitario REAL NOT NULL,
            FOREIGN KEY (pedido_id) REFERENCES pedidos(id),
            FOREIGN KEY (produto_id) REFERENCES produtos(id)
        );
        """)
        quantidade = conn.execute("SELECT COUNT(*) FROM vendedores").fetchone()[0]
        if quantidade == 0:
            conn.executemany(
                "INSERT INTO vendedores (nome, email, telefone) VALUES (?, ?, ?)",
                [
                    ("Loja da Ana", "ana@exemplo.com", "(74) 99999-1111"),
                    ("Tech do João", "joao@exemplo.com", "(74) 98888-2222"),
                    ("Ateliê de Maria", "maria@exemplo.com", "(74) 97777-3333"),
                ],
            )
            conn.executemany("""
                INSERT INTO produtos (nome, descricao, preco, categoria, estoque, imagem, vendedor_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, [
                ("Fone Bluetooth", "Fone sem fio com estojo de carregamento.", 89.90, "Eletrônicos", 12, "https://images.unsplash.com/photo-1505740420928-5e560c06d30e?w=700", 2),
                ("Mochila Casual", "Mochila resistente para estudo e trabalho.", 119.00, "Acessórios", 8, "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=700", 1),
                ("Vaso Artesanal", "Peça decorativa feita à mão.", 45.00, "Casa e decoração", 5, "https://images.unsplash.com/photo-1578500494198-246f612d3b3d?w=700", 3),
                ("Relógio Minimalista", "Relógio de pulso com design clássico.", 159.90, "Acessórios", 4, "https://images.unsplash.com/photo-1523275335684-37898b6baf30?w=700", 2),
                ("Caderno Criativo", "Caderno para anotações e organização.", 32.50, "Papelaria", 20, "https://images.unsplash.com/photo-1531346878377-a5be20888e57?w=700", 1),
                ("Luminária de Mesa", "Luminária moderna para ambiente de estudo.", 74.90, "Casa e decoração", 7, "https://images.unsplash.com/photo-1507473885765-e6ed057f782c?w=700", 3),
            ])

@app.template_filter("moeda")
def moeda(valor):
    return f"R$ {valor:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")

@app.route("/")
def inicio():
    termo = request.args.get("q", "").strip()
    categoria = request.args.get("categoria", "").strip()
    sql = """SELECT p.*, v.nome AS vendedor_nome
             FROM produtos p JOIN vendedores v ON p.vendedor_id = v.id
             WHERE p.estoque > 0"""
    params = []
    if termo:
        sql += " AND (p.nome LIKE ? OR p.descricao LIKE ?)"
        params += [f"%{termo}%", f"%{termo}%"]
    if categoria:
        sql += " AND p.categoria = ?"
        params.append(categoria)
    sql += " ORDER BY p.id DESC"
    with conectar() as conn:
        produtos = conn.execute(sql, params).fetchall()
        categorias = conn.execute("SELECT DISTINCT categoria FROM produtos ORDER BY categoria").fetchall()
    return render_template("index.html", produtos=produtos, categorias=categorias,
                           termo=termo, categoria_atual=categoria)

@app.route("/produto/<int:produto_id>")
def detalhe(produto_id):
    with conectar() as conn:
        produto = conn.execute("""
            SELECT p.*, v.nome AS vendedor_nome, v.email AS vendedor_email
            FROM produtos p JOIN vendedores v ON p.vendedor_id = v.id
            WHERE p.id = ?
        """, (produto_id,)).fetchone()
    if not produto:
        flash("Produto não encontrado.", "erro")
        return redirect(url_for("inicio"))
    return render_template("produto.html", produto=produto)

@app.route("/vender", methods=["GET", "POST"])
def vender():
    if request.method == "POST":
        nome_vendedor = request.form.get("vendedor", "").strip()
        email = request.form.get("email", "").strip().lower()
        telefone = request.form.get("telefone", "").strip()
        nome = request.form.get("nome", "").strip()
        descricao = request.form.get("descricao", "").strip()
        categoria = request.form.get("categoria", "").strip()
        imagem = request.form.get("imagem", "").strip()
        try:
            preco = float(request.form.get("preco", "0").replace(",", "."))
            estoque = int(request.form.get("estoque", "1"))
            if not all([nome_vendedor, email, nome, categoria]) or preco <= 0 or estoque < 1:
                raise ValueError
        except ValueError:
            flash("Confira os campos obrigatórios, o preço e a quantidade.", "erro")
            return render_template("vender.html")
        with conectar() as conn:
            vendedor = conn.execute("SELECT id FROM vendedores WHERE email = ?", (email,)).fetchone()
            if vendedor:
                vendedor_id = vendedor["id"]
                conn.execute("UPDATE vendedores SET nome=?, telefone=? WHERE id=?",
                             (nome_vendedor, telefone, vendedor_id))
            else:
                try:
                    cur = conn.execute("INSERT INTO vendedores (nome, email, telefone) VALUES (?, ?, ?)",
                                       (nome_vendedor, email, telefone))
                    vendedor_id = cur.lastrowid
                except sqlite3.IntegrityError:
                    flash("Não foi possível cadastrar o vendedor.", "erro")
                    return render_template("vender.html")
            conn.execute("""
                INSERT INTO produtos (nome, descricao, preco, categoria, estoque, imagem, vendedor_id)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (nome, descricao, preco, categoria, estoque, imagem, vendedor_id))
        flash("Produto anunciado com sucesso!", "sucesso")
        return redirect(url_for("inicio"))
    return render_template("vender.html")

@app.route("/carrinho")
def carrinho():
    ids = session.get("carrinho", {})
    itens, total = [], 0
    if ids:
        with conectar() as conn:
            for produto_id, quantidade in ids.items():
                produto = conn.execute("SELECT * FROM produtos WHERE id=?", (produto_id,)).fetchone()
                if produto and produto["estoque"] > 0:
                    subtotal = produto["preco"] * quantidade
                    itens.append({"produto": produto, "quantidade": quantidade, "subtotal": subtotal})
                    total += subtotal
    return render_template("carrinho.html", itens=itens, total=total)

@app.route("/carrinho/adicionar/<int:produto_id>", methods=["POST"])
def adicionar_carrinho(produto_id):
    with conectar() as conn:
        produto = conn.execute("SELECT id, estoque FROM produtos WHERE id=?", (produto_id,)).fetchone()
    if not produto or produto["estoque"] < 1:
        flash("Produto indisponível.", "erro")
        return redirect(url_for("inicio"))
    carrinho = session.get("carrinho", {})
    chave = str(produto_id)
    carrinho[chave] = min(carrinho.get(chave, 0) + 1, produto["estoque"])
    session["carrinho"] = carrinho
    flash("Produto adicionado ao carrinho.", "sucesso")
    return redirect(request.referrer or url_for("inicio"))

@app.route("/carrinho/remover/<int:produto_id>", methods=["POST"])
def remover_carrinho(produto_id):
    carrinho = session.get("carrinho", {})
    carrinho.pop(str(produto_id), None)
    session["carrinho"] = carrinho
    return redirect(url_for("carrinho"))

@app.route("/finalizar", methods=["POST"])
def finalizar():
    comprador = request.form.get("comprador", "").strip()
    email = request.form.get("email", "").strip()
    carrinho = session.get("carrinho", {})
    if not comprador or not email or not carrinho:
        flash("Informe seu nome e e-mail e adicione produtos ao carrinho.", "erro")
        return redirect(url_for("carrinho"))
    with conectar() as conn:
        itens = []
        total = 0
        for produto_id, quantidade in carrinho.items():
            produto = conn.execute("SELECT * FROM produtos WHERE id=?", (produto_id,)).fetchone()
            if not produto or produto["estoque"] < quantidade:
                flash("Estoque insuficiente para um dos produtos. Revise o carrinho.", "erro")
                return redirect(url_for("carrinho"))
            itens.append((produto, quantidade))
            total += produto["preco"] * quantidade
        cur = conn.execute("INSERT INTO pedidos (comprador, email, total) VALUES (?, ?, ?)",
                           (comprador, email, total))
        pedido_id = cur.lastrowid
        for produto, quantidade in itens:
            conn.execute("""INSERT INTO itens_pedido
                (pedido_id, produto_id, quantidade, preco_unitario) VALUES (?, ?, ?, ?)""",
                (pedido_id, produto["id"], quantidade, produto["preco"]))
            conn.execute("UPDATE produtos SET estoque = estoque - ? WHERE id=?",
                         (quantidade, produto["id"]))
    session["carrinho"] = {}
    return render_template("confirmacao.html", pedido_id=pedido_id, total=total, comprador=comprador)

@app.route("/sobre")
def sobre():
    return render_template("sobre.html")

if __name__ == "__main__":
    inicializar_banco()
    app.run(debug=True)
