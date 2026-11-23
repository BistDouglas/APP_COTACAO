"""
Lógica compartilhada de importação de resposta de fornecedor.
Usada tanto pela tela Fechar Cotação quanto pela tela E-mail.
"""
from pathlib import Path
import customtkinter as ctk
from tkinter import messagebox

from ui_ctk.tema import (
    COR_AZUL, COR_AZUL_HOVER, COR_TEXTO, COR_TEXTO_SECUNDARIO,
    COR_VERMELHO, FONTE_BOTAO,
)

from core.importador_respostas import ler_resposta_fornecedor
from core.cotacao import salvar_respostas
from core.database import conectar


def pedir_codigo_fornecedor(master, total_itens, arquivo, sugestao=""):
    """
    Abre a caixa de diálogo pedindo o código do fornecedor.
    Retorna o código (str) ou None se cancelou.
    """
    resultado = {"codigo": None}

    janela = ctk.CTkToplevel(master)
    janela.title("Qual fornecedor respondeu?")
    janela.geometry("480x320")
    janela.transient(master)
    janela.grab_set()

    ctk.CTkLabel(janela, text="Qual fornecedor respondeu este arquivo?",
                 font=("Segoe UI", 14, "bold")).pack(pady=(20, 5))
    ctk.CTkLabel(janela, text=f"Arquivo: {arquivo}",
                 font=("Segoe UI", 10),
                 text_color=COR_TEXTO_SECUNDARIO).pack()
    ctk.CTkLabel(janela, text=f"Itens com preço: {total_itens}",
                 font=("Segoe UI", 10),
                 text_color=COR_TEXTO_SECUNDARIO).pack()

    ctk.CTkLabel(janela, text="Código do fornecedor:",
                 font=("Segoe UI", 12)).pack(pady=(20, 5))

    var = ctk.StringVar(value=sugestao)
    entrada = ctk.CTkEntry(janela, textvariable=var,
                            font=("Segoe UI", 16),
                            justify="center", width=140, height=42)
    entrada.pack()
    entrada.focus_set()
    entrada.select_range(0, "end")

    lbl_nome = ctk.CTkLabel(janela, text="",
                            font=("Segoe UI", 12, "bold"))
    lbl_nome.pack(pady=(10, 0))

    def buscar_nome(codigo):
        conn = conectar()
        cur = conn.cursor()
        cur.execute("SELECT nome FROM fornecedores WHERE codigo = ? LIMIT 1",
                    (codigo,))
        r = cur.fetchone()
        conn.close()
        return r["nome"] if r else None

    def atualizar_nome(*args):
        cod = var.get().strip()
        if not cod:
            lbl_nome.configure(text="", text_color=COR_TEXTO_SECUNDARIO)
            return
        nome = buscar_nome(cod)
        if nome:
            lbl_nome.configure(text=f"✓ {nome}", text_color="#2E7D32")
        else:
            lbl_nome.configure(text="⚠ Fornecedor não encontrado",
                                text_color=COR_VERMELHO)

    var.trace_add("write", atualizar_nome)
    atualizar_nome()

    def confirmar(_evt=None):
        cod = var.get().strip()
        if not cod:
            messagebox.showwarning("Aviso", "Digite o código do fornecedor.")
            return
        resultado["codigo"] = cod
        janela.destroy()

    def cancelar():
        janela.destroy()

    entrada.bind("<Return>", confirmar)

    botoes = ctk.CTkFrame(janela, fg_color="transparent")
    botoes.pack(pady=20)

    ctk.CTkButton(botoes, text="Confirmar",
                   width=120, height=38, corner_radius=8,
                   fg_color=COR_AZUL, hover_color=COR_AZUL_HOVER,
                   font=FONTE_BOTAO,
                   command=confirmar).pack(side="left", padx=5)

    ctk.CTkButton(botoes, text="Cancelar",
                   width=120, height=38, corner_radius=8,
                   fg_color="#e2e8f0", hover_color="#cbd5e1",
                   text_color=COR_TEXTO,
                   font=FONTE_BOTAO,
                   command=cancelar).pack(side="left", padx=5)

    master.wait_window(janela)
    return resultado["codigo"]


def importar_resposta_com_dialogo(master, caminho: Path, app) -> dict:
    """
    Faz o fluxo completo:
    1. Lê o arquivo (aceita .xlsx, .xls, .ods, .csv)
    2. Abre a caixa de diálogo pedindo o código
    3. Salva no banco pra as 2 filiais

    Retorna {"ok": True/False, "msg": "...", "codigo": "...", "itens": N}
    """
    caminho = Path(caminho)
    ano_mes = app._ano_mes_ativo()

    try:
        dados = ler_resposta_fornecedor(caminho)
    except Exception as e:
        return {"ok": False, "msg": f"Erro ao ler arquivo: {e}"}

    if not dados["itens"]:
        return {
            "ok": False,
            "msg": (f"Nenhum item com preço encontrado no arquivo.\n\n"
                    f"Código lido da célula C3: {dados['codigo_fornecedor_c3']}"),
        }

    codigo_c3 = dados.get("codigo_fornecedor_c3") or ""

    codigo = pedir_codigo_fornecedor(
        master,
        total_itens=dados["total_itens"],
        arquivo=caminho.name,
        sugestao=codigo_c3,
    )
    if not codigo:
        return {"ok": False, "msg": "Cancelado pelo usuário."}

    # Converte códigos de barras em produto_id
    respostas = []
    nao_encontrados = []
    conn = conectar()
    cur = conn.cursor()

    for item in dados["itens"]:
        cur.execute("SELECT id FROM produtos WHERE codigo_barras = ?",
                    (item["codigo_barras"],))
        r = cur.fetchone()
        if r:
            respostas.append({"produto_id": r[0], "preco": item["preco"]})
        else:
            nao_encontrados.append(item["codigo_barras"])

    conn.close()

    if not respostas:
        return {
            "ok": False,
            "msg": (f"Nenhum item reconhecido no cadastro.\n"
                    f"Não encontrados: {len(nao_encontrados)}"),
        }

    try:
        for filial_id in [1, 2]:
            salvar_respostas(
                filial_id=filial_id,
                ano_mes=ano_mes,
                fornecedor_codigo=codigo,
                respostas=respostas,
                arquivo_origem=caminho.name,
            )
    except Exception as e:
        return {"ok": False, "msg": f"Erro ao salvar: {e}"}

    msg = f"Fornecedor {codigo} importado!\n\n"
    msg += f"✓ {len(respostas)} itens salvos"
    if nao_encontrados:
        msg += f"\n⚠ {len(nao_encontrados)} códigos não encontrados"

    return {
        "ok": True,
        "msg": msg,
        "codigo": codigo,
        "itens": len(respostas),
    }