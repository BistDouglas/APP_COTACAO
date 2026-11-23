"""
Gera e importa o arquivo COMPRADOS.xlsx (CP).
O CP é compartilhado entre todos os PCs pra marcar o que já foi comprado.

Ao importar, também popula cotacao_respostas e cotacao_itens,
pra que a aba Análise funcione em todos os PCs.
"""
from datetime import date, datetime
from pathlib import Path

import openpyxl
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side

from core.config import caminho_pasta_cp, carregar_config
from core.database import conectar


NOME_ARQUIVO = "COMPRADOS.xlsx"


# ============================================================
# GERAR CP
# ============================================================

def gerar_cp(ano_mes: str, pedidos: dict, config: dict = None) -> Path:
    """
    Gera o COMPRADOS.xlsx a partir da estrutura de pedidos
    (mesma retornada por listar_pedidos_por_fornecedor).

    Salva em dados_entrada/CP/COMPRADOS.xlsx.
    Retorna o Path do arquivo.
    """
    if config is None:
        config = carregar_config()

    pasta = caminho_pasta_cp(config)
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / NOME_ARQUIVO

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "COMPRADOS"

    cabecalho = [
        "FILIAL", "CODIGO_INTERNO", "CODIGO_BARRAS", "DESCRICAO",
        "QTD_COMPRADA", "PRECO_UNITARIO", "FORNECEDOR",
        "DATA_PEDIDO", "ANO_MES"
    ]
    ws.append(cabecalho)

    fill_head = PatternFill("solid", fgColor="1E40AF")
    fonte_head = Font(bold=True, color="FFFFFF", size=11)
    align_head = Alignment(horizontal="center", vertical="center")
    borda = Border(*[Side(style="thin", color="94A3B8")] * 4)

    for col, _ in enumerate(cabecalho, 1):
        cel = ws.cell(row=1, column=col)
        cel.fill = fill_head
        cel.font = fonte_head
        cel.alignment = align_head
        cel.border = borda

    data_hoje = date.today().isoformat()
    linhas = 0

    for cod_forn, d in pedidos.items():
        for filial_numero, chave in ((1, "filial_1"), (2, "filial_2")):
            for item in d.get(chave, []):
                qtd = item.get("qtd") or 0
                if qtd <= 0:
                    continue

                ws.append([
                    filial_numero,
                    item.get("codigo_interno", ""),
                    item.get("codigo_barras", ""),
                    item.get("descricao", ""),
                    float(qtd),
                    float(item.get("preco") or 0),
                    str(cod_forn),
                    data_hoje,
                    ano_mes,
                ])
                linhas += 1

    larguras = {
        "A": 8, "B": 16, "C": 18, "D": 45,
        "E": 14, "F": 15, "G": 12, "H": 14, "I": 12,
    }
    for col, w in larguras.items():
        ws.column_dimensions[col].width = w

    for row in range(2, linhas + 2):
        cel = ws.cell(row=row, column=6)
        cel.number_format = '"R$" #,##0.00'
        cel.alignment = Alignment(horizontal="right")

    ws.freeze_panes = "A2"

    wb.save(caminho)
    return caminho


# ============================================================
# IMPORTAR CP (agora também popula cotação)
# ============================================================

def importar_cp(config: dict = None) -> dict:
    """
    Lê o COMPRADOS.xlsx e grava:
    - produtos_comprados  (bloqueia a sugestão)
    - cotacao_respostas   (preços + fornecedor)
    - cotacao_itens       (qtd_comprador)
    """
    if config is None:
        config = carregar_config()

    pasta = caminho_pasta_cp(config)
    caminho = pasta / NOME_ARQUIVO

    stats = {
        "arquivo": NOME_ARQUIVO,
        "ano_mes": None,
        "linhas": 0,
        "inseridos": 0,
        "produtos_nao_encontrados": 0,
        "erros": 0,
        "mensagem_erro": None,
        "inseridos_respostas": 0,
        "inseridos_itens": 0,
    }

    if not caminho.exists():
        stats["mensagem_erro"] = "Arquivo não encontrado"
        stats["erros"] = 1
        return stats

    try:
        wb = openpyxl.load_workbook(caminho, data_only=True)
        ws = wb.active
    except Exception as e:
        stats["mensagem_erro"] = str(e)
        stats["erros"] = 1
        return stats

    linhas = list(ws.iter_rows(min_row=2, values_only=True))
    stats["linhas"] = len(linhas)
    print(f"[CP] {len(linhas)} linhas lidas")

    if not linhas:
        return stats

    conn = conectar()
    cur = conn.cursor()

    cur.execute("SELECT id, codigo_interno FROM produtos")
    mapa_produtos = {r["codigo_interno"]: r["id"] for r in cur.fetchall()}

    anos_mes = set()
    for linha in linhas:
        if len(linha) >= 9 and linha[8]:
            anos_mes.add(str(linha[8]).strip())

    print(f"[CP] Meses detectados: {sorted(anos_mes)}")

    for am in anos_mes:
        cur.execute("DELETE FROM produtos_comprados WHERE ano_mes = ?", (am,))
        cur.execute("DELETE FROM cotacao_respostas WHERE ano_mes = ?", (am,))
        cur.execute("DELETE FROM cotacao_itens WHERE ano_mes = ?", (am,))

    agora = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    for i, linha in enumerate(linhas):
        try:
            if len(linha) < 9:
                stats["erros"] += 1
                continue

            filial = int(linha[0]) if linha[0] else 0
            cod_int = str(linha[1]).strip() if linha[1] else ""
            cod_bar = str(linha[2]).strip() if linha[2] else ""
            desc = str(linha[3]).strip() if linha[3] else ""
            qtd = float(linha[4]) if linha[4] else 0
            preco = float(linha[5]) if linha[5] else 0
            forn = str(linha[6]).strip() if linha[6] else ""
            data_ped = str(linha[7]).strip() if linha[7] else ""
            am = str(linha[8]).strip() if linha[8] else ""

            if i < 3:
                print(f"[CP] linha {i}: filial={filial} cod={cod_int} qtd={qtd} preco={preco} forn={repr(forn)} am={am}")

            if not filial or not cod_int or not am:
                stats["erros"] += 1
                continue

            produto_id = mapa_produtos.get(cod_int)
            if not produto_id:
                stats["produtos_nao_encontrados"] += 1
                continue

            # 1. produtos_comprados
            cur.execute("""
                INSERT OR REPLACE INTO produtos_comprados
                (filial_id, produto_id, ano_mes, qtd_comprada,
                 preco_unitario, fornecedor_codigo, data_pedido, data_importacao)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (filial, produto_id, am, qtd, preco, forn, data_ped, agora))
            stats["inseridos"] += 1
            stats["ano_mes"] = am

            # 2. cotacao_respostas
            if forn and preco > 0:
                cur.execute("""
                    INSERT OR REPLACE INTO cotacao_respostas
                    (filial_id, produto_id, ano_mes, fornecedor_codigo,
                     preco_unitario, data_importacao, arquivo_origem)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (filial, produto_id, am, forn, preco, agora, NOME_ARQUIVO))
                stats["inseridos_respostas"] += 1

            # 3. cotacao_itens
            if qtd > 0:
                cur.execute("""
                    INSERT OR REPLACE INTO cotacao_itens
                    (filial_id, produto_id, ano_mes, qtd_comprador, data_atualizacao)
                    VALUES (?, ?, ?, ?, ?)
                """, (filial, produto_id, am, qtd, agora))
                stats["inseridos_itens"] += 1

        except Exception as e:
            print(f"[CP] ERRO na linha {i}: {e}")
            stats["erros"] += 1

    conn.commit()
    conn.close()

    print(f"[CP] Final: {stats['inseridos']} em produtos_comprados, "
          f"{stats['inseridos_respostas']} em cotacao_respostas, "
          f"{stats['inseridos_itens']} em cotacao_itens, "
          f"{stats['erros']} erros")

    return stats


# ============================================================
# CONSULTA
# ============================================================

def listar_comprados_ativos(ano_mes: str) -> dict:
    """
    Retorna {(filial_id, produto_id): {...}} dos produtos comprados
    daquele ano_mes.
    """
    conn = conectar()
    cur = conn.cursor()
    cur.execute("""
        SELECT filial_id, produto_id, qtd_comprada,
               preco_unitario, fornecedor_codigo, data_pedido
        FROM produtos_comprados
        WHERE ano_mes = ?
    """, (ano_mes,))
    linhas = cur.fetchall()
    conn.close()
    return {
        (r["filial_id"], r["produto_id"]): dict(r)
        for r in linhas
    }


def limpar_comprados(ano_mes: str = None):
    """Remove produtos_comprados. Se ano_mes=None, apaga tudo."""
    conn = conectar()
    cur = conn.cursor()
    if ano_mes:
        cur.execute("DELETE FROM produtos_comprados WHERE ano_mes = ?", (ano_mes,))
    else:
        cur.execute("DELETE FROM produtos_comprados")
    conn.commit()
    conn.close()