"""
Cálculos: estoque (novo modelo), CX, sugestão, regra dos 60%.
"""
from core.database import conectar
from core.util_meses import ultimos_n_meses


# ============================================================
# ESTOQUE — NOVA REGRA (acumulativa com zeragem)
# ============================================================

def calcular_estoque(filial_id: int, produto_id: int,
                     ano_mes_atual: str, meses: int = 12) -> float:
    lista_meses = ultimos_n_meses(ano_mes_atual, meses)
    conn = conectar()
    cur = conn.cursor()
    ph = ",".join("?" * len(lista_meses))
    cur.execute(f"""
        SELECT ano_mes, qtd_entrada, qtd_venda, qtd_avaria
        FROM historico_mensal
        WHERE filial_id = ? AND produto_id = ?
          AND ano_mes IN ({ph})
    """, [filial_id, produto_id] + lista_meses)
    dados = {r["ano_mes"]: r for r in cur.fetchall()}
    conn.close()

    saldo = 0.0
    for m in lista_meses:
        r = dados.get(m)
        if r:
            saldo += (r["qtd_entrada"] or 0) - (r["qtd_venda"] or 0) - (r["qtd_avaria"] or 0)
            if saldo < 0: saldo = 0
    return round(saldo, 2)


# ============================================================
# CX = menor qtd_entrada MENSAL dos últimos 12 meses
# ============================================================

def calcular_cx(filial_id: int, produto_id: int,
                ano_mes_atual: str, meses: int = 12) -> int:
    lista_meses = ultimos_n_meses(ano_mes_atual, meses)
    conn = conectar()
    cur = conn.cursor()
    ph = ",".join("?" * len(lista_meses))
    cur.execute(f"""
        SELECT qtd_entrada
        FROM historico_mensal
        WHERE filial_id = ? AND produto_id = ?
          AND ano_mes IN ({ph})
          AND qtd_entrada > 0
    """, [filial_id, produto_id] + lista_meses)
    valores = [r["qtd_entrada"] for r in cur.fetchall()]
    conn.close()
    if not valores: return 1
    return max(1, int(min(valores)))


# ============================================================
# VL UNIT / FORNECEDOR (direto do banco)
# ============================================================

def obter_vl_unit_ultima_entrada(filial_id: int, produto_id: int) -> float:
    conn = conectar()
    cur = conn.cursor()
    cur.execute("""
        SELECT vl_unit_ultima_entrada
        FROM historico_mensal
        WHERE produto_id = ? AND qtd_entrada > 0
        ORDER BY ano_mes DESC, data_ultima_entrada DESC LIMIT 1
    """, (produto_id,))
    r = cur.fetchone()
    conn.close()
    return round(r["vl_unit_ultima_entrada"] or 0, 2) if r else 0.0

def obter_fornecedor_ultima_entrada(filial_id: int, produto_id: int) -> str:
    conn = conectar()
    cur = conn.cursor()
    cur.execute("""
        SELECT fornecedor_ultima_entrada
        FROM historico_mensal
        WHERE produto_id = ? AND qtd_entrada > 0
        ORDER BY ano_mes DESC, data_ultima_entrada DESC LIMIT 1
    """, (produto_id,))
    r = cur.fetchone()
    conn.close()
    return r["fornecedor_ultima_entrada"] or "" if r else ""


# ============================================================
# MOTOR DE SUGESTÃO (AGORA SÓ COM CP, SEM TRÂNSITO)
# ============================================================

def montar_sugestoes(filial_id: int, ano_mes_atual: str,
                     config: dict,
                     filtro_departamento: str = None,
                     filtro_fornecedor: str = None,
                     filtro_busca: str = None,
                     filtro_codigo: str = None,
                     incluir_fora_de_linha: bool = False) -> list:
    
    pct_regra = config.get("percentual_regra_sugestao", 0.60)
    meses_sug = config.get("meses_media_sugestao", 6)
    meses_est = config.get("meses_estoque", 12)

    lista_est = ultimos_n_meses(ano_mes_atual, meses_est)
    lista_sug = ultimos_n_meses(ano_mes_atual, meses_sug)

    conn = conectar()
    cur = conn.cursor()
    
    sql = """
        SELECT id, codigo_interno, descricao, departamento,
               fornecedor_codigo, categoria, secao, fora_de_linha
        FROM produtos WHERE 1=1
    """
    params = []
    tem_busca = bool(filtro_busca) or bool(filtro_codigo)
    
    if not incluir_fora_de_linha and not tem_busca:
        sql += " AND UPPER(COALESCE(fora_de_linha, '')) != 'FL'"
    
    if filtro_departamento:
        sql += " AND departamento = ?"
        params.append(filtro_departamento)
    if filtro_fornecedor:
        sql += " AND fornecedor_codigo = ?"
        params.append(filtro_fornecedor)
        
    if filtro_codigo:
        codigos = [c.strip() for c in filtro_codigo.split(",") if c.strip()]
        if codigos:
            placeholders = ",".join(["?"] * len(codigos))
            sql += f" AND codigo_interno IN ({placeholders})"
            params.extend(codigos)

    if filtro_busca:
        termos = filtro_busca.strip().split()
        for termo in termos:
            sql += " AND UPPER(descricao) LIKE UPPER(?)"
            params.append(f"%{termo}%")
            
    sql += " ORDER BY descricao"

    cur.execute(sql, params)
    produtos = cur.fetchall()
    if not produtos:
        conn.close()
        return []

    ph_est = ",".join("?" * len(lista_est))
    cur.execute(f"""
        SELECT produto_id, ano_mes, qtd_entrada, qtd_venda, qtd_avaria, vl_unit_ultima_entrada
        FROM historico_mensal WHERE filial_id = ? AND ano_mes IN ({ph_est})
    """, [filial_id] + lista_est)

    hist_por_produto = {}
    for r in cur.fetchall():
        pid = r["produto_id"]
        if pid not in hist_por_produto: hist_por_produto[pid] = {}
        hist_por_produto[pid][r["ano_mes"]] = {
            "qtd_entrada": r["qtd_entrada"] or 0, "qtd_venda": r["qtd_venda"] or 0,
            "qtd_avaria": r["qtd_avaria"] or 0, "vl_unit": r["vl_unit_ultima_entrada"] or 0,
        }
    conn.close()

    # CARREGA APENAS O CP (SEM TRÂNSITO)
    from core.produtos_comprados import listar_comprados_ativos
    comprados = listar_comprados_ativos(ano_mes_atual)

    sugestoes = []
    for p in produtos:
        pid = p["id"]
        hist = hist_por_produto.get(pid, {})

        saldo = 0.0
        for m in lista_est:
            h = hist.get(m)
            if h:
                saldo += h["qtd_entrada"] - h["qtd_venda"] - h["qtd_avaria"]
                if saldo < 0: saldo = 0
        estoque = round(saldo, 2)

        entradas = [hist[m]["qtd_entrada"] for m in lista_est if m in hist and hist[m]["qtd_entrada"] > 0]
        cx = max(1, int(min(entradas))) if entradas else 1

        soma_sug = sum(hist[m]["qtd_venda"] for m in lista_sug if m in hist)
        sugestao_bruta = soma_sug / meses_sug
        sugestao = int(sugestao_bruta) if cx <= 1 else int(sugestao_bruta // cx) * cx

        vl_unit = 0.0
        ultimo_mes_entrada = None
        for m in sorted(hist.keys(), reverse=True):
            if hist[m]["qtd_entrada"] > 0:
                vl_unit = hist[m]["vl_unit"]
                ultimo_mes_entrada = m
                break

        pct_vendido = 0.0
        if ultimo_mes_entrada:
            qtd_ult = hist[ultimo_mes_entrada]["qtd_entrada"]
            if qtd_ult > 0:
                vendido = sum(hist[m]["qtd_venda"] for m in hist if ultimo_mes_entrada <= m <= ano_mes_atual)
                pct_vendido = vendido / qtd_ult

        incluir = True
        if not tem_busca:
            tem_movimento = any((hist[m]["qtd_entrada"] + hist[m]["qtd_venda"]) > 0 for m in lista_est if m in hist)
            if not tem_movimento: incluir = False
            if incluir and pct_vendido < pct_regra: incluir = False

        # TRAVA ÚNICA: Bloqueia APENAS se estiver no CP
        chave_cp = (filial_id, pid)
        if chave_cp in comprados:
            incluir = False

        if incluir:
            sugestoes.append({
                "produto_id": pid,
                "codigo_interno": p["codigo_interno"],
                "descricao": p["descricao"],
                "departamento": p["departamento"],
                "fornecedor_codigo": p["fornecedor_codigo"],
                "categoria": p["categoria"],
                "secao": p["secao"],
                "fora_de_linha": p["fora_de_linha"],
                "estoque_atual": estoque,
                "cx": cx,
                "sugestao": sugestao,
                "vl_unit": vl_unit,
                "pct_vendido": round(pct_vendido * 100, 1),
                "qtd_comprador": 0.0,
                "comprado": False, # Nunca vai ser True se chegou aqui
            })

    return sugestoes