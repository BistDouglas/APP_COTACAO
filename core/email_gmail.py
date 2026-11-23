"""
Integração com Gmail via IMAP.
Lista e-mails com anexos e baixa os arquivos.
Usa cache local para acelerar carregamentos subsequentes.
"""
import email
import imaplib
import json
import re
from datetime import datetime, date, timedelta
from email.header import decode_header, make_header
from pathlib import Path

from core.config import caminho_pasta_anexos, carregar_config


IMAP_HOST = "imap.gmail.com"
IMAP_PORT = 993


# ============================================================
# CONEXÃO
# ============================================================

def conectar_gmail(config: dict = None):
    if config is None:
        config = carregar_config()

    email_cfg = config.get("email", {})
    usuario = email_cfg.get("usuario", "").strip()
    senha = email_cfg.get("senha_app", "").replace(" ", "").strip()

    if not usuario or not senha:
        raise ValueError("E-mail e senha de app precisam estar configurados.")

    try:
        mail = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT)
        mail.login(usuario, senha)
        return mail
    except imaplib.IMAP4.error as e:
        raise ValueError(f"Falha ao autenticar no Gmail: {e}")


# ============================================================
# HELPERS
# ============================================================

def _decodificar(valor) -> str:
    if valor is None:
        return ""
    try:
        return str(make_header(decode_header(str(valor))))
    except Exception:
        return str(valor)


def _limpar_assunto(assunto: str) -> str:
    if not assunto:
        return ""
    padrao = re.compile(r"^\s*(re|res|enc|fwd|fw|r)\s*:\s*", re.IGNORECASE)
    while padrao.match(assunto):
        assunto = padrao.sub("", assunto, count=1).strip()
    return assunto


def _listar_anexos(msg) -> list:
    """Retorna lista de anexos {nome, conteudo, part_index}."""
    anexos = []
    for i, part in enumerate(msg.walk()):
        if part.get_content_maintype() == "multipart":
            continue
        if part.get("Content-Disposition") is None:
            continue

        nome = part.get_filename()
        if not nome:
            continue
        nome = _decodificar(nome)

        try:
            conteudo = part.get_payload(decode=True)
            if conteudo:
                anexos.append({
                    "nome": nome,
                    "conteudo": conteudo,
                    "part_index": i,
                })
        except Exception:
            continue

    return anexos


def _parse_remetente(de: str):
    if not de:
        return ("", "")
    m = re.match(r'"?([^"<]*?)"?\s*<([^>]+)>', de)
    if m:
        return (m.group(1).strip(), m.group(2).strip())
    return (de, de)


def _parse_data(data_str: str) -> str:
    if not data_str:
        return ""
    try:
        from email.utils import parsedate_to_datetime
        dt = parsedate_to_datetime(data_str)
        return dt.strftime("%d/%m/%Y %H:%M")
    except Exception:
        return data_str[:16]


# ============================================================
# CACHE
# ============================================================

def _caminho_cache(config: dict) -> Path:
    pasta = caminho_pasta_anexos(config)
    pasta.mkdir(parents=True, exist_ok=True)
    return pasta / ".cache_emails.json"


def _carregar_cache(config: dict) -> dict:
    """Retorna {"ultimo_uid": int, "emails": [...]}"""
    try:
        caminho = _caminho_cache(config)
        if caminho.exists():
            with open(caminho, "r", encoding="utf-8") as f:
                return json.load(f)
    except Exception:
        pass
    return {"ultimo_uid": 0, "emails": []}


def _salvar_cache(config: dict, cache: dict):
    try:
        caminho = _caminho_cache(config)
        with open(caminho, "w", encoding="utf-8") as f:
            json.dump(cache, f, ensure_ascii=False, indent=2)
    except Exception:
        pass


def limpar_cache(config: dict = None):
    """Apaga o cache. A próxima atualização baixa tudo de novo."""
    if config is None:
        config = carregar_config()
    try:
        caminho = _caminho_cache(config)
        if caminho.exists():
            caminho.unlink()
    except Exception:
        pass


# ============================================================
# LISTAR E-MAILS (COM CACHE)
# ============================================================

def listar_emails_para_cotacao(config: dict = None,
                                apenas_com_anexo: bool = True,
                                limite: int = 500,
                                dias: int = 5,
                                forcar: bool = False) -> list:
    """
    Busca e-mails. Usa cache local pra acelerar.

    forcar=True → ignora o cache e baixa tudo de novo.
    """
    if config is None:
        config = carregar_config()

    cache = _carregar_cache(config)
    ultimo_uid_cache = int(cache.get("ultimo_uid", 0))
    emails_cache = cache.get("emails", [])

    # Se forçar, começa do zero
    if forcar:
        ultimo_uid_cache = 0
        emails_cache = []

    mail = conectar_gmail(config)

    try:
        mail.select("INBOX")

        # Busca todos os UIDs
        status, dados = mail.uid("search", None, "ALL")
        if status != "OK":
            return emails_cache

        todos_uids = [int(u) for u in dados[0].split()]
        if not todos_uids:
            return emails_cache

        # Filtra só os que ainda não temos no cache
        novos_uids = [u for u in todos_uids if u > ultimo_uid_cache]

        # Limita pra não baixar 5000 de uma vez
        novos_uids = novos_uids[-limite:]

        novos_emails = []

        for uid_int in novos_uids:
            try:
                uid_str = str(uid_int).encode()

                # Baixa o e-mail inteiro (header + body)
                status, msg_data = mail.uid("fetch", uid_str, "(RFC822)")
                if status != "OK":
                    continue

                msg = email.message_from_bytes(msg_data[0][1])

                de = _decodificar(msg.get("From", ""))
                assunto = _decodificar(msg.get("Subject", ""))
                data_str = msg.get("Date", "")

                nome_remetente, email_remetente = _parse_remetente(de)
                data_fmt = _parse_data(data_str)
                anexos = _listar_anexos(msg)

                if apenas_com_anexo and not anexos:
                    continue

                novos_emails.append({
                    "uid": str(uid_int),
                    "remetente_nome": nome_remetente,
                    "remetente_email": email_remetente,
                    "assunto": assunto,
                    "assunto_limpo": _limpar_assunto(assunto),
                    "data": data_fmt,
                    "anexos": [
                        {"nome": a["nome"], "tamanho": len(a["conteudo"])}
                        for a in anexos
                    ],
                    "tem_anexo": bool(anexos),
                })

            except Exception:
                continue

        # Junta cache + novos
        todos_emails = emails_cache + novos_emails

        # Aplica filtro de dias (só os últimos N dias)
        data_limite = date.today() - timedelta(days=dias)
        todos_emails = [e for e in todos_emails
                        if _data_emails_maior_que(e.get("data", ""), data_limite)]

        # Ordena por data decrescente
        todos_emails.sort(key=lambda e: e.get("data", ""), reverse=True)

        # Salva cache atualizado
        novo_ultimo_uid = max(todos_uids) if todos_uids else ultimo_uid_cache
        _salvar_cache(config, {
            "ultimo_uid": novo_ultimo_uid,
            "emails": todos_emails,
            "atualizado_em": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        })

        return todos_emails

    finally:
        try:
            mail.logout()
        except Exception:
            pass


def _data_emails_maior_que(data_str: str, data_limite: date) -> bool:
    """Verifica se a data 'DD/MM/YYYY HH:MM' é >= data_limite."""
    if not data_str:
        return True  # se não sabe a data, inclui
    try:
        d = datetime.strptime(data_str.split(" ")[0], "%d/%m/%Y").date()
        return d >= data_limite
    except Exception:
        return True


# ============================================================
# BAIXAR ANEXO
# ============================================================

def baixar_anexo(uid: str, nome_arquivo: str, config: dict = None) -> Path:
    if config is None:
        config = carregar_config()

    mail = conectar_gmail(config)
    try:
        mail.select("INBOX")
        status, msg_data = mail.uid("fetch",
                                     uid.encode() if isinstance(uid, str) else uid,
                                     "(RFC822)")
        if status != "OK":
            raise ValueError(f"Não consegui baixar o e-mail {uid}")

        msg = email.message_from_bytes(msg_data[0][1])
        anexos = _listar_anexos(msg)

        anexo = None
        for a in anexos:
            if a["nome"] == nome_arquivo:
                anexo = a
                break

        if not anexo:
            raise ValueError(f"Anexo '{nome_arquivo}' não encontrado no e-mail.")

        pasta = caminho_pasta_anexos(config)
        pasta.mkdir(parents=True, exist_ok=True)

        nome_limpo = _nome_seguro(nome_arquivo)
        destino = pasta / nome_limpo

        contador = 1
        base = destino.stem
        while destino.exists():
            destino = pasta / f"{base}_{contador}{destino.suffix}"
            contador += 1

        destino.write_bytes(anexo["conteudo"])
        return destino

    finally:
        try:
            mail.logout()
        except Exception:
            pass


def _nome_seguro(nome: str) -> str:
    nome = re.sub(r'[<>:"/\\|?*]', "_", nome)
    return nome.strip() or "anexo"


# ============================================================
# TESTE
# ============================================================

def testar_conexao(config: dict = None) -> dict:
    if config is None:
        config = carregar_config()

    try:
        mail = conectar_gmail(config)
        mail.select("INBOX")
        status, dados = mail.search(None, "ALL")
        total = len(dados[0].split()) if status == "OK" else 0
        mail.logout()
        return {"ok": True, "total_emails": total}
    except Exception as e:
        return {"ok": False, "erro": str(e)}