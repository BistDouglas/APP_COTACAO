"""
Tela Cotação em CustomTkinter.
Duas tabelas lado a lado (MJZ e SZ) + geração do Excel cego.
Otimizada com ttk.Treeview para máxima fluidez.
"""
import customtkinter as ctk
import tkinter.ttk as ttk
from tkinter import messagebox, filedialog
import os
import sys
import subprocess
from pathlib import Path

from ui_ctk.tema import (
    COR_FUNDO, COR_CARD, COR_AZUL, COR_AZUL_HOVER,
    COR_VERDE, COR_VERDE_HOVER, COR_LARANJA, COR_LARANJA_HOVER,
    COR_TEXTO, COR_TEXTO_SECUNDARIO, COR_BORDA,
    FONTE_TITULO, FONTE_SUBTITULO, FONTE_BOTAO,
)

from core.cotacao import listar_itens_para_preview, salvar_qtd
from core.excel_cotacao import (
    gerar_excel_cego,
    listar_fornecedores_do_banco,
    fazer_backup_excel,
    PASTA_TRABALHO,
)
from core.sync_qtds import exportar_qtds, importar_qtds
from ui_ctk.loading import LoadingOverlay


ARQUIVO_CEGO = PASTA_TRABALHO / "cotacao_cega.xlsx"


class TelaCotacao(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=COR_FUNDO, **kwargs)
        self.app = app
        self.itens_f1 = []
        self.itens_f2 = []

        self._montar_titulo()
        self._montar_tabelas()
        self._montar_rodape()

        self.loading = LoadingOverlay(self)
        self._carregado = False
        self.after(40, self._primeira_carga)


    def _primeira_carga(self):
        if not self._carregado:
            self.recarregar()

    def on_show(self):
        if not self._carregado:
            self.recarregar()
    # ============================================================
    # TÍTULO
    # ============================================================
    def _montar_titulo(self):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x", pady=(0, 12))

        ctk.CTkLabel(
            frame, text="💲  Cotação",
            font=("Segoe UI", 22, "bold"),
            text_color=COR_TEXTO
        ).pack(anchor="w")

        ctk.CTkLabel(
            frame, text="Itens com QTD > 0 — dê um duplo-clique na QTD para editar. Clique no cabeçalho para ordenar.",
            font=("Segoe UI", 13),
            text_color=COR_TEXTO_SECUNDARIO
        ).pack(anchor="w", pady=(2, 0))

    # ============================================================
    # TABELAS LADO A LADO
    # ============================================================
    def _montar_tabelas(self):
        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="both", expand=True, pady=(0, 12))
        container.grid_columnconfigure(0, weight=1, uniform="col")
        container.grid_columnconfigure(1, weight=1, uniform="col")
        container.grid_rowconfigure(0, weight=1)

        nome_f1 = self.app.config.get("filiais", {}).get("1", {}).get("nome", "FILIAL 1")
        nome_f2 = self.app.config.get("filiais", {}).get("2", {}).get("nome", "FILIAL 2")

        # F1
        self.card_f1 = self._criar_card(container, nome_f1, filial=1)
        self.card_f1.grid(row=0, column=0, padx=(0, 6), sticky="nsew")

        # F2
        self.card_f2 = self._criar_card(container, nome_f2, filial=2)
        self.card_f2.grid(row=0, column=1, padx=(6, 0), sticky="nsew")

    def _criar_card(self, parent, nome_filial, filial):
        card = ctk.CTkFrame(parent, corner_radius=12, fg_color=COR_CARD,
                            border_width=1, border_color=COR_BORDA)

        header = ctk.CTkFrame(card, fg_color="#1F4E79", corner_radius=0, height=36)
        header.pack(fill="x")
        header.pack_propagate(False)

        ctk.CTkLabel(
            header, text=nome_filial,
            font=("Segoe UI", 12, "bold"),
            text_color="white"
        ).pack(side="left", padx=15)

        lbl_total = ctk.CTkLabel(
            header, text="Total: R$ 0,00",
            font=("Segoe UI", 11, "bold"),
            text_color="#86efac"
        )
        lbl_total.pack(side="right", padx=(0, 15))

        lbl_info = ctk.CTkLabel(
            header, text="0 itens",
            font=("Segoe UI", 10),
            text_color="#cbd5e1"
        )
        lbl_info.pack(side="right", padx=(0, 15))

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure(f"Cotacao{filial}.Treeview",
                        background=COR_CARD, fieldbackground=COR_CARD,
                        foreground=COR_TEXTO, rowheight=34, # Aumentei um pouco a altura da linha
                        font=("Segoe UI", 11), borderwidth=0)
        style.configure(f"Cotacao{filial}.Treeview.Heading",
                        background="#f8fafc", foreground=COR_TEXTO_SECUNDARIO,
                        font=("Segoe UI", 10, "bold"), borderwidth=0)
        # Adicione essa linha para tirar a borda preta feia do cabeçalho
        style.layout(f"Cotacao{filial}.Treeview", [('Treeview.treearea', {'sticky': 'nswe'})])
        style.map(f"Cotacao{filial}.Treeview",
                  background=[("selected", COR_AZUL)],
                  foreground=[("selected", "white")])

        cols = ("codigo", "produto", "qtd", "vl_unit")
        tree = ttk.Treeview(card, columns=cols, show="headings", style=f"Cotacao{filial}.Treeview")

        headers = {
            "codigo": ("Código", 80, "center"),
            "produto": ("Produto", 220, "w"),
            "qtd": ("QTD", 70, "center"),
            "vl_unit": ("VL Unit", 85, "center")
        }
        
        for c, (txt, w, anchor) in headers.items():
            tree.heading(c, text=txt, command=lambda col=c, f=filial: self._ordenar(f, col))
            tree.column(c, width=w, anchor=anchor)

        scrollbar = ttk.Scrollbar(card, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=scrollbar.set)
        
        tree.pack(side="left", fill="both", expand=True, padx=(5, 0), pady=5)
        scrollbar.pack(side="right", fill="y", padx=(0, 5), pady=5)

        tree.bind("<Double-1>", lambda event, f=filial: self._editar_qtd_popup(event, f))

        if filial == 1:
            self.tree_f1 = tree
            self.lbl_info_f1 = lbl_info
            self.lbl_total_f1 = lbl_total
        else:
            self.tree_f2 = tree
            self.lbl_info_f2 = lbl_info
            self.lbl_total_f2 = lbl_total

        return card

    # ============================================================
    # RODAPÉ — BOTÕES
    # ============================================================
    def _montar_rodape(self):
        rodape = ctk.CTkFrame(self, fg_color="transparent")
        rodape.pack(fill="x")

        # --- Lado Esquerdo: Ações do Excel ---
        ctk.CTkButton(
            rodape, text="📋  Gerar Excel Cego",
            height=42, corner_radius=8,
            fg_color=COR_VERDE, hover_color=COR_VERDE_HOVER,
            font=FONTE_BOTAO,
            command=self._gerar_excel_cego
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            rodape, text="📂  Abrir Excel Cego",
            height=42, corner_radius=8,
            fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER,
            font=FONTE_BOTAO,
            command=self._abrir_excel_cego
        ).pack(side="left", padx=(0, 10))

        ctk.CTkButton(
            rodape, text="🔄  Recarregar",
            height=42, corner_radius=8,
            fg_color="#e2e8f0", hover_color="#cbd5e1",
            text_color=COR_TEXTO,
            font=FONTE_BOTAO,
            command=self.recarregar
        ).pack(side="left")

        # --- Lado Direito: Sincronização de QTDs ---
        ctk.CTkButton(
            rodape, text="📥  Importar Quantidades",
            height=42, corner_radius=8,
            fg_color=COR_LARANJA, hover_color=COR_LARANJA_HOVER,
            font=FONTE_BOTAO,
            command=self._importar_qtds
        ).pack(side="right", padx=(10, 0))

        ctk.CTkButton(
            rodape, text="📤  Enviar Quantidades",
            height=42, corner_radius=8,
            fg_color="#06b6d4", hover_color="#0891b2",
            font=FONTE_BOTAO,
            command=self._exportar_qtds
        ).pack(side="right")

    # ============================================================
    # RECARREGAR E ORDENAR
    # ============================================================
    def recarregar(self):
        self.loading.mostrar("Carregando cotação...")
        self.update_idletasks()
        try:
            ano_mes = self.app._ano_mes_ativo()
            self.itens_f1 = listar_itens_para_preview(1, ano_mes)
            self.itens_f2 = listar_itens_para_preview(2, ano_mes)
            self._popular(1)
            self._popular(2)
            self._carregado = True
        finally:
            self.loading.esconder()

    def _popular(self, filial):
        tree = self.tree_f1 if filial == 1 else self.tree_f2
        itens = self.itens_f1 if filial == 1 else self.itens_f2

        for i in tree.get_children():
            tree.delete(i)

        for it in itens:
            qtd = it.get("qtd_comprador", 0)
            vl = it.get("vl_unit", 0)
            tree.insert("", "end", iid=str(it["produto_id"]), values=(
                str(it["codigo_interno"])[:15], (it["descricao"] or ""),
                f"{qtd:.0f}", f"R$ {vl:.2f}"
            ))
        self._atualizar_rodape(filial)

    def _atualizar_rodape(self, filial):
        itens = self.itens_f1 if filial == 1 else self.itens_f2
        lbl_info = self.lbl_info_f1 if filial == 1 else self.lbl_info_f2
        lbl_total = self.lbl_total_f1 if filial == 1 else self.lbl_total_f2

        total = len(itens)
        total_reais = sum((it.get("qtd_comprador", 0) or 0) * (it.get("vl_unit", 0) or 0) for it in itens)

        lbl_info.configure(text=f"{total} itens")
        lbl_total.configure(text=f"Total: R$ {total_reais:,.2f}".replace(",", "X").replace(".", ",").replace("X", "."))

    def _ordenar(self, filial, coluna):
        itens = self.itens_f1 if filial == 1 else self.itens_f2
        attr = f"_ordem_{filial}_{coluna}"
        reverso = getattr(self, attr, False)

        if coluna == "codigo":
            itens.sort(key=lambda x: str(x.get("codigo_interno", "")), reverse=reverso)
        elif coluna == "produto":
            itens.sort(key=lambda x: str(x.get("descricao", "")), reverse=reverso)
        elif coluna == "qtd":
            itens.sort(key=lambda x: float(x.get("qtd_comprador", 0)), reverse=reverso)
        elif coluna == "vl_unit":
            itens.sort(key=lambda x: float(x.get("vl_unit", 0)), reverse=reverso)

        setattr(self, attr, not reverso)
        self._popular(filial)

    # ============================================================
    # EDITAR QTD
    # ============================================================
    def _editar_qtd_popup(self, event, filial):
        tree = self.tree_f1 if filial == 1 else self.tree_f2
        item_id = tree.identify_row(event.y)
        coluna_id = tree.identify_column(event.x)

        if not item_id or coluna_id != "#3":
            return

        produto_id = int(item_id)
        itens = self.itens_f1 if filial == 1 else self.itens_f2
        item_dados = next((c for c in itens if c["produto_id"] == produto_id), None)
        if not item_dados:
            return

        x, y, width, height = tree.bbox(item_id, coluna_id)
        if not x:
            return

        var_qtd = ctk.StringVar(value=f"{item_dados.get('qtd_comprador', 0):.0f}")

        popup = ctk.CTkToplevel(self)
        popup.overrideredirect(True)
        popup.geometry(f"{width}x{height}+{tree.winfo_rootx() + x}+{tree.winfo_rooty() + y}")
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

            ano_mes = self.app._ano_mes_ativo()
            salvar_qtd(filial, produto_id, ano_mes, nova_qtd)
            item_dados["qtd_comprador"] = nova_qtd
            tree.set(item_id, "qtd", f"{nova_qtd:.0f}")
            self._atualizar_rodape(filial)
            popup.destroy()

        def cancelar(_=None):
            popup.destroy()

        entry.bind("<Return>", confirmar)
        entry.bind("<FocusOut>", confirmar)
        entry.bind("<Escape>", cancelar)

    # ============================================================
    # SINCRONIZAÇÃO DE QTDs (JSON)
    # ============================================================
    def _exportar_qtds(self):
        from tkinter import simpledialog
        ano_mes = self.app._ano_mes_ativo()
        autor = simpledialog.askstring("Exportar", "Identificação:", initialvalue="PC") or "PC"
        try:
            caminho = exportar_qtds(ano_mes, autor)
            messagebox.showinfo("Exportado", f"Arquivo gerado em:\n{caminho}")
        except Exception as e:
            messagebox.showerror("Erro", str(e))

    def _importar_qtds(self):
        caminho = filedialog.askopenfilename(
            title="Selecione o arquivo .json",
            filetypes=[("Arquivo QTDs", "*.json"), ("Todos", "*.*")]
        )
        if not caminho:
            return
        try:
            r = importar_qtds(Path(caminho))
        except Exception as e:
            messagebox.showerror("Erro", str(e))
            return
        if not r.get("ok"):
            messagebox.showerror("Erro", r.get("erro") or "Falha")
            return
        messagebox.showinfo("Importado",
            f"{r['total_no_arquivo']} itens\n"
            f"{r['inseridos']} novos | {r['atualizados']} atualizados")
        self.recarregar()

    # ============================================================
    # GERAR EXCEL CEGO
    # ============================================================
    def _gerar_excel_cego(self):
        if not self.itens_f1 and not self.itens_f2:
            messagebox.showwarning("Aviso", "Nenhum item com QTD > 0.\nDecida as quantidades primeiro.")
            return

        produtos_f1 = [{"codigo_barras": it.get("codigo_barras") or it["codigo_interno"], "descricao": it["descricao"], "qtd": it.get("qtd_comprador", 0)} for it in self.itens_f1]
        produtos_f2 = [{"codigo_barras": it.get("codigo_barras") or it["codigo_interno"], "descricao": it["descricao"], "qtd": it.get("qtd_comprador", 0)} for it in self.itens_f2]

        fornecedores = listar_fornecedores_do_banco()
        if not fornecedores:
            messagebox.showwarning("Aviso", "Nenhum fornecedor cadastrado.\nConfira o arquivo FORNECEDORES_COTACAO.xls e reimporte.")
            return

        if ARQUIVO_CEGO.exists():
            resp = messagebox.askyesno("Backup", "Já existe um Excel cego. Fazer backup antes?")
            if resp:
                try: fazer_backup_excel(ARQUIVO_CEGO, "cego_antes_gerar")
                except Exception: pass

        try:
            gerar_excel_cego(
                produtos_f1=produtos_f1, produtos_f2=produtos_f2,
                fornecedores=fornecedores, config=self.app.config, caminho_destino=ARQUIVO_CEGO,
            )
            messagebox.showinfo("Excel Cego gerado", f"Arquivo criado:\n\n• MJZ: {len(produtos_f1)} itens\n• SZ: {len(produtos_f2)} itens\n• Fornecedores: {len(fornecedores)}\n\n{ARQUIVO_CEGO}")
        except Exception as e:
            messagebox.showerror("Erro ao gerar Excel cego", str(e))

    def _abrir_excel_cego(self):
        if not ARQUIVO_CEGO.exists():
            messagebox.showwarning("Aviso", "Gere o Excel cego primeiro.")
            return
        try:
            if sys.platform == "win32": os.startfile(ARQUIVO_CEGO)
            elif sys.platform == "darwin": subprocess.Popen(["open", ARQUIVO_CEGO])
            else: subprocess.Popen(["xdg-open", ARQUIVO_CEGO])
        except Exception as e:
            messagebox.showerror("Erro", str(e))