"""
Tela de Envio de Pedidos por E-mail.
Varre a pasta de PDFs, agrupa por fornecedor e dispara via SMTP.
"""
import threading
import customtkinter as ctk
from tkinter import messagebox
from datetime import datetime

from ui_ctk.tema import (
    COR_FUNDO, COR_CARD, COR_AZUL, COR_AZUL_HOVER,
    COR_VERDE, COR_VERDE_HOVER,
    COR_VERMELHO, COR_VERMELHO_HOVER,
    COR_LARANJA, COR_LARANJA_HOVER,
    COR_TEXTO, COR_TEXTO_SECUNDARIO, COR_BORDA,
    FONTE_TITULO, FONTE_CARD_TITULO, FONTE_BOTAO, FONTE_PEQUENA,
    PADDING_PADRAO, RAIO_CARD,
)
from core.email_sender import escanear_pdfs_por_fornecedor, enviar_email_pedido
from core.util_meses import calcular_ano_mes


class TelaEnviarEmail(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=COR_FUNDO, **kwargs)
        self.app = app
        self.ano_mes_ativo = calcular_ano_mes(self.app.config["mes_ativo"])
        self.fornecedores = {}
        self.enviando = False
        self.variaveis = {} # {codigo: BooleanVar}

        self.scroll = ctk.CTkScrollableFrame(
            self, fg_color=COR_FUNDO,
            scrollbar_button_color="#cbd5e1",
            scrollbar_button_hover_color="#94a3b8"
        )
        self.scroll.pack(fill="both", expand=True)

        self._montar_topo()
        self._montar_campos()
        self._montar_lista()
        self._montar_rodape()

        self.recarregar()

    # ============================================================
    # TOPO
    # ============================================================
    def _montar_topo(self):
        topo = ctk.CTkFrame(self.scroll, fg_color="transparent")
        topo.pack(fill="x", padx=PADDING_PADRAO, pady=(PADDING_PADRAO, 12))

        esq = ctk.CTkFrame(topo, fg_color="transparent")
        esq.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(esq, text="📧 Enviar Pedidos",
                     font=FONTE_TITULO, text_color=COR_TEXTO,
                     anchor="w").pack(anchor="w")

        self.lbl_info = ctk.CTkLabel(esq, text="",
                                      font=FONTE_PEQUENA,
                                      text_color=COR_TEXTO_SECUNDARIO,
                                      anchor="w")
        self.lbl_info.pack(anchor="w", pady=(2, 0))

        ctk.CTkButton(topo, text="🔄 Recarregar PDFs", width=150, height=36,
                      corner_radius=8, fg_color=COR_AZUL,
                      hover_color=COR_AZUL_HOVER, font=FONTE_BOTAO,
                      command=self.recarregar).pack(side="right")

    # ============================================================
    # CAMPOS (Assunto / Corpo)
    # ============================================================
    def _montar_campos(self):
        card = ctk.CTkFrame(self.scroll, fg_color=COR_CARD, corner_radius=RAIO_CARD,
                            border_width=1, border_color=COR_BORDA)
        card.pack(fill="x", padx=PADDING_PADRAO, pady=(0, 12))

        corpo = ctk.CTkFrame(card, fg_color="transparent")
        corpo.pack(fill="x", padx=18, pady=16)

        ctk.CTkLabel(corpo, text="Assunto padrão",
                     font=("Segoe UI", 11, "bold"),
                     text_color=COR_TEXTO).pack(anchor="w")

        self.entry_assunto = ctk.CTkEntry(corpo, height=36,
                                           placeholder_text="Pedido de Compra - {nome}")
        self.entry_assunto.insert(0, "Pedido de Compra - Fornecedor {codigo} - {mes}")
        self.entry_assunto.pack(fill="x", pady=(4, 12))

        ctk.CTkLabel(corpo, text="Corpo do e-mail",
                     font=("Segoe UI", 11, "bold"),
                     text_color=COR_TEXTO).pack(anchor="w")

        self.txt_corpo = ctk.CTkTextbox(corpo, height=130, font=("Segoe UI", 12))
        self.txt_corpo.pack(fill="x", pady=(4, 6))

        texto_padrao = (
            "Olá, {nome}!\n\n"
            "Segue em anexo o pedido de compra referente à cotação do mês {mes}.\n\n"
            "Por favor, confirmem o recebimento.\n\n"
            "Atenciosamente,\n"
            "Supermercado Bistecão"
        )
        self.txt_corpo.insert("1.0", texto_padrao)

        ctk.CTkLabel(
            corpo,
            text="Variáveis disponíveis: {codigo} = código, {nome} = nome, {mes} = mês ativo",
            font=FONTE_PEQUENA, text_color=COR_TEXTO_SECUNDARIO
        ).pack(anchor="w")

    # ============================================================
    # LISTA DE FORNECEDORES
    # ============================================================
    def _montar_lista(self):
        self.card_lista = ctk.CTkFrame(self.scroll, fg_color=COR_CARD, corner_radius=RAIO_CARD,
                                        border_width=1, border_color=COR_BORDA)
        self.card_lista.pack(fill="x", padx=PADDING_PADRAO, pady=(0, 12))

        ctk.CTkLabel(self.card_lista, text="🏢 Fornecedores detectados",
                     font=FONTE_CARD_TITULO, text_color=COR_TEXTO,
                     anchor="w").pack(fill="x", padx=18, pady=(14, 8))

        self.frame_lista = ctk.CTkFrame(self.card_lista, fg_color="transparent")
        self.frame_lista.pack(fill="x", padx=18, pady=(0, 16))

    # ============================================================
    # RODAPÉ (Botão Enviar)
    # ============================================================
    def _montar_rodape(self):
        rodape = ctk.CTkFrame(self.scroll, fg_color="transparent")
        rodape.pack(fill="x", padx=PADDING_PADRAO, pady=(0, PADDING_PADRAO))

        self.lbl_status = ctk.CTkLabel(rodape, text="",
                                        font=("Segoe UI", 12, "bold"),
                                        text_color=COR_TEXTO_SECUNDARIO)
        self.lbl_status.pack(side="left")

        self.btn_enviar = ctk.CTkButton(
            rodape, text="🚀  Enviar E-mails Selecionados",
            height=46, corner_radius=8, width=260,
            fg_color=COR_VERDE, hover_color=COR_VERDE_HOVER,
            font=("Segoe UI", 14, "bold"),
            command=self._enviar_todos
        )
        self.btn_enviar.pack(side="right")

        # Barra de progresso (escondida por padrão)
        self.progressbar = ctk.CTkProgressBar(rodape, width=300, height=14)
        self.progressbar.pack(side="right", padx=(0, 16))
        self.progressbar.set(0)
        self.progressbar.pack_forget()

    # ============================================================
    # RECARREGAR
    # ============================================================
    def recarregar(self):
        self.fornecedores = escanear_pdfs_por_fornecedor()
        self.variaveis = {}

        for w in self.frame_lista.winfo_children():
            w.destroy()

        if not self.fornecedores:
            ctk.CTkLabel(self.frame_lista, text="Nenhum PDF encontrado na pasta pedidos/.",
                         font=("Segoe UI", 13), text_color=COR_TEXTO_SECUNDARIO).pack(pady=40)
            self.lbl_info.configure(text="")
            return

        sem_email = sum(1 for f in self.fornecedores.values() if not f["email"])
        com_email = len(self.fornecedores) - sem_email

        self.lbl_info.configure(
            text=f"{len(self.fornecedores)} fornecedores com PDFs ({com_email} com e-mail, {sem_email} sem e-mail)"
        )

        for cod in sorted(self.fornecedores.keys(), key=lambda x: (len(x), x)):
            self._criar_linha_fornecedor(cod, self.fornecedores[cod])

    def _criar_linha_fornecedor(self, cod, info):
        linha = ctk.CTkFrame(self.frame_lista, fg_color="transparent")
        linha.pack(fill="x", pady=3)

        tem_email = bool(info["email"])
        var = ctk.BooleanVar(value=tem_email)
        self.variaveis[cod] = var

        chk = ctk.CTkCheckBox(
            linha, text="", width=24, variable=var,
            checkbox_width=20, checkbox_height=20, corner_radius=4,
            fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER,
            state="normal" if tem_email else "disabled"
        )
        chk.pack(side="left", padx=(0, 8))

        # Código
        ctk.CTkLabel(linha, text=f"{cod}", width=50, anchor="w",
                     font=("Consolas", 11, "bold"),
                     text_color=COR_TEXTO).pack(side="left", padx=(0, 12))

        # Nome
        nome = info["nome_fornecedor"] or "—"
        ctk.CTkLabel(linha, text=nome[:35], width=300, anchor="w",
                     font=("Segoe UI", 11),
                     text_color=COR_TEXTO).pack(side="left", padx=(0, 12))

        # E-mail
        email = info["email"] if tem_email else "⚠ Sem e-mail cadastrado"
        cor_email = COR_TEXTO_SECUNDARIO if tem_email else COR_VERMELHO
        ctk.CTkLabel(linha, text=email, width=280, anchor="w",
                     font=("Segoe UI", 10),
                     text_color=cor_email).pack(side="left", padx=(0, 12))

        # Filiais com PDF
        filiais = sorted({a["filial"] for a in info["anexos"]})
        txt_filial = " + ".join([f"F{f}" for f in filiais])
        ctk.CTkLabel(linha, text=f"📎 {len(info['anexos'])} PDF(s) ({txt_filial})",
                     width=200, anchor="w",
                     font=("Segoe UI", 10),
                     text_color=COR_AZUL).pack(side="left")

    # ============================================================
    # ENVIO
    # ============================================================
    def _enviar_todos(self):
        if self.enviando:
            return

        selecionados = [cod for cod, var in self.variaveis.items() if var.get()]
        if not selecionados:
            messagebox.showwarning("Aviso", "Nenhum fornecedor selecionado.")
            return

        assunto_tpl = self.entry_assunto.get().strip()
        corpo_tpl = self.txt_corpo.get("1.0", "end").strip()

        if not assunto_tpl or not corpo_tpl:
            messagebox.showwarning("Aviso", "Assunto e corpo do e-mail não podem ficar vazios.")
            return

        resp = messagebox.askyesno(
            "Confirmar envio",
            f"Deseja realmente enviar {len(selecionados)} e-mail(s)?"
        )
        if not resp:
            return

        # Prepara dados pra thread
        dados_envio = []
        for cod in selecionados:
            info = self.fornecedores[cod]
            assunto = assunto_tpl.replace("{codigo}", cod) \
                                   .replace("{nome}", info["nome_fornecedor"]) \
                                   .replace("{mes}", self.ano_mes_ativo)
            corpo = corpo_tpl.replace("{codigo}", cod) \
                             .replace("{nome}", info["nome_fornecedor"]) \
                             .replace("{mes}", self.ano_mes_ativo)
            dados_envio.append({
                "codigo": cod,
                "email": info["email"],
                "assunto": assunto,
                "corpo": corpo,
                "anexos": info["anexos"],
            })

        self._executar_envio_thread(dados_envio)

    def _executar_envio_thread(self, dados_envio):
        self.enviando = True
        self.btn_enviar.configure(state="disabled", text="Enviando...")
        self.progressbar.pack(side="right", padx=(0, 16), before=self.btn_enviar)
        self.progressbar.set(0)

        total = len(dados_envio)
        resultados = {"ok": 0, "falhas": []}

        def worker():
            for i, d in enumerate(dados_envio):
                # Atualiza progresso na thread principal (via after)
                self.after(0, lambda i=i, total=total, d=d: self._atualizar_progresso(i, total, d))

                r = enviar_email_pedido(
                    destinatario=d["email"],
                    assunto=d["assunto"],
                    corpo=d["corpo"],
                    anexos=d["anexos"],
                    config=self.app.config,
                )
                if r.get("ok"):
                    resultados["ok"] += 1
                else:
                    resultados["falhas"].append(f"Fornecedor {d['codigo']}: {r.get('erro')}")

            self.after(0, lambda: self._finalizar_envio(resultados))

        t = threading.Thread(target=worker, daemon=True)
        t.start()

    def _atualizar_progresso(self, i, total, dados):
        pct = (i + 1) / total if total > 0 else 0
        self.progressbar.set(pct)
        self.lbl_status.configure(text=f"Enviando {i+1}/{total}: Fornecedor {dados['codigo']}...")

    def _finalizar_envio(self, resultados):
        self.enviando = False
        self.btn_enviar.configure(state="normal", text="🚀  Enviar E-mails Selecionados")
        self.progressbar.pack_forget()

        n_ok = resultados["ok"]
        falhas = resultados["falhas"]

        msg = f"✅ {n_ok} e-mail(s) enviado(s) com sucesso!"
        if falhas:
            msg += f"\n\n⚠️ {len(falhas)} falha(s):\n"
            for f in falhas[:10]:
                msg += f"- {f}\n"
            if len(falhas) > 10:
                msg += f"... e mais {len(falhas) - 10} erro(s)."

        self.lbl_status.configure(
            text=f"Concluído: {n_ok} OK, {len(falhas)} falha(s)",
            text_color=COR_VERDE if not falhas else COR_VERMELHO
        )

        if falhas:
            messagebox.showwarning("Envio concluído com falhas", msg)
        else:
            messagebox.showinfo("Tudo certo!", msg)