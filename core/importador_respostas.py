"""
Importador BLINDADO do Excel de resposta dos fornecedores.
Aceita .xlsx, .xlsm, .xls, .ods e .csv.
Atualizado para ler o preço na coluna D (índice 3), pois a C agora é QTD.
"""
import csv
from pathlib import Path

import openpyxl


# ============================================================
# LEITURA MULTI-FORMATO
# ============================================================

def _ler_arquivo_como_matriz(caminho: Path) -> list:
    ext = caminho.suffix.lower()

    if ext in (".xlsx", ".xlsm"):
        return _ler_com_openpyxl(caminho)
    if ext == ".xls":
        return _ler_com_xlrd(caminho)
    if ext == ".ods":
        return _ler_com_pandas(caminho)
    if ext == ".csv":
        return _ler_com_csv(caminho)

    return _ler_com_openpyxl(caminho)


def _ler_com_openpyxl(caminho: Path) -> list:
    wb = openpyxl.load_workbook(str(caminho), data_only=True)
    ws = wb.active
    matriz = []
    for row in ws.iter_rows(values_only=True):
        matriz.append(list(row))
    wb.close()
    return matriz


def _ler_com_xlrd(caminho: Path) -> list:
    import xlrd
    livro = xlrd.open_workbook(str(caminho))
    planilha = livro.sheet_by_index(0)
    matriz = []
    for i in range(planilha.nrows):
        matriz.append(planilha.row_values(i))
    return matriz


def _ler_com_pandas(caminho: Path) -> list:
    import pandas as pd
    df = pd.read_excel(str(caminho), header=None, engine="odf")
    return df.values.tolist()


def _ler_com_csv(caminho: Path) -> list:
    matriz = []
    for encoding in ("utf-8", "latin-1"):
        try:
            with open(caminho, "r", encoding=encoding, newline="") as f:
                leitor = csv.reader(f)
                for linha in leitor:
                    matriz.append(linha)
            return matriz
        except UnicodeDecodeError:
            matriz = []
            continue
    return matriz


# ============================================================
# LEITURA PRINCIPAL
# ============================================================

def ler_resposta_fornecedor(caminho: Path) -> dict:
    resultado = {
        "codigo_fornecedor_c3": None,
        "itens": [],
        "erros": [],
        "total_itens": 0,
    }

    caminho = Path(caminho)

    try:
        matriz = _ler_arquivo_como_matriz(caminho)
    except Exception as e:
        resultado["erros"].append(f"Não consegui abrir o arquivo: {e}")
        return resultado

    if not matriz:
        resultado["erros"].append("Arquivo vazio.")
        return resultado

    # ============================================
    # 1. Tenta ler o código do fornecedor (agora na coluna D3)
    # ============================================
    try:
        # Procura em qualquer célula das primeiras 10 linhas o código do fornecedor
        # O Excel cego formata a célula amarela como C3 ou D3 dependendo da versão.
        # A forma mais segura é varrer as primeiras 10 linhas procurando o padrão.
        for row in matriz[:10]:
            if len(row) > 3 and row[3] is not None:
                valor_d3 = row[3]
                if isinstance(valor_d3, float) and valor_d3.is_integer():
                    valor_d3 = int(valor_d3)
                s = str(valor_d3).strip()
                if s.isdigit() and len(s) <= 5:
                    resultado["codigo_fornecedor_c3"] = s
                    break
    except Exception:
        pass

    # ============================================
    # 2. Varre TODAS as linhas procurando o padrão
    #    "código | descrição | qtd | preço"
    #    Lendo o preço no índice 3 (Coluna D)
    # ============================================
    for row in matriz:
        try:
            col_a = row[0] if len(row) > 0 else None
            col_b = row[1] if len(row) > 1 else None
            col_d = row[3] if len(row) > 3 else None # Preço agora está na D

            if col_a is None or col_b is None:
                continue

            if _e_cabecalho(col_a) or _e_cabecalho(col_b):
                continue

            if _e_linha_de_bloco(col_b):
                continue

            preco = _extrair_preco(col_d)
            if preco is None or preco <= 0:
                continue

            codigo_barras = _limpar_texto(col_a)
            descricao = _limpar_texto(col_b)

            resultado["itens"].append({
                "codigo_barras": codigo_barras,
                "descricao": descricao,
                "preco": preco,
            })

        except Exception as e:
            resultado["erros"].append(f"Erro numa linha: {e}")
            continue

    resultado["total_itens"] = len(resultado["itens"])
    return resultado


# ============================================================
# HELPERS
# ============================================================

def _e_cabecalho(valor) -> bool:
    if valor is None:
        return False
    s = str(valor).strip().upper()
    cabecalhos = {
        "COD", "CÓD", "CODIGO", "CÓDIGO", "COD BARRAS", "CÓD BARRAS",
        "COD/BARRAS", "CÓD/BARRAS", "PRODUTO", "DESCRICAO", "DESCRIÇÃO",
        "VL UNIT", "VL UNIT.", "PRECO", "PREÇO", "VALOR", "VL", "QTD",
    }
    return s in cabecalhos


def _e_linha_de_bloco(valor) -> bool:
    if valor is None:
        return False
    s = str(valor).strip().upper()
    return (
        "COMERCIAL" in s or "SUPERMERCADO" in s or
        "FILIAL" in s or "FORNECEDOR" in s
    )


def _extrair_preco(valor):
    if valor is None:
        return None
    if isinstance(valor, (int, float)):
        return float(valor)
    s = str(valor).strip()
    if not s:
        return None
    s = s.replace("R$", "").replace(" ", "").strip()
    if "," in s and "." in s:
        s = s.replace(".", "").replace(",", ".")
    elif "," in s:
        s = s.replace(",", ".")
    try:
        return float(s)
    except ValueError:
        return None


def _limpar_texto(valor) -> str:
    if valor is None:
        return ""
    if isinstance(valor, float) and valor.is_integer():
        return str(int(valor))
    return str(valor).strip()   