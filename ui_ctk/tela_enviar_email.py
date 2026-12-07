"""
Tela de Envio de E-mail.
Duas abas: Enviar Cotação (Excel Cego) e Enviar Pedidos (PDFs).
Sistema de abas manual para evitar bugs de renderização.
"""
import threading
import customtkinter as ctk
from tkinter import messagebox, filedialog
from datetime import datetime
from pathlib import Path

from ui_ctk.tema import (
    COR_FUNDO, COR_CARD, COR_AZUL, COR_AZUL_HOVER,
    COR_VERDE, COR_VERDE_HOVER,
    COR_VERMELHO, COR_VERMELHO_HOVER,
    COR_TEXTO, COR_TEXTO_SECUNDARIO, COR_BORDA,
    FONTE_TITULO, FONTE_CARD_TITULO, FONTE_BOTAO, FONTE_PEQUENA,
    PADDING_PADRAO, RAIO_CARD,
)
from core.email_sender import (
    listar_emails_fornecedores,
    escanear_pdfs_por_fornecedor,
    enviar_email_pedido,
    enviar_email_cotacao
)
from core.config import carregar_config, salvar_config, RAIZ
from core.util_meses import calcular_ano_mes


class TelaEnviarEmail(ctk.CTkFrame):
    def __init__(self, master, app, **kwargs):
        super().__init__(master, fg_color=COR_FUNDO, **kwargs)
        self.app = app
        self.config_app = app.config_app
        self.ano_mes_ativo = calcular_ano_mes(self.app.config["mes_ativo"])
        
        self.pdfs_fornecedores = {}
        self.variaveis_pedidos = {}
        
        # Variáveis para a aba de cotação
        self.arquivo_cotacao_selecionado = None
        self.variaveis_cotacao = {}

        self._montar_topo()
        self._montar_abas_manuais()
        
    # ============================================================
    # TOPO
    # ============================================================
    def _montar_topo(self):
        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=PADDING_PADRAO, pady=(PADDING_PADRAO, 0))

        ctk.CTkLabel(topo, text="📧 Enviar E-mail", font=FONTE_TITULO, text_color=COR_TEXTO).pack(anchor="w")

        linha_abas = ctk.CTkFrame(self, fg_color="transparent")
        linha_abas.pack(fill="x", padx=PADDING_PADRAO, pady=(10, 0))

        self.btn_aba_cot = ctk.CTkButton(linha_abas, text="📋 Enviar Cotação", width=150, height=36,
                                          fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER, font=FONTE_BOTAO,
                                          command=lambda: self._trocar_aba("cotacao"))
        self.btn_aba_cot.pack(side="left", padx=(0, 5))

        self.btn_aba_ped = ctk.CTkButton(linha_abas, text="📦 Enviar Pedidos", width=150, height=36,
                                          fg_color="#64748b", hover_color="#475569", font=FONTE_BOTAO,
                                          command=lambda: self._trocar_aba("pedidos"))
        self.btn_aba_ped.pack(side="left")

        self.area_conteudo = ctk.CTkFrame(self, fg_color=COR_CARD, corner_radius=12)
        self.area_conteudo.pack(fill="both", expand=True, padx=PADDING_PADRAO, pady=PADDING_PADRAO)

    def _montar_abas_manuais(self):
        self.aba_atual = None
        self._trocar_aba("cotacao")

    def _trocar_aba(self, nome_aba):
        if self.aba_atual == nome_aba:
            return
            
        for w in self.area_conteudo.winfo_children():
            w.destroy()

        self.aba_atual = nome_aba

        if nome_aba == "cotacao":
            self.btn_aba_cot.configure(fg_color=COR_AZUL)
            self.btn_aba_ped.configure(fg_color="#64748b")
            self._montar_aba_cotacao()
        else:
            self.btn_aba_ped.configure(fg_color=COR_AZUL)
            self.btn_aba_cot.configure(fg_color="#64748b")
            self._montar_aba_pedidos()

    # ============================================================
    # ABA 1: ENVIAR COTAÇÃO
    # ============================================================
    def _montar_aba_cotacao(self):
        textos = self.config_app.get("email_textos", {})
        assunto_padrao = textos.get("cotacao_assunto", "Cotação Bistecão - {mes}")
        corpo_padrao = textos.get("cotacao_corpo", "")
        
        # Container com scroll para caber tudo
        scroll = ctk.CTkScrollableFrame(self.area_conteudo, fg_color="transparent")
        scroll.pack(fill="both", expand=True, padx=10, pady=10)
        
        frame = ctk.CTkFrame(scroll, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=10, pady=10)

        # --- CAMPO PARA SELECIONAR O ARQUIVO ---
        ctk.CTkLabel(frame, text="Arquivo da Cotação (Excel Cego)", font=("Segoe UI", 11, "bold"), text_color=COR_TEXTO).pack(anchor="w")
        
        linha_arquivo = ctk.CTkFrame(frame, fg_color="transparent")
        linha_arquivo.pack(fill="x", pady=(4, 12))
        
        self.entry_arquivo_cot = ctk.CTkEntry(linha_arquivo, height=36, placeholder_text="Nenhum arquivo selecionado...")
        self.entry_arquivo_cot.pack(side="left", fill="x", expand=True, padx=(0, 10))
        
        ctk.CTkButton(linha_arquivo, text="📂 Procurar...", width=120, height=36,
                      fg_color="#64748b", hover_color="#475569", font=FONTE_BOTAO,
                      command=self._selecionar_arquivo_cotacao).pack(side="right")

        if self.arquivo_cotacao_selecionado:
            self.entry_arquivo_cot.insert(0, str(self.arquivo_cotacao_selecionado))

        # --- CAMPOS DE TEXTO ---
        ctk.CTkLabel(frame, text="Assunto do E-mail", font=("Segoe UI", 11, "bold"), text_color=COR_TEXTO).pack(anchor="w")
        self.entry_assunto_cot = ctk.CTkEntry(frame, height=36)
        self.entry_assunto_cot.insert(0, assunto_padrao)
        self.entry_assunto_cot.pack(fill="x", pady=(4, 12))

        ctk.CTkLabel(frame, text="Corpo do E-mail", font=("Segoe UI", 11, "bold"), text_color=COR_TEXTO).pack(anchor="w")
        self.txt_corpo_cot = ctk.CTkTextbox(frame, height=120, font=("Segoe UI", 12))
        self.txt_corpo_cot.insert("1.0", corpo_padrao)
        self.txt_corpo_cot.pack(fill="x", pady=(4, 6))

        ctk.CTkLabel(frame, text="Variáveis: {mes} (mês ativo), {nome} (nome do fornecedor)", 
                     font=FONTE_PEQUENA, text_color=COR_TEXTO_SECUNDARIO).pack(anchor="w", pady=(0, 15))

        ctk.CTkButton(frame, text="💾 Salvar Texto no Config", width=200, height=36,
                      fg_color="#64748b", hover_color="#475569", font=FONTE_BOTAO,
                      command=self._salvar_textos_cotacao).pack(anchor="w", pady=(0, 20))

        # --- NOVO: SELEÇÃO DE FORNECEDORES ---
        frame_forns = ctk.CTkFrame(frame, fg_color="transparent")
        frame_forns.pack(fill="x", pady=(0, 15))
        
        ctk.CTkLabel(frame_forns, text="Selecione os Fornecedores que receberão a cotação:", 
                     font=("Segoe UI", 11, "bold"), text_color=COR_TEXTO).pack(anchor="w")
        
        # Botão para marcar/desmarcar todos
        ctk.CTkButton(frame_forns, text="☑ Marcar/Desmarcar Todos", width=200, height=28,
                      fg_color="#64748b", hover_color="#475569", font=("Segoe UI", 11),
                      command=self._toggle_todos_forns_cotacao).pack(anchor="w", pady=(4, 8))

        self.scroll_forns_cot = ctk.CTkScrollableFrame(frame_forns, fg_color="#f8fafc", height=150, corner_radius=8)
        self.scroll_forns_cot.pack(fill="x")
        
        self._carregar_fornecedores_cotacao()

        # --- BOTÃO ENVIAR ---
        self.btn_enviar_cot = ctk.CTkButton(frame, text="🚀 Enviar Cotação para Selecionados", 
                      height=46, corner_radius=8, fg_color=COR_VERDE, hover_color=COR_VERDE_HOVER,
                      font=("Segoe UI", 14, "bold"), command=self._enviar_cotacao)
        self.btn_enviar_cot.pack(fill="x", pady=(15, 0))

        self.lbl_status_cot = ctk.CTkLabel(frame, text="", text_color=COR_TEXTO_SECUNDARIO, font=("Segoe UI", 12))
        self.lbl_status_cot.pack(pady=10)
        self.progressbar_cot = ctk.CTkProgressBar(frame, height=14)
        self.progressbar_cot.set(0)

    def _carregar_fornecedores_cotacao(self):
        # Limpa
        for w in self.scroll_forns_cot.winfo_children():
            w.destroy()
        
        self.variaveis_cotacao = {}
        emails = listar_emails_fornecedores()
        
        if not emails:
            ctk.CTkLabel(self.scroll_forns_cot, text="Nenhum fornecedor cadastrado.", text_color=COR_TEXTO_SECUNDARIO).pack(pady=10)
            return

        # Busca os nomes dos fornecedores no banco
        from core.database import conectar
        nomes = {}
        try:
            conn = conectar()
            cur = conn.cursor()
            cur.execute("SELECT codigo, nome FROM fornecedores")
            nomes = {r["codigo"]: (r["nome"] or "") for r in cur.fetchall()}
            conn.close()
        except Exception:
            pass

        for cod, email in emails.items():
            var = ctk.BooleanVar(value=True) # Começa marcado por padrão
            self.variaveis_cotacao[cod] = var
            
            linha = ctk.CTkFrame(self.scroll_forns_cot, fg_color="transparent")
            linha.pack(fill="x", pady=1)
            
            chk = ctk.CTkCheckBox(linha, text="", variable=var, width=24)
            chk.pack(side="left", padx=(5, 5))
            
            nome = nomes.get(cod, "Desconhecido")
            ctk.CTkLabel(linha, text=f"Cód {cod} - {nome[:30]}", 
                         text_color=COR_TEXTO, width=250, anchor="w").pack(side="left", padx=(0, 10))
            
            ctk.CTkLabel(linha, text=email, 
                         text_color=COR_TEXTO_SECUNDARIO, anchor="w").pack(side="left")

    def _toggle_todos_forns_cotacao(self):
        if not self.variaveis_cotacao: return
        
        # Se todos estão marcados, desmarca todos. Se não, marca todos.
        todos_marcados = all(var.get() for var in self.variaveis_cotacao.values())
        novo_estado = not todos_marcados
        
        for var in self.variaveis_cotacao.values():
            var.set(novo_estado)

    def _selecionar_arquivo_cotacao(self):
        from core.excel_cotacao import PASTA_TRABALHO
        caminho = filedialog.askopenfilename(
            title="Selecione o Excel Cego para enviar",
            initialdir=PASTA_TRABALHO,
            filetypes=[("Planilhas Excel", "*.xlsx *.xls"), ("Todos os arquivos", "*.*")]
        )
        if caminho:
            self.arquivo_cotacao_selecionado = Path(caminho)
            self.entry_arquivo_cot.delete(0, "end")
            self.entry_arquivo_cot.insert(0, caminho)

    def _salvar_textos_cotacao(self):
        assunto = self.entry_assunto_cot.get().strip()
        corpo = self.txt_corpo_cot.get("1.0", "end-1c").strip()
        
        self.config_app.setdefault("email_textos", {})
        self.config_app["email_textos"]["cotacao_assunto"] = assunto
        self.config_app["email_textos"]["cotacao_corpo"] = corpo
        
        try:
            salvar_config(self.config_app)
            messagebox.showinfo("Salvo", "Texto da cotação salvo com sucesso!")
        except Exception as e:
            messagebox.showerror("Erro", str(e))

    def _enviar_cotacao(self):
        caminho_digitado = self.entry_arquivo_cot.get().strip()
        
        if not caminho_digitado:
            messagebox.showwarning("Aviso", "Você precisa selecionar o arquivo da cotação clicando em 'Procurar...'.")
            return

        arquivo_cego = Path(caminho_digitado)
        
        if not arquivo_cego.exists():
            messagebox.showwarning("Aviso", f"O arquivo selecionado não foi encontrado:\n{arquivo_cego}")
            return

        # Pega apenas os fornecedores que estão com o check marcado
        selecionados = [cod for cod, var in self.variaveis_cotacao.items() if var.get()]
        
        if not selecionados:
            messagebox.showwarning("Aviso", "Nenhum fornecedor selecionado para receber a cotação.")
            return
            
        emails = listar_emails_fornecedores()

        resp = messagebox.askyesno("Confirmar", f"Deseja enviar o arquivo '{arquivo_cego.name}' para {len(selecionados)} fornecedores?")
        if not resp:
            return

        assunto = self.entry_assunto_cot.get().strip()
        corpo = self.txt_corpo_cot.get("1.0", "end-1c").strip()
        
        self.btn_enviar_cot.configure(state="disabled", text="Enviando...")
        self.progressbar_cot.pack(pady=10, fill="x")
        self.progressbar_cot.set(0)
        
        total = len(selecionados)
        sucessos = 0
        falhas = []

        def worker():
            nonlocal sucessos
            for i, cod in enumerate(selecionados):
                email = emails.get(cod)
                if not email:
                    continue
                    
                assunto_env = assunto.replace("{mes}", self.ano_mes_ativo)
                corpo_env = corpo.replace("{mes}", self.ano_mes_ativo).replace("{nome}", f"Fornecedor {cod}")
                
                resultado = enviar_email_cotacao(
                    destinatario=email,
                    assunto=assunto_env,
                    corpo=corpo_env,
                    anexos=[arquivo_cego],
                    config=self.config_app
                )
                
                if resultado.get("ok"):
                    sucessos += 1
                else:
                    falhas.append(f"Cód {cod}: {resultado.get('erro')}")
                
                pct = (i + 1) / total
                self.after(0, lambda p=pct, c=cod: self._atualizar_progresso_cot(p, c, total))
            
            self.after(0, lambda: self._finalizar_cotacao(sucessos, falhas))

        threading.Thread(target=worker, daemon=True).start()

    def _atualizar_progresso_cot(self, pct, cod, total):
        self.progressbar_cot.set(pct)
        self.lbl_status_cot.configure(text=f"Enviando {int(pct*total)}/{total} - Fornecedor {cod}")

    def _finalizar_cotacao(self, ok, falhas):
        self.btn_enviar_cot.configure(state="normal", text="🚀 Enviar Cotação para Selecionados")
        self.lbl_status_cot.configure(text=f"Concluído: {ok} enviados, {len(falhas)} falhas.")
        if falhas:
            messagebox.showwarning("Aviso", "Falhas no envio:\n" + "\n".join(falhas[:5]))
        else:
            messagebox.showinfo("Sucesso", f"{ok} cotações enviadas!")

    # ============================================================
    # ABA 2: ENVIAR PEDIDOS
    # ============================================================
    # ... O restante do código da aba de pedidos continua igual ...
    def _montar_aba_pedidos(self):
        textos = self.config_app.get("email_textos", {})
        assunto_padrao = textos.get("pedido_assunto", "Pedido - {codigo} - {mes}")
        corpo_padrao = textos.get("pedido_corpo", "")
        
        frame = ctk.CTkFrame(self.area_conteudo, fg_color="transparent")
        frame.pack(fill="both", expand=True, padx=20, pady=20)

        ctk.CTkLabel(frame, text="Assunto do E-mail", font=("Segoe UI", 11, "bold"), text_color=COR_TEXTO).pack(anchor="w")
        self.entry_assunto_ped = ctk.CTkEntry(frame, height=36)
        self.entry_assunto_ped.insert(0, assunto_padrao)
        self.entry_assunto_ped.pack(fill="x", pady=(4, 12))

        ctk.CTkLabel(frame, text="Corpo do E-mail", font=("Segoe UI", 11, "bold"), text_color=COR_TEXTO).pack(anchor="w")
        self.txt_corpo_ped = ctk.CTkTextbox(frame, height=150, font=("Segoe UI", 12))
        self.txt_corpo_ped.insert("1.0", corpo_padrao)
        self.txt_corpo_ped.pack(fill="x", pady=(4, 6))

        ctk.CTkLabel(frame, text="Variáveis: {codigo}, {mes}, {nome}", 
                     font=FONTE_PEQUENA, text_color=COR_TEXTO_SECUNDARIO).pack(anchor="w", pady=(0, 15))

        ctk.CTkButton(frame, text="💾 Salvar Texto no Config", width=200, height=36,
                      fg_color="#64748b", hover_color="#475569", font=FONTE_BOTAO,
                      command=self._salvar_textos_pedido).pack(anchor="w", pady=(0, 20))

        linha_lista = ctk.CTkFrame(frame, fg_color="transparent")
        linha_lista.pack(fill="x", pady=(0, 5))
        
        ctk.CTkLabel(linha_lista, text="Fornecedores com Pedidos Gerados", font=("Segoe UI", 12, "bold"), text_color=COR_TEXTO).pack(side="left")
        
        ctk.CTkButton(linha_lista, text="🔄 Atualizar Lista", width=120, height=28, corner_radius=6,
                      fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER, font=("Segoe UI", 11, "bold"),
                      command=self._recarregar_lista_pdfs).pack(side="right")

        self.scroll_ped = ctk.CTkScrollableFrame(frame, fg_color="transparent", height=150)
        self.scroll_ped.pack(fill="x", pady=(4, 15))

        self.btn_enviar_ped = ctk.CTkButton(frame, text="🚀 Enviar Pedidos Selecionados", 
                      height=46, corner_radius=8, fg_color=COR_VERDE, hover_color=COR_VERDE_HOVER,
                      font=("Segoe UI", 14, "bold"), command=self._enviar_pedidos)
        self.btn_enviar_ped.pack(fill="x")
        
        self.lbl_status_ped = ctk.CTkLabel(frame, text="", text_color=COR_TEXTO_SECUNDARIO, font=("Segoe UI", 12))
        self.lbl_status_ped.pack(pady=10)
        self.progressbar_ped = ctk.CTkProgressBar(frame, height=14)
        self.progressbar_ped.set(0)

        self._recarregar_lista_pdfs()

    def _salvar_textos_pedido(self):
        assunto = self.entry_assunto_ped.get().strip()
        corpo = self.txt_corpo_ped.get("1.0", "end-1c").strip()
        
        self.config_app.setdefault("email_textos", {})
        self.config_app["email_textos"]["pedido_assunto"] = assunto
        self.config_app["email_textos"]["pedido_corpo"] = corpo
        
        try:
            salvar_config(self.config_app)
            messagebox.showinfo("Salvo", "Texto do pedido salvo com sucesso!")
        except Exception as e:
            messagebox.showerror("Erro", str(e))

    def _recarregar_lista_pdfs(self):
        for w in self.scroll_ped.winfo_children():
            w.destroy()
        
        self.pdfs_fornecedores = escanear_pdfs_por_fornecedor()
        self.variaveis_pedidos = {}

        if not self.pdfs_fornecedores:
            ctk.CTkLabel(self.scroll_ped, text="Nenhum PDF encontrado na pasta pedidos/.", text_color=COR_TEXTO_SECUNDARIO).pack(pady=20)
            return

        for cod, info in self.pdfs_fornecedores.items():
            tem_email = bool(info["email"])
            var = ctk.BooleanVar(value=tem_email)
            self.variaveis_pedidos[cod] = var
            
            linha = ctk.CTkFrame(self.scroll_ped, fg_color="transparent")
            linha.pack(fill="x", pady=2)
            
            chk = ctk.CTkCheckBox(linha, text="", variable=var, width=24, state="normal" if tem_email else "disabled")
            chk.pack(side="left", padx=(0, 8))
            
            ctk.CTkLabel(linha, text=f"Cód {cod} - {info['nome_fornecedor'] or 'Desconhecido'}", 
                         text_color=COR_TEXTO, width=250, anchor="w").pack(side="left", padx=(0, 10))
            
            ctk.CTkLabel(linha, text=info["email"] or "Sem e-mail", 
                         text_color=COR_TEXTO_SECUNDARIO if tem_email else COR_VERMELHO, 
                         anchor="w").pack(side="left")

    def _enviar_pedidos(self):
        if not self.pdfs_fornecedores:
            return
            
        selecionados = [cod for cod, var in self.variaveis_pedidos.items() if var.get()]
        if not selecionados:
            messagebox.showwarning("Aviso", "Nenhum fornecedor selecionado.")
            return

        assunto = self.entry_assunto_ped.get().strip()
        corpo = self.txt_corpo_ped.get("1.0", "end-1c").strip()

        self.btn_enviar_ped.configure(state="disabled", text="Enviando...")
        self.progressbar_ped.pack(pady=10, fill="x")
        self.progressbar_ped.set(0)

        total = len(selecionados)
        sucessos = 0
        falhas = []

        def worker():
            nonlocal sucessos
            for i, cod in enumerate(selecionados):
                info = self.pdfs_fornecedores[cod]
                
                assunto_env = assunto.replace("{codigo}", cod).replace("{mes}", self.ano_mes_ativo).replace("{nome}", info['nome_fornecedor'] or "Fornecedor")
                corpo_env = corpo.replace("{codigo}", cod).replace("{mes}", self.ano_mes_ativo).replace("{nome}", info['nome_fornecedor'] or "Fornecedor")
                
                resultado = enviar_email_pedido(
                    destinatario=info["email"],
                    assunto=assunto_env,
                    corpo=corpo_env,
                    anexos=info["anexos"],
                    config=self.config_app
                )
                
                if resultado.get("ok"):
                    sucessos += 1
                else:
                    falhas.append(f"Cód {cod}: {resultado.get('erro')}")
                
                pct = (i + 1) / total
                self.after(0, lambda p=pct, c=cod: self._atualizar_progresso_ped(p, c, total))
            
            self.after(0, lambda: self._finalizar_pedidos(sucessos, falhas))

        threading.Thread(target=worker, daemon=True).start()

    def _atualizar_progresso_ped(self, pct, cod, total):
        self.progressbar_ped.set(pct)
        self.lbl_status_ped.configure(text=f"Enviando {int(pct*total)}/{total} - Fornecedor {cod}")

    def _finalizar_pedidos(self, ok, falhas):
        self.btn_enviar_ped.configure(state="normal", text="🚀 Enviar Pedidos Selecionados")
        self.lbl_status_ped.configure(text=f"Concluído: {ok} enviados, {len(falhas)} falhas.")
        if falhas:
            messagebox.showwarning("Aviso", "Falhas no envio:\n" + "\n".join(falhas[:5]))
        else:
            messagebox.showinfo("Sucesso", f"{ok} pedidos enviados!")