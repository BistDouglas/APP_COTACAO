"""
Tema visual moderno para o CustomTkinter.
Paleta baseada em Tailwind CSS (Slate + Blue).
"""

# ============================================================
# CORES GERAIS
# ============================================================
COR_FUNDO = "#f8fafc"          # Cinza bem claro (fundo do app)
COR_CARD = "#ffffff"           # Branco (fundo dos painéis)
COR_BORDA = "#e2e8f0"          # Cinza claro (bordas sutis)
COR_BORDA_HOVER = "#cbd5e1"

COR_TEXTO = "#0f172a"          # Azul escuro quase preto
COR_TEXTO_SECUNDARIO = "#64748b" # Cinza médio
COR_TEXTO_CLARO = "#ffffff"

# ============================================================
# CORES DE AÇÃO (Botões)
# ============================================================
COR_AZUL = "#2563eb"           # Azul moderno
COR_AZUL_HOVER = "#1d4ed8"
COR_AZUL_SUAVE = "#eff6ff"     # Fundo de ícone azul

COR_VERDE = "#16a34a"          # Verde esmeralda
COR_VERDE_HOVER = "#15803d"
COR_VERDE_SUAVE = "#f0fdf4"

COR_ROXO = "#7c3aed"
COR_ROXO_HOVER = "#6d28d9"
COR_ROXO_SUAVE = "#f5f3ff"

COR_LARANJA = "#ea580c"
COR_LARANJA_HOVER = "#c2410c"
COR_LARANJA_SUAVE = "#fff7ed"

COR_VERMELHO = "#dc2626"
COR_VERMELHO_HOVER = "#b91c1c"
COR_VERMELHO_SUAVE = "#fef2f2"

COR_CIANO = "#0891b2"

# ============================================================
# MENU LATERAL (Sidebar Dark)
# ============================================================
COR_SIDEBAR = "#0f172a"        # Azul escuro quase preto
COR_SIDEBAR_HOVER = "#1e293b"
COR_SIDEBAR_ATIVO = "#2563eb"  # Azul de destaque
COR_SIDEBAR_TEXTO = "#94a3b8"  # Cinza claro
COR_SIDEBAR_TEXTO_ATIVO = "#ffffff"

LARGURA_SIDEBAR = 220

# ============================================================
# TIPOGRAFIA (Segoe UI)
# ============================================================
FONTE_TITULO = ("Segoe UI", 24, "bold")
FONTE_SUBTITULO = ("Segoe UI", 14)
FONTE_PADRAO = ("Segoe UI", 12)
FONTE_PEQUENA = ("Segoe UI", 11)
FONTE_BOTAO = ("Segoe UI", 12, "bold")
FONTE_MENU = ("Segoe UI", 13, "bold")
FONTE_CARD_TITULO = ("Segoe UI", 14, "bold")
FONTE_CARD_DESC = ("Segoe UI", 12)

# ============================================================
# ESPAÇAMENTOS
# ============================================================
RAIO_CARD = 12
PADDING_PADRAO = 20

# ============================================================
# CONFIGURAÇÕES GLOBAIS DO CUSTOMTKINTER
# ============================================================
def aplicar_tema():
    """Aplica as configurações visuais globais do app."""
    import customtkinter as ctk
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

# Alias para manter compatibilidade com o janela_principal.py antigo
aplicar_tema_global = aplicar_tema