"""
Migrações incrementais do banco (executadas na inicialização).
Seguro rodar várias vezes — todas as funções são idempotentes.
"""
from core.database import conectar


def aplicar_migracoes():
    """
    Aplica migrações necessárias. Seguro rodar várias vezes.
    """
    _adicionar_fornecedor_ultima_entrada()
    _adicionar_fora_l1_l2()


def _adicionar_fornecedor_ultima_entrada():
    """Adiciona coluna fornecedor_ultima_entrada em historico_mensal."""
    conn = conectar()
    cur = conn.cursor()

    cur.execute("PRAGMA table_info(historico_mensal)")
    colunas = [row["name"] for row in cur.fetchall()]

    if "fornecedor_ultima_entrada" not in colunas:
        try:
            cur.execute("""
                ALTER TABLE historico_mensal
                ADD COLUMN fornecedor_ultima_entrada TEXT
            """)
            conn.commit()
        except Exception as e:
            print(f"[MIGRACAO] Erro ao adicionar fornecedor_ultima_entrada: {e}")

    conn.close()


def _adicionar_fora_l1_l2():
    """Adiciona colunas fora_l1 e fora_l2 em produtos."""
    conn = conectar()
    cur = conn.cursor()

    cur.execute("PRAGMA table_info(produtos)")
    colunas = [row["name"] for row in cur.fetchall()]

    if "fora_l1" not in colunas:
        try:
            cur.execute("ALTER TABLE produtos ADD COLUMN fora_l1 TEXT")
            conn.commit()
        except Exception as e:
            print(f"[MIGRACAO] Erro ao adicionar fora_l1: {e}")

    if "fora_l2" not in colunas:
        try:
            cur.execute("ALTER TABLE produtos ADD COLUMN fora_l2 TEXT")
            conn.commit()
        except Exception as e:
            print(f"[MIGRACAO] Erro ao adicionar fora_l2: {e}")

    conn.close()