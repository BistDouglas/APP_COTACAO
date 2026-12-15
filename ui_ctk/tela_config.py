"""
Tela de Configurações — parâmetros, filiais, credenciais do Gmail,
e-mails dos fornecedores e zona de perigo.
"""
import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox
from datetime import date, datetime
import tkinter.ttk as ttk

from ui_ctk.tema import (
    COR_FUNDO, COR_CARD, COR_BORDA, COR_TEXTO, COR_TEXTO_SECUNDARIO,
    COR_AZUL, COR_AZUL_HOVER, COR_VERDE, COR_VERDE_HOVER,
    COR_VERMELHO, COR_VERMELHO_HOVER, COR_LARANJA, COR_LARANJA_HOVER,
    FONTE_TITULO, FONTE_SUBTITULO, FONTE_PADRAO, FONTE_PEQUENA,
    FONTE_CARD_TITULO, FONTE_BOTAO,
    RAIO_CARD, PADDING_PADRAO,
)
from core.config import carregar_config, salvar_config, RAIZ
from core.database import conectar
from core.util_meses import calcular_ano_mes
from core.email_sender import listar_emails_fornecedores, salvar_email_fornecedor, remover_email_fornecedor


# ============================================================
# HELPERS
# ============================================================

def _secao(parent, titulo: str, subtitulo: str = ""):
    card = ctk.CTkFrame(parent, fg_color=COR_CARD, corner_radius=RAIO_CARD,
                        border_width=1, border_color=COR_BORDA)
    card.pack(fill="x", padx=PADDING_PADRAO, pady=(0, 12))

    header = ctk.CTkFrame(card, fg_color="transparent")
    header.pack(fill="x", padx=18, pady=(14, 4))

    ctk.CTkLabel(header, text=titulo, font=FONTE_CARD_TITULO,
                 text_color=COR_TEXTO, anchor="w").pack(anchor="w")

    if subtitulo:
        ctk.CTkLabel(header, text=subtitulo, font=FONTE_PEQUENA,
                     text_color=COR_TEXTO_SECUNDARIO,
                     anchor="w").pack(anchor="w", pady=(2, 0))

    corpo = ctk.CTkFrame(card, fg_color="transparent")
    corpo.pack(fill="x", padx=18, pady=(6, 16))

    return corpo


def _campo(parent, label: str, valor_inicial, largura=180, unidade=""):
    wrap = ctk.CTkFrame(parent, fg_color="transparent")
    wrap.pack(side="left", padx=(0, 18))

    ctk.CTkLabel(wrap, text=label, font=("Segoe UI", 10, "bold"),
                 text_color=COR_TEXTO_SECUNDARIO,
                 anchor="w").pack(anchor="w")

    linha = ctk.CTkFrame(wrap, fg_color="transparent")
    linha.pack(anchor="w", pady=(2, 0))

    entry = ctk.CTkEntry(linha, width=largura, height=34, font=FONTE_PADRAO)
    entry.insert(0, str(valor_inicial))
    entry.pack(side="left")

    if unidade:
        ctk.CTkLabel(linha, text=unidade, font=FONTE_PADRAO,
                     text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=(6, 0))

    return entry


def _confirmacao_dupla(parent, titulo: str, mensagem: str) -> bool:
    try:
        raiz = parent.winfo_toplevel()
    except Exception:
        raiz = parent

    resultado = {"ok": False}

    dlg = ctk.CTkToplevel(raiz)
    dlg.title(titulo)
    dlg.resizable(False, False)

    frame = ctk.CTkFrame(dlg, fg_color="transparent")
    frame.pack(fill="both", expand=True, padx=30, pady=20)

    ctk.CTkLabel(frame, text="⚠️  AÇÃO DESTRUTIVA", font=("Segoe UI", 16, "bold"),
                 text_color=COR_VERMELHO).pack(pady=(0, 12))

    ctk.CTkLabel(frame, text=mensagem, font=FONTE_PADRAO,
                 text_color=COR_TEXTO, wraplength=420, justify="left").pack(pady=(0, 16))

    ctk.CTkLabel(frame, text="Digite APAGAR para confirmar:", font=FONTE_PEQUENA,
                 text_color=COR_TEXTO_SECUNDARIO).pack()

    entry = ctk.CTkEntry(frame, width=240, height=38, font=("Segoe UI", 14),
                         placeholder_text="APAGAR", justify="center")
    entry.pack(pady=(6, 18))
    entry.focus_set()

    def confirmar(_evt=None):
        if entry.get().strip().upper() == "APAGAR":
            resultado["ok"] = True
            dlg.grab_release()
            dlg.destroy()

    def cancelar(_evt=None):
        dlg.grab_release()
        dlg.destroy()

    btns = ctk.CTkFrame(frame, fg_color="transparent")
    btns.pack()

    ctk.CTkButton(btns, text="Cancelar", width=130, height=38, fg_color="#e2e8f0",
                  hover_color="#cbd5e1", text_color=COR_TEXTO, font=FONTE_BOTAO,
                  command=cancelar).pack(side="left", padx=(0, 10))

    ctk.CTkButton(btns, text="Confirmar", width=130, height=38, fg_color=COR_VERMELHO,
                  hover_color=COR_VERMELHO_HOVER, font=FONTE_BOTAO,
                  command=confirmar).pack(side="left")

    entry.bind("<Return>", confirmar)
    dlg.bind("<Escape>", cancelar)

    dlg.update_idletasks()
    largura = max(dlg.winfo_reqwidth(), 500)
    altura = max(dlg.winfo_reqheight(), 350)
    largura_tela = dlg.winfo_screenwidth()
    altura_tela = dlg.winfo_screenheight()
    x = (largura_tela - largura) // 2
    y = (altura_tela - altura) // 2
    dlg.geometry(f"{largura}x{altura}+{x}+{y}")

    dlg.lift()
    dlg.attributes("-topmost", True)
    dlg.after(200, lambda: dlg.attributes("-topmost", False))
    dlg.grab_set()
    dlg.focus_force()

    try: parent.wait_window(dlg)
    except Exception: pass

    return resultado["ok"]


# ============================================================
# TELA PRINCIPAL
# ============================================================

class TelaConfig(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=COR_FUNDO, corner_radius=0, **kwargs)
        self.app = app
        self.config_app = app.config_app
        self.ano_mes_ativo = calcular_ano_mes(self.config_app["mes_ativo"])

        self.entries = {}

        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color=COR_FUNDO, corner_radius=0,
            scrollbar_button_color="#cbd5e1",
            scrollbar_button_hover_color="#94a3b8"
        )
        self.scroll.pack(fill="both", expand=True)

        self._montar_topo()
        self._montar_filiais()
        self._montar_motor()
        self._montar_emails_gmail()
        self._montar_emails_fornecedores()
        self._montar_zonas_perigo()
        self._montar_rodape()

    # --------------------------------------------------------
    # TOPO
    # --------------------------------------------------------
    def on_show(self):
        pass

    def _montar_topo(self):
        topo = ctk.CTkFrame(self.scroll, fg_color="transparent")
        topo.pack(fill="x", padx=PADDING_PADRAO, pady=(PADDING_PADRAO, 12))

        ctk.CTkLabel(topo, text="⚙️ Configurações", font=FONTE_TITULO,
                     text_color=COR_TEXTO, anchor="w").pack(anchor="w")

        ctk.CTkLabel(topo,
                     text=f"Mês ativo: {self.config_app['mes_ativo']}  |  Fonte das pastas: {self.config_app['pasta_entrada']}",
                     font=FONTE_PEQUENA, text_color=COR_TEXTO_SECUNDARIO, anchor="w").pack(anchor="w", pady=(2, 0))

    # --------------------------------------------------------
    # FILIAIS
    # --------------------------------------------------------
    def _montar_filiais(self):
        corpo = _secao(self.scroll, "🏪 Filiais", "Sigla, nome e CNPJ usados nos PDFs de pedido.")
        filiais = self.config_app.get("filiais", {})

        for num in ("1", "2"):
            info = filiais.get(num, {})
            linha = ctk.CTkFrame(corpo, fg_color="transparent")
            linha.pack(fill="x", pady=(0, 10))

            ctk.CTkLabel(linha, text=f"Filial {num}", font=("Segoe UI", 12, "bold"),
                         text_color=COR_TEXTO, width=80, anchor="w").pack(side="left")

            self.entries[f"filial_{num}_sigla"] = _campo(linha, "Sigla", info.get("sigla", ""), largura=100)
            self.entries[f"filial_{num}_nome"] = _campo(linha, "Nome", info.get("nome", ""), largura=280)
            self.entries[f"filial_{num}_cnpj"] = _campo(linha, "CNPJ", info.get("cnpj", ""), largura=180)

    # --------------------------------------------------------
    # MOTOR DE SUGESTÃO
    # --------------------------------------------------------
    def _montar_motor(self):
        corpo = _secao(self.scroll, "🎯 Motor de Sugestão", "Parâmetros que controlam quais produtos entram na cotação.")

        linha1 = ctk.CTkFrame(corpo, fg_color="transparent")
        linha1.pack(fill="x", pady=(0, 10))

        self.entries["pct_regra"] = _campo(linha1, "Regra de venda", self.config_app.get("percentual_regra_sugestao", 0.60) * 100, largura=90, unidade="%")
        self.entries["meses_media"] = _campo(linha1, "Média de venda", self.config_app.get("meses_media_sugestao", 6), largura=90, unidade="meses")
        self.entries["meses_estoque"] = _campo(linha1, "Cálculo de estoque", self.config_app.get("meses_estoque", 12), largura=90, unidade="meses")

        ctk.CTkLabel(corpo, text="💡 Regra de venda: produto só entra na sugestão se vendeu esse % do que foi comprado desde a última entrada.",
                     font=FONTE_PEQUENA, text_color=COR_TEXTO_SECUNDARIO, justify="left", anchor="w").pack(anchor="w", pady=(6, 0))

    # --------------------------------------------------------
    # E-MAIL (GMAIL)
    # --------------------------------------------------------
    def _montar_emails_gmail(self):
        corpo = _secao(self.scroll, "📧 Credenciais do Gmail", "Usuário e senha de app usados para ENVIAR e LER e-mails.")
        email_cfg = self.config_app.get("email", {})

        linha1 = ctk.CTkFrame(corpo, fg_color="transparent")
        linha1.pack(fill="x", pady=(0, 10))

        self.entries["email_usuario"] = _campo(linha1, "E-mail (Gmail)", email_cfg.get("usuario", ""), largura=280)
        self.entries["email_senha"] = _campo(linha1, "Senha de App", email_cfg.get("senha_app", ""), largura=280)

        ctk.CTkLabel(corpo, text="💡 A senha de app NÃO é a senha normal do Gmail. Gere em: https://myaccount.google.com/apppasswords",
                     font=FONTE_PEQUENA, text_color=COR_TEXTO_SECUNDARIO, justify="left", anchor="w").pack(anchor="w", pady=(6, 0))

    # --------------------------------------------------------
    # E-MAILS DOS FORNECEDORES
    # --------------------------------------------------------
    def _montar_emails_fornecedores(self):
        corpo = _secao(self.scroll, "✉️ E-mails dos Fornecedores", "Associe o código do fornecedor ao e-mail que receberá os pedidos.")

        linha_cad = ctk.CTkFrame(corpo, fg_color="transparent")
        linha_cad.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(linha_cad, text="Cód. Fornecedor", font=("Segoe UI", 10, "bold"), text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=(0, 6))
        self.entry_cod = ctk.CTkEntry(linha_cad, width=80, height=34, placeholder_text="ex: 4")
        self.entry_cod.pack(side="left", padx=(0, 16))

        ctk.CTkLabel(linha_cad, text="E-mail", font=("Segoe UI", 10, "bold"), text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=(0, 6))
        self.entry_email = ctk.CTkEntry(linha_cad, width=300, height=34, placeholder_text="ex: compras@fornecedor.com")
        self.entry_email.pack(side="left", padx=(0, 16))

        ctk.CTkButton(linha_cad, text="➕ Adicionar", height=34, width=130, corner_radius=6, fg_color=COR_AZUL,
                      hover_color=COR_AZUL_HOVER, font=FONTE_BOTAO,
                      command=self._adicionar_email_fornecedor).pack(side="left")

        frame_emails = ctk.CTkFrame(corpo, fg_color="transparent", height=300)
        frame_emails.pack(fill="x", pady=(0, 8))

        cols = ("codigo", "nome", "email")
        self.tree_emails = ttk.Treeview(frame_emails, columns=cols, show="headings", height=10)

        headers = {"codigo": ("Código", 100), "nome": ("Fornecedor", 380), "email": ("E-mail", 350)}
        for c, (txt, w) in headers.items():
            self.tree_emails.heading(c, text=txt)
            self.tree_emails.column(c, width=w, anchor="center" if c == "codigo" else "w")

        scroll_emails = ttk.Scrollbar(frame_emails, orient="vertical", command=self.tree_emails.yview)
        self.tree_emails.configure(yscrollcommand=scroll_emails.set)

        self.tree_emails.pack(side="left", fill="both", expand=True)
        scroll_emails.pack(side="right", fill="y")

        btns = ctk.CTkFrame(corpo, fg_color="transparent")
        btns.pack(fill="x")

        ctk.CTkButton(btns, text="🗑️  Remover selecionado", height=34, corner_radius=8, fg_color=COR_VERMELHO,
                      hover_color=COR_VERMELHO_HOVER, font=FONTE_BOTAO,
                      command=self._remover_email_fornecedor).pack(side="left")

        self._carregar_emails_fornecedores()

    def _carregar_emails_fornecedores(self):
        for i in self.tree_emails.get_children(): self.tree_emails.delete(i)
        
        emails = listar_emails_fornecedores()

        nomes = {}
        try:
            conn = conectar()
            cur = conn.cursor()
            cur.execute("SELECT codigo, nome FROM fornecedores")
            nomes = {r["codigo"]: (r["nome"] or "") for r in cur.fetchall()}
            conn.close()
        except Exception: pass

        for cod in sorted(emails.keys(), key=lambda x: (len(x), x)):
            self.tree_emails.insert("", "end", values=(cod, nomes.get(cod, "—"), emails[cod]))

    def _adicionar_email_fornecedor(self):
        cod = self.entry_cod.get().strip()
        email = self.entry_email.get().strip()

        if not cod: return messagebox.showwarning("Aviso", "Informe o código do fornecedor.")
        if not email or "@" not in email: return messagebox.showwarning("Aviso", "Informe um e-mail válido.")

        try:
            salvar_email_fornecedor(cod, email)
        except Exception as e: return messagebox.showerror("Erro", str(e))

        self.entry_cod.delete(0, "end")
        self.entry_email.delete(0, "end")
        self.entry_cod.focus_set()
        self._carregar_emails_fornecedores()

    def _remover_email_fornecedor(self):
        sel = self.tree_emails.selection()
        if not sel: return messagebox.showwarning("Aviso", "Selecione um e-mail pra remover.")
        item = self.tree_emails.item(sel[0])
        valores = item["values"]
        if not valores: return
        cod = valores[0]

        if not messagebox.askyesno("Remover e-mail", f"Remover o e-mail do fornecedor:\n\nCódigo: {cod}\n\nO fornecedor deixará de receber pedidos."): return
        try:
            remover_email_fornecedor(cod)
            self._carregar_emails_fornecedores()
        except Exception as e: messagebox.showerror("Erro", str(e))

    # --------------------------------------------------------
    # ZONA DE PERIGO (AGORA COM APENAS 2 OPÇÕES)
    # --------------------------------------------------------
    def _montar_zonas_perigo(self):
        card = ctk.CTkFrame(self.scroll, fg_color=COR_CARD, corner_radius=RAIO_CARD, border_width=2, border_color=COR_VERMELHO)
        card.pack(fill="x", padx=PADDING_PADRAO, pady=(0, 12))

        header = ctk.CTkFrame(card, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(14, 4))

        ctk.CTkLabel(header, text="🧪 Zona de Perigo", font=("Segoe UI", 15, "bold"), text_color=COR_VERMELHO, anchor="w").pack(anchor="w")
        ctk.CTkLabel(header, text="Ações destrutivas. Cada uma pede confirmação digitando APAGAR.",
                     font=FONTE_PEQUENA, text_color=COR_TEXTO_SECUNDARIO, anchor="w").pack(anchor="w", pady=(2, 0))

        corpo = ctk.CTkFrame(card, fg_color="transparent")
        corpo.pack(fill="x", padx=18, pady=(6, 16))

        # Botão 1 - Zerar cotação ativa
        l1 = ctk.CTkFrame(corpo, fg_color="transparent")
        l1.pack(fill="x", pady=(0, 10))
        ctk.CTkButton(l1, text="🧹  Zerar cotação em andamento", height=38, corner_radius=8, fg_color=COR_LARANJA,
                      hover_color=COR_LARANJA_HOVER, font=FONTE_BOTAO, command=self._zerar_cotacao_ativa).pack(side="left")
        ctk.CTkLabel(l1, text=f"  Apaga as QTDs, respostas e Excels do mês ativo ({self.config_app['mes_ativo']}).",
                     font=FONTE_PEQUENA, text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=(8, 0))

        # Botão 2 - Reset Total
        l3 = ctk.CTkFrame(corpo, fg_color="transparent")
        l3.pack(fill="x")
        ctk.CTkButton(l3, text="💣  Reset TOTAL do banco", height=38, corner_radius=8, fg_color=COR_VERMELHO,
                      hover_color=COR_VERMELHO_HOVER, font=FONTE_BOTAO, command=self._reset_total).pack(side="left")
        ctk.CTkLabel(l3, text="  ⚠️ Apaga TUDO: produtos, histórico, fornecedores, QTDs, respostas.",
                     font=FONTE_PEQUENA, text_color=COR_VERMELHO).pack(side="left", padx=(8, 0))

    def _zerar_cotacao_ativa(self):
        if not _confirmacao_dupla(self, "Zerar cotação ativa", f"Vai apagar QTDs, respostas e Excels do mês {self.config_app['mes_ativo']}."): return
        from core.cotacao import zerar_qtds
        for f in [1, 2]: zerar_qtds(f, self.ano_mes_ativo)
        conn = conectar()
        cur = conn.cursor()
        cur.execute("DELETE FROM cotacao_respostas WHERE ano_mes = ?", (self.ano_mes_ativo,))
        conn.commit(); conn.close()
        from core.excel_cotacao import PASTA_TRABALHO
        for nome in ["cotacao_trabalho.xlsx", "cotacao_cego.xlsx"]:
            p = PASTA_TRABALHO / nome
            if p.exists():
                try: p.unlink()
                except Exception: pass
        messagebox.showinfo("Pronto", f"Cotação de {self.config_app['mes_ativo']} zerada!")

    def _reset_total(self):
        if not _confirmacao_dupla(self, "RESET TOTAL", "⚠️ VAI APAGAR TUDO:\n• Produtos\n• Histórico\n• Fornecedores\n• QTDs\n• Respostas"): return
        try:
            from core.database import apagar_banco
            apagar_banco()
        except Exception as e: return messagebox.showerror("Erro", str(e))
        messagebox.showinfo("Pronto", "Banco resetado!\n\nFeche e abra o app para recarregar tudo do zero.")

    # --------------------------------------------------------
    # RODAPÉ (Salvar tudo)
    # --------------------------------------------------------
    def _montar_rodape(self):
        wrap = ctk.CTkFrame(self.scroll, fg_color="transparent")
        wrap.pack(fill="x", padx=PADDING_PADRAO, pady=(0, PADDING_PADRAO))

        ctk.CTkButton(wrap, text="💾  Salvar tudo", height=46, corner_radius=8, width=200, fg_color=COR_VERDE,
                      hover_color=COR_VERDE_HOVER, font=("Segoe UI", 14, "bold"),
                      command=self._salvar).pack(side="right")

        ctk.CTkLabel(wrap, text="Parâmetros são aplicados na próxima geração de sugestão.",
                     font=FONTE_PEQUENA, text_color=COR_TEXTO_SECUNDARIO).pack(side="right", padx=(0, 12))

    # --------------------------------------------------------
    # SALVAR
    # --------------------------------------------------------
    def _salvar(self):
        def valor(chave, padrao=None):
            e = self.entries.get(chave)
            if not e: return padrao
            try: return e.get().strip()
            except Exception: return padrao

        novo = dict(self.config_app)
        novo.setdefault("filiais", {})
        
        for num in ("1", "2"):
            novo["filiais"][num] = {
                "sigla": valor(f"filial_{num}_sigla", ""),
                "nome": valor(f"filial_{num}_nome", ""),
                "cnpj": valor(f"filial_{num}_cnpj", ""),
            }

        try:
            novo["percentual_regra_sugestao"] = float(valor("pct_regra", "60").replace(",", ".")) / 100.0
            novo["meses_media_sugestao"] = int(valor("meses_media", "6"))
            novo["meses_estoque"] = int(valor("meses_estoque", "12"))
        except (ValueError, AttributeError) as e:
            return messagebox.showerror("Erro", f"Valor inválido em algum campo: {e}")

        novo.setdefault("email", {})
        novo["email"]["usuario"] = valor("email_usuario", "")
        novo["email"]["senha_app"] = valor("email_senha", "")

        try:
            salvar_config(novo)
            self.app.config_app.clear()
            self.app.config_app.update(novo)
            self.app.config.clear()
            self.app.config.update(novo)
        except Exception as e:
            return messagebox.showerror("Erro ao salvar", str(e))

        messagebox.showinfo("OK", "Configurações salvas!\n\nAs mudanças valem a partir da próxima sugestão.")