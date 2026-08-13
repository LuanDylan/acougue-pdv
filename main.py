import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime

# --- BANCO DE DADOS ---
def conectar():
    conn = sqlite3.connect("acougue.db", timeout=30, check_same_thread=False)
    conn.isolation_level = None  # Autocommit mode para evitar locks prolongados
    # se houver configurações de row_factory, mantenha-as aqui
    return conn
def registrar_movimentacao_caixa(caixa_id, tipo, valor, motivo, usuario):
    """Grava Sangria ou Suprimento no banco."""
    conn = conectar()
    cursor = conn.cursor()
    
    # Se o usuário vier vazio ou None, define um padrão
    if not usuario:
        usuario = "Gerente"
        
    cursor.execute("""
        INSERT INTO caixa_movimentacoes (caixa_id, tipo, valor, motivo, usuario, data_hora)
        VALUES (?, ?, ?, ?, ?, DATETIME('now', 'localtime'))
    """, (caixa_id, tipo, valor, motivo, usuario))
    
    conn.commit()
    conn.close()

def obter_totais_movimentacoes(caixa_id):
    """Calcula total de sangrias e suprimentos do caixa atual."""
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            COALESCE(SUM(CASE WHEN tipo = 'SUPRIMENTO' THEN valor ELSE 0 END), 0.0),
            COALESCE(SUM(CASE WHEN tipo = 'SANGRIA' THEN valor ELSE 0 END), 0.0)
        FROM caixa_movimentacoes
        WHERE caixa_id = ?
    """, (caixa_id,))
    res = cursor.fetchone()
    conn.close()
    return res[0], res[1]  # Retorna (total_suprimento, total_sangria)

    def abrir_janela_sangria_suprimento(parent, tipo, caixa_id, usuario_atual, callback_atualizar=None):
        janela = tk.Toplevel(parent)
        janela.title(f"Registrar {tipo.capitalize()}")
        janela.geometry("360x260")
        janela.resizable(False, False)
        janela.grab_set()

        cor_tema = "#d9534f" if tipo == "SANGRIA" else "#5cb85c"

        tk.Label(
            janela, 
            text=f"Nova {tipo.capitalize()}", 
            font=("Arial", 14, "bold"), 
            fg=cor_tema
        ).pack(pady=10)

        # Campo Valor
        tk.Label(janela, text="Valor (R$):", font=("Arial", 10)).pack(anchor="w", padx=20)
        ent_valor = ttk.Entry(janela, font=("Arial", 12))
        ent_valor.pack(fill="x", padx=20, pady=(0, 10))
        ent_valor.focus_set()

        # Campo Motivo
        tk.Label(janela, text="Motivo / Observação:", font=("Arial", 10)).pack(anchor="w", padx=20)
        ent_motivo = ttk.Entry(janela, font=("Arial", 10))
        ent_motivo.pack(fill="x", padx=20, pady=(0, 15))

        def salvar():
            val_str = ent_valor.get().replace(",", ".").strip()
            motivo = ent_motivo.get().strip()

            try:
                valor = float(val_str)
                if valor <= 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Erro", "Informe um valor numérico válido maior que zero.", parent=janela)
                return

            if not motivo:
                messagebox.showwarning("Atenção", "Preencha o motivo/observação.", parent=janela)
                return

            registrar_movimentacao_caixa(caixa_id, tipo, valor, motivo, usuario_atual)
            messagebox.showinfo("Sucesso", f"{tipo.capitalize()} de R$ {valor:.2f} registrada!", parent=janela)
            
            if callback_atualizar:
                callback_atualizar()
                
            janela.destroy()

        tk.Button(
            janela, 
            text="Confirmar", 
            bg=cor_tema, 
            fg="white", 
            font=("Arial", 11, "bold"),
            command=salvar
        ).pack(fill="x", padx=20, pady=5)
def inicializar_banco():
    conn = conectar()
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            usuario TEXT UNIQUE NOT NULL,
            senha TEXT NOT NULL,
            perfil TEXT NOT NULL CHECK (perfil IN ('ADMIN', 'CAIXA'))
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS produtos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            codigo_barras TEXT,
            unidade_medida TEXT DEFAULT 'KG',
            preco_venda REAL NOT NULL,
            tipo TEXT NOT NULL CHECK (tipo IN ('CARCACA', 'CORTE', 'OUTRO')),
            estoque_atual REAL DEFAULT 0.000
        )
    ''')
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS caixa_sessoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER,
            data_abertura TEXT,
            data_fechamento TEXT,
            saldo_inicial REAL DEFAULT 0.0,
            saldo_final_informado REAL DEFAULT 0.0,
            saldo_final_calculado REAL DEFAULT 0.0,
            status TEXT DEFAULT 'ABERTO'
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS clientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nome TEXT NOT NULL,
            cpf TEXT,
            telefone TEXT,
            limite_credito REAL DEFAULT 0.0,
            saldo_devedor REAL DEFAULT 0.0
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS caixa_movimentacoes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            caixa_id INTEGER,
            tipo TEXT NOT NULL,
            valor REAL NOT NULL,
            motivo TEXT NOT NULL,
            usuario TEXT NOT NULL,
            data_hora DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (caixa_id) REFERENCES caixa_sessoes(id)
        )
    ''')
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS vendas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            caixa_id INTEGER,
            usuario_id INTEGER,
            cliente_id INTEGER,
            produto_id INTEGER,
            nome_produto TEXT,
            peso_kg REAL,
            valor_total REAL,
            forma_pagamento TEXT,
            troco REAL DEFAULT 0.0,
            data_venda TEXT,
            origem TEXT,
            FOREIGN KEY(cliente_id) REFERENCES clientes(id)
        )
    ''')

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS desossas (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER,
            carcaca_id INTEGER,
            nome_carcaca TEXT,
            peso_bruto REAL,
            peso_aproveitado REAL,
            peso_perda REAL,
            rendimento_pct REAL,
            data_desossa TEXT
        )
    ''')

    cursor.execute("SELECT COUNT(*) FROM usuarios")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO usuarios (nome, usuario, senha, perfil) VALUES ('Gerente Geral', 'admin', '1234', 'ADMIN')")
        cursor.execute("INSERT INTO usuarios (nome, usuario, senha, perfil) VALUES ('Operador Caixa', 'caixa', '1234', 'CAIXA')")

    cursor.execute("SELECT COUNT(*) FROM produtos")
    if cursor.fetchone()[0] == 0:
        cursor.execute("INSERT INTO produtos (nome, preco_venda, tipo, estoque_atual) VALUES ('Traseiro Bovino', 0.00, 'CARCACA', 100.0)")
        cursor.execute("INSERT INTO produtos (nome, preco_venda, tipo, estoque_atual) VALUES ('Dianteiro Bovino', 0.00, 'CARCACA', 100.0)")
        cursor.execute("INSERT INTO produtos (nome, preco_venda, tipo, estoque_atual) VALUES ('Picanha', 90.00, 'CORTE', 10.0)")
        cursor.execute("INSERT INTO produtos (nome, preco_venda, tipo, estoque_atual) VALUES ('Alcatra', 48.00, 'CORTE', 25.0)")
        cursor.execute("INSERT INTO produtos (nome, preco_venda, tipo, estoque_atual) VALUES ('Carne Moída', 30.00, 'CORTE', 50.0)")

    # --- MIGRAÇÃO: Adicionar coluna saldo_devedor se não existir ---
    try:
        cursor.execute("PRAGMA table_info(clientes)")
        colunas = [col[1] for col in cursor.fetchall()]
        
        if 'saldo_devedor' not in colunas:
            cursor.execute("ALTER TABLE clientes ADD COLUMN saldo_devedor REAL DEFAULT 0.0")
        
        if 'limite_credito' not in colunas:
            cursor.execute("ALTER TABLE clientes ADD COLUMN limite_credito REAL DEFAULT 0.0")
    except Exception as e:
        print(f"Aviso: Erro na migração de colunas de clientes: {e}")

    conn.commit()
    conn.close()

# --- TELA DE LOGIN ---
class TelaLogin:
    def __init__(self, root, callback_sucesso):
        self.root = root
        self.callback_sucesso = callback_sucesso
        self.root.title("Acesso ao Sistema PDV")
        self.root.geometry("340x320")
        self.root.resizable(False, False)

        tk.Label(self.root, text="SISTEMA PDV AÇOUGUE", font=("Segoe UI", 13, "bold")).pack(pady=15)

        tk.Label(self.root, text="Usuário:", font=("Segoe UI", 10)).pack(pady=2)
        self.ent_usuario = tk.Entry(self.root, font=("Segoe UI", 11), width=22)
        self.ent_usuario.insert(0, "admin")
        self.ent_usuario.pack(pady=2)
        self.ent_usuario.focus_set()

        tk.Label(self.root, text="Senha:", font=("Segoe UI", 10)).pack(pady=2)
        self.ent_senha = tk.Entry(self.root, font=("Segoe UI", 11), width=22, show="*")
        self.ent_senha.insert(0, "1234")
        self.ent_senha.pack(pady=2)

        self.root.bind('<Return>', lambda event: self.autenticar())

        tk.Button(self.root, text="Entrar no Sistema (Enter)", bg="#007bff", fg="white", font=("Segoe UI", 10, "bold"), command=self.autenticar, cursor="hand2").pack(pady=15)
        
        tk.Label(self.root, text="Usuários de teste:\nadmin / 1234 (Gerente)\ncaixa / 1234 (Operador)", font=("Segoe UI", 8), fg="#6c757d").pack()

    def autenticar(self):
        usr = self.ent_usuario.get().strip()
        pwd = self.ent_senha.get().strip()

        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("SELECT id, nome, perfil FROM usuarios WHERE usuario = ? AND senha = ?", (usr, pwd))
        res = cursor.fetchone()
        conn.close()

        if res:
            usuario_logado = {"id": res[0], "nome": res[1], "perfil": res[2]}
            self.callback_sucesso(usuario_logado)
        else:
            messagebox.showerror("Erro de Acesso", "Usuário ou senha incorretos!")

# --- INTERFACE PRINCIPAL DO PDV ---
class AppAcougue:
    def __init__(self, root, usuario_logado):
        self.root = root
        self.usuario_logado = usuario_logado
        self.root.title(f"Sistema PDV Comercial - Açougue | Operador: {self.usuario_logado['nome']} ({self.usuario_logado['perfil']})")
        self.root.geometry("1020x760")

        self.caixa_id_atual = None
        self.verificar_status_caixa()
        self.root.bind_all("<F10>", lambda event: self.abrir_janela_caixa())
        # Barra Superior
        frame_user = tk.Frame(root, bg="#212529", height=35)
        frame_user.pack(fill="x")
        tk.Label(frame_user, text=f"👤 Operador: {self.usuario_logado['nome']} [{self.usuario_logado['perfil']}]", fg="#ffc107", bg="#212529", font=("Segoe UI", 9, "bold")).pack(side="left", padx=10, pady=5)
        
        btn_logout = tk.Button(frame_user, text="Sair / Trocar Usuário", bg="#dc3545", fg="white", font=("Segoe UI", 8, "bold"), command=self.logout, cursor="hand2")
        btn_logout.pack(side="right", padx=10, pady=4)

        # Status do Caixa
        self.frame_status = tk.Frame(root, bg="#343a40", height=40)
        self.frame_status.pack(fill="x")
        self.lbl_caixa_status = tk.Label(self.frame_status, text="STATUS DO CAIXA: VERIFICANDO...", fg="white", bg="#343a40", font=("Segoe UI", 11, "bold"))
        self.lbl_caixa_status.pack(pady=8)

        # Tabela de Estoque / Produtos
        self.tree = ttk.Treeview(root, columns=("ID", "Nome", "Tipo", "Preço/kg", "Estoque (kg)"), show="headings", height=10)
        self.tree.heading("ID", text="ID")
        self.tree.heading("Nome", text="Nome do Corte")
        self.tree.heading("Tipo", text="Tipo")
        self.tree.heading("Preço/kg", text="Preço/kg (R$)")
        self.tree.heading("Estoque (kg)", text="Estoque (kg)")
        
        self.tree.column("ID", width=50, anchor="center")
        self.tree.column("Nome", width=250)
        self.tree.column("Tipo", width=110, anchor="center")
        self.tree.column("Preço/kg", width=120, anchor="e")
        self.tree.column("Estoque (kg)", width=140, anchor="e")
        self.tree.pack(pady=10, fill="x", padx=15)

        # Painel Leitor EAN-13
        frame_ean = tk.LabelFrame(root, text=" Passar Etiqueta de Balança [F2] ", font=("Segoe UI", 9, "bold"))
        frame_ean.pack(fill="x", padx=15, pady=5)

        tk.Label(frame_ean, text="Código de Barras:").grid(row=0, column=0, padx=5, pady=5)
        self.ent_ean = tk.Entry(frame_ean, width=25, font=("Segoe UI", 11))
        self.ent_ean.grid(row=0, column=1, padx=5, pady=5)
        self.ent_ean.bind("<Return>", lambda event: self.processar_ean13())

        btn_ean = tk.Button(frame_ean, text="Processar Bip (Enter)", bg="#17a2b8", fg="white", font=("Segoe UI", 9, "bold"), command=self.processar_ean13, cursor="hand2")
        btn_ean.grid(row=0, column=2, padx=10, pady=5)

        # Painel Venda Manual
        frame_venda = tk.LabelFrame(root, text=" Registrar Venda Manual [F3] ", font=("Segoe UI", 9, "bold"))
        frame_venda.pack(fill="x", padx=15, pady=5)

        tk.Label(frame_venda, text="ID do Produto:").grid(row=0, column=0, padx=5, pady=5)
        self.ent_id = tk.Entry(frame_venda, width=8, font=("Segoe UI", 10))
        self.ent_id.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(frame_venda, text="Peso (kg):").grid(row=0, column=2, padx=5, pady=5)
        self.ent_peso = tk.Entry(frame_venda, width=8, font=("Segoe UI", 10))
        self.ent_peso.grid(row=0, column=3, padx=5, pady=5)
        self.ent_peso.bind("<Return>", lambda event: self.confirmar_venda_manual())

        btn_vender = tk.Button(frame_venda, text="Avançar p/ Pagamento", bg="#28a745", fg="white", font=("Segoe UI", 9, "bold"), command=self.confirmar_venda_manual, cursor="hand2")
        btn_vender.grid(row=0, column=4, padx=15, pady=5)

        # Barra de Botões Principais
        frame_botoes = tk.Frame(root)
        frame_botoes.pack(pady=10)

        btn_caixa_acao = tk.Button(frame_botoes, text="🔑 Gestão Caixa [F10]", bg="#6f42c1", fg="white", font=("Segoe UI", 9, "bold"), command=self.abrir_janela_caixa, cursor="hand2")
        btn_caixa_acao.pack(side="left", padx=4)

        btn_clientes = tk.Button(frame_botoes, text="🤝 Clientes [F4]", bg="#20c997", fg="white", font=("Segoe UI", 9, "bold"), command=self.abrir_janela_clientes, cursor="hand2")
        btn_clientes.pack(side="left", padx=4)

        self.btn_cadastrar = tk.Button(frame_botoes, text="+ Novo Produto", bg="#007bff", fg="white", font=("Segoe UI", 9, "bold"), command=self.abrir_janela_cadastro, cursor="hand2")
        self.btn_cadastrar.pack(side="left", padx=4)

        self.btn_reposicao = tk.Button(frame_botoes, text="📦 Repor Estoque", bg="#20c997", fg="white", font=("Segoe UI", 9, "bold"), command=self.abrir_janela_adicionar_estoque, cursor="hand2")
        self.btn_reposicao.pack(side="left", padx=4)

        self.btn_gerenciar = tk.Button(frame_botoes, text="🗑 Gerenciar Produtos", bg="#fd7e14", fg="white", font=("Segoe UI", 9, "bold"), command=self.abrir_janela_gerenciar_produtos, cursor="hand2")
        self.btn_gerenciar.pack(side="left", padx=4)

        self.btn_desossa = tk.Button(frame_botoes, text="⚙ Desossa & Rendimento", bg="#ffc107", fg="black", font=("Segoe UI", 9, "bold"), command=self.abrir_janela_desossa, cursor="hand2")
        self.btn_desossa.pack(side="left", padx=4)

        self.btn_usuarios = tk.Button(frame_botoes, text="👥 Usuários", bg="#17a2b8", fg="white", font=("Segoe UI", 9, "bold"), command=self.abrir_janela_usuarios, cursor="hand2")
        self.btn_usuarios.pack(side="left", padx=4)

        self.btn_relatorios = tk.Button(frame_botoes, text="📊 Relatórios", bg="#fd7e14", fg="white", font=("Segoe UI", 9, "bold"), command=self.abrir_janela_relatorios, cursor="hand2")
        self.btn_relatorios.pack(side="left", padx=4)

        btn_atualizar = tk.Button(frame_botoes, text="🔄 Atualizar [F5]", command=self.carregar_produtos, cursor="hand2")
        btn_atualizar.pack(side="left", padx=4)

        # Rodapé
        frame_rodape = tk.Frame(root, bg="#e9ecef", height=30)
        frame_rodape.pack(fill="x", side="bottom")
        tk.Label(frame_rodape, text="Atalhos: [F2] Leitor EAN-13 | [F3] Venda Manual | [F4] Clientes/Crediário | [F5] Atualizar Tabela | [F10] Gestão do Caixa", bg="#e9ecef", font=("Segoe UI", 8, "bold"), fg="#495057").pack(pady=5)

        # Binds Globais
        self.root.bind('<F2>', lambda e: self.ent_ean.focus_set())
        self.root.bind('<F3>', lambda e: self.ent_id.focus_set())
        self.root.bind('<F4>', lambda e: self.abrir_janela_clientes())
        self.root.bind('<F5>', lambda e: self.carregar_produtos())
        self.root.bind('<F10>', lambda e: self.abrir_janela_gestao_caixa())

        self.aplicar_permissoes()
        self.carregar_produtos()
        self.atualizar_interface_caixa()

        self.ent_ean.focus_set()

    def aplicar_permissoes(self):
        if self.usuario_logado['perfil'] == 'CAIXA':
            self.btn_cadastrar.config(state="disabled", bg="#cccccc")
            self.btn_reposicao.config(state="disabled", bg="#cccccc")
            self.btn_gerenciar.config(state="disabled", bg="#cccccc")
            self.btn_desossa.config(state="disabled", bg="#cccccc")
            self.btn_usuarios.config(state="disabled", bg="#cccccc")
            self.btn_relatorios.config(state="disabled", bg="#cccccc")

    def logout(self):
        self.root.destroy()
        iniciar_aplicacao()

    def verificar_status_caixa(self):
        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM caixa_sessoes WHERE status = 'ABERTO' ORDER BY id DESC LIMIT 1")
        res = cursor.fetchone()
        conn.close()
        self.caixa_id_atual = res[0] if res else None

    def atualizar_interface_caixa(self):
        self.verificar_status_caixa()
        if self.caixa_id_atual:
            self.lbl_caixa_status.config(text=f"STATUS DO CAIXA: ABERTO (Sessão nº {self.caixa_id_atual})", bg="#28a745")
        else:
            self.lbl_caixa_status.config(text="STATUS DO CAIXA: FECHADO (Abra o caixa para vender)", bg="#dc3545")

    def carregar_produtos(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        try:
            conn = conectar()
            cursor = conn.cursor()
            cursor.execute("SELECT id, nome, tipo, preco_venda, estoque_atual FROM produtos")
            for row in cursor.fetchall():
                self.tree.insert("", "end", values=(row[0], row[1], row[2], f"R$ {row[3]:.2f}", f"{row[4]:.3f} kg"))
        finally:
            conn.close()

    def processar_ean13(self):
        if not self.caixa_id_atual:
            messagebox.showwarning("Caixa Fechado", "Abra o caixa antes de realizar vendas!")
            return

        codigo = self.ent_ean.get().strip()

        if len(codigo) != 13 or not codigo.startswith('2'):
            messagebox.showerror("Código Inválido", "Digite um código EAN-13 válido (13 dígitos iniciando com 2).")
            return

        try:
            id_produto = int(codigo[1:6])
            peso_gramas = int(codigo[6:12])
            peso_kg = peso_gramas / 1000.0

            self.iniciar_checkout(id_produto, peso_kg, f"EAN: {codigo}")
            self.ent_ean.delete(0, tk.END)
        except ValueError:
            messagebox.showerror("Erro", "Falha ao extrair dados da etiqueta.")

    def confirmar_venda_manual(self):
        if not self.caixa_id_atual:
            messagebox.showwarning("Caixa Fechado", "Abra o caixa antes de realizar vendas!")
            return

        id_prod = self.ent_id.get().strip()
        peso_str = self.ent_peso.get().replace(',', '.').strip()

        if not id_prod or not peso_str:
            messagebox.showwarning("Aviso", "Preencha o ID do produto e o Peso!")
            return

        try:
            self.iniciar_checkout(int(id_prod), float(peso_str), "Manual")
            self.ent_id.delete(0, tk.END)
            self.ent_peso.delete(0, tk.END)
        except ValueError:
            messagebox.showerror("Erro", "Digite valores numéricos válidos.")

    def iniciar_checkout(self, id_prod, peso_kg, origem):
        conn = conectar()
        cursor = conn.cursor()
        cursor.execute("SELECT nome, preco_venda, estoque_atual FROM produtos WHERE id = ?", (id_prod,))
        prod = cursor.fetchone()
        conn.close()

        if not prod:
            messagebox.showerror("Erro", f"Produto ID {id_prod} não encontrado!")
            return

        nome, preco, estoque = prod

        if estoque < peso_kg:
            messagebox.showwarning("Estoque Insuficiente", f"Estoque disponível de {nome}: {estoque:.3f} kg")
            return

        total = preco * peso_kg
        self.abrir_janela_pagamento(id_prod, nome, peso_kg, preco, total, origem)

    def abrir_janela_pagamento(self, id_prod, nome, peso_kg, preco, total, origem):
        janela_pgto = tk.Toplevel(self.root)
        janela_pgto.title("Tela de Pagamento")
        janela_pgto.geometry("400x480")

        tk.Label(janela_pgto, text="TOTAL DA COMPRA", font=("Segoe UI", 12)).pack(pady=5)
        tk.Label(janela_pgto, text=f"R$ {total:.2f}", font=("Segoe UI", 22, "bold"), fg="#28a745").pack(pady=5)
        tk.Label(janela_pgto, text=f"Item: {nome} ({peso_kg:.3f} kg)").pack()

        tk.Label(janela_pgto, text="Forma de Pagamento:", font=("Segoe UI", 10, "bold")).pack(pady=10)
        combo_forma = ttk.Combobox(janela_pgto, values=["Dinheiro", "PIX", "Cartão de Débito", "Cartão de Crédito", "Fiado / Crediário"], state="readonly", font=("Segoe UI", 10))
        combo_forma.set("Dinheiro")
        combo_forma.pack(pady=5)

        frame_cred = tk.Frame(janela_pgto)
        
        tk.Label(frame_cred, text="Cliente Crediário:").pack()
        try:
            conn = conectar()
            cursor = conn.cursor()
            
            # Verificar se a coluna saldo_devedor existe
            cursor.execute("PRAGMA table_info(clientes)")
            colunas_clientes = [col[1] for col in cursor.fetchall()]
            
            # Se saldo_devedor existe, usar o valor da coluna; senão, usar 0.0
            if 'saldo_devedor' in colunas_clientes:
                cursor.execute("SELECT id, nome, saldo_devedor, limite_credito FROM clientes ORDER BY nome ASC")
            else:
                # Fallback: carregar clientes sem saldo_devedor, atribuindo 0.0
                cursor.execute("SELECT id, nome, limite_credito FROM clientes ORDER BY nome ASC")
            
            resultado = cursor.fetchall()
            
            # Processar resultado conforme as colunas
            if 'saldo_devedor' in colunas_clientes:
                lista_clientes = resultado  # (id, nome, saldo_devedor, limite_credito)
            else:
                # Adicionar 0.0 como saldo_devedor fictício
                lista_clientes = [(r[0], r[1], 0.0, r[2]) for r in resultado]
        finally:
            conn.close()

        dict_clientes = {f"{c[1]} (ID: {c[0]} | Débito: R${c[2]:.2f})": (c[0], c[1], c[2], c[3]) for c in lista_clientes}
        combo_cliente = ttk.Combobox(frame_cred, values=list(dict_clientes.keys()), state="readonly", width=35)
        if dict_clientes:
            combo_cliente.current(0)
        combo_cliente.pack(pady=2)

        lbl_recebido = tk.Label(janela_pgto, text="Valor Entregue (R$):")
        lbl_recebido.pack(pady=2)
        ent_recebido = tk.Entry(janela_pgto, font=("Segoe UI", 12), width=15)
        ent_recebido.insert(0, f"{total:.2f}")
        ent_recebido.pack(pady=2)
        ent_recebido.focus_set()

        lbl_troco = tk.Label(janela_pgto, text="Troco: R$ 0.00", font=("Segoe UI", 12, "bold"), fg="#007bff")
        lbl_troco.pack(pady=10)

        def alternar_forma(event):
            if combo_forma.get() == "Fiado / Crediário":
                frame_cred.pack(pady=5)
                ent_recebido.config(state="disabled")
            else:
                frame_cred.pack_forget()
                ent_recebido.config(state="normal")

        combo_forma.bind("<<ComboboxSelected>>", alternar_forma)

        def calcular_troco(*args):
            try:
                recebido = float(ent_recebido.get().replace(',', '.'))
                troco = recebido - total
                if troco >= 0:
                    lbl_troco.config(text=f"Troco: R$ {troco:.2f}", fg="#007bff")
                else:
                    lbl_troco.config(text="Falta Dinheiro!", fg="#dc3545")
            except ValueError:
                lbl_troco.config(text="Valor Inválido", fg="#dc3545")

        ent_recebido.bind("<KeyRelease>", calcular_troco)

        def finalizar():
            forma = combo_forma.get()
            cliente_id = None
            troco = 0.0

            if forma == "Fiado / Crediário":
                if not dict_clientes:
                    messagebox.showerror("Erro", "Nenhum cliente cadastrado para registrar fiado!")
                    return

                sel = combo_cliente.get()
                c_id, c_nome, c_saldo, c_limite = dict_clientes[sel]
                
                if (c_saldo + total) > c_limite:
                    messagebox.showerror("Limite Excedido", f"Venda excede o limite do cliente!\n\nLimite: R$ {c_limite:.2f}\nDébito Atual: R$ {c_saldo:.2f}\nTentativa: R$ {total:.2f}")
                    return

                cliente_id = c_id
                
                try:
                    conn = conectar()
                    cursor = conn.cursor()
                    cursor.execute("UPDATE clientes SET saldo_devedor = saldo_devedor + ? WHERE id = ?", (total, cliente_id))
                    conn.commit()
                finally:
                    conn.close()

            else:
                try:
                    recebido = float(ent_recebido.get().replace(',', '.'))
                    if forma == "Dinheiro" and recebido < total:
                        messagebox.showerror("Erro", "O valor pago em dinheiro é insuficiente!")
                        return
                    troco = max(0.0, recebido - total)
                except ValueError:
                    messagebox.showerror("Erro", "Digite um valor de pagamento válido.")
                    return

            self.efetuar_baixa_venda(id_prod, nome, peso_kg, preco, total, forma, troco, origem, cliente_id)
            janela_pgto.destroy()

        janela_pgto.bind('<Return>', lambda event: finalizar())
        tk.Button(janela_pgto, text="✔ CONCLUIR VENDA (Enter)", bg="#28a745", fg="white", font=("Segoe UI", 11, "bold"), command=finalizar, cursor="hand2").pack(pady=15)

    def efetuar_baixa_venda(self, id_prod, nome, peso_kg, preco, total, forma, troco, origem, cliente_id=None):
        data_agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            conn = conectar()
            cursor = conn.cursor()

            cursor.execute("UPDATE produtos SET estoque_atual = estoque_atual - ? WHERE id = ?", (peso_kg, id_prod))
            
            # Inspecionar as colunas da tabela vendas dinamicamente
            cursor.execute("PRAGMA table_info(vendas)")
            colunas_info = [col[1] for col in cursor.fetchall()]
            
            # Construir INSERT apenas com as colunas que existem
            valores = {
                'caixa_id': self.caixa_id_atual,
                'usuario_id': self.usuario_logado['id'],
                'cliente_id': cliente_id,
                'produto_id': id_prod,
                'nome_produto': nome,
                'peso_kg': peso_kg,
                'valor_total': total,
                'forma_pagamento': forma,
                'troco': troco,
                'data_venda': data_agora,
                'origem': origem
            }
            
            # Filtrar apenas as colunas que existem na tabela
            colunas_validas = [col for col in valores.keys() if col in colunas_info]
            placeholders = ', '.join(['?' for _ in colunas_validas])
            colunas_str = ', '.join(colunas_validas)
            valores_lista = [valores[col] for col in colunas_validas]
            
            insert_sql = f"INSERT INTO vendas ({colunas_str}) VALUES ({placeholders})"
            cursor.execute(insert_sql, valores_lista)

            conn.commit()
        finally:
            conn.close()

        self.exibir_comprovante(nome, peso_kg, preco, total, forma, troco, data_agora)
        self.carregar_produtos()

    def exibir_comprovante(self, nome, peso, preco, total, forma, troco, data):
        janela_cupom = tk.Toplevel(self.root)
        janela_cupom.title("Comprovante de Venda")
        janela_cupom.geometry("320x380")

        texto_cupom = f"""
=================================
       AÇOUGUE NOTA FISCAL       
=================================
Data: {data}
Caixa nº: {self.caixa_id_atual}
Operador: {self.usuario_logado['nome']}

Item: {nome}
Peso: {peso:.3f} kg | R$/kg: {preco:.2f}
---------------------------------
TOTAL A PAGAR: R$ {total:.2f}
Forma Pgto:    {forma}
Troco:         R$ {troco:.2f}
=================================
    Obrigado pela preferência!
        """
        lbl = tk.Label(janela_cupom, text=texto_cupom, font=("Consolas", 10), justify="left")
        lbl.pack(pady=10)

        janela_cupom.bind('<Return>', lambda event: janela_cupom.destroy())
        tk.Button(janela_cupom, text="OK / Fechar (Enter)", command=janela_cupom.destroy, cursor="hand2").pack(pady=5)

    # --- MÓDULO DE CLIENTES E CREDIÁRIO ---
    def abrir_janela_clientes(self):
        janela_cli = tk.Toplevel(self.root)
        janela_cli.title("Gestão de Clientes e Crediário / Fiado")
        janela_cli.geometry("780x520")

        tk.Label(janela_cli, text="CADASTRO E DÉBITOS DE CLIENTES", font=("Segoe UI", 11, "bold")).pack(pady=8)

        tree_c = ttk.Treeview(janela_cli, columns=("ID", "Nome", "CPF", "Telefone", "Limite (R$)", "Débito Atual (R$)"), show="headings", height=8)
        tree_c.heading("ID", text="ID")
        tree_c.heading("Nome", text="Nome")
        tree_c.heading("CPF", text="CPF")
        tree_c.heading("Telefone", text="Telefone")
        tree_c.heading("Limite (R$)", text="Limite (R$)")
        tree_c.heading("Débito Atual (R$)", text="Débito Atual (R$)")

        tree_c.column("ID", width=40, anchor="center")
        tree_c.column("Nome", width=180)
        tree_c.column("CPF", width=110, anchor="center")
        tree_c.column("Telefone", width=110, anchor="center")
        tree_c.column("Limite (R$)", width=110, anchor="e")
        tree_c.column("Débito Atual (R$)", width=120, anchor="e")
        tree_c.pack(padx=10, pady=5, fill="x")

        def recarregar_clientes():
            for item in tree_c.get_children():
                tree_c.delete(item)
            try:
                conn = conectar()
                cursor = conn.cursor()
                
                # Verificar se as colunas existem
                cursor.execute("PRAGMA table_info(clientes)")
                colunas_info = [col[1] for col in cursor.fetchall()]
                
                # Construir query dinamicamente baseado nas colunas disponíveis
                if 'saldo_devedor' in colunas_info:
                    cursor.execute("SELECT id, nome, cpf, telefone, limite_credito, saldo_devedor FROM clientes ORDER BY nome ASC")
                    for r in cursor.fetchall():
                        tree_c.insert("", "end", values=(r[0], r[1], r[2], r[3], f"R$ {r[4]:.2f}", f"R$ {r[5]:.2f}"))
                else:
                    cursor.execute("SELECT id, nome, cpf, telefone, limite_credito FROM clientes ORDER BY nome ASC")
                    for r in cursor.fetchall():
                        tree_c.insert("", "end", values=(r[0], r[1], r[2], r[3], f"R$ {r[4]:.2f}", "R$ 0.00"))
            finally:
                conn.close()

        recarregar_clientes()

        frame_novo_c = tk.LabelFrame(janela_cli, text=" Novo Cliente ", font=("Segoe UI", 9, "bold"))
        frame_novo_c.pack(fill="x", padx=10, pady=5)

        tk.Label(frame_novo_c, text="Nome:").grid(row=0, column=0, padx=4, pady=2)
        ent_nome_c = tk.Entry(frame_novo_c, width=18)
        ent_nome_c.grid(row=0, column=1, padx=4, pady=2)

        tk.Label(frame_novo_c, text="CPF:").grid(row=0, column=2, padx=4, pady=2)
        ent_cpf_c = tk.Entry(frame_novo_c, width=12)
        ent_cpf_c.grid(row=0, column=3, padx=4, pady=2)

        tk.Label(frame_novo_c, text="Tel:").grid(row=0, column=4, padx=4, pady=2)
        ent_tel_c = tk.Entry(frame_novo_c, width=12)
        ent_tel_c.grid(row=0, column=5, padx=4, pady=2)

        tk.Label(frame_novo_c, text="Limite (R$):").grid(row=0, column=6, padx=4, pady=2)
        ent_limite_c = tk.Entry(frame_novo_c, width=10)
        ent_limite_c.insert(0, "300.00")
        ent_limite_c.grid(row=0, column=7, padx=4, pady=2)

        def salvar_cliente():
            n = ent_nome_c.get().strip()
            cpf = ent_cpf_c.get().strip()
            tel = ent_tel_c.get().strip()
            lim = ent_limite_c.get().replace(',', '.').strip()

            if not n:
                messagebox.showwarning("Aviso", "Digite ao menos o nome do cliente!")
                return

            try:
                lim_val = float(lim) if lim else 0.0
                try:
                    conn = conectar()
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO clientes (nome, cpf, telefone, limite_credito) VALUES (?, ?, ?, ?)", (n, cpf, tel, lim_val))
                    conn.commit()
                finally:
                    conn.close()

                messagebox.showinfo("Sucesso", f"Cliente '{n}' cadastrado!")
                ent_nome_c.delete(0, tk.END)
                ent_cpf_c.delete(0, tk.END)
                ent_tel_c.delete(0, tk.END)
                recarregar_clientes()
            except ValueError:
                messagebox.showerror("Erro", "Valor de limite inválido.")

        tk.Button(frame_novo_c, text="+ Cadastrar", bg="#28a745", fg="white", font=("Segoe UI", 9, "bold"), command=salvar_cliente, cursor="hand2").grid(row=0, column=8, padx=8, pady=2)

        frame_pagar_c = tk.LabelFrame(janela_cli, text=" Receber Pagamento de Conta / Quitar ", font=("Segoe UI", 9, "bold"))
        frame_pagar_c.pack(fill="x", padx=10, pady=5)

        tk.Label(frame_pagar_c, text="Valor a Abater (R$):").pack(side="left", padx=5, pady=5)
        ent_abater = tk.Entry(frame_pagar_c, width=12, font=("Segoe UI", 10))
        ent_abater.pack(side="left", padx=5, pady=5)

        def abater_debito():
            if not self.caixa_id_atual:
                messagebox.showwarning("Caixa Fechado", "Abra o caixa antes de receber pagamentos de clientes!")
                return

            item_sel = tree_c.selection()
            if not item_sel:
                messagebox.showwarning("Aviso", "Selecione um cliente na tabela acima para dar baixa no débito!")
                return

            valores = tree_c.item(item_sel, "values")
            c_id = valores[0]
            c_nome = valores[1]
            debito_atual = float(valores[5].replace("R$", "").strip())

            if debito_atual <= 0:
                messagebox.showinfo("Aviso", "Este cliente não possui débitos pendentes.")
                return

            try:
                v_abater = float(ent_abater.get().replace(',', '.').strip())
                if v_abater <= 0 or v_abater > debito_atual:
                    messagebox.showerror("Erro", "Valor inválido! Digite um valor maior que zero e menor ou igual ao débito atual.")
                    return

                try:
                    conn = conectar()
                    cursor = conn.cursor()
                    cursor.execute("UPDATE clientes SET saldo_devedor = saldo_devedor - ? WHERE id = ?", (v_abater, c_id))
                    
                    data_agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    # Inspecionar as colunas da tabela vendas dinamicamente
                    cursor.execute("PRAGMA table_info(vendas)")
                    colunas_info = [col[1] for col in cursor.fetchall()]
                    
                    # Construir INSERT apenas com as colunas que existem
                    valores = {
                        'caixa_id': self.caixa_id_atual,
                        'usuario_id': self.usuario_logado['id'],
                        'cliente_id': c_id,
                        'produto_id': None,
                        'nome_produto': f"Pgto Conta Fiado - {c_nome}",
                        'peso_kg': 0.0,
                        'valor_total': v_abater,
                        'forma_pagamento': 'Dinheiro',
                        'data_venda': data_agora,
                        'origem': 'Recebimento Crediário'
                    }
                    
                    # Filtrar apenas as colunas que existem na tabela
                    colunas_validas = [col for col in valores.keys() if col in colunas_info]
                    placeholders = ', '.join(['?' for _ in colunas_validas])
                    colunas_str = ', '.join(colunas_validas)
                    valores_lista = [valores[col] for col in colunas_validas]
                    
                    insert_sql = f"INSERT INTO vendas ({colunas_str}) VALUES ({placeholders})"
                    cursor.execute(insert_sql, valores_lista)

                    conn.commit()
                finally:
                    conn.close()

                messagebox.showinfo("Pagamento Registrado", f"Recebido R$ {v_abater:.2f} do cliente {c_nome}!\nValor lançado no caixa da sessão.")
                ent_abater.delete(0, tk.END)
                recarregar_clientes()

            except ValueError:
                messagebox.showerror("Erro", "Digite um valor numérico válido.")

        tk.Button(frame_pagar_c, text="💵 Confirmar Recebimento", bg="#17a2b8", fg="white", font=("Segoe UI", 9, "bold"), command=abater_debito, cursor="hand2").pack(side="left", padx=10, pady=5)

    def abrir_janela_gestao_caixa(self):
        if self.caixa_id_atual:
            self.abrir_janela_caixa()
            return

        janela_c = tk.Toplevel(self.root)
        janela_c.title("Gestão e Fechamento de Caixa")
        janela_c.geometry("400x460")

        if not self.caixa_id_atual:
            tk.Label(janela_c, text="ABERTURA DE CAIXA", font=("Segoe UI", 12, "bold")).pack(pady=10)
            tk.Label(janela_c, text="Fundo de Troco Inicial (R$):").pack(pady=5)
            ent_fundo = tk.Entry(janela_c, font=("Segoe UI", 11), width=15)
            ent_fundo.insert(0, "100.00")
            ent_fundo.pack(pady=5)
            ent_fundo.focus_set()

            def abrir():
                try:
                    fundo = float(ent_fundo.get().replace(',', '.'))
                    data = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    conn = conectar()
                    cursor = conn.cursor()
                    cursor.execute("INSERT INTO caixa_sessoes (usuario_id, data_abertura, saldo_inicial, status) VALUES (?, ?, ?, 'ABERTO')", 
                                   (self.usuario_logado['id'], data, fundo))
                    conn.commit()
                    conn.close()

                    messagebox.showinfo("Sucesso", "Caixa aberto com sucesso!")
                    janela_c.destroy()
                    self.atualizar_interface_caixa()
                except ValueError:
                    messagebox.showerror("Erro", "Digite um valor inicial válido.")

            janela_c.bind('<Return>', lambda event: abrir())
            tk.Button(janela_c, text="Abrir Caixa Agora (Enter)", bg="#28a745", fg="white", font=("Segoe UI", 10, "bold"), command=abrir, cursor="hand2").pack(pady=15)

        else:
            tk.Label(janela_c, text=f"FECHAMENTO DE CAIXA (Sessão #{self.caixa_id_atual})", font=("Segoe UI", 11, "bold")).pack(pady=10)

            conn = conectar()
            cursor = conn.cursor()
            cursor.execute("SELECT saldo_inicial FROM caixa_sessoes WHERE id = ?", (self.caixa_id_atual,))
            fundo_inicial = cursor.fetchone()[0]

            cursor.execute("""
                SELECT forma_pagamento, SUM(valor_total) 
                FROM vendas 
                WHERE caixa_id = ? 
                GROUP BY forma_pagamento
            """, (self.caixa_id_atual,))
            vendas_res = cursor.fetchall()
            conn.close()

            totais = {"Dinheiro": 0.0, "PIX": 0.0, "Cartão de Débito": 0.0, "Cartão de Crédito": 0.0, "Fiado / Crediário": 0.0}
            total_geral = 0.0
            for forma, v in vendas_res:
                if forma in totais:
                    totais[forma] = v
                total_geral += v

            resumo_txt = f"Fundo Inicial: R$ {fundo_inicial:.2f}\n\nVendas Registradas:\n"
            for f, val in totais.items():
                resumo_txt += f" - {f}: R$ {val:.2f}\n"

            dinheiro_esperado = fundo_inicial + totais["Dinheiro"]
            resumo_txt += f"\n👉 Dinheiro Esperado na Gaveta: R$ {dinheiro_esperado:.2f}"

            tk.Label(janela_c, text=resumo_txt, font=("Consolas", 9), justify="left").pack(pady=5)

            tk.Label(janela_c, text="Contagem Real de Dinheiro na Gaveta (R$):", font=("Segoe UI", 9, "bold")).pack(pady=5)
            ent_informado = tk.Entry(janela_c, font=("Segoe UI", 11), width=15)
            ent_informado.pack(pady=2)
            ent_informado.focus_set()

            def fechar():
                try:
                    informado = float(ent_informado.get().replace(',', '.'))
                    diferenca = informado - dinheiro_esperado
                    data_fecho = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

                    conn = conectar()
                    cursor = conn.cursor()
                    cursor.execute("""
                        UPDATE caixa_sessoes 
                        SET data_fechamento = ?, saldo_final_informado = ?, saldo_final_calculado = ?, status = 'FECHADO'
                        WHERE id = ?
                    """, (data_fecho, informado, dinheiro_esperado, self.caixa_id_atual))
                    conn.commit()
                    conn.close()

                    msg_quebra = f"Diferença de Caixa: R$ {diferenca:.2f}"
                    if diferenca == 0:
                        msg_quebra += " (Caixa Bateu Exatamente!)"
                    elif diferenca < 0:
                        msg_quebra += " (Faltou dinheiro)"
                    else:
                        msg_quebra += " (Sobrou dinheiro)"

                    messagebox.showinfo("Caixa Fechado", f"Sessão Encerrada com Sucesso!\n\n{msg_quebra}")
                    janela_c.destroy()
                    self.atualizar_interface_caixa()

                except ValueError:
                    messagebox.showerror("Erro", "Digite o valor contado na gaveta.")

            janela_c.bind('<Return>', lambda event: fechar())
            tk.Button(janela_c, text="🔒 Confirmar e Fechar Caixa (Enter)", bg="#dc3545", fg="white", font=("Segoe UI", 10, "bold"), command=fechar, cursor="hand2").pack(pady=15)

    def abrir_janela_cadastro(self):
        janela_cad = tk.Toplevel(self.root)
        janela_cad.title("Cadastrar Produto")
        janela_cad.geometry("320x270")

        tk.Label(janela_cad, text="Nome:").pack(pady=2)
        ent_nome = tk.Entry(janela_cad, width=25)
        ent_nome.pack(pady=2)

        tk.Label(janela_cad, text="Preço/kg (R$):").pack(pady=2)
        ent_preco = tk.Entry(janela_cad, width=25)
        ent_preco.pack(pady=2)

        tk.Label(janela_cad, text="Estoque Inicial (kg):").pack(pady=2)
        ent_estoque = tk.Entry(janela_cad, width=25)
        ent_estoque.pack(pady=2)

        tk.Label(janela_cad, text="Tipo:").pack(pady=2)
        combo_tipo = ttk.Combobox(janela_cad, values=["CORTE", "CARCACA"], state="readonly")
        combo_tipo.set("CORTE")
        combo_tipo.pack(pady=2)

        def salvar():
            nome = ent_nome.get().strip()
            preco = ent_preco.get().replace(',', '.').strip()
            estoque = ent_estoque.get().replace(',', '.').strip()
            tipo = combo_tipo.get()

            if not nome or not preco or not estoque:
                messagebox.showwarning("Aviso", "Preencha todos os campos!")
                return

            try:
                conn = conectar()
                cursor = conn.cursor()
                cursor.execute("INSERT INTO produtos (nome, tipo, preco_venda, estoque_atual) VALUES (?, ?, ?, ?)",
                               (nome, tipo, float(preco), float(estoque)))
                conn.commit()
                conn.close()
                messagebox.showinfo("Sucesso", "Produto cadastrado!")
                janela_cad.destroy()
                self.carregar_produtos()
            except ValueError:
                messagebox.showerror("Erro", "Valores numéricos inválidos.")

        janela_cad.bind('<Return>', lambda event: salvar())
        tk.Button(janela_cad, text="Salvar Produto (Enter)", bg="#28a745", fg="white", command=salvar, cursor="hand2").pack(pady=15)

    def abrir_janela_adicionar_estoque(self):
        """Tela para adicionar (repor) estoque de produtos já cadastrados."""
        janela_repo = tk.Toplevel(self.root)
        janela_repo.title("Repor Estoque de Produto")
        janela_repo.geometry("420x380")
        janela_repo.resizable(False, False)

        tk.Label(janela_repo, text="REPOSIÇÃO DE ESTOQUE", font=("Segoe UI", 12, "bold")).pack(pady=10)

        # Carregar lista de produtos disponíveis
        try:
            conn = conectar()
            cursor = conn.cursor()
            cursor.execute("SELECT id, nome, estoque_atual FROM produtos ORDER BY nome ASC")
            produtos = cursor.fetchall()
        finally:
            conn.close()

        dict_produtos = {f"{p[1]} (Estoque atual: {p[2]:.3f} kg)": (p[0], p[1], p[2]) for p in produtos}

        # Seleção de produto
        tk.Label(janela_repo, text="Selecione o Produto:", font=("Segoe UI", 10, "bold")).pack(pady=5)
        combo_produto = ttk.Combobox(janela_repo, values=list(dict_produtos.keys()), state="readonly", width=45)
        combo_produto.pack(padx=15, pady=5)
        if dict_produtos:
            combo_produto.current(0)

        # Exibir informações do produto selecionado
        frame_info = tk.LabelFrame(janela_repo, text=" Informações do Produto ", font=("Segoe UI", 9, "bold"))
        frame_info.pack(fill="x", padx=15, pady=5)

        lbl_estoque_atual = tk.Label(frame_info, text="Estoque Atual: 0.000 kg", font=("Segoe UI", 10), fg="#2980b9")
        lbl_estoque_atual.pack(pady=5)

        def atualizar_info():
            sel = combo_produto.get()
            if sel and sel in dict_produtos:
                _, _, estoque = dict_produtos[sel]
                lbl_estoque_atual.config(text=f"Estoque Atual: {estoque:.3f} kg")

        combo_produto.bind("<<ComboboxSelected>>", lambda e: atualizar_info())
        atualizar_info()

        # Entrada de quantidade a adicionar
        tk.Label(janela_repo, text="Quantidade a Adicionar (kg):", font=("Segoe UI", 10, "bold")).pack(pady=5)
        ent_quantidade = tk.Entry(janela_repo, font=("Segoe UI", 12), width=18)
        ent_quantidade.pack(padx=15, pady=5)
        ent_quantidade.focus_set()

        # Observação (opcional)
        tk.Label(janela_repo, text="Observação (opcional):", font=("Segoe UI", 9)).pack(pady=2)
        ent_obs = tk.Entry(janela_repo, font=("Segoe UI", 10), width=40)
        ent_obs.pack(padx=15, pady=2)

        def adicionar():
            sel = combo_produto.get()
            if not sel or sel not in dict_produtos:
                messagebox.showwarning("Aviso", "Selecione um produto!")
                return

            qty_str = ent_quantidade.get().replace(',', '.').strip()
            if not qty_str:
                messagebox.showwarning("Aviso", "Informe a quantidade em kg!")
                return

            try:
                quantidade = float(qty_str)
                if quantidade <= 0:
                    raise ValueError("Quantidade deve ser maior que zero")
            except ValueError as e:
                messagebox.showerror("Erro", f"Quantidade inválida: {str(e)}")
                return

            # Obter ID do produto
            id_prod, nome_prod, estoque_atual = dict_produtos[sel]
            novo_estoque = estoque_atual + quantidade

            # Confirmar operação
            resposta = messagebox.askyesno(
                "Confirmar Reposição",
                f"Produto: {nome_prod}\n"
                f"Estoque Atual: {estoque_atual:.3f} kg\n"
                f"+ Adicionar: {quantidade:.3f} kg\n"
                f"= Novo Estoque: {novo_estoque:.3f} kg\n\n"
                f"Confirma?"
            )

            if not resposta:
                return

            # Atualizar banco de dados
            try:
                conn = conectar()
                cursor = conn.cursor()
                cursor.execute(
                    "UPDATE produtos SET estoque_atual = estoque_atual + ? WHERE id = ?",
                    (quantidade, id_prod)
                )
                conn.commit()
            finally:
                conn.close()

            messagebox.showinfo(
                "Sucesso",
                f"Estoque de '{nome_prod}' atualizado!\n"
                f"Novo estoque: {novo_estoque:.3f} kg"
            )

            # Limpar e atualizar
            ent_quantidade.delete(0, tk.END)
            ent_obs.delete(0, tk.END)
            
            # Recarregar lista de produtos
            try:
                conn = conectar()
                cursor = conn.cursor()
                cursor.execute("SELECT id, nome, estoque_atual FROM produtos ORDER BY nome ASC")
                produtos_novo = cursor.fetchall()
            finally:
                conn.close()

            dict_produtos.clear()
            for p in produtos_novo:
                chave = f"{p[1]} (Estoque atual: {p[2]:.3f} kg)"
                dict_produtos[chave] = (p[0], p[1], p[2])

            combo_produto['values'] = list(dict_produtos.keys())
            if dict_produtos:
                combo_produto.current(0)
                atualizar_info()

            self.carregar_produtos()  # Atualizar tabela principal

        # Botão de confirmação
        tk.Button(
            janela_repo,
            text="✅ ADICIONAR AO ESTOQUE (Enter)",
            bg="#28a745",
            fg="white",
            font=("Segoe UI", 11, "bold"),
            command=adicionar,
            cursor="hand2"
        ).pack(pady=15, fill="x", padx=20)

        janela_repo.bind('<Return>', lambda e: adicionar())

    def abrir_janela_gerenciar_produtos(self):
        """Tela para gerenciar (deletar/inativar) produtos cadastrados."""
        janela_ger = tk.Toplevel(self.root)
        janela_ger.title("Gerenciar Produtos")
        janela_ger.geometry("720x450")
        
        tk.Label(janela_ger, text="GERENCIAMENTO DE PRODUTOS", font=("Segoe UI", 12, "bold")).pack(pady=10)

        # Tabela de produtos
        tree_prod = ttk.Treeview(janela_ger, columns=("ID", "Nome", "Tipo", "Preço", "Estoque"), show="headings", height=12)
        tree_prod.heading("ID", text="ID")
        tree_prod.heading("Nome", text="Nome do Produto")
        tree_prod.heading("Tipo", text="Tipo")
        tree_prod.heading("Preço", text="Preço/kg (R$)")
        tree_prod.heading("Estoque", text="Estoque (kg)")
        
        tree_prod.column("ID", width=40, anchor="center")
        tree_prod.column("Nome", width=280)
        tree_prod.column("Tipo", width=80, anchor="center")
        tree_prod.column("Preço", width=100, anchor="e")
        tree_prod.column("Estoque", width=100, anchor="e")
        tree_prod.pack(padx=10, pady=5, fill="both", expand=True)

        def recarregar_produtos():
            for item in tree_prod.get_children():
                tree_prod.delete(item)
            try:
                conn = conectar()
                cursor = conn.cursor()
                cursor.execute("SELECT id, nome, tipo, preco_venda, estoque_atual FROM produtos ORDER BY nome ASC")
                for r in cursor.fetchall():
                    tree_prod.insert("", "end", values=(r[0], r[1], r[2], f"R$ {r[3]:.2f}", f"{r[4]:.3f} kg"))
            finally:
                conn.close()

        recarregar_produtos()

        # Frame com botões de ação
        frame_acoes = tk.Frame(janela_ger)
        frame_acoes.pack(fill="x", padx=10, pady=10)

        def deletar_produto():
            """Deleta o produto selecionado com confirmação de segurança.
            Permite deletar mesmo que tenha estoque, com motivo da exclusão."""
            selecao = tree_prod.selection()
            if not selecao:
                messagebox.showwarning("Aviso", "Selecione um produto para deletar!")
                return
            
            valores = tree_prod.item(selecao, "values")
            id_prod = valores[0]
            nome_prod = valores[1]
            estoque = float(valores[4].replace(" kg", "").strip())
            
            # Se há estoque, pedir motivo da exclusão
            if estoque > 0:
                janela_motivo = tk.Toplevel(janela_ger)
                janela_motivo.title("Confirmar Exclusão com Estoque")
                janela_motivo.geometry("420x280")
                janela_motivo.resizable(False, False)
                janela_motivo.grab_set()
                
                tk.Label(janela_motivo, text="⚠️ ATENÇÃO", font=("Segoe UI", 12, "bold"), fg="#dc3545").pack(pady=10)
                
                msg = f"Você está tentando deletar:\n\n"
                msg += f"Produto: {nome_prod}\n"
                msg += f"Estoque: {estoque:.3f} kg\n\n"
                msg += "Este estoque será PERDIDO permanentemente!\n\n"
                msg += "Qual é o motivo da exclusão?"
                
                tk.Label(janela_motivo, text=msg, font=("Segoe UI", 10), justify="left").pack(padx=20, pady=10)
                
                tk.Label(janela_motivo, text="Motivo:", font=("Segoe UI", 10, "bold")).pack(anchor="w", padx=20)
                combo_motivo = ttk.Combobox(
                    janela_motivo, 
                    values=["Produto Estragado", "Perda/Danificado", "Devolução", "Ajuste de Inventário", "Outro"],
                    state="readonly",
                    width=40
                )
                combo_motivo.set("Produto Estragado")
                combo_motivo.pack(padx=20, pady=5)
                
                def confirmar_delecao():
                    motivo = combo_motivo.get()
                    if not motivo:
                        messagebox.showwarning("Aviso", "Selecione um motivo!", parent=janela_motivo)
                        return
                    
                    # Confirmação final
                    resposta = messagebox.askyesno(
                        "Confirmar Exclusão Final",
                        f"DELETAR permanentemente '{nome_prod}'?\n"
                        f"Estoque perdido: {estoque:.3f} kg\n"
                        f"Motivo: {motivo}\n\n"
                        "Esta ação é IRREVERSÍVEL!",
                        parent=janela_motivo
                    )
                    
                    if not resposta:
                        return
                    
                    # Deletar do banco
                    try:
                        conn = conectar()
                        cursor = conn.cursor()
                        cursor.execute("DELETE FROM produtos WHERE id = ?", (id_prod,))
                        conn.commit()
                    finally:
                        conn.close()
                    
                    messagebox.showinfo(
                        "Sucesso", 
                        f"Produto '{nome_prod}' deletado!\n"
                        f"Motivo: {motivo}\n"
                        f"Estoque perdido: {estoque:.3f} kg",
                        parent=janela_motivo
                    )
                    janela_motivo.destroy()
                    recarregar_produtos()
                    self.carregar_produtos()
                
                tk.Button(
                    janela_motivo,
                    text="✅ Confirmar Exclusão",
                    bg="#dc3545",
                    fg="white",
                    font=("Segoe UI", 11, "bold"),
                    command=confirmar_delecao,
                    cursor="hand2"
                ).pack(pady=15, fill="x", padx=20)
                
                tk.Button(
                    janela_motivo,
                    text="❌ Cancelar",
                    bg="#6c757d",
                    fg="white",
                    font=("Segoe UI", 10),
                    command=janela_motivo.destroy,
                    cursor="hand2"
                ).pack(pady=5, fill="x", padx=20)
            else:
                # Estoque zerado - deletar direto com confirmação simples
                resposta = messagebox.askyesno(
                    "Confirmar Exclusão",
                    f"Tem certeza que deseja DELETAR permanentemente '{nome_prod}'?\n\n"
                    "Esta ação é irreversível!"
                )
                
                if not resposta:
                    return
                
                # Deletar do banco
                try:
                    conn = conectar()
                    cursor = conn.cursor()
                    cursor.execute("DELETE FROM produtos WHERE id = ?", (id_prod,))
                    conn.commit()
                finally:
                    conn.close()
                
                messagebox.showinfo("Sucesso", f"Produto '{nome_prod}' deletado com sucesso!")
                recarregar_produtos()
                self.carregar_produtos()

        tk.Button(
            frame_acoes, 
            text="🗑 Deletar Produto", 
            bg="#dc3545", 
            fg="white", 
            font=("Segoe UI", 9, "bold"),
            command=deletar_produto, 
            cursor="hand2"
        ).pack(side="left", padx=5)

        tk.Button(
            frame_acoes,
            text="🔄 Recarregar",
            bg="#17a2b8",
            fg="white",
            font=("Segoe UI", 9, "bold"),
            command=recarregar_produtos,
            cursor="hand2"
        ).pack(side="left", padx=5)

    # --- MÓDULO DE DESOSSA E RENDIMENTO DA CARCAÇA ---
    def abrir_janela_desossa(self):
        janela_des = tk.Toplevel(self.root)
        janela_des.title("Gestão de Desossa & Rendimento de Carcaça")
        janela_des.geometry("750x620")

        tk.Label(janela_des, text="REGISTRO DE DESOSSA E RENDIMENTO", font=("Segoe UI", 12, "bold")).pack(pady=8)

        # 1. Escolha da Carcaça / Peça Inteira
        frame_carcaca = tk.LabelFrame(janela_des, text=" 1. Peça / Carcaça de Origem ", font=("Segoe UI", 9, "bold"))
        frame_carcaca.pack(fill="x", padx=15, pady=5)

        try:
            conn = conectar()
            cursor = conn.cursor()
            cursor.execute("SELECT id, nome, estoque_atual FROM produtos WHERE tipo = 'CARCACA'")
            carcacas = cursor.fetchall()

            cursor.execute("SELECT id, nome FROM produtos WHERE tipo = 'CORTE' ORDER BY nome ASC")
            cortes_existentes = cursor.fetchall()
        finally:
            conn.close()

        dict_carcacas = {f"{c[1]} (Estoque: {c[2]:.3f} kg)": (c[0], c[1], c[2]) for c in carcacas}
        dict_cortes = {f"{c[1]} (ID: {c[0]})": (c[0], c[1]) for c in cortes_existentes}

        tk.Label(frame_carcaca, text="Carcaça:").grid(row=0, column=0, padx=5, pady=5)
        combo_carcaca = ttk.Combobox(frame_carcaca, values=list(dict_carcacas.keys()), state="readonly", width=35)
        if dict_carcacas:
            combo_carcaca.current(0)
        combo_carcaca.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(frame_carcaca, text="Peso Bruto Desossado (kg):").grid(row=0, column=2, padx=5, pady=5)
        ent_peso_bruto = tk.Entry(frame_carcaca, width=12, font=("Segoe UI", 10))
        ent_peso_bruto.grid(row=0, column=3, padx=5, pady=5)

        # 2. Lançamento de Cortes Obtidos
        frame_cortes = tk.LabelFrame(janela_des, text=" 2. Cortes Obtidos na Desossa ", font=("Segoe UI", 9, "bold"))
        frame_cortes.pack(fill="x", padx=15, pady=5)

        tk.Label(frame_cortes, text="Corte:").grid(row=0, column=0, padx=5, pady=5)
        combo_corte = ttk.Combobox(frame_cortes, values=list(dict_cortes.keys()), state="readonly", width=30)
        if dict_cortes:
            combo_corte.current(0)
        combo_corte.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(frame_cortes, text="Peso Obtido (kg):").grid(row=0, column=2, padx=5, pady=5)
        ent_peso_corte = tk.Entry(frame_cortes, width=10, font=("Segoe UI", 10))
        ent_peso_corte.grid(row=0, column=3, padx=5, pady=5)

        itens_desossa = [] # Guardará (corte_id, nome, peso)

        tree_d = ttk.Treeview(frame_cortes, columns=("ID", "Nome do Corte", "Peso Obtido (kg)"), show="headings", height=5)
        tree_d.heading("ID", text="ID Corte")
        tree_d.heading("Nome do Corte", text="Nome do Corte")
        tree_d.heading("Peso Obtido (kg)", text="Peso Obtido (kg)")
        tree_d.column("ID", width=60, anchor="center")
        tree_d.column("Nome do Corte", width=250)
        tree_d.column("Peso Obtido (kg)", width=120, anchor="e")
        tree_d.grid(row=1, column=0, columnspan=5, padx=5, pady=5, sticky="ew")

        # Painel de Rendimento
        frame_resumo = tk.Frame(janela_des, bg="#e9ecef", bd=1, relief="solid")
        frame_resumo.pack(fill="x", padx=15, pady=8)

        lbl_rendimento = tk.Label(frame_resumo, text="Peso Bruto: 0.000 kg | Carne Aproveitada: 0.000 kg | Perda/Osso/Sebo: 0.000 kg | Rendimento: 0.0%", font=("Segoe UI", 10, "bold"), bg="#e9ecef", fg="#212529")
        lbl_rendimento.pack(pady=8)

        def calcular_rendimento_local():
            try:
                bruto = float(ent_peso_bruto.get().replace(',', '.').strip()) if ent_peso_bruto.get() else 0.0
                aproveitado = sum(item[2] for item in itens_desossa)
                perda = max(0.0, bruto - aproveitado)
                pct = (aproveitado / bruto * 100) if bruto > 0 else 0.0

                lbl_rendimento.config(
                    text=f"Peso Bruto: {bruto:.3f} kg | Carne Aproveitada: {aproveitado:.3f} kg | Perda/Osso/Sebo: {perda:.3f} kg | Rendimento: {pct:.1f}%",
                    fg="#28a745" if pct >= 70 else "#fd7e14"
                )
                return bruto, aproveitado, perda, pct
            except ValueError:
                lbl_rendimento.config(text="Digite um peso bruto válido para calcular o rendimento.", fg="#dc3545")
                return 0, 0, 0, 0

        ent_peso_bruto.bind("<KeyRelease>", lambda e: calcular_rendimento_local())

        def adicionar_item_corte():
            if not dict_cortes:
                messagebox.showerror("Erro", "Nenhum corte cadastrado.")
                return

            sel_c = combo_corte.get()
            c_id, c_nome = dict_cortes[sel_c]
            p_str = ent_peso_corte.get().replace(',', '.').strip()

            try:
                peso = float(p_str)
                if peso <= 0:
                    messagebox.showwarning("Aviso", "O peso do corte deve ser maior que zero!")
                    return

                itens_desossa.append((c_id, c_nome, peso))
                tree_d.insert("", "end", values=(c_id, c_nome, f"{peso:.3f} kg"))
                ent_peso_corte.delete(0, tk.END)
                calcular_rendimento_local()

            except ValueError:
                messagebox.showerror("Erro", "Digite um peso numérico válido.")

        btn_add_corte = tk.Button(frame_cortes, text="+ Adicionar Corte", bg="#17a2b8", fg="white", font=("Segoe UI", 9, "bold"), command=adicionar_item_corte, cursor="hand2")
        btn_add_corte.grid(row=0, column=4, padx=10, pady=5)

        def finalizar_desossa():
            if not dict_carcacas:
                messagebox.showerror("Erro", "Nenhuma carcaça disponível.")
                return

            if not itens_desossa:
                messagebox.showwarning("Aviso", "Adicione ao menos um corte obtido na desossa!")
                return

            bruto, aproveitado, perda, pct = calcular_rendimento_local()
            if bruto <= 0:
                messagebox.showerror("Erro", "Informe o peso bruto desossado da carcaça!")
                return

            if aproveitado > bruto:
                messagebox.showerror("Erro de Digestão", "O peso dos cortes obtidos não pode ser maior do que o peso bruto da carcaça!")
                return

            sel_carc = combo_carcaca.get()
            carc_id, carc_nome, carc_est = dict_carcacas[sel_carc]

            if bruto > carc_est:
                messagebox.showwarning("Estoque Insuficiente", f"O estoque atual de '{carc_nome}' é de apenas {carc_est:.3f} kg!")
                return

            # Confirmação Final
            if messagebox.askyesno("Confirmar Desossa", f"Deseja processar a desossa?\n\n- Abater {bruto:.3f} kg de {carc_nome}\n- Dar entrada em {len(itens_desossa)} corte(s)\n- Rendimento Final: {pct:.1f}%"):
                data_agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                conn = conectar()
                cursor = conn.cursor()

                # 1. Abater peso bruto da carcaça
                cursor.execute("UPDATE produtos SET estoque_atual = estoque_atual - ? WHERE id = ?", (bruto, carc_id))

                # 2. Adicionar estoque dos cortes
                for c_id, c_nome, c_peso in itens_desossa:
                    cursor.execute("UPDATE produtos SET estoque_atual = estoque_atual + ? WHERE id = ?", (c_peso, c_id))

                # 3. Registrar histórico de desossa
                cursor.execute("""
                    INSERT INTO desossas (usuario_id, carcaca_id, nome_carcaca, peso_bruto, peso_aproveitado, peso_perda, rendimento_pct, data_desossa)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """, (self.usuario_logado['id'], carc_id, carc_nome, bruto, aproveitado, perda, pct, data_agora))

                conn.commit()
                conn.close()

                messagebox.showinfo("Desossa Concluída", f"Desossa de {carc_nome} registrada com sucesso!\nRendimento: {pct:.1f}%")
                janela_des.destroy()
                self.carregar_produtos()

        tk.Button(janela_des, text="⚙ PROCESSAR DESOSSA E ATUALIZAR ESTOQUE", bg="#28a745", fg="white", font=("Segoe UI", 11, "bold"), command=finalizar_desossa, cursor="hand2").pack(pady=10)

    def abrir_janela_usuarios(self):
        janela_u = tk.Toplevel(self.root)
        janela_u.title("Gerenciamento de Usuários")
        janela_u.geometry("520x420")

        tk.Label(janela_u, text="USUÁRIOS DO SISTEMA", font=("Segoe UI", 11, "bold")).pack(pady=10)

        tree_u = ttk.Treeview(janela_u, columns=("ID", "Nome", "Usuário", "Perfil"), show="headings", height=6)
        tree_u.heading("ID", text="ID")
        tree_u.heading("Nome", text="Nome")
        tree_u.heading("Usuário", text="Login")
        tree_u.heading("Perfil", text="Perfil")

        tree_u.column("ID", width=40, anchor="center")
        tree_u.column("Nome", width=160)
        tree_u.column("Usuário", width=120)
        tree_u.column("Perfil", width=100, anchor="center")
        tree_u.pack(padx=10, pady=5, fill="x")

        def recarregar_usuarios():
            for item in tree_u.get_children():
                tree_u.delete(item)
            try:
                conn = conectar()
                cursor = conn.cursor()
                cursor.execute("SELECT id, nome, usuario, perfil FROM usuarios")
                for r in cursor.fetchall():
                    tree_u.insert("", "end", values=r)
            finally:
                conn.close()

        recarregar_usuarios()

        frame_novo = tk.LabelFrame(janela_u, text=" Cadastrar Novo Operador ", font=("Segoe UI", 9, "bold"))
        frame_novo.pack(fill="x", padx=10, pady=10)

        tk.Label(frame_novo, text="Nome:").grid(row=0, column=0, padx=5, pady=2, sticky="e")
        ent_nome_u = tk.Entry(frame_novo, width=20)
        ent_nome_u.grid(row=0, column=1, padx=5, pady=2)

        tk.Label(frame_novo, text="Login:").grid(row=0, column=2, padx=5, pady=2, sticky="e")
        ent_login_u = tk.Entry(frame_novo, width=15)
        ent_login_u.grid(row=0, column=3, padx=5, pady=2)

        tk.Label(frame_novo, text="Senha:").grid(row=1, column=0, padx=5, pady=2, sticky="e")
        ent_senha_u = tk.Entry(frame_novo, width=20, show="*")
        ent_senha_u.grid(row=1, column=1, padx=5, pady=2)

        tk.Label(frame_novo, text="Perfil:").grid(row=1, column=2, padx=5, pady=2, sticky="e")
        combo_perfil_u = ttk.Combobox(frame_novo, values=["CAIXA", "ADMIN"], state="readonly", width=12)
        combo_perfil_u.set("CAIXA")
        combo_perfil_u.grid(row=1, column=3, padx=5, pady=2)

        def salvar_usuario():
            n = ent_nome_u.get().strip()
            u = ent_login_u.get().strip()
            s = ent_senha_u.get().strip()
            p = combo_perfil_u.get()

            if not n or not u or not s:
                messagebox.showwarning("Aviso", "Preencha todos os campos do usuário!")
                return

            try:
                conn = conectar()
                cursor = conn.cursor()
                cursor.execute("INSERT INTO usuarios (nome, usuario, senha, perfil) VALUES (?, ?, ?, ?)", (n, u, s, p))
                conn.commit()
                conn.close()
                messagebox.showinfo("Sucesso", f"Usuário '{u}' cadastrado!")
                ent_nome_u.delete(0, tk.END)
                ent_login_u.delete(0, tk.END)
                ent_senha_u.delete(0, tk.END)
                recarregar_usuarios()
            except sqlite3.IntegrityError:
                messagebox.showerror("Erro", f"O login '{u}' já está cadastrado no sistema!")

        tk.Button(frame_novo, text="+ Salvar Usuário", bg="#28a745", fg="white", font=("Segoe UI", 9, "bold"), command=salvar_usuario, cursor="hand2").grid(row=2, column=0, columnspan=4, pady=8)

        def excluir_usuario():
            item_sel = tree_u.selection()
            if not item_sel:
                messagebox.showwarning("Aviso", "Selecione um usuário na tabela para excluir!")
                return

            valores = tree_u.item(item_sel, "values")
            u_id, u_nome, u_login = valores[0], valores[1], valores[2]

            if int(u_id) == self.usuario_logado['id']:
                messagebox.showerror("Erro de Segurança", "Você não pode excluir a sua própria conta logada!")
                return

            if messagebox.askyesno("Confirmar Exclusão", f"Tem certeza que deseja remover o operador '{u_nome}' ({u_login})?"):
                conn = conectar()
                cursor = conn.cursor()
                cursor.execute("DELETE FROM usuarios WHERE id = ?", (u_id,))
                conn.commit()
                conn.close()
                messagebox.showinfo("Sucesso", "Usuário removido!")
                recarregar_usuarios()

        tk.Button(janela_u, text="🗑 Excluir Usuário Selecionado", bg="#dc3545", fg="white", font=("Segoe UI", 9, "bold"), command=excluir_usuario, cursor="hand2").pack(pady=5)

    def abrir_janela_relatorios(self):
        janela_r = tk.Toplevel(self.root)
        janela_r.title("Histórico e Relatórios de Vendas")
        janela_r.geometry("820x540")

        frame_filtros = tk.LabelFrame(janela_r, text=" Filtros de Consulta ", font=("Segoe UI", 9, "bold"))
        frame_filtros.pack(fill="x", padx=10, pady=5)

        data_hoje = datetime.now().strftime("%Y-%m-%d")

        tk.Label(frame_filtros, text="Data Início (AAAA-MM-DD):").grid(row=0, column=0, padx=5, pady=5)
        ent_dt_inicio = tk.Entry(frame_filtros, width=12)
        ent_dt_inicio.insert(0, data_hoje)
        ent_dt_inicio.grid(row=0, column=1, padx=5, pady=5)

        tk.Label(frame_filtros, text="Data Fim (AAAA-MM-DD):").grid(row=0, column=2, padx=5, pady=5)
        ent_dt_fim = tk.Entry(frame_filtros, width=12)
        ent_dt_fim.insert(0, data_hoje)
        ent_dt_fim.grid(row=0, column=3, padx=5, pady=5)

        tk.Label(frame_filtros, text="Forma Pgto:").grid(row=0, column=4, padx=5, pady=5)
        combo_filtro_pgto = ttk.Combobox(frame_filtros, values=["TODAS", "Dinheiro", "PIX", "Cartão de Débito", "Cartão de Crédito", "Fiado / Crediário"], state="readonly", width=16)
        combo_filtro_pgto.set("TODAS")
        combo_filtro_pgto.grid(row=0, column=5, padx=5, pady=5)

        tree_v = ttk.Treeview(janela_r, columns=("ID", "Data", "Produto", "Peso (kg)", "Total (R$)", "Forma Pgto", "Sessão Caixa"), show="headings", height=12)
        tree_v.heading("ID", text="ID Venda")
        tree_v.heading("Data", text="Data / Hora")
        tree_v.heading("Produto", text="Produto")
        tree_v.heading("Peso (kg)", text="Peso (kg)")
        tree_v.heading("Total (R$)", text="Total (R$)")
        tree_v.heading("Forma Pgto", text="Forma Pgto")
        tree_v.heading("Sessão Caixa", text="Caixa nº")

        tree_v.column("ID", width=60, anchor="center")
        tree_v.column("Data", width=140, anchor="center")
        tree_v.column("Produto", width=180)
        tree_v.column("Peso (kg)", width=90, anchor="e")
        tree_v.column("Total (R$)", width=100, anchor="e")
        tree_v.column("Forma Pgto", width=120, anchor="center")
        tree_v.column("Sessão Caixa", width=70, anchor="center")

        tree_v.pack(padx=10, pady=5, fill="both", expand=True)

        frame_totais = tk.Frame(janela_r, bg="#e9ecef")
        frame_totais.pack(fill="x", padx=10, pady=5)

        lbl_resumo_vendas = tk.Label(frame_totais, text="Transações: 0 | Volume Total: 0.000 kg | Faturamento Total: R$ 0.00", font=("Segoe UI", 10, "bold"), bg="#e9ecef", fg="#212529")
        lbl_resumo_vendas.pack(pady=8)

        def buscar_vendas():
            dt_i = ent_dt_inicio.get().strip()
            dt_f = ent_dt_fim.get().strip()
            forma_sel = combo_filtro_pgto.get()

            for item in tree_v.get_children():
                tree_v.delete(item)

            try:
                conn = conectar()
                cursor = conn.cursor()

                query = "SELECT id, data_venda, nome_produto, peso_kg, valor_total, forma_pagamento, caixa_id FROM vendas WHERE data_venda >= ? AND data_venda <= ?"
                params = [f"{dt_i} 00:00:00", f"{dt_f} 23:59:59"]

                if forma_sel != "TODAS":
                    query += " AND forma_pagamento = ?"
                    params.append(forma_sel)

                query += " ORDER BY id DESC"

                cursor.execute(query, params)
                vendas = cursor.fetchall()
            finally:
                conn.close()

            qtd_vendas = len(vendas)
            soma_peso = 0.0
            soma_faturamento = 0.0

            for v in vendas:
                p_nome = v[2] if v[2] else "N/A"
                tree_v.insert("", "end", values=(v[0], v[1], p_nome, f"{v[3]:.3f}", f"R$ {v[4]:.2f}", v[5], v[6]))
                soma_peso += v[3]
                soma_faturamento += v[4]

            lbl_resumo_vendas.config(text=f"Transações: {qtd_vendas} | Volume Total: {soma_peso:.3f} kg | Faturamento Total: R$ {soma_faturamento:.2f}")

        btn_filtrar = tk.Button(frame_filtros, text="🔍 Buscar Vendas", bg="#007bff", fg="white", font=("Segoe UI", 9, "bold"), command=buscar_vendas, cursor="hand2")
        btn_filtrar.grid(row=0, column=6, padx=10, pady=5)

        buscar_vendas()
        # ==============================================================================
    # MÓDULO F10 - GESTÃO DE CAIXA, SALDO E IMPRESSÃO
    # ==============================================================================

    def obter_saldo_dinheiro_caixa(self):
        """Calcula o saldo atual em dinheiro disponível no caixa."""
        if not getattr(self, 'caixa_id_atual', None):
            return 0.0

        try:
            conn = conectar()
            cursor = conn.cursor()

            # 1. Valor inicial
            cursor.execute("SELECT saldo_inicial FROM caixa_sessoes WHERE id = ?", (self.caixa_id_atual,))
            res_inicial = cursor.fetchone()
            valor_inicial = res_inicial[0] if res_inicial else 0.0

           # 2. Suprimentos
            cursor.execute("""
                SELECT COALESCE(SUM(valor), 0) FROM caixa_movimentacoes 
                WHERE caixa_id = ? AND tipo = 'SUPRIMENTO'
            """, (self.caixa_id_atual,))
            total_suprimento = cursor.fetchone()[0]

            # 3. Sangrias
            cursor.execute("""
                SELECT COALESCE(SUM(valor), 0) FROM caixa_movimentacoes 
                WHERE caixa_id = ? AND tipo = 'SANGRIA'
            """, (self.caixa_id_atual,))
            total_sangria = cursor.fetchone()[0]

           # 4. Vendas em Dinheiro
            cursor.execute("PRAGMA table_info(vendas)")
            colunas = [col[1] for col in cursor.fetchall()]
            
            campo_valor = next((c for c in ['valor_pago', 'valor_total', 'total_venda', 'total', 'valor'] if c in colunas), None)
            campo_caixa = next((c for c in ['caixa_sessao_id', 'caixa_id', 'id_caixa', 'sessao_id'] if c in colunas), None)

            if campo_valor and campo_caixa:
                cursor.execute(f"""
                    SELECT COALESCE(SUM({campo_valor}), 0) FROM vendas
                    WHERE {campo_caixa} = ? AND forma_pagamento = 'DINHEIRO'
                """, (self.caixa_id_atual,))
                total_vendas_dinheiro = cursor.fetchone()[0]
            else:
                total_vendas_dinheiro = 0.0
        finally:
            conn.close()

        return valor_inicial + total_suprimento + total_vendas_dinheiro - total_sangria


    def imprimir_comprovante_movimentacao(self, tipo, valor, observacao):
        """Gera e imprime o comprovante térmico de sangria/suprimento."""
        import datetime
        data_hora = datetime.datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        
        operador = self.usuario_logado.get('nome', 'Operador') if isinstance(self.usuario_logado, dict) else 'Operador'

        texto_comprovante = f"""
========================================
         COMPROVANTE DE {tipo}
========================================
Data/Hora : {data_hora}
Sessao Caixa: #{getattr(self, 'caixa_id_atual', 'N/A')}
Operador  : {operador}
----------------------------------------
Tipo      : {tipo}
Valor     : R$ {valor:.2f}
Motivo    : {observacao if observacao else 'N/A'}
----------------------------------------
Assinatura: ___________________________
========================================
\n\n\n\n
"""

        try:
            import win32print
            printer_name = win32print.GetDefaultPrinter()
            hPrinter = win32print.OpenPrinter(printer_name)
            try:
                hJob = win32print.StartDocPrinter(hPrinter, 1, (f"Comprovante_{tipo}", None, "RAW"))
                win32print.StartPagePrinter(hPrinter)
                win32print.WritePrinter(hPrinter, texto_comprovante.encode('utf-8'))
                win32print.EndPagePrinter(hPrinter)
                win32print.EndDocPrinter(hPrinter)
            finally:
                win32print.ClosePrinter(hPrinter)
        except Exception as e:
            with open("ultimo_comprovante.txt", "w", encoding="utf-8") as f:
                f.write(texto_comprovante)


    def abrir_janela_caixa(self):
        """Abre a tela modal do F10 exibindo o saldo em tempo real."""
        if not getattr(self, 'caixa_id_atual', None):
            messagebox.showwarning("Aviso", "Não há nenhuma sessão de caixa aberta!")
            return

        win_f10 = tk.Toplevel(self.root)
        win_f10.title("F10 - Gestão de Caixa (Movimentação)")
        win_f10.geometry("420x400")
        win_f10.grab_set()
        win_f10.resizable(False, False)

        lbl_titulo = tk.Label(win_f10, text="Sangria / Suprimento", font=("Arial", 14, "bold"))
        lbl_titulo.pack(pady=5)

        # Exibição do Saldo Atual em Dinheiro
        saldo_em_caixa = self.obter_saldo_dinheiro_caixa()
        frame_saldo = tk.Frame(win_f10, bg="#ecf0f1", relief="sunken", bd=1)
        frame_saldo.pack(fill="x", padx=20, pady=5)
        
        lbl_saldo_txt = tk.Label(frame_saldo, text="Saldo Atual em Dinheiro:", font=("Arial", 10), bg="#ecf0f1")
        lbl_saldo_txt.pack(side="left", padx=10, pady=5)
        
        lbl_saldo_valor = tk.Label(
            frame_saldo, 
            text=f"R$ {saldo_em_caixa:.2f}", 
            font=("Arial", 11, "bold"), 
            fg="#27ae60" if saldo_em_caixa >= 0 else "#c0392b",
            bg="#ecf0f1"
        )
        lbl_saldo_valor.pack(side="right", padx=10, pady=5)

        # Opção Tipo
        frame_tipo = tk.Frame(win_f10)
        frame_tipo.pack(pady=10)
        var_tipo = tk.StringVar(value="SANGRIA")
        rb_sangria = tk.Radiobutton(frame_tipo, text="Sangria (Saída)", variable=var_tipo, value="SANGRIA", font=("Arial", 11))
        rb_suprimento = tk.Radiobutton(frame_tipo, text="Suprimento (Entrada)", variable=var_tipo, value="SUPRIMENTO", font=("Arial", 11))
        rb_sangria.pack(side="left", padx=10)
        rb_suprimento.pack(side="left", padx=10)

        # Entrada de Valor
        frame_valor = tk.Frame(win_f10)
        frame_valor.pack(pady=5)
        tk.Label(frame_valor, text="Valor (R$):", font=("Arial", 11)).pack(side="left", padx=5)
        ent_valor = tk.Entry(frame_valor, font=("Arial", 12), width=12)
        ent_valor.pack(side="left", padx=5)
        ent_valor.focus()

        # Motivo
        frame_obs = tk.Frame(win_f10)
        frame_obs.pack(pady=5)
        tk.Label(frame_obs, text="Motivo / Observação:", font=("Arial", 10)).pack(anchor="w", padx=25)
        ent_obs = tk.Entry(frame_obs, font=("Arial", 10), width=38)
        ent_obs.pack(padx=25, pady=2)

        # Impressão Checkbox
        var_imprimir = tk.BooleanVar(value=True)
        chk_imprimir = tk.Checkbutton(win_f10, text="Imprimir Comprovante", variable=var_imprimir, font=("Arial", 10))
        chk_imprimir.pack(pady=5)

        def executar_confirmacao():
            self.salvar_movimentacao_caixa(
                var_tipo.get(), 
                ent_valor.get(), 
                ent_obs.get(), 
                var_imprimir.get(), 
                win_f10
            )

        btn_confirmar = tk.Button(
            win_f10, 
            text="Confirmar [Enter]", 
            font=("Arial", 11, "bold"), 
            bg="#27ae60", 
            fg="white",
            command=executar_confirmacao
        )
        btn_confirmar.pack(pady=15, fill="x", padx=30)

        win_f10.bind("<Return>", lambda e: executar_confirmacao())


    def salvar_movimentacao_caixa(self, tipo, valor_str, observacao, deve_imprimir, janela):
        """Persiste no banco e aciona impressão se marcada."""
        try:
            valor = float(valor_str.replace(",", "."))
            if valor <= 0:
                messagebox.showerror("Erro", "Informe um valor maior que zero.")
                return
        except ValueError:
            messagebox.showerror("Erro", "Valor inválido! Digite apenas números.")
            return

        if tipo == "SANGRIA":
            saldo_atual = self.obter_saldo_dinheiro_caixa()
            if valor > saldo_atual:
                if not messagebox.askyesno("Aviso de Sangria", f"O valor da sangria (R$ {valor:.2f}) é maior que o saldo em dinheiro disponível (R$ {saldo_atual:.2f}). Deseja continuar assim mesmo?"):
                    return

        try:
            # Obter nome do usuário logado
            usuario = self.usuario_logado['nome'] if self.usuario_logado else "Sistema"
            
            conn = conectar()
            cursor = conn.cursor()

            cursor.execute("PRAGMA table_info(caixa_movimentacoes)")
            colunas = [col[1] for col in cursor.fetchall()]

            campo_caixa = next((c for c in ['caixa_id', 'caixa_sessao_id', 'id_caixa'] if c in colunas), 'caixa_id')
            campo_obs = next((c for c in ['observacao', 'descricao', 'motivo', 'obs'] if c in colunas), None)

            if campo_obs:
                cursor.execute(f"""
                    INSERT INTO caixa_movimentacoes ({campo_caixa}, tipo, valor, {campo_obs}, usuario, data_hora)
                    VALUES (?, ?, ?, ?, ?, DATETIME('now', 'localtime'))
                """, (self.caixa_id_atual, tipo, valor, observacao.strip(), usuario))
            else:
                cursor.execute(f"""
                    INSERT INTO caixa_movimentacoes ({campo_caixa}, tipo, valor, usuario, data_hora)
                    VALUES (?, ?, ?, ?, DATETIME('now', 'localtime'))
                """, (self.caixa_id_atual, tipo, valor, usuario))

            conn.commit()
            conn.close()

            if deve_imprimir:
                self.imprimir_comprovante_movimentacao(tipo, valor, observacao.strip())

            messagebox.showinfo("Sucesso", f"{tipo.title()} de R$ {valor:.2f} registrada com sucesso!")
            janela.destroy()
            
        except Exception as e:
            messagebox.showerror("Erro no Banco", f"Falha ao registrar movimentação: {e}")

# --- INICIALIZAÇÃO CONTROLADA ---
def iniciar_aplicacao():
    inicializar_banco()
    root_login = tk.Tk()

    def login_com_sucesso(usuario_logado):
        root_login.destroy()
        root_app = tk.Tk()
        app = AppAcougue(root_app, usuario_logado)
        root_app.mainloop()

    TelaLogin(root_login, login_com_sucesso)
    root_login.mainloop()

if __name__ == "__main__":
    iniciar_aplicacao()