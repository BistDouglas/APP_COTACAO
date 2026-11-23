"""
Janela principal em CustomTkinter.
Menu lateral + área de conteúdo (com cache de telas e otimização gráfica).
"""
import customtkinter as ctk
import tkinter as tk

from ui_ctk.tema import aplicar_tema_global

from ui_ctk.tema import (
    COR_SIDEBAR, COR_SIDEBAR_HOVER, COR_SIDEBAR_ATIVO,
    COR_SIDEBAR_TEXTO, COR_SIDEBAR_TEXTO_ATIVO,
    COR_FUNDO, COR_AZUL, COR_AZUL_HOVER,
    FONTE_TITULO, FONTE_SUBTITULO, FONTE_PADRAO,
    FONTE_MENU, LARGURA_SIDEBAR,
)


# ============================================================
# MENU LATERAL
# ============================================================

class MenuLateral(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, width=LARGURA_SIDEBAR,
                         corner_radius=0, fg_color=COR_SIDEBAR, **kwargs)
        aplicar_tema_global()
        self.pack_propagate(False)
        self.app = app
        self.botoes = {}

        self._montar_logo()
        self._montar_botoes()
        self._montar_rodape()

    def _montar_logo(self):
        frame = ctk.CTkFrame(self, fg_color="transparent", height=100)
        frame.pack(fill="x", pady=(20, 30), padx=20)

        ctk.CTkLabel(frame, text="BISTECÃO",
                     font=("Segoe UI", 20, "bold"),
                     text_color=COR_SIDEBAR_TEXTO_ATIVO).pack(anchor="w")

        ctk.CTkLabel(frame, text="Sistema de Cotação",
                     font=("Segoe UI", 11),
                     text_color=COR_SIDEBAR_TEXTO).pack(anchor="w")

    def _montar_botoes(self):
        itens = [
            ("🏠", "Início", "inicio"),
            ("📥", "Importação", "importacao"),
            ("💡", "Sugestão", "sugestao"),
            ("💲", "Cotação", "cotacao"),
            ("🔒", "Fechar Cotação", "fechar"),
            ("🛒", "Pedidos", "pedidos"),
            ("📧", "Enviar E-mail", "enviar_email"),
            ("📬", "Receber E-mail", "email"),
            ("🏆", "Mais Vendidos", "top20"),
            ("⚙️", "Configurações", "config"),
        ]

        for icone, texto, chave in itens:
            btn = ctk.CTkButton(
                self,
                text=f"  {icone}   {texto}",
                anchor="w", height=42, corner_radius=8,
                font=FONTE_MENU,
                fg_color="transparent",
                hover_color=COR_SIDEBAR_HOVER,
                text_color=COR_SIDEBAR_TEXTO,
                command=lambda k=chave: self.app.trocar_tela(k),
            )
            btn.pack(fill="x", padx=12, pady=2)
            self.botoes[chave] = btn

        self.marcar_ativo("inicio")

    def marcar_ativo(self, chave):
        for k, btn in self.botoes.items():
            if k == chave:
                btn.configure(fg_color=COR_SIDEBAR_ATIVO,
                              text_color=COR_SIDEBAR_TEXTO_ATIVO)
            else:
                btn.configure(fg_color="transparent",
                              text_color=COR_SIDEBAR_TEXTO)

    def _montar_rodape(self):
        rodape = ctk.CTkFrame(self, fg_color="transparent")
        rodape.pack(side="bottom", fill="x", padx=20, pady=20)

        ctk.CTkLabel(rodape, text="● Sistema Online",
                     font=("Segoe UI", 10),
                     text_color=COR_SIDEBAR_TEXTO).pack(anchor="w")

        ctk.CTkLabel(rodape, text="Versão 1.6.5",
                     font=("Segoe UI", 9),
                     text_color=COR_SIDEBAR_TEXTO).pack(anchor="w")


# ============================================================
# JANELA PRINCIPAL
# ============================================================

class JanelaPrincipalCTK(ctk.CTk):
    def __init__(self, config):
        super().__init__()
        self.config_app = config
        self.config = config

        self.title("Sistema de Compras — Cotação")
        self.minsize(1100, 700)

        try:
            self.state("zoomed")
        except Exception:
            self.attributes("-zoomed", True)
        self.after(100, lambda: self.state("zoomed"))

        # Cache de telas
        self.telas = {}
        self.tela_atual = None
        
        # Controle de Debounce (para não renderizar duas telas se você clicar rápido)
        self._job_troca = None

        self._montar_layout()
        self.trocar_tela("inicio")

    def _montar_layout(self):
        self.menu = MenuLateral(self, self)
        self.menu.pack(side="left", fill="y")

        self.area_conteudo = ctk.CTkFrame(self, fg_color=COR_FUNDO, corner_radius=0)
        self.area_conteudo.pack(side="right", fill="both", expand=True, padx=20, pady=20)

    def trocar_tela(self, chave):
        """Troca a tela atual usando cache e debounce para evitar travamentos."""
        
        # Cancela se estava tentando trocar de tela nos últimos 50ms (Debounce)
        if self._job_troca is not None:
            self.after_cancel(self._job_troca)

        # Congela o menu visualmente na hora
        self.menu.marcar_ativo(chave)

        # Agenda a troca para daqui a 50 milissegundos
        self._job_troca = self.after(50, lambda: self._executar_troca(chave))

    def _executar_troca(self, chave):
        self._job_troca = None

        # 1. Esconde a tela atual
        if self.tela_atual in self.telas:
            tela_antiga = self.telas[self.tela_atual]
            tela_antiga.pack_forget()
            
            # OTIMIZAÇÃO EXTREMA: Se a tela antiga for a Sugestão, Cotação ou Análise,
            # limpa os widgets pesados da memória gráfica para o Windows não engasgar.
            if self.tela_atual in ("sugestao", "cotacao"):
                if hasattr(tela_antiga, "scroll_frame"):
                    for w in tela_antiga.scroll_frame.winfo_children():
                        w.destroy()

        self.tela_atual = chave

        # 2. Se a tela já existe no cache, só mostra de volta
        if chave in self.telas:
            tela = self.telas[chave]
            
            # Se a tela estava vazia (porque limpamos), manda ela recarregar os dados
            if hasattr(tela, "recarregar"):
                tela.recarregar()
                
            tela.pack(fill="both", expand=True)
            return

        # 3. Se não existe, cria a tela nova
        tela = None
        if chave == "inicio":
            from ui_ctk.tela_inicio import TelaInicio
            tela = TelaInicio(self.area_conteudo, self)
        elif chave == "importacao":
            from ui_ctk.tela_importacao import TelaImportacao
            tela = TelaImportacao(self.area_conteudo, self)
        elif chave == "sugestao":
            from ui_ctk.tela_sugestao import TelaSugestao
            tela = TelaSugestao(self.area_conteudo, self)
        elif chave == "email":
            from ui_ctk.tela_email import TelaEmail
            tela = TelaEmail(self.area_conteudo, self)
        elif chave == "enviar_email":
            from ui_ctk.tela_enviar_email import TelaEnviarEmail
            tela = TelaEnviarEmail(self.area_conteudo, self)
        elif chave == "top20":
            from ui_ctk.tela_top20 import TelaTop20
            tela = TelaTop20(self.area_conteudo, self)
        elif chave == "cotacao":
            from ui_ctk.tela_cotacao import TelaCotacao
            tela = TelaCotacao(self.area_conteudo, self)
        elif chave == "fechar":
            from ui_ctk.tela_fechar_cotacao import TelaFecharCotacao
            tela = TelaFecharCotacao(self.area_conteudo, self)
        elif chave == "pedidos":
            from ui_ctk.tela_pedidos import TelaPedidos
            tela = TelaPedidos(self.area_conteudo, self)
        elif chave == "config":
            from ui_ctk.tela_config import TelaConfig
            tela = TelaConfig(self.area_conteudo, self)
        else:
            tela = ctk.CTkLabel(
                self.area_conteudo,
                text=f"📌 Tela '{chave}' — em construção",
                font=("Segoe UI", 18, "bold"),
                text_color="#64748b"
            )

        self.telas[chave] = tela
        tela.pack(fill="both", expand=True)

    def recarregar_tela_atual(self):
        if self.tela_atual and hasattr(self.telas.get(self.tela_atual), "recarregar"):
            self.telas[self.tela_atual].recarregar()

    def _ano_mes_ativo(self):
        from core.util_meses import calcular_ano_mes
        return calcular_ano_mes(self.config["mes_ativo"])

    def set_status(self, texto: str):
        print(f"[STATUS] {texto}")