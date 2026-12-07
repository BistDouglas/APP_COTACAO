"""
Módulo de envio de e-mail (SMTP Gmail) para pedidos.
Gerencia os e-mails dos fornecedores no config.json.
"""
import smtplib
import ssl
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

from core.config import RAIZ, carregar_config, salvar_config


PASTA_PEDIDOS = RAIZ / "pedidos"
PASTA_PDF_F1 = PASTA_PEDIDOS / "PDF_F1"
PASTA_PDF_F2 = PASTA_PEDIDOS / "PDF_F2"

SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587


# ============================================================
# E-MAILS NO CONFIG.JSON
# ============================================================

def listar_emails_fornecedores() -> dict:
    """Retorna {fornecedor_codigo: email} direto do config.json."""
    config = carregar_config()
    return config.get("emails_fornecedores", {})


def salvar_email_fornecedor(fornecedor_codigo: str, email: str):
    """Insere ou atualiza o e-mail de um fornecedor no config.json."""
    config = carregar_config()
    emails = config.setdefault("emails_fornecedores", {})
    emails[str(fornecedor_codigo).strip()] = email.strip()
    salvar_config(config)


def remover_email_fornecedor(fornecedor_codigo: str):
    """Remove o e-mail de um fornecedor do config.json."""
    config = carregar_config()
    emails = config.get("emails_fornecedores", {})
    if str(fornecedor_codigo).strip() in emails:
        del emails[str(fornecedor_codigo).strip()]
        salvar_config(config)


def obter_email_fornecedor(fornecedor_codigo: str) -> str:
    """Busca o e-mail de um fornecedor específico no config.json."""
    emails = listar_emails_fornecedores()
    return emails.get(str(fornecedor_codigo).strip(), "")


# ============================================================
# ESCANEAR PASTA DE PDFs
# ============================================================

def escanear_pdfs_por_fornecedor() -> dict:
    """
    Varre PDF_F1/ e PDF_F2/ e retorna um dicionário com os arquivos.
    """
    resultado = {}
    emails = listar_emails_fornecedores()

    def _varrer(pasta: Path, filial_num: int):
        if not pasta.exists():
            return
        for arq in pasta.iterdir():
            if arq.suffix.lower() != ".pdf":
                continue

            # Nome esperado: {codigo}-F{n}.pdf
            stem = arq.stem  # ex: "4-F1"
            partes = stem.split("-")
            if len(partes) < 2:
                continue

            codigo = partes[0].strip()
            if not codigo:
                continue

            sufixo_filial = partes[1].upper()
            if not sufixo_filial.startswith("F"):
                continue
            try:
                if int(sufixo_filial[1:]) != filial_num:
                    continue
            except ValueError:
                continue

            if codigo not in resultado:
                resultado[codigo] = {
                    "nome_fornecedor": "",
                    "email": emails.get(codigo, ""),
                    "anexos": [],
                }
            resultado[codigo]["anexos"].append({
                "filial": filial_num,
                "caminho": arq,
            })

    _varrer(PASTA_PDF_F1, 1)
    _varrer(PASTA_PDF_F2, 2)

    # Preenche o nome do fornecedor via banco
    if resultado:
        from core.database import conectar
        conn = conectar()
        cur = conn.cursor()
        codigos = list(resultado.keys())
        ph = ",".join("?" * len(codigos))
        cur.execute(f"SELECT codigo, nome FROM fornecedores WHERE codigo IN ({ph})", codigos)
        nomes = {r["codigo"]: (r["nome"] or "") for r in cur.fetchall()}
        conn.close()

        for cod, info in resultado.items():
            info["nome_fornecedor"] = nomes.get(cod, "")

    return resultado


# ============================================================
# ENVIO SMTP (Pedidos e Cotação)
# ============================================================

def _validar_config_email(config: dict) -> tuple:
    email_cfg = config.get("email", {})
    usuario = (email_cfg.get("usuario") or "").strip()
    senha = (email_cfg.get("senha_app") or "").strip()

    if not usuario or not senha:
        return None, None, (
            "Credenciais de e-mail não configuradas.\n\n"
            "Vá em ⚙️ Configurações → aba E-mail e preencha o usuário e a senha de app do Gmail."
        )

    return usuario, senha, None


def enviar_email_pedido(destinatario: str, assunto: str, corpo: str,
                        anexos: list, config: dict = None) -> dict:
    """
    Envia um e-mail com anexos (PDFs) via SMTP do Gmail.
    """
    if config is None:
        config = carregar_config()

    usuario, senha, erro = _validar_config_email(config)
    if erro:
        return {"ok": False, "erro": erro}

    if not destinatario or "@" not in destinatario:
        return {"ok": False, "erro": f"E-mail inválido: {destinatario}"}

    msg = EmailMessage()
    msg["Subject"] = assunto
    msg["From"] = usuario
    msg["To"] = destinatario
    msg.set_content(corpo)

    for item in anexos:
        caminho: Path = item["caminho"]
        if not caminho.exists():
            return {"ok": False, "erro": f"Anexo não encontrado: {caminho.name}"}

        try:
            with open(caminho, "rb") as f:
                dados = f.read()
        except Exception as e:
            return {"ok": False, "erro": f"Erro ao ler {caminho.name}: {e}"}

        msg.add_attachment(
            dados,
            maintype="application",
            subtype="pdf",
            filename=caminho.name,
        )

    try:
        contexto = ssl.create_default_context()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
            server.ehlo()
            server.starttls(context=contexto)
            server.ehlo()
            server.login(usuario, senha)
            server.send_message(msg)
    except smtplib.SMTPAuthenticationError:
        return {
            "ok": False,
            "erro": (
                "Falha na autenticação do Gmail.\n\n"
                "Verifique se a 'senha de app' está correta em Configurações → E-mail.\n"
                "A senha de app é gerada em https://myaccount.google.com/apppasswords"
            ),
        }
    except Exception as e:
        return {"ok": False, "erro": f"Erro ao enviar: {e}"}

    return {"ok": True, "erro": None}


def enviar_email_cotacao(destinatario: str, assunto: str, corpo: str,
                         anexos: list, config: dict = None) -> dict:
    """
    Envia o Excel Cego (cotação) para um fornecedor.
    anexos = [Path(".../cotacao_cega.xlsx")]
    """
    if config is None:
        config = carregar_config()

    usuario, senha, erro = _validar_config_email(config)
    if erro:
        return {"ok": False, "erro": erro}

    if not destinatario or "@" not in destinatario:
        return {"ok": False, "erro": f"E-mail inválido: {destinatario}"}

    msg = EmailMessage()
    msg["Subject"] = assunto
    msg["From"] = usuario
    msg["To"] = destinatario
    msg.set_content(corpo)

    for caminho in anexos:
        caminho = Path(caminho)
        if not caminho.exists():
            return {"ok": False, "erro": f"Anexo não encontrado: {caminho.name}"}

        try:
            with open(caminho, "rb") as f:
                dados = f.read()
        except Exception as e:
            return {"ok": False, "erro": f"Erro ao ler {caminho.name}: {e}"}

        msg.add_attachment(
            dados,
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=caminho.name,
        )

    try:
        contexto = ssl.create_default_context()
        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
            server.ehlo()
            server.starttls(context=contexto)
            server.ehlo()
            server.login(usuario, senha)
            server.send_message(msg)
    except smtplib.SMTPAuthenticationError:
        return {
            "ok": False,
            "erro": (
                "Falha na autenticação do Gmail.\n\n"
                "Verifique se a 'senha de app' está correta em Configurações → E-mail.\n"
                "A senha de app é gerada em https://myaccount.google.com/apppasswords"
            ),
        }
    except Exception as e:
        return {"ok": False, "erro": f"Erro ao enviar: {e}"}

    return {"ok": True, "erro": None}