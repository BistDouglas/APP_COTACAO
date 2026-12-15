"""
Overlay de carregamento leve.
"""
import customtkinter as ctk

from ui_ctk.tema import COR_CARD, COR_TEXTO, COR_TEXTO_SECUNDARIO, COR_AZUL


class LoadingOverlay(ctk.CTkFrame):
    """Overlay simples de carregamento."""

    def __init__(self, master, **kwargs):
        super().__init__(master, fg_color=("#000000", "#000000"), **kwargs)
        # cor semi-transparente simulada via cor clara (CTk não suporta alpha real no frame)
        self.configure(fg_color="#eef2f7")
        self._visivel = False

        self.card = ctk.CTkFrame(
            self, corner_radius=16, fg_color=COR_CARD,
            border_width=1, border_color="#dbe3ee"
        )
        self.card.place(relx=0.5, rely=0.5, anchor="center")

        self.lbl_spinner = ctk.CTkLabel(
            self.card, text="●", font=("Segoe UI", 28), text_color=COR_AZUL
        )
        self.lbl_spinner.pack(padx=44, pady=(26, 8))

        self.lbl_msg = ctk.CTkLabel(
            self.card, text="Carregando...",
            font=("Segoe UI", 14, "bold"), text_color=COR_TEXTO,
        )
        self.lbl_msg.pack(padx=44, pady=(0, 4))

        self.lbl_sub = ctk.CTkLabel(
            self.card, text="Aguarde um instante",
            font=("Segoe UI", 11), text_color=COR_TEXTO_SECUNDARIO,
        )
        self.lbl_sub.pack(padx=44, pady=(0, 24))

        self._animando = False
        self._frames = ["●  ○  ○", "○  ●  ○", "○  ○  ●", "○  ●  ○"]
        self._idx = 0

    def mostrar(self, mensagem="Carregando..."):
        self.lbl_msg.configure(text=mensagem)
        if not self._visivel:
            self.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.lift()
            self._visivel = True
        self._animando = True
        self._animar()

    def esconder(self):
        if not self._visivel:
            return
        self._animando = False
        self.place_forget()
        self._visivel = False

    def _animar(self):
        if not self._animando:
            return
        self._idx = (self._idx + 1) % len(self._frames)
        self.lbl_spinner.configure(text=self._frames[self._idx])
        self.after(220, self._animar)
