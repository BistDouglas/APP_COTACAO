"""
Tela Sugestão em CustomTkinter.
Otimizada com ttk.Treeview para máxima fluidez.
"""
import customtkinter as ctk
import tkinter.ttk as ttk
import tkinter as tk
from tkinter import messagebox, filedialog
import os
import sys
import subprocess
from pathlib import Path

from ui_ctk.tema import (
    COR_FUNDO, COR_CARD, COR_AZUL, COR_AZUL_HOVER,
    COR_VERDE, COR_VERDE_HOVER,
    COR_ROXO, COR_ROXO_HOVER,
    COR_LARANJA, COR_LARANJA_HOVER,
    COR_VERMELHO, COR_VERMELHO_HOVER,
    FONTE_TITULO, FONTE_BOTAO, COR_BORDA,
    COR_TEXTO, COR_TEXTO_SECUNDARIO,
)

from core.calculos import montar_sugestoes
from core.cotacao import salvar_qtds_em_lote, carregar_qtds, zerar_qtds
from core.excel_cotacao import (
    gerar_excel_trabalho, ler_excel_trabalho,
    fazer_backup_excel, PASTA_TRABALHO,
)
from core.database import conectar
from core.config import salvar_config
from ui_ctk.loading import LoadingOverlay


ARQUIVO_TRABALHO = PASTA_TRABALHO / "cotacao_trabalho.xlsx"
ARQUIVO_CEGO = PASTA_TRABALHO / "cotacao_cego.xlsx"


class TelaSugestao(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=COR_FUNDO, **kwargs)
        self.app = app
        self.dados = []
        self.marcados = set()

        self._montar_cabecalho()
        self._montar_filtros()
        self._montar_tabela()
        self._montar_rodape()

        self.loading = LoadingOverlay(self)
        self._carregado = False
        # carrega após render para não travar abertura da tela
        self.after(40, self._primeira_carga)


    def _primeira_carga(self):
        if not self._carregado:
            self.recarregar()

    def on_show(self):
        # Só carrega automaticamente na primeira vez.
        # Depois, o usuário usa o botão Atualizar (evita travar troca de tela).
        if not self._carregado:
            self.recarregar()
    # ============================================================
    # CABEÇALHO
    # ============================================================
    def _montar_cabecalho(self):
        card = ctk.CTkFrame(self, corner_radius=12, fg_color=COR_CARD,
                            border_width=1, border_color=COR_BORDA)
        card.pack(fill="x", pady=(0, 12))

        linha = ctk.CTkFrame(card, fg_color="transparent")
        linha.pack(fill="x", padx=15, pady=10)

        ctk.CTkLabel(linha, text="🏪 Filial:",
                     font=("Segoe UI", 11, "bold")).pack(side="left", padx=(0, 5))
        self.var_filial = ctk.StringVar(value=f"Filial {self.app.config['filial_ativa']}")
        combo_filial = ctk.CTkComboBox(
            linha, values=["Filial 1", "Filial 2"],
            variable=self.var_filial, width=120, height=32,
            command=self._on_filial_change
        )
        combo_filial.pack(side="left", padx=(0, 20))

        ctk.CTkLabel(linha, text="📅 Mês ativo:",
                     font=("Segoe UI", 11, "bold")).pack(side="left", padx=(0, 5))
        
        lbl_mes = ctk.CTkLabel(
            linha, text=self.app.config["mes_ativo"],
            font=("Segoe UI", 12, "bold"),
            text_color=COR_AZUL,
            width=100, anchor="w"
        )
        lbl_mes.pack(side="left", padx=(0, 20))

        ctk.CTkButton(linha, text="🔄  Atualizar",
                       width=120, height=32, corner_radius=8,
                       fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER,
                       font=("Segoe UI", 12, "bold"),
                       command=self.recarregar).pack(side="left")

    def _on_filial_change(self, valor):
        num = 1 if valor.endswith("1") else 2
        self.app.config["filial_ativa"] = num
        salvar_config(self.app.config)
        self.recarregar()

    # ============================================================
    # FILTROS
    # ============================================================
    def _montar_filtros(self):
        card = ctk.CTkFrame(self, corner_radius=12, fg_color=COR_CARD,
                            border_width=1, border_color=COR_BORDA)
        card.pack(fill="x", pady=(0, 12))

        linha1 = ctk.CTkFrame(card, fg_color="transparent")
        linha1.pack(fill="x", padx=15, pady=(12, 6))

        ctk.CTkLabel(linha1, text="Departamento",
                     font=("Segoe UI", 10, "bold"),
                     text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=(0, 5))
        self.var_depto = ctk.StringVar(value="Todos")
        self.combo_depto = ctk.CTkComboBox(
            linha1, values=["Todos"], variable=self.var_depto,
            width=180, height=32
        )
        self.combo_depto.pack(side="left", padx=(0, 20))

        ctk.CTkLabel(linha1, text="Fornecedor",
                     font=("Segoe UI", 10, "bold"),
                     text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=(0, 5))
        self.var_forn = ctk.StringVar(value="Todos")
        self.combo_forn = ctk.CTkComboBox(
            linha1, values=["Todos"], variable=self.var_forn,
            width=180, height=32
        )
        self.combo_forn.pack(side="left", padx=(0, 20))

        self.var_fora_linha = ctk.BooleanVar(value=False)
        self.chk_fora_linha = ctk.CTkCheckBox(
            linha1, text="Fora de linha",
            variable=self.var_fora_linha,
            font=("Segoe UI", 11),
            checkbox_width=20, checkbox_height=20,
            corner_radius=4,
            fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER,
            command=self.recarregar
        )
        self.chk_fora_linha.pack(side="left")

        linha2 = ctk.CTkFrame(card, fg_color="transparent")
        linha2.pack(fill="x", padx=15, pady=(0, 12))

        ctk.CTkLabel(linha2, text="Buscar por Descrição",
                     font=("Segoe UI", 10, "bold"),
                     text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=(0, 5))
        self.var_busca = ctk.StringVar()
        self.entrada_busca = ctk.CTkEntry(
            linha2, textvariable=self.var_busca,
            placeholder_text="ex: pastilha garoto",
            width=260, height=32
        )
        self.entrada_busca.pack(side="left", padx=(0, 20))
        self.entrada_busca.bind("<Return>", lambda e: self.recarregar())

        ctk.CTkLabel(linha2, text="Buscar por Código",
                     font=("Segoe UI", 10, "bold"),
                     text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=(0, 5))
        self.var_codigo = ctk.StringVar()
        self.entrada_codigo = ctk.CTkEntry(
            linha2, textvariable=self.var_codigo,
            placeholder_text="ex: 23, 25, 27",
            width=180, height=32
        )
        self.entrada_codigo.pack(side="left", padx=(0, 20))
        self.entrada_codigo.bind("<Return>", lambda e: self.recarregar())

        ctk.CTkButton(
            linha2, text="🔍  Filtrar",
            width=110, height=32, corner_radius=8,
            fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER,
            font=("Segoe UI", 12, "bold"),
            command=self.recarregar
        ).pack(side="left", padx=(0, 8))

        ctk.CTkButton(
            linha2, text="♻  Limpar",
            width=110, height=32, corner_radius=8,
            fg_color="#e2e8f0", hover_color="#cbd5e1",
            text_color=COR_TEXTO,
            font=("Segoe UI", 12, "bold"),
            command=self._limpar_filtros
        ).pack(side="left")

    def _limpar_filtros(self):
        self.var_depto.set("Todos")
        self.var_forn.set("Todos")
        self.var_busca.set("")
        self.var_codigo.set("")
        self.var_fora_linha.set(False)
        self.recarregar()

    # ============================================================
    # TABELA
    # ============================================================
    def _montar_tabela(self):
        card = ctk.CTkFrame(self, corner_radius=12, fg_color=COR_CARD,
                            border_width=1, border_color=COR_BORDA)
        card.pack(fill="both", expand=True, pady=(0, 12))

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure("Sugestao.Treeview",
                        background=COR_CARD, fieldbackground=COR_CARD,
                        foreground=COR_TEXTO, rowheight=34,
                        font=("Segoe UI", 11), borderwidth=0)
        style.configure("Sugestao.Treeview.Heading",
                        background="#f8fafc", foreground=COR_TEXTO_SECUNDARIO,
                        font=("Segoe UI", 10, "bold"), borderwidth=0)
        # Tira a borda preta feia
        style.layout("Sugestao.Treeview", [('Treeview.treearea', {'sticky': 'nswe'})])
        style.map("Sugestao.Treeview",
                  background=[("selected", COR_AZUL)],
                  foreground=[("selected", "white")])

        cols = ("sel", "codigo", "produto", "depto", "fornecedor", "pct", "fl")
        
        frame_tree = ctk.CTkFrame(card, fg_color="transparent")
        frame_tree.pack(fill="both", expand=True, padx=5, pady=5)

        self.tree = ttk.Treeview(frame_tree, columns=cols, show="headings", style="Sugestao.Treeview")

        headers = {
            "sel": ("✓", 40, "center"),
            "codigo": ("Código", 110, "center"),
            "produto": ("Produto", 450, "w"),
            "depto": ("Departamento", 150, "w"),
            "fornecedor": ("Fornecedor", 120, "center"),
            "pct": ("% Vend.", 100, "center"),
            "fl": ("FL", 50, "center")
        }
        
        for c, (txt, w, anchor) in headers.items():
            self.tree.heading(c, text=txt, command=lambda col=c: self._ordenar(col))
            self.tree.column(c, width=w, anchor=anchor)

        self.tree.tag_configure("fl", foreground=COR_LARANJA)

        scrollbar = ttk.Scrollbar(frame_tree, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=scrollbar.set)
        
        self.tree.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")

        self.tree.bind("<Button-1>", self._on_click)

    def _ordenar(self, coluna):
        attr = f"_ordem_{coluna}"
        reverso = getattr(self, attr, False)

        chaves = {
            "codigo": "codigo_interno",
            "produto": "descricao",
            "depto": "departamento",
            "fornecedor": "fornecedor_codigo",
            "pct": "pct_vendido",
            "fl": "fora_de_linha"
        }
        
        if coluna in chaves:
            chave = chaves[coluna]
            self.dados.sort(key=lambda x: str(x.get(chave, "")), reverse=reverso)
            setattr(self, attr, not reverso)
            self._popular()

    # ============================================================
    # CLIQUES NA TABELA
    # ============================================================
    def _on_click(self, event):
        item_id = self.tree.identify_row(event.y)
        coluna_id = self.tree.identify_column(event.x)

        if not item_id:
            return

        if coluna_id == "#1":
            pid = int(item_id)
            if pid in self.marcados:
                self.marcados.remove(pid)
            else:
                self.marcados.add(pid)
            
            self._atualizar_check_visual(item_id)
            self._atualizar_contador()

    def _atualizar_check_visual(self, item_id):
        pid = int(item_id)
        marcado = "☑" if pid in self.marcados else "☐"
        self.tree.set(item_id, "sel", marcado)

    def _toggle_todos(self):
        todos = self.tree.get_children()
        if not todos: return
        
        marcar = not all(int(i) in self.marcados for i in todos)
        
        for i in todos:
            pid = int(i)
            if marcar:
                self.marcados.add(pid)
            else:
                self.marcados.discard(pid)
            self._atualizar_check_visual(i)
            
        self._atualizar_contador()

    def _atualizar_contador(self):
        total = len(self.dados)
        marc = len(self.marcados)
        self.lbl_marcados.configure(
            text=f"✓ {marc} de {total} marcados",
            text_color=COR_VERDE if marc > 0 else COR_TEXTO_SECUNDARIO
        )

    # ============================================================
    # RODAPÉ
    # ============================================================
    def _montar_rodape(self):
        rodape = ctk.CTkFrame(self, fg_color="transparent")
        rodape.pack(fill="x")

        linha_info = ctk.CTkFrame(rodape, fg_color="transparent")
        linha_info.pack(fill="x", pady=5)

        self.btn_acoes = ctk.CTkButton(linha_info, text="☰  Ações ▾", height=38, corner_radius=8, width=120,
                                       fg_color="#64748b", hover_color="#475569", font=FONTE_BOTAO,
                                       command=self._toggle_todos)
        self.btn_acoes.pack(side="left", padx=(0, 8))

        ctk.CTkButton(linha_info, text="📤  Enviar p/ Excel", height=38, corner_radius=8, width=140,
                       fg_color=COR_VERDE, hover_color=COR_VERDE_HOVER,
                       font=FONTE_BOTAO, command=self._enviar_excel).pack(side="left", padx=(0, 8))

        ctk.CTkButton(linha_info, text="📂  Abrir Excel", height=38, corner_radius=8, width=120,
                       fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER,
                       font=FONTE_BOTAO, command=self._abrir_excel).pack(side="left", padx=(0, 8))

        ctk.CTkButton(linha_info, text="💾  Salvar QTDs", height=38, corner_radius=8, width=130,
                       fg_color=COR_ROXO, hover_color=COR_ROXO_HOVER,
                       font=FONTE_BOTAO, command=self._salvar_qtds).pack(side="left")

        ctk.CTkButton(linha_info, text="🆕  Nova Cotação", height=38, corner_radius=8, width=140,
                       fg_color=COR_VERMELHO, hover_color=COR_VERMELHO_HOVER,
                       font=FONTE_BOTAO, command=self._nova_cotacao).pack(side="right")

        frame_centro = ctk.CTkFrame(linha_info, fg_color="transparent")
        frame_centro.pack(side="left", expand=True)

        self.lbl_marcados = ctk.CTkLabel(frame_centro, text="", font=("Segoe UI", 12, "bold"), text_color=COR_VERDE)
        self.lbl_marcados.pack(side="left", padx=(0, 20))

        self.lbl_total_tabela = ctk.CTkLabel(frame_centro, text="", font=("Segoe UI", 12), text_color=COR_TEXTO_SECUNDARIO)
        self.lbl_total_tabela.pack(side="left")

    # ============================================================
    # RECARREGAR E POPULAR
    # ============================================================
    def recarregar(self):
        self.loading.mostrar("Carregando sugestões...")
        self.update_idletasks()

        try:
            self._recarregar_interno()
        finally:
            self.loading.esconder()

    def _recarregar_interno(self):
        filial = self.app.config["filial_ativa"]
        ano_mes = self.app._ano_mes_ativo()

        depto = self.var_depto.get()
        forn = self.var_forn.get()
        busca = self.entrada_busca.get().strip()
        codigo = self.entrada_codigo.get().strip()
        fora_linha = self.var_fora_linha.get()

        depto = None if depto in ("Todos", "") else depto
        forn = None if forn in ("Todos", "") else forn
        busca = None if not busca else busca
        codigo = None if not codigo else codigo

        try:
            self.dados = montar_sugestoes(
                filial_id=filial,
                ano_mes_atual=ano_mes,
                config=self.app.config,
                filtro_departamento=depto,
                filtro_fornecedor=forn,
                filtro_busca=busca,
                filtro_codigo=codigo,
                incluir_fora_de_linha=fora_linha,
            )
        except Exception as e:
            messagebox.showerror("Erro", str(e))
            self.dados = []

        # Marca todos por padrão
        self.marcados = {d["produto_id"] for d in self.dados}

        self._popular()
        self._atualizar_combos()
        self._carregado = True

    def _popular(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        for d in self.dados:
            pid = str(d["produto_id"])
            marcado = "☑" if int(pid) in self.marcados else "☐"
            
            tag = ""
            pct_str = f"{d['pct_vendido']:.1f}%"
            
            if (d.get("fora_de_linha") or "").upper() == "FL":
                tag = "fl"

            self.tree.insert("", "end", iid=pid, values=(
                marcado,
                d["codigo_interno"],
                d["descricao"],
                d["departamento"] or "",
                d["fornecedor_codigo"] or "",
                pct_str,
                "FL" if tag == "fl" else ""
            ), tags=(tag,))

        self.lbl_total_tabela.configure(text=f"Mostrando {len(self.dados)} produtos")
        self._atualizar_contador()

    def _atualizar_combos(self):
        deptos = sorted({d["departamento"] for d in self.dados if d["departamento"]})
        forns = sorted({d["fornecedor_codigo"] for d in self.dados if d["fornecedor_codigo"]})
        self.combo_depto.configure(values=["Todos"] + deptos)
        self.combo_forn.configure(values=["Todos"] + forns)

    # ============================================================
    # AÇÕES
    # ============================================================
    def _enviar_excel(self):
        if not self.dados:
            messagebox.showwarning("Aviso", "Sem produtos na tela.")
            return

        dados_marcados = [d for d in self.dados if d["produto_id"] in self.marcados]
        if not dados_marcados:
            messagebox.showwarning("Aviso", "Nenhum produto marcado.")
            return

        filial = self.app.config["filial_ativa"]
        ano_mes = self.app._ano_mes_ativo()

        if ARQUIVO_TRABALHO.exists():
            resp = messagebox.askyesno("Backup", "Já existe um Excel de trabalho. Fazer backup antes?")
            if resp:
                try: fazer_backup_excel(ARQUIVO_TRABALHO, "antes_gerar")
                except Exception: pass

        self.loading.mostrar("Gerando Excel de trabalho...")
        self.update_idletasks()
        try:
            produtos_excel = self._montar_produtos_para_excel(filial, ano_mes)
            gerar_excel_trabalho(produtos_excel, ano_mes, ARQUIVO_TRABALHO, self.app.config)
            messagebox.showinfo("OK", f"Excel gerado com {len(produtos_excel)} produtos.")
        except Exception as e:
            messagebox.showerror("Erro ao gerar Excel", str(e))
        finally:
            self.loading.esconder()

    def _montar_produtos_para_excel(self, filial_id, ano_mes):
        from core.util_meses import ultimos_n_meses
        lista_meses = ultimos_n_meses(ano_mes, 12)
        ph = ",".join("?" * len(lista_meses))

        dados_marcados = [d for d in self.dados if d["produto_id"] in self.marcados]
        ids = [d["produto_id"] for d in dados_marcados]
        if not ids:
            return []

        conn = conectar()
        cur = conn.cursor()

        ph_ids = ",".join("?" * len(ids))
        cur.execute(f"""
            SELECT produto_id, ano_mes, qtd_entrada, qtd_venda, qtd_avaria
            FROM historico_mensal
            WHERE filial_id = ?
              AND produto_id IN ({ph_ids})
              AND ano_mes IN ({ph})
        """, [filial_id] + ids + lista_meses)

        hist_por_produto = {}
        for r in cur.fetchall():
            pid = r["produto_id"]
            if pid not in hist_por_produto:
                hist_por_produto[pid] = {}
            hist_por_produto[pid][r["ano_mes"]] = {
                "qtd_entrada": r["qtd_entrada"] or 0,
                "qtd_venda": r["qtd_venda"] or 0,
                "qtd_avaria": r["qtd_avaria"] or 0,
            }

        cur.execute(f"SELECT id, codigo_barras FROM produtos WHERE id IN ({ph_ids})", ids)
        barras = {r["id"]: (r["codigo_barras"] or "") for r in cur.fetchall()}
        conn.close()

        produtos = []
        for d in dados_marcados:
            pid = d["produto_id"]
            produtos.append({
                "codigo_interno": d["codigo_interno"],
                "codigo_barras": barras.get(pid, ""),
                "descricao": d["descricao"],
                "vl_unit": d["vl_unit"],
                "estoque": d["estoque_atual"],
                "cx": d.get("cx", 1),
                "hist": hist_por_produto.get(pid, {}),
            })
        return produtos

    def _abrir_excel(self):
        if not ARQUIVO_TRABALHO.exists():
            messagebox.showwarning("Aviso", "Gere o Excel primeiro.")
            return
        try:
            if sys.platform == "win32": os.startfile(ARQUIVO_TRABALHO)
            else: subprocess.Popen(["xdg-open", str(ARQUIVO_TRABALHO)])
        except Exception as e:
            messagebox.showerror("Erro", str(e))

    def _salvar_qtds(self):
        if not ARQUIVO_TRABALHO.exists():
            messagebox.showwarning("Aviso", "Gere o Excel primeiro.")
            return

        filial = self.app.config["filial_ativa"]
        ano_mes = self.app._ano_mes_ativo()

        self.loading.mostrar("Lendo Excel e salvando quantidades...")
        self.update_idletasks()

        try:
            linhas = ler_excel_trabalho(ARQUIVO_TRABALHO)
        except Exception as e:
            self.loading.esconder()
            messagebox.showerror("Erro ao ler", str(e))
            return

        conn = conectar()
        cur = conn.cursor()
        salvar = []
        for linha in linhas:
            cur.execute("SELECT id FROM produtos WHERE codigo_interno = ?", (linha["codigo_interno"],))
            r = cur.fetchone()
            if r:
                salvar.append({"produto_id": r[0], "qtd": linha["qtd"]})
        conn.close()

        try:
            n = salvar_qtds_em_lote(filial, ano_mes, salvar)
        except Exception as e:
            messagebox.showerror("Erro", str(e))
            return

        fazer_backup_excel(ARQUIVO_TRABALHO, f"salvo_{filial}_{ano_mes}")
        self.loading.esconder()
        messagebox.showinfo("OK", f"{n} QTDs salvas!")
        self.recarregar()

    def _nova_cotacao(self):
        ano_mes = self.app._ano_mes_ativo()

        resp = messagebox.askyesno(
            "Nova Cotação",
            "Isso vai apagar da cotação do mês ativo (as 2 filiais):\n\n"
            "• QTDs digitadas (cotacao_itens)\n"
            "• Respostas dos fornecedores (cotacao_respostas)\n"
            "• Excel de trabalho\n"
            "• Excel cego\n\n"
            "⚠️ O CP (produtos comprados) NÃO é apagado.\n"
            "Os produtos já comprados continuam bloqueados.\n\n"
            "Começar uma nova rodada?"
        )
        if not resp:
            return

        for f in [1, 2]:
            zerar_qtds(f, ano_mes)

        if ARQUIVO_TRABALHO.exists():
            try:
                fazer_backup_excel(ARQUIVO_TRABALHO, f"nova_cot_{ano_mes}")
                ARQUIVO_TRABALHO.unlink()
            except Exception:
                pass

        if ARQUIVO_CEGO.exists():
            try:
                fazer_backup_excel(ARQUIVO_CEGO, f"nova_cot_cego_{ano_mes}")
                ARQUIVO_CEGO.unlink()
            except Exception:
                pass

        try:
            conn = conectar()
            cur = conn.cursor()
            cur.execute("DELETE FROM cotacao_respostas WHERE ano_mes = ?", (ano_mes,))
            conn.commit()
            conn.close()
        except Exception:
            pass

        messagebox.showinfo(
            "Nova Cotação",
            "Cotação reiniciada!\n\n"
            "• QTDs zeradas\n"
            "• Respostas apagadas\n"
            "• Excels apagados\n\n"
            "✅ Os produtos comprados (CP) continuam bloqueados."
        )
        self.recarregar()