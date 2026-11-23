"""
Tela Top 20 Mais Vendidos — aba separada.
"""
import customtkinter as ctk
import tkinter.ttk as ttk

from ui_ctk.tema import (
    COR_FUNDO, COR_CARD, COR_BORDA, COR_TEXTO, COR_TEXTO_SECUNDARIO,
    COR_AZUL, COR_VERDE, COR_VERDE_HOVER,
    FONTE_TITULO, FONTE_SUBTITULO, FONTE_PADRAO, FONTE_CARD_TITULO,
    FONTE_BOTAO, RAIO_CARD, PADDING_PADRAO,
)
from core.database import conectar
from core.util_meses import calcular_ano_mes, eh_pasta_de_mes
from core.config import caminho_pasta_entrada


def fmt_numero(v) -> str:
    try:
        return f"{int(v):,}".replace(",", ".")
    except Exception:
        return str(v)


class TelaTop20(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=COR_FUNDO, corner_radius=0, **kwargs)
        self.app = app
        self.config_app = app.config_app

        self._montar_topo()
        self._montar_filtros()
        self._montar_tabela()

        self.after(150, self._carregar)

    # --------------------------------------------------------
    # TOPO
    # --------------------------------------------------------
    def _montar_topo(self):
        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=PADDING_PADRAO, pady=(PADDING_PADRAO, 10))

        ctk.CTkLabel(topo, text="🏆 Top 50 Mais Vendidos",
                     font=FONTE_TITULO, text_color=COR_TEXTO,
                     anchor="w").pack(anchor="w")
        ctk.CTkLabel(topo,
                     text="Produtos que mais saem em cada mês",
                     font=FONTE_SUBTITULO, text_color=COR_TEXTO_SECUNDARIO,
                     anchor="w").pack(anchor="w", pady=(2, 0))

    # --------------------------------------------------------
    # FILTROS
    # --------------------------------------------------------
    def _montar_filtros(self):
        card = ctk.CTkFrame(self, fg_color=COR_CARD, corner_radius=RAIO_CARD,
                            border_width=1, border_color=COR_BORDA)
        card.pack(fill="x", padx=PADDING_PADRAO, pady=(0, 10))

        linha = ctk.CTkFrame(card, fg_color="transparent")
        linha.pack(fill="x", padx=18, pady=14)

        ctk.CTkLabel(linha, text="Mês:", font=("Segoe UI", 11, "bold"),
                     text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=(0, 6))

        meses = self._listar_meses()
        self.cmb_mes = ctk.CTkOptionMenu(
            linha, values=meses, width=140, font=FONTE_PADRAO,
            fg_color=COR_AZUL, button_color=COR_AZUL,
            button_hover_color="#2563eb",
            command=lambda _: self._carregar()
        )
        self.cmb_mes.set(self.config_app["mes_ativo"])
        self.cmb_mes.pack(side="left", padx=(0, 14))

        ctk.CTkLabel(linha, text="Filial:", font=("Segoe UI", 11, "bold"),
                     text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=(0, 6))

        self.cmb_filial = ctk.CTkOptionMenu(
            linha, values=["Todas", "1 — MJZ", "2 — SZ"], width=130,
            font=FONTE_PADRAO,
            fg_color=COR_AZUL, button_color=COR_AZUL,
            button_hover_color="#2563eb",
            command=lambda _: self._carregar()
        )
        self.cmb_filial.set("Todas")
        self.cmb_filial.pack(side="left", padx=(0, 14))

        ctk.CTkLabel(linha, text="Departamento:", font=("Segoe UI", 11, "bold"),
                     text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=(0, 6))

        deptos = self._listar_departamentos()
        self.cmb_depto = ctk.CTkOptionMenu(
            linha, values=deptos, width=150, font=FONTE_PADRAO,
            fg_color=COR_AZUL, button_color=COR_AZUL,
            button_hover_color="#2563eb",
            command=lambda _: self._carregar()
        )
        self.cmb_depto.set("Todos")
        self.cmb_depto.pack(side="left", padx=(0, 14))

        ctk.CTkButton(linha, text="🔍 Analisar", width=110,
                      font=FONTE_BOTAO, fg_color=COR_VERDE,
                      hover_color=COR_VERDE_HOVER,
                      command=self._carregar).pack(side="left")

    # --------------------------------------------------------
    # TABELA
    # --------------------------------------------------------
    def _montar_tabela(self):
        card = ctk.CTkFrame(self, fg_color=COR_CARD, corner_radius=RAIO_CARD,
                            border_width=1, border_color=COR_BORDA)
        card.pack(fill="both", expand=True, padx=PADDING_PADRAO,
                  pady=(0, PADDING_PADRAO))

        ctk.CTkLabel(card, text="Top 50",
                     font=FONTE_CARD_TITULO, text_color=COR_TEXTO,
                     anchor="w").pack(fill="x", padx=18, pady=(14, 6))

        style = ttk.Style()
        try:
            style.theme_use("clam")
        except Exception:
            pass

        style.configure("Top20.Treeview",
                        background=COR_CARD, fieldbackground=COR_CARD,
                        foreground=COR_TEXTO, rowheight=30,
                        font=("Segoe UI", 11), borderwidth=0)
        style.configure("Top20.Treeview.Heading",
                        background=COR_FUNDO, foreground=COR_TEXTO,
                        font=("Segoe UI", 11, "bold"), borderwidth=0)
        style.map("Top20.Treeview",
                  background=[("selected", COR_AZUL)],
                  foreground=[("selected", "white")])

        cols = ("rank", "codigo", "descricao", "qtd_vendida", "qtd_entrada")
        self.tree = ttk.Treeview(card, columns=cols, show="headings",
                                  style="Top20.Treeview", height=15)

        headers = {
            "rank": ("#", 50),
            "codigo": ("Código", 110),
            "descricao": ("Descrição", 380),
            "qtd_vendida": ("Qtd Vendida", 130),
            "qtd_entrada": ("Qtd Entrada", 130),
        }
        for c, (txt, w) in headers.items():
            self.tree.heading(c, text=txt)
            self.tree.column(c, width=w,
                             anchor="w" if c == "descricao" else "center")

        scrollbar = ctk.CTkScrollbar(card, orientation="vertical",
                                      command=self.tree.yview,
                                      button_color="#cbd5e1",
                                      button_hover_color="#94a3b8")
        scrollbar.pack(side="right", fill="y", padx=(0, 18), pady=(6, 14))

        self.tree.configure(yscrollcommand=scrollbar.set)
        self.tree.pack(side="left", fill="both", expand=True,
                       padx=(18, 0), pady=(6, 14))

    # --------------------------------------------------------
    # HELPERS
    # --------------------------------------------------------
    def _listar_meses(self):
        pasta = caminho_pasta_entrada(self.config_app) / "MOVIMENTO"
        if not pasta.exists():
            return [self.config_app["mes_ativo"]]
        meses = [p.name for p in pasta.iterdir()
                 if p.is_dir() and eh_pasta_de_mes(p.name)]
        meses.sort()
        return meses or [self.config_app["mes_ativo"]]

    def _listar_departamentos(self):
        """Retorna lista de departamentos distintos do banco."""
        try:
            conn = conectar()
            cur = conn.cursor()
            cur.execute("""
                SELECT DISTINCT departamento
                FROM produtos
                WHERE departamento IS NOT NULL AND departamento != ''
                ORDER BY departamento
            """)
            deptos = [r["departamento"] for r in cur.fetchall()]
            conn.close()
        except Exception:
            deptos = []
        return ["Todos"] + deptos

    # --------------------------------------------------------
    # CARREGAR
    # --------------------------------------------------------
    def _carregar(self):
        for i in self.tree.get_children():
            self.tree.delete(i)

        mes_pasta = self.cmb_mes.get()
        try:
            ano_mes = calcular_ano_mes(mes_pasta)
        except Exception:
            return

        filial_txt = self.cmb_filial.get()
        if filial_txt.startswith("1"):
            filial_id = 1
        elif filial_txt.startswith("2"):
            filial_id = 2
        else:
            filial_id = None

        depto_txt = self.cmb_depto.get()
        depto = None if depto_txt in ("Todos", "") else depto_txt

        conn = conectar()
        cur = conn.cursor()

        # Monta WHERE dinamicamente
        where_filial = ""
        where_depto = ""
        params = [ano_mes]

        if filial_id:
            where_filial = "AND h.filial_id = ?"
            params.append(filial_id)

        if depto:
            where_depto = "AND p.departamento = ?"
            params.append(depto)

        cur.execute(f"""
            SELECT
                p.codigo_interno,
                p.descricao,
                SUM(h.qtd_venda) AS qtd_vendida,
                SUM(h.qtd_entrada) AS qtd_entrada
            FROM historico_mensal h
            JOIN produtos p ON p.id = h.produto_id
            WHERE h.ano_mes = ?
              AND h.qtd_venda > 0
              {where_filial}
              {where_depto}
            GROUP BY p.id
            ORDER BY qtd_vendida DESC
            LIMIT 50
        """, params)

        linhas = cur.fetchall()
        conn.close()

        for i, r in enumerate(linhas, 1):
            self.tree.insert("", "end", values=(
                i,
                r["codigo_interno"] or "—",
                r["descricao"] or "—",
                fmt_numero(r["qtd_vendida"] or 0),
                fmt_numero(r["qtd_entrada"] or 0),
            ))