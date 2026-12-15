"""
Tela inicial (dashboard) com visual moderno.
"""
import os
import customtkinter as ctk

from ui_ctk.tema import (
    COR_FUNDO, COR_CARD, COR_BORDA, COR_TEXTO, COR_TEXTO_SECUNDARIO,
    COR_AZUL, COR_AZUL_SUAVE,
    COR_VERDE, COR_VERDE_SUAVE,
    COR_ROXO, COR_ROXO_SUAVE,
    COR_LARANJA, COR_LARANJA_SUAVE,
    COR_VERMELHO, COR_VERMELHO_SUAVE,
    COR_CIANO, COR_CIANO_SUAVE,
    FONTE_CARD_TITULO, FONTE_CARD_DESC,
)


class TelaInicio(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=COR_FUNDO, **kwargs)
        self.app = app
        self._montar_banner()
        self._montar_secao()
        self._montar_cards()

    def _montar_banner(self):
        banner = ctk.CTkFrame(self, height=132, corner_radius=18, fg_color="#0f1f3a")
        banner.pack(fill="x", pady=(0, 22))
        banner.pack_propagate(False)

        # tentativa de carregar ícone
        icone = None
        try:
            from core.config import RAIZ
            from PIL import Image
            caminho = os.path.join(RAIZ, "icone.ico")
            if os.path.exists(caminho):
                img = Image.open(caminho)
                icone = ctk.CTkImage(light_image=img, dark_image=img, size=(54, 54))
        except Exception:
            icone = None

        left = ctk.CTkFrame(banner, fg_color="transparent")
        left.pack(side="left", fill="y", padx=28, pady=20)

        row = ctk.CTkFrame(left, fg_color="transparent")
        row.pack(anchor="w")

        if icone:
            ctk.CTkLabel(row, text="", image=icone).pack(side="left", padx=(0, 14))
        else:
            ctk.CTkLabel(row, text="🛒", font=("Segoe UI", 34)).pack(side="left", padx=(0, 14))

        txt = ctk.CTkFrame(row, fg_color="transparent")
        txt.pack(side="left")
        ctk.CTkLabel(
            txt, text="SUPERMERCADO BISTECÃO",
            font=("Segoe UI", 24, "bold"), text_color="#ffffff"
        ).pack(anchor="w")
        ctk.CTkLabel(
            txt, text="Sistema de gerenciamento de cotações e compras",
            font=("Segoe UI", 12), text_color="#b8c7dc"
        ).pack(anchor="w", pady=(4, 0))



    def _montar_secao(self):
        head = ctk.CTkFrame(self, fg_color="transparent")
        head.pack(fill="x", pady=(0, 10))
        ctk.CTkLabel(
            head, text="Módulos do Sistema",
            font=("Segoe UI", 20, "bold"), text_color=COR_TEXTO
        ).pack(anchor="w")
        ctk.CTkLabel(
            head, text="Acesse rapidamente as áreas principais do fluxo de compras.",
            font=("Segoe UI", 12), text_color=COR_TEXTO_SECUNDARIO
        ).pack(anchor="w", pady=(4, 0))

    def _montar_cards(self):
        modulos = [
            ("📥", "Importação", "Importe arquivos e atualize a base.", COR_AZUL, COR_AZUL_SUAVE, "importacao"),
            ("💡", "Sugestão", "Veja sugestões de compra por produto.", COR_VERDE, COR_VERDE_SUAVE, "sugestao"),
            ("📋", "Cotação", "Gere e acompanhe as cotações.", COR_LARANJA, COR_LARANJA_SUAVE, "cotacao"),
            ("✅", "Fechar Cotação", "Importe respostas e compare preços.", COR_VERMELHO, COR_VERMELHO_SUAVE, "fechar"),
            ("📦", "Pedidos", "Gere pedidos dos fornecedores vencedores.", COR_ROXO, COR_ROXO_SUAVE, "pedidos"),
            ("📩", "Receber E-mail", "Baixe anexos de cotações recebidas.", COR_CIANO, COR_CIANO_SUAVE, "email"),
            ("📤", "Enviar E-mail", "Envie cotações e pedidos por e-mail.", COR_AZUL, COR_AZUL_SUAVE, "enviar_email"),
            ("🏆", "Mais Vendidos", "Consulte os produtos com maior saída.", COR_LARANJA, COR_LARANJA_SUAVE, "top20"),
            ("⚙️", "Configurações", "Ajuste parâmetros e cadastros do sistema.", "#475569", "#f1f5f9", "config"),
        ]

        grid = ctk.CTkFrame(self, fg_color="transparent")
        grid.pack(fill="both", expand=True)
        for i in range(3):
            grid.grid_columnconfigure(i, weight=1, uniform="card")
        for i in range(3):
            grid.grid_rowconfigure(i, weight=1, uniform="row")

        for idx, (icone, titulo, desc, cor, cor_suave, chave) in enumerate(modulos):
            card = self._criar_card(grid, icone, titulo, desc, cor, cor_suave, chave)
            card.grid(row=idx // 3, column=idx % 3, padx=8, pady=8, sticky="nsew")

    def _criar_card(self, master, icone, titulo, desc, cor, cor_suave, chave):
        card = ctk.CTkFrame(
            master, corner_radius=14, fg_color=COR_CARD,
            border_width=1, border_color=COR_BORDA
        )

        topo = ctk.CTkFrame(card, fg_color="transparent")
        topo.pack(fill="x", padx=18, pady=(18, 10))

        icon_box = ctk.CTkFrame(topo, width=46, height=46, corner_radius=12, fg_color=cor_suave)
        icon_box.pack(side="left")
        icon_box.pack_propagate(False)
        ctk.CTkLabel(icon_box, text=icone, font=("Segoe UI", 20)).pack(expand=True)

        ctk.CTkLabel(topo, text="→", font=("Segoe UI", 18, "bold"), text_color=cor).pack(side="right")

        ctk.CTkLabel(
            card, text=titulo, font=FONTE_CARD_TITULO, text_color=COR_TEXTO
        ).pack(anchor="w", padx=18)
        ctk.CTkLabel(
            card, text=desc, font=FONTE_CARD_DESC, text_color=COR_TEXTO_SECUNDARIO,
            wraplength=260, justify="left"
        ).pack(anchor="w", padx=18, pady=(6, 18))

        def on_enter(_=None):
            card.configure(border_color=cor)

        def on_leave(_=None):
            card.configure(border_color=COR_BORDA)

        def on_click(_=None):
            self.app.trocar_tela(chave)

        def bind_all(widget):
            widget.bind("<Enter>", on_enter)
            widget.bind("<Leave>", on_leave)
            widget.bind("<Button-1>", on_click)
            for c in widget.winfo_children():
                bind_all(c)

        bind_all(card)
        return card
