"""
Janela de Análise por Item (CustomTkinter).
Usa ttk.Treeview para performance extrema + Tags para manter as cores.
"""
import customtkinter as ctk
import tkinter.ttk as ttk
from tkinter import messagebox
from ui_ctk.loading import LoadingOverlay

from ui_ctk.tema import (
    COR_FUNDO, COR_CARD, COR_AZUL, COR_AZUL_HOVER,
    COR_VERDE, COR_VERDE_HOVER,
    COR_VERMELHO, COR_VERMELHO_HOVER,
    COR_TEXTO, COR_TEXTO_SECUNDARIO, COR_BORDA,
    FONTE_TITULO, FONTE_BOTAO,
)

from core.analise import calcular_campeoes
from core.cotacao import salvar_qtd, carregar_qtds


def abrir_janela_analise_itens(app):
    JanelaAnaliseItens(app)


def _formatar_data_br(data_iso: str) -> str:
    """Converte 'YYYY-MM-DD' → 'DD/MM/YYYY'."""
    if not data_iso:
        return ""
    try:
        if "/" in data_iso:
            return data_iso
        from datetime import datetime
        d = datetime.strptime(data_iso[:10], "%Y-%m-%d")
        return d.strftime("%d/%m/%Y")
    except Exception:
        return str(data_iso)


class JanelaAnaliseItens:
    def __init__(self, app):
        self.app = app
        self.dados = []
        self.qtds_originais = {}
        self.filtro_filial = None

        self.janela = ctk.CTkToplevel(app)
        self.janela.title("📊 Análise por Item")
        self.janela.minsize(1100, 600)

        self.janela.update_idletasks()
        try:
            self.janela.state("zoomed")
        except Exception:
            self.janela.attributes("-zoomed", True)

        self.janela.after(200, self._maximizar)

        self._montar_topo()
        self._montar_tabela()
        self._montar_rodape()

        self.loading = LoadingOverlay(self.janela)
        self.recarregar()

    def _maximizar(self):
        try:
            self.janela.state("zoomed")
        except Exception:
            try:
                self.janela.attributes("-zoomed", True)
            except Exception:
                pass
        self.janela.lift()
        self.janela.focus_force()

    # ============================================================
    # TOPO
    # ============================================================
    def _montar_topo(self):
        topo = ctk.CTkFrame(self.janela, fg_color="transparent")
        topo.pack(fill="x", padx=15, pady=(15, 8))

        ctk.CTkLabel(topo, text="Filial:",
                     font=("Segoe UI", 11, "bold")).pack(side="left", padx=(0, 5))
        self.var_filial = ctk.StringVar(value="")
        ctk.CTkComboBox(topo, values=["", "Filial 1", "Filial 2"],
                         variable=self.var_filial,
                         width=140, command=lambda v: self.recarregar()
                         ).pack(side="left", padx=(0, 15))

        ctk.CTkLabel(topo, text="Ordenar por:",
                     font=("Segoe UI", 11, "bold")).pack(side="left", padx=(0, 5))
        
        self.var_ordem = ctk.StringVar(value="Maior aumento %")
        ctk.CTkComboBox(topo,
                         values=["Maior aumento %", "Maior queda %",
                                 "Maior valor R$", "Produto (A-Z)",
                                 "Código Interno", "Fornecedor", "Qtd (Maior p/ Menor)"],
                         variable=self.var_ordem,
                         width=180, command=lambda v: self._aplicar_ordem()
                         ).pack(side="left", padx=(0, 15))

        ctk.CTkButton(topo, text="🔄  Recarregar",
                       width=120, height=32, corner_radius=8,
                       fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER,
                       font=FONTE_BOTAO,
                       command=self.recarregar).pack(side="left")

        self.lbl_info = ctk.CTkLabel(topo, text="",
                                      font=("Segoe UI", 11),
                                      text_color=COR_TEXTO_SECUNDARIO)
        self.lbl_info.pack(side="right")

    # ============================================================
    # TABELA
    # ============================================================
    def _montar_tabela(self):
        card = ctk.CTkFrame(self.janela, corner_radius=12,
                            fg_color=COR_CARD, border_width=1, border_color=COR_BORDA)
        card.pack(fill="both", expand=True, padx=15, pady=(0, 8))

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure("Analise.Treeview",
                        background=COR_CARD, fieldbackground=COR_CARD,
                        foreground=COR_TEXTO, rowheight=32,
                        font=("Segoe UI", 11), borderwidth=0)
        style.configure("Analise.Treeview.Heading",
                        background="#f8fafc", foreground=COR_TEXTO,
                        font=("Segoe UI", 11, "bold"), borderwidth=0)
        style.map("Analise.Treeview",
                  background=[("selected", COR_AZUL)],
                  foreground=[("selected", "white")])

        cols = ("codigo", "produto", "qtd_ult", "filial", "vl_compra", "vl_ant", "var", "campeao", "forn_ant", "data", "qtd")
        self.tree = ttk.Treeview(card, columns=cols, show="headings",
                                  style="Analise.Treeview")

        headers = {
            "codigo": ("Código", 90, "center"),
            "produto": ("Produto", 250, "w"),
            "qtd_ult": ("Qtd Últ. Ent.", 90, "center"),
            "filial": ("Filial", 60, "center"),
            "vl_compra": ("VL Compra", 100, "center"),
            "vl_ant": ("VL Ant", 90, "center"),
            "var": ("Var %", 80, "center"),
            "campeao": ("Campeão", 150, "center"),
            "forn_ant": ("Forn. Ant.", 150, "center"),
            "data": ("Últ. Entrada", 100, "center"),
            "qtd": ("QTD", 80, "center"),
        }
        
        for c, (txt, w, anchor) in headers.items():
            self.tree.heading(c, text=txt, command=lambda col=c: self._ordenar_por_coluna(col))
            self.tree.column(c, width=w, anchor=anchor)

        self.tree.tag_configure("bg_verde", background="#E2EFDA")
        self.tree.tag_configure("bg_amarelo", background="#FFF2CC")
        self.tree.tag_configure("bg_laranja", background="#FFE699")
        self.tree.tag_configure("bg_vermelho", background="#F8CBAD")
        self.tree.tag_configure("bg_sem_dado", background="#F1F5F9")

        scrollbar = ttk.Scrollbar(card, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True, padx=(5, 0), pady=5)
        scrollbar.pack(side="right", fill="y", padx=(0, 5), pady=5)

        self.tree.bind("<Double-1>", self._editar_qtd_popup)

    # ============================================================
    # RODAPÉ
    # ============================================================
    def _montar_rodape(self):
        rodape = ctk.CTkFrame(self.janela, fg_color="transparent")
        rodape.pack(fill="x", padx=15, pady=(0, 15))

        ctk.CTkButton(rodape, text="💾  Salvar Alterações",
                       width=180, height=40, corner_radius=8,
                       fg_color=COR_VERDE, hover_color=COR_VERDE_HOVER,
                       font=FONTE_BOTAO,
                       command=self._salvar).pack(side="left", padx=(0, 8))

        ctk.CTkButton(rodape, text="✅  Salvar e Fechar",
                       width=180, height=40, corner_radius=8,
                       fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER,
                       font=FONTE_BOTAO,
                       command=self._salvar_e_fechar).pack(side="left", padx=(0, 8))

        ctk.CTkButton(rodape, text="❌  Fechar sem Salvar",
                       width=180, height=40, corner_radius=8,
                       fg_color=COR_VERMELHO, hover_color=COR_VERMELHO_HOVER,
                       font=FONTE_BOTAO,
                       command=self._fechar_sem_salvar).pack(side="right")

        ctk.CTkLabel(rodape, text="Dica: Dê um duplo-clique na linha para editar a QTD.",
                     font=("Segoe UI", 11), text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=20)

    # ============================================================
    # RECARREGAR
    # ============================================================
    def recarregar(self):
        filtro = self.var_filial.get()

        if not filtro or filtro not in ("Filial 1", "Filial 2"):
            self.dados = []
            self.lbl_info.configure(text="Escolha uma filial para analisar")
            self._popular()
            return

        self.loading.mostrar("Carregando análise...")
        self.janela.update_idletasks()

        try:
            self._recarregar_interno()
        finally:
            self.loading.esconder()

    def _recarregar_interno(self):
        filtro = self.var_filial.get()
        self.filtro_filial = 1 if filtro == "Filial 1" else 2
        ano_mes = self.app._ano_mes_ativo()

        try:
            campeoes = calcular_campeoes(ano_mes, self.filtro_filial)
        except Exception as e:
            messagebox.showerror("Erro", str(e))
            campeoes = []

        qtds = carregar_qtds(self.filtro_filial, ano_mes)

        for c in campeoes:
            c["qtd_comprador"] = qtds.get(c["produto_id"], 0)

        self.dados = campeoes
        self.qtds_originais = {c["produto_id"]: c.get("qtd_comprador", 0) for c in campeoes}
        
        self._aplicar_ordem()

    def _aplicar_ordem(self):
        ordem = self.var_ordem.get()
        
        if ordem == "Maior aumento %":
            self.dados.sort(key=lambda x: x.get("variacao_pct") if x.get("variacao_pct") is not None else -9999, reverse=True)
        elif ordem == "Maior queda %":
            self.dados.sort(key=lambda x: x.get("variacao_pct") if x.get("variacao_pct") is not None else 9999)
        elif ordem == "Maior valor R$":
            self.dados.sort(key=lambda x: (x.get("preco_unitario") or 0) * (x.get("qtd_comprador") or 0), reverse=True)
        elif ordem == "Produto (A-Z)":
            self.dados.sort(key=lambda x: x.get("descricao", ""))
        elif ordem == "Código Interno":
            self.dados.sort(key=lambda x: str(x.get("codigo_interno", "")))
        elif ordem == "Fornecedor":
            self.dados.sort(key=lambda x: str(x.get("fornecedor_codigo", "")))
        elif ordem == "Qtd (Maior p/ Menor)":
            self.dados.sort(key=lambda x: float(x.get("qtd_comprador", 0)), reverse=True)

        self._popular()

    def _ordenar_por_coluna(self, coluna):
        chaves = {
            "codigo": "codigo_interno",
            "produto": "descricao",
            "vl_compra": "preco_unitario",
            "qtd": "qtd_comprador",
            "campeao": "fornecedor_codigo"
        }
        if coluna not in chaves:
            return
            
        chave = chaves[coluna]
        
        if getattr(self, "_ultima_ordem_col", None) == coluna:
            self.dados.reverse()
            self._ultima_ordem_col = None
        else:
            self.dados.sort(key=lambda x: str(x.get(chave, "")))
            self._ultima_ordem_col = coluna
            
        self._popular()

    # ============================================================
    # POPULAR TABELA
    # ============================================================
    def _popular(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        for c in self.dados:
            var = c.get("variacao_pct")
            
            if var is None:
                var_str = "—"
                tag = "bg_sem_dado"
            else:
                var_str = f"{var:+.1f}%"
                if var < -10:
                    tag = "bg_verde"
                elif var <= 10:
                    tag = "bg_amarelo"
                elif var <= 20:
                    tag = "bg_laranja"
                else:
                    tag = "bg_vermelho"

            filial_str = "F1" if c["filial_id"] == 1 else "F2"
            nome_forn = c.get("fornecedor_nome") or f"Forn {c['fornecedor_codigo']}"

            cod_ant = c.get("fornecedor_ultima_entrada", "")
            nome_ant = c.get("fornecedor_ultima_entrada_nome", "")
            if cod_ant:
                forn_ant_str = f"{cod_ant} — {nome_ant[:12]}" if nome_ant else str(cod_ant)
            else:
                forn_ant_str = "—"

            data_ue = c.get("data_ultima_entrada", "") or ""
            data_ue_str = _formatar_data_br(data_ue) if data_ue else "—"

            qtd_ult = c.get("qtd_ultima_entrada", 0) or 0
            qtd_ult_str = f"{int(qtd_ult)}" if qtd_ult else "—"

            qtd_comp = c.get("qtd_comprador", 0)
            qtd_comp_str = f"{qtd_comp:.0f}"

            self.tree.insert("", "end", iid=str(c["produto_id"]), values=(
                str(c.get("codigo_interno", ""))[:12],
                c.get("descricao", ""),
                qtd_ult_str,
                filial_str,
                f"R$ {c.get('preco_unitario', 0):.2f}",
                f"R$ {c.get('vl_ant', 0):.2f}" if c.get('vl_ant') else "—",
                var_str,
                nome_forn[:18],
                forn_ant_str[:20],
                data_ue_str,
                qtd_comp_str,
            ), tags=(tag,))

        total = len(self.dados)
        if total > 0:
            self.lbl_info.configure(text=f"{total} itens campeões")
        elif self.var_filial.get() in ("Filial 1", "Filial 2"):
            self.lbl_info.configure(text="Nenhum item nesta filial")

    # ============================================================
    # EDITAR QTD (Popup flutuante)
    # ============================================================
    def _editar_qtd_popup(self, event):
        item_id = self.tree.identify_row(event.y)
        coluna_id = self.tree.identify_column(event.x)

        if not item_id or coluna_id != "#11":
            return

        produto_id = int(item_id)
        item_dados = next((c for c in self.dados if c["produto_id"] == produto_id), None)
        if not item_dados:
            return

        x, y, width, height = self.tree.bbox(item_id, coluna_id)
        if not x:
            return

        var_qtd = ctk.StringVar(value=f"{item_dados.get('qtd_comprador', 0):.0f}")

        popup = ctk.CTkToplevel(self.janela)
        popup.overrideredirect(True) 
        popup.geometry(f"{width}x{height}+{self.tree.winfo_rootx() + x}+{self.tree.winfo_rooty() + y}")
        popup.attributes("-topmost", True)

        entry = ctk.CTkEntry(popup, textvariable=var_qtd, width=width, height=height,
                             font=("Segoe UI", 11, "bold"), justify="center",
                             fg_color="#FFF9E6", border_color=COR_AZUL, border_width=2)
        entry.pack(fill="both", expand=True)
        entry.focus_set()
        entry.select_range(0, "end")

        def confirmar(_=None):
            try:
                nova_qtd = float(var_qtd.get().replace(",", "."))
                if nova_qtd < 0:
                    raise ValueError
            except ValueError:
                messagebox.showerror("Erro", "Valor inválido.", parent=popup)
                entry.focus_set()
                return

            item_dados["qtd_comprador"] = nova_qtd
            self.tree.set(item_id, "qtd", f"{nova_qtd:.0f}")
            
            ano_mes = self.app._ano_mes_ativo()
            salvar_qtd(self.filtro_filial, produto_id, ano_mes, nova_qtd)
            
            popup.destroy()

        def cancelar(_=None):
            popup.destroy()

        entry.bind("<Return>", confirmar)
        entry.bind("<FocusOut>", confirmar)
        entry.bind("<Escape>", cancelar)

    # ============================================================
    # SALVAR
    # ============================================================
    def _salvar(self, silencioso=False):
        if not self.filtro_filial:
            return 0

        ano_mes = self.app._ano_mes_ativo()
        alterados = 0

        try:
            for c in self.dados:
                qtd_antiga = self.qtds_originais.get(c["produto_id"], 0)
                qtd_nova = c.get("qtd_comprador", 0)
                if abs(qtd_nova - qtd_antiga) > 0.001:
                    salvar_qtd(self.filtro_filial, c["produto_id"], ano_mes, qtd_nova)
                    alterados += 1
        except Exception as e:
            messagebox.showerror("Erro ao salvar", str(e))
            return 0

        self.qtds_originais = {c["produto_id"]: c.get("qtd_comprador", 0) for c in self.dados}

        if not silencioso:
            if alterados == 0:
                messagebox.showinfo("Nada a salvar", "Nenhuma alteração detectada.")
            else:
                messagebox.showinfo("Salvo", f"{alterados} quantidades atualizadas!")

        return alterados

    def _salvar_e_fechar(self):
        self._salvar(silencioso=True)
        self.janela.destroy()

    def _fechar_sem_salvar(self):
        tem_alteracoes = any(
            abs(c.get("qtd_comprador", 0) - self.qtds_originais.get(c["produto_id"], 0)) > 0.001
            for c in self.dados
        )

        if tem_alteracoes:
            resp = messagebox.askyesno("Alterações não salvas",
                "Existem alterações não salvas.\nDeseja sair mesmo assim?")
            if not resp:
                return

        self.janela.destroy()