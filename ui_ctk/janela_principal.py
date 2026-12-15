"""
Janela principal - layout moderno com menu lateral e troca de telas rápida.
"""
import customtkinter as ctk

from ui_ctk.tema import (
    COR_SIDEBAR, COR_SIDEBAR_HOVER, COR_SIDEBAR_ATIVO,
    COR_SIDEBAR_TEXTO, COR_SIDEBAR_TEXTO_ATIVO, COR_SIDEBAR_SUB,
    COR_FUNDO, COR_BORDA, COR_TEXTO_SECUNDARIO,
    FONTE_MENU, LARGURA_SIDEBAR, aplicar_tema,
)


class MenuLateral(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(
            master, width=LARGURA_SIDEBAR, corner_radius=0,
            fg_color=COR_SIDEBAR, border_width=0, **kwargs
        )
        self.pack_propagate(False)
        self.app = app
        self.botoes = {}
        self._montar_logo()
        self._montar_botoes()
        self._montar_rodape()

    def _montar_logo(self):
        frame = ctk.CTkFrame(self, fg_color="transparent")
        frame.pack(fill="x", pady=(28, 24), padx=24)

        ctk.CTkLabel(
            frame, text="BISTECÃO",
            font=("Segoe UI", 22, "bold"),
            text_color=COR_SIDEBAR_TEXTO_ATIVO,
        ).pack(anchor="w")
        ctk.CTkLabel(
            frame, text="Sistema de Cotação",
            font=("Segoe UI", 11),
            text_color=COR_SIDEBAR_SUB,
        ).pack(anchor="w", pady=(2, 0))

        # linha sutil
        ctk.CTkFrame(self, height=1, fg_color="#1e293b", corner_radius=0).pack(fill="x", padx=16, pady=(0, 12))

    def _montar_botoes(self):
        itens = [
            ("🏠", "Início", "inicio"),
            ("📥", "Importação", "importacao"),
            ("💡", "Sugestão", "sugestao"),
            ("📋", "Cotação", "cotacao"),
            ("✅", "Fechar Cotação", "fechar"),
            ("📦", "Pedidos", "pedidos"),
            ("📤", "Enviar E-mail", "enviar_email"),
            ("📩", "Receber E-mail", "email"),
            ("🏆", "Mais Vendidos", "top20"),
            ("⚙️", "Configurações", "config"),
        ]

        container = ctk.CTkFrame(self, fg_color="transparent")
        container.pack(fill="x", padx=10)

        for icone, texto, chave in itens:
            btn = ctk.CTkButton(
                container,
                text=f"  {icone}    {texto}",
                anchor="w",
                height=40,
                corner_radius=10,
                font=FONTE_MENU,
                fg_color="transparent",
                hover_color=COR_SIDEBAR_HOVER,
                text_color=COR_SIDEBAR_TEXTO,
                command=lambda k=chave: self.app.trocar_tela(k),
            )
            btn.pack(fill="x", pady=2)
            self.botoes[chave] = btn

        self.marcar_ativo("inicio")

    def marcar_ativo(self, chave):
        for k, btn in self.botoes.items():
            if k == chave:
                btn.configure(
                    fg_color=COR_SIDEBAR_ATIVO,
                    text_color=COR_SIDEBAR_TEXTO_ATIVO,
                )
            else:
                btn.configure(
                    fg_color="transparent",
                    text_color=COR_SIDEBAR_TEXTO,
                )

    def _montar_rodape(self):
        rodape = ctk.CTkFrame(self, fg_color="transparent")
        rodape.pack(side="bottom", fill="x", padx=20, pady=20)

        ctk.CTkFrame(self, height=1, fg_color="#1e293b", corner_radius=0).pack(
            side="bottom", fill="x", padx=16, pady=(0, 8)
        )

        ctk.CTkLabel(
            rodape, text="●  Sistema pronto",
            font=("Segoe UI", 10),
            text_color="#34d399",
        ).pack(anchor="w")
        ctk.CTkLabel(
            rodape, text="Versão 1.6.5",
            font=("Segoe UI", 9),
            text_color=COR_SIDEBAR_SUB,
        ).pack(anchor="w", pady=(2, 0))


class JanelaPrincipalCTK(ctk.CTk):
    def __init__(self, config):
        super().__init__()
        self.config_app = config
        self.config = config

        self.title("Bistecão • Sistema de Cotação")
        self.minsize(1180, 720)

        # Inicia em tela cheia (maximizado)
        self._aplicar_tela_cheia()
        self.after(60, self._aplicar_tela_cheia)

        self.telas = {}
        self.tela_atual = None
        self._job_troca = None

        self._montar_layout()
        # primeira tela após a janela renderizar
        self.after(10, lambda: self.trocar_tela("inicio"))

    def _aplicar_tela_cheia(self):
        try:
            self.state("zoomed")
            return
        except Exception:
            pass
        try:
            self.attributes("-zoomed", True)
            return
        except Exception:
            pass
        try:
            w = self.winfo_screenwidth()
            h = self.winfo_screenheight()
            self.geometry(f"{w}x{h}+0+0")
        except Exception:
            self.geometry("1400x860")

    def _montar_layout(self):
        self.menu = MenuLateral(self, self)
        self.menu.pack(side="left", fill="y")

        # área de conteúdo com padding uniforme
        self.area_conteudo = ctk.CTkFrame(self, fg_color=COR_FUNDO, corner_radius=0)
        self.area_conteudo.pack(side="right", fill="both", expand=True)

        # container interno para padding consistente
        self.container = ctk.CTkFrame(self.area_conteudo, fg_color=COR_FUNDO, corner_radius=0)
        self.container.pack(fill="both", expand=True, padx=22, pady=18)

    def trocar_tela(self, chave):
        """Troca de tela instantânea com cache (sem rebuild)."""
        if self._job_troca is not None:
            try:
                self.after_cancel(self._job_troca)
            except Exception:
                pass
            self._job_troca = None

        self.menu.marcar_ativo(chave)

        # troca imediata (sem delay artificial)
        self._executar_troca(chave)

    def _executar_troca(self, chave):
        self._job_troca = None

        if self.tela_atual == chave and chave in self.telas:
            return

        # esconde tela atual (sem destruir - mantém cache real)
        if self.tela_atual and self.tela_atual in self.telas:
            try:
                self.telas[self.tela_atual].pack_forget()
            except Exception:
                pass

        self.tela_atual = chave

        # reutiliza do cache (troca instantânea, sem recarregar pesado)
        if chave in self.telas:
            tela = self.telas[chave]
            tela.pack(fill="both", expand=True)
            if hasattr(tela, "on_show"):
                # on_show decide se precisa carregar (evita travar a troca)
                self.after(10, tela.on_show)
            return

        # cria sob demanda
        tela = self._criar_tela(chave)
        self.telas[chave] = tela
        tela.pack(fill="both", expand=True)

        # primeira carga
        if hasattr(tela, "on_show"):
            self.after(10, tela.on_show)

    def _criar_tela(self, chave):
        if chave == "inicio":
            from ui_ctk.tela_inicio import TelaInicio
            return TelaInicio(self.container, self)
        if chave == "importacao":
            from ui_ctk.tela_importacao import TelaImportacao
            return TelaImportacao(self.container, self)
        if chave == "sugestao":
            from ui_ctk.tela_sugestao import TelaSugestao
            return TelaSugestao(self.container, self)
        if chave == "email":
            from ui_ctk.tela_email import TelaEmail
            return TelaEmail(self.container, self)
        if chave == "enviar_email":
            from ui_ctk.tela_enviar_email import TelaEnviarEmail
            return TelaEnviarEmail(self.container, self)
        if chave == "top20":
            from ui_ctk.tela_top20 import TelaTop20
            return TelaTop20(self.container, self)
        if chave == "cotacao":
            from ui_ctk.tela_cotacao import TelaCotacao
            return TelaCotacao(self.container, self)
        if chave == "fechar":
            from ui_ctk.tela_fechar_cotacao import TelaFecharCotacao
            return TelaFecharCotacao(self.container, self)
        if chave == "pedidos":
            from ui_ctk.tela_pedidos import TelaPedidos
            return TelaPedidos(self.container, self)
        if chave == "config":
            from ui_ctk.tela_config import TelaConfig
            return TelaConfig(self.container, self)

        return ctk.CTkLabel(
            self.container,
            text=f"Tela '{chave}' em construção",
            font=("Segoe UI", 18, "bold"),
            text_color="#64748b",
        )

    def recarregar_tela_atual(self):
        tela = self.telas.get(self.tela_atual)
        if tela and hasattr(tela, "recarregar"):
            tela.recarregar()

    def _ano_mes_ativo(self):
        from core.util_meses import calcular_ano_mes
        return calcular_ano_mes(self.config["mes_ativo"])

    def set_status(self, texto: str):
        print(f"[STATUS] {texto}")
