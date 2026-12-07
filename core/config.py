"""
Leitura e gravação do config.json.
"""
import json
import os
import sys
from pathlib import Path


if getattr(sys, 'frozen', False):
    RAIZ = Path(sys.executable).resolve().parent
else:
    RAIZ = Path(__file__).resolve().parent.parent


ARQUIVO_CONFIG = RAIZ / "config.json"

DEFAULTS = {
    "pasta_entrada": "dados_entrada",
    "filial_ativa": 1,
    "mes_ativo": "I-SET",
    "percentual_regra_sugestao": 0.60,
    "meses_media_sugestao": 6,
    "meses_estoque": 12,
    "backup_manter": 5,
    "dias_pedido_pendente": 11,
    "email": {
        "usuario": "",
        "senha_app": "",
    },
    "emails_fornecedores": {
        "53": "adaljisopereira@gmail.com",
        "139": "hailtonbispo1@gmail.com",
        "1": "gilberto.miranda478@gmail.com",
        "629": "gy-anna@hotmail.com",
        "695": "kelen.superadega@gmail.com",
        "525": "robertorsilva@yahoo.com.br",
        "694": "nagila.meneses@gmail.com",
        "82": "clebermacedoqueiroz@gmail.com",
        "1305": "gringer.ferreirajc@gmail.com",
        "8": "gilbertomaia02@hotmail.com",
        "4": "abmmatos@gmail.com",
        "47": "odairrodrigues1010@gmail.com",
        "1130": "filipe.rca@gmail.com",
        "158": "martinsdelima2011@gmail.com",
        "243": "jdanieltrader22@gmail.com",
        "75": "gabyshimith@gmail.com",
        "820": "edson.afonseca501@gmail.com",
        "68": "cleber-rodrigues07@hotmail.com",
    },
    "email_textos": {
        "cotacao_assunto": "Cotação Bistecão - {mes}",
        "cotacao_corpo": (
            "Olá, {nome}!\n\n"
            "Segue em anexo a cotação do mês {mes}.\n"
            "Por favor, preencha os preços e nos envie de volta.\n\n"
            "Atenciosamente,\n"
            "Supermercado Bistecão"
        ),
        "pedido_assunto": "Pedido de Compra - Fornecedor {codigo} - {mes}",
        "pedido_corpo": (
            "Olá, {nome}!\n\n"
            "Segue em anexo o pedido de compra referente à cotação do mês {mes}.\n\n"
            "Por favor, confirmem o recebimento.\n\n"
            "Atenciosamente,\n"
            "Supermercado Bistecão"
        ),
    },
}


def carregar_config() -> dict:
    """Carrega o config.json. Se não existir, cria com defaults."""
    if not ARQUIVO_CONFIG.exists():
        salvar_config(DEFAULTS)
        return dict(DEFAULTS)

    try:
        with open(ARQUIVO_CONFIG, "r", encoding="utf-8") as f:
            dados = json.load(f)
    except Exception:
        salvar_config(DEFAULTS)
        return dict(DEFAULTS)

    for k, v in DEFAULTS.items():
        dados.setdefault(k, v)
    return dados


def salvar_config(config: dict) -> None:
    """Grava o config.json."""
    with open(ARQUIVO_CONFIG, "w", encoding="utf-8") as f:
        json.dump(config, f, indent=4, ensure_ascii=False)


def caminho_pasta_entrada(config: dict) -> Path:
    """Retorna o Path absoluto da pasta de entrada."""
    return RAIZ / config["pasta_entrada"]


def caminho_pasta_produtos(config: dict) -> Path:
    return caminho_pasta_entrada(config) / "PRODUTOS"


def caminho_pasta_fornecedores(config: dict) -> Path:
    return caminho_pasta_entrada(config) / "FORNECEDORES"


def caminho_pasta_movimento(config: dict) -> Path:
    return caminho_pasta_entrada(config) / "MOVIMENTO"


def caminho_pasta_cp(config: dict) -> Path:
    """Pasta dos arquivos de comprados (CP)."""
    return caminho_pasta_entrada(config) / "CP"


def caminho_pasta_anexos(config: dict) -> Path:
    """Pasta onde os anexos do e-mail são salvos."""
    return caminho_pasta_entrada(config) / "ANEXOS"


def caminho_banco() -> Path:
    p = RAIZ / "data"
    p.mkdir(parents=True, exist_ok=True)
    return p / "compras.db"


def caminho_logs() -> Path:
    p = RAIZ / "logs"
    p.mkdir(parents=True, exist_ok=True)
    return p