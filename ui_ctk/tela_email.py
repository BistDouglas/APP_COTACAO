"""
Tela de E-mail — Caixa de entrada integrada.
Lista e-mails com anexo, permite baixar e importar.
"""
import customtkinter as ctk
import json
import os
import subprocess
import sys
import threading
from datetime import datetime
from pathlib import Path
from tkinter import messagebox

from ui_ctk.tema import (
    COR_FUNDO, COR_CARD, COR_BORDA, COR_TEXTO, COR_TEXTO_SECUNDARIO,
    COR_AZUL, COR_AZUL_HOVER, COR_VERDE, COR_VERDE_HOVER,
    COR_LARANJA, COR_LARANJA_HOVER, COR_VERMELHO, COR_VERMELHO_HOVER,
    FONTE_TITULO, FONTE_SUBTITULO, FONTE_PADRAO, FONTE_PEQUENA,
    FONTE_CARD_TITULO, FONTE_BOTAO, RAIO_CARD, PADDING_PADRAO,
)
from core.email_gmail import listar_emails_para_cotacao, baixar_anexo
from core.config import carregar_config, caminho_pasta_anexos
from core.importar_resposta_ui import importar_resposta_com_dialogo


class TelaEmail(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=COR_FUNDO, corner_radius=0, **kwargs)
        self.app = app
        self.config_app = app.config_app

        self.emails = []
        self.email_widgets = []

        # Histórico de downloads (por uid:anexo)
        self.historico = self._carregar_historico()

        self._montar_topo()
        self._montar_filtros()
        self._montar_lista()

        self.after(150, self._carregar)

    # --------------------------------------------------------
    # HISTÓRICO DE DOWNLOADS
    # --------------------------------------------------------
    def _caminho_historico(self) -> Path:
        pasta = caminho_pasta_anexos(self.config_app)
        pasta.mkdir(parents=True, exist_ok=True)
        return pasta / ".historico_downloads.json"

    def _carregar_historico(self) -> dict:
        try:
            caminho = self._caminho_historico()
            if caminho.exists():
                with open(caminho, "r", encoding="utf-8") as f:
                    return json.load(f)
        except Exception:
            pass
        return {}

    def _salvar_historico(self):
        try:
            caminho = self._caminho_historico()
            with open(caminho, "w", encoding="utf-8") as f:
                json.dump(self.historico, f, indent=2, ensure_ascii=False)
        except Exception:
            pass

    def _chave_historico(self, uid, nome):
        return f"{uid}:{nome}"

    def _registrar_download(self, uid, nome, arquivo_salvo):
        chave = self._chave_historico(uid, nome)
        reg = self.historico.get(chave, {"baixado_vezes": 0})
        reg["baixado_vezes"] = reg.get("baixado_vezes", 0) + 1
        reg["ultima_data"] = datetime.now().strftime("%d/%m/%Y %H:%M")
        reg["arquivo_salvo"] = str(arquivo_salvo)
        self.historico[chave] = reg
        self._salvar_historico()

    def _info_download(self, uid, nome):
        chave = self._chave_historico(uid, nome)
        return self.historico.get(chave)

    # --------------------------------------------------------
    # TOPO
    # --------------------------------------------------------
    def _montar_topo(self):
        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=PADDING_PADRAO, pady=(PADDING_PADRAO, 10))

        esq = ctk.CTkFrame(topo, fg_color="transparent")
        esq.pack(side="left", fill="x", expand=True)

        ctk.CTkLabel(esq, text="📬 Caixa de Entrada — Cotações",
                     font=FONTE_TITULO, text_color=COR_TEXTO,
                     anchor="w").pack(anchor="w")
        ctk.CTkLabel(esq,
                     text="Últimos 5 dias · qualquer tipo de anexo.",
                     font=FONTE_SUBTITULO, text_color=COR_TEXTO_SECUNDARIO,
                     anchor="w").pack(anchor="w", pady=(2, 0))

        dir_ = ctk.CTkFrame(topo, fg_color="transparent")
        dir_.pack(side="right")

        ctk.CTkButton(dir_, text="📂 Abrir pasta", width=130,
                      font=FONTE_BOTAO, fg_color="#64748b",
                      hover_color="#475569",
                      command=self._abrir_pasta).pack(side="left", padx=(0, 8))

        ctk.CTkButton(dir_, text="🧹 Limpar cache", width=130,
                      font=FONTE_BOTAO, fg_color="#64748b",
                      hover_color="#475569",
                      command=self._limpar_cache).pack(side="left", padx=(0, 8))

        ctk.CTkButton(dir_, text="🔄 Atualizar", width=120,
                      font=FONTE_BOTAO, fg_color=COR_AZUL,
                      hover_color=COR_AZUL_HOVER,
                      command=self._carregar).pack(side="left", padx=(0, 8))

        ctk.CTkButton(dir_, text="⚙️ Testar", width=100,
                      font=FONTE_BOTAO, fg_color="#64748b",
                      hover_color="#475569",
                      command=self._testar_conexao).pack(side="left")

    def _abrir_pasta(self):
        pasta = caminho_pasta_anexos(self.config_app)
        pasta.mkdir(parents=True, exist_ok=True)
        try:
            if sys.platform == "win32":
                os.startfile(pasta)
            elif sys.platform == "darwin":
                subprocess.Popen(["open", str(pasta)])
            else:
                subprocess.Popen(["xdg-open", str(pasta)])
        except Exception as e:
            messagebox.showerror("Erro", str(e))

    # --------------------------------------------------------
    # FILTROS
    # --------------------------------------------------------
    def _montar_filtros(self):
        card = ctk.CTkFrame(self, fg_color=COR_CARD, corner_radius=RAIO_CARD,
                            border_width=1, border_color=COR_BORDA)
        card.pack(fill="x", padx=PADDING_PADRAO, pady=(0, 10))

        linha = ctk.CTkFrame(card, fg_color="transparent")
        linha.pack(fill="x", padx=18, pady=12)

        self.var_so_anexo = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(
            linha, text="Só com anexo",
            variable=self.var_so_anexo,
            font=FONTE_PADRAO,
            checkbox_width=20, checkbox_height=20,
            corner_radius=4,
            fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER,
            command=self._carregar
        ).pack(side="left", padx=(0, 20))

        ctk.CTkLabel(linha, text="Buscar:",
                     font=FONTE_PADRAO,
                     text_color=COR_TEXTO_SECUNDARIO).pack(side="left", padx=(0, 6))

        self.var_busca = ctk.StringVar()
        self.entrada_busca = ctk.CTkEntry(
            linha, textvariable=self.var_busca,
            placeholder_text="remetente ou assunto...",
            width=320, height=32
        )
        self.entrada_busca.pack(side="left", padx=(0, 12))
        self.entrada_busca.bind("<Return>", lambda e: self._aplicar_busca())

        ctk.CTkButton(linha, text="🔍 Buscar", width=100, height=32,
                      font=FONTE_BOTAO, fg_color=COR_AZUL,
                      hover_color=COR_AZUL_HOVER,
                      command=self._aplicar_busca).pack(side="left", padx=(0, 8))

        ctk.CTkButton(linha, text="♻ Limpar", width=100, height=32,
                      font=FONTE_BOTAO, fg_color="#e2e8f0",
                      hover_color="#cbd5e1", text_color=COR_TEXTO,
                      command=self._limpar_busca).pack(side="left")

    def _aplicar_busca(self):
        termo = self.var_busca.get().strip().lower()
        for w in self.email_widgets:
            w.destroy()
        self.email_widgets = []
        if not termo:
            self._renderizar_lista()
            return
        for email in self.emails:
            if (termo in email["remetente_nome"].lower() or
                termo in email["remetente_email"].lower() or
                termo in email["assunto"].lower()):
                self._criar_linha_email(email)

    def _limpar_busca(self):
        self.var_busca.set("")
        self._renderizar_lista()

    # --------------------------------------------------------
    # LISTA
    # --------------------------------------------------------
    def _montar_lista(self):
        self.card_lista = ctk.CTkFrame(self, fg_color=COR_CARD,
                                        corner_radius=RAIO_CARD,
                                        border_width=1, border_color=COR_BORDA)
        self.card_lista.pack(fill="both", expand=True,
                              padx=PADDING_PADRAO, pady=(0, PADDING_PADRAO))

        header = ctk.CTkFrame(self.card_lista, fg_color="transparent")
        header.pack(fill="x", padx=18, pady=(14, 6))

        ctk.CTkLabel(header, text="E-mails",
                     font=FONTE_CARD_TITULO, text_color=COR_TEXTO,
                     anchor="w").pack(side="left")

        self.lbl_info = ctk.CTkLabel(header, text="",
                                      font=FONTE_PEQUENA,
                                      text_color=COR_TEXTO_SECUNDARIO)
        self.lbl_info.pack(side="right")

        self.scroll = ctk.CTkScrollableFrame(
            self.card_lista, fg_color="transparent",
            scrollbar_button_color="#cbd5e1",
            scrollbar_button_hover_color="#94a3b8"
        )
        self.scroll.pack(fill="both", expand=True, padx=6, pady=(0, 12))

    def _renderizar_lista(self):
        for w in self.email_widgets:
            w.destroy()
        self.email_widgets = []

        if not self.emails:
            vazio = ctk.CTkLabel(
                self.scroll,
                text="Nenhum e-mail encontrado.\n\nClique em 🔄 Atualizar para buscar.",
                font=FONTE_PADRAO,
                text_color=COR_TEXTO_SECUNDARIO,
                justify="center"
            )
            vazio.pack(pady=40)
            self.email_widgets.append(vazio)
            return

        for email in self.emails:
            self._criar_linha_email(email)
    def _limpar_cache(self):
        resp = messagebox.askyesno(
            "Limpar cache",
            "Isso apaga o cache local de e-mails.\n\n"
            "A próxima atualização vai baixar tudo de novo (mais lento).\n\n"
            "Continuar?"
        )
        if not resp:
            return
        from core.email_gmail import limpar_cache
        limpar_cache(self.config_app)
        messagebox.showinfo("OK", "Cache limpo. Clique em 🔄 Atualizar.")
    def _criar_linha_email(self, email: dict):
        tem_anexo = email.get("tem_anexo", False)
        linha = ctk.CTkFrame(self.scroll, fg_color="#f8fafc",
                              corner_radius=8, border_width=1,
                              border_color=COR_BORDA)
        linha.pack(fill="x", pady=4, padx=4)
        self.email_widgets.append(linha)

        top = ctk.CTkFrame(linha, fg_color="transparent")
        top.pack(fill="x", padx=14, pady=(10, 4))

        icone = "📎" if tem_anexo else "✉️"
        ctk.CTkLabel(top, text=icone, font=("Segoe UI", 16),
                     text_color=COR_AZUL if tem_anexo else COR_TEXTO_SECUNDARIO
                     ).pack(side="left")

        info_rem = ctk.CTkFrame(top, fg_color="transparent")
        info_rem.pack(side="left", padx=(8, 0))

        nome = email.get("remetente_nome") or email.get("remetente_email") or "?"
        ctk.CTkLabel(info_rem, text=nome,
                     font=("Segoe UI", 12, "bold"),
                     text_color=COR_TEXTO, anchor="w"
                     ).pack(anchor="w")

        ctk.CTkLabel(info_rem,
                     text=email.get("remetente_email", ""),
                     font=("Segoe UI", 10),
                     text_color=COR_TEXTO_SECUNDARIO,
                     anchor="w").pack(anchor="w", pady=(0, 2))

        ctk.CTkLabel(top, text=email.get("data", ""),
                     font=FONTE_PEQUENA,
                     text_color=COR_TEXTO_SECUNDARIO
                     ).pack(side="right", anchor="n")

        ctk.CTkLabel(linha, text=email.get("assunto", "") or "(sem assunto)",
                     font=FONTE_PADRAO,
                     text_color=COR_TEXTO_SECUNDARIO,
                     anchor="w", justify="left"
                     ).pack(fill="x", padx=14, pady=(0, 6))

        if tem_anexo:
            for anexo in email.get("anexos", []):
                self._criar_bloco_anexo(linha, email, anexo)
        else:
            ctk.CTkLabel(linha, text="(sem anexo)",
                         font=FONTE_PEQUENA,
                         text_color=COR_TEXTO_SECUNDARIO,
                         anchor="w"
                         ).pack(fill="x", padx=14, pady=(0, 10))

    def _criar_bloco_anexo(self, parent, email, anexo):
        bloco = ctk.CTkFrame(parent, fg_color="#e0e7ff",
                              corner_radius=6)
        bloco.pack(fill="x", padx=14, pady=(0, 10))

        esq = ctk.CTkFrame(bloco, fg_color="transparent")
        esq.pack(side="left", fill="x", expand=True, padx=10, pady=8)

        ctk.CTkLabel(
            esq,
            text=f"📄 {anexo['nome']}  ({self._fmt_tamanho(anexo['tamanho'])})",
            font=("Consolas", 11),
            text_color="#1e40af",
            anchor="w"
        ).pack(anchor="w")

        # Badge de download
        info = self._info_download(email["uid"], anexo["nome"])
        if info:
            vezes = info.get("baixado_vezes", 0)
            data = info.get("ultima_data", "")
            texto = f"✅ Baixado {vezes}x · último: {data}" if vezes > 1 \
                    else f"✅ Baixado · {data}"
            ctk.CTkLabel(
                esq, text=texto,
                font=("Segoe UI", 9),
                text_color="#2E7D32",
                anchor="w"
            ).pack(anchor="w", pady=(2, 0))

        ctk.CTkButton(
            bloco, text="📥 Importar",
            width=110, height=28, corner_radius=6,
            font=("Segoe UI", 11, "bold"),
            fg_color=COR_VERDE, hover_color=COR_VERDE_HOVER,
            command=lambda u=email["uid"], n=anexo["nome"]: self._importar_anexo(u, n)
        ).pack(side="right", padx=(0, 6), pady=6)

        ctk.CTkButton(
            bloco, text="⬇️ Baixar",
            width=90, height=28, corner_radius=6,
            font=("Segoe UI", 11, "bold"),
            fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER,
            command=lambda u=email["uid"], n=anexo["nome"]: self._baixar_anexo(u, n)
        ).pack(side="right", padx=(0, 6), pady=6)

    @staticmethod
    def _fmt_tamanho(bytes_: int) -> str:
        if not bytes_:
            return "0 B"
        for unidade in ["B", "KB", "MB"]:
            if bytes_ < 1024:
                return f"{bytes_:.0f} {unidade}"
            bytes_ /= 1024
        return f"{bytes_:.1f} GB"

    # --------------------------------------------------------
    # CARREGAR
    # --------------------------------------------------------
    def _carregar(self):
        self.lbl_info.configure(text="Carregando...", text_color=COR_AZUL)
        for w in self.email_widgets:
            w.destroy()
        self.email_widgets = []

        def worker():
            try:
                so_anexo = self.var_so_anexo.get()
                emails = listar_emails_para_cotacao(
                    config=self.config_app,
                    apenas_com_anexo=so_anexo,
                    limite=500,
                    dias=5,
                )
                self.after(0, lambda: self._on_carregado(emails))
            except Exception as e:
                self.after(0, lambda: self._on_erro(e))

        threading.Thread(target=worker, daemon=True).start()

    def _on_carregado(self, emails):
        self.emails = emails
        self._renderizar_lista()
        self.lbl_info.configure(
            text=f"{len(emails)} e-mail(s)",
            text_color=COR_TEXTO_SECUNDARIO
        )

    def _on_erro(self, e):
        self.lbl_info.configure(text="Erro", text_color=COR_VERMELHO)
        messagebox.showerror("Erro", str(e))

    # --------------------------------------------------------
    # AÇÕES
    # --------------------------------------------------------
    def _baixar_anexo(self, uid, nome):
        try:
            caminho = baixar_anexo(uid, nome, self.config_app)
            self._registrar_download(uid, nome, caminho)
            messagebox.showinfo("Baixado!", f"Anexo salvo em:\n{caminho}")
            self._renderizar_lista()  # atualiza badge
        except Exception as e:
            messagebox.showerror("Erro ao baixar", str(e))

    def _importar_anexo(self, uid, nome):
        resp = messagebox.askyesno(
            "Importar anexo",
            f"Baixar e importar '{nome}' agora?\n\n"
            "Vai abrir a caixa pra confirmar o código do fornecedor."
        )
        if not resp:
            return

        self.lbl_info.configure(text="Importando...", text_color=COR_AZUL)

        def worker():
            try:
                # 1. Baixa
                caminho = baixar_anexo(uid, nome, self.config_app)
                self._registrar_download(uid, nome, caminho)

                # 2. Chama o fluxo compartilhado (com diálogo)
                self.after(0, lambda: self._abrir_dialogo_importacao(caminho))

            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Erro", str(e)))
                self.after(0, lambda: self.lbl_info.configure(
                    text="Erro", text_color=COR_VERMELHO))

        threading.Thread(target=worker, daemon=True).start()

    def _abrir_dialogo_importacao(self, caminho):
        """Roda na thread principal (precisa ser, por causa do diálogo Tk)."""
        try:
            resultado = importar_resposta_com_dialogo(self, caminho, self.app)
            if resultado.get("ok"):
                messagebox.showinfo("OK", resultado["msg"])
                self.lbl_info.configure(text="Importado", text_color=COR_VERDE)
                self._renderizar_lista()
            else:
                messagebox.showwarning("Aviso", resultado.get("msg", "Falha."))
                self.lbl_info.configure(text="", text_color=COR_TEXTO_SECUNDARIO)
        except Exception as e:
            messagebox.showerror("Erro", str(e))
            self.lbl_info.configure(text="Erro", text_color=COR_VERMELHO)

    def _testar_conexao(self):
        from core.email_gmail import testar_conexao
        resultado = testar_conexao(self.config_app)
        if resultado.get("ok"):
            messagebox.showinfo("Conexão OK",
                f"✅ Conectado ao Gmail!\n\n"
                f"Total de e-mails na caixa: {resultado['total_emails']}")
        else:
            messagebox.showerror("Falha na conexão",
                f"❌ {resultado.get('erro', 'Erro desconhecido')}")