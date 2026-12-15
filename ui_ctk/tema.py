"""
Tema visual moderno do app (paleta Slate + Indigo/Blue).
"""
import customtkinter as ctk

# ============================================================
# CORES BASE
# ============================================================
COR_FUNDO = "#f1f5f9"          # fundo da área de conteúdo
COR_FUNDO_ALT = "#f8fafc"
COR_CARD = "#ffffff"
COR_BORDA = "#e2e8f0"
COR_BORDA_HOVER = "#cbd5e1"

COR_TEXTO = "#0f172a"
COR_TEXTO_SECUNDARIO = "#64748b"
COR_TEXTO_SUAVE = "#94a3b8"
COR_TEXTO_CLARO = "#ffffff"

# ============================================================
# AÇÕES
# ============================================================
COR_AZUL = "#2563eb"
COR_AZUL_HOVER = "#1d4ed8"
COR_AZUL_SUAVE = "#eff6ff"

COR_VERDE = "#16a34a"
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
COR_CIANO_SUAVE = "#ecfeff"

# ============================================================
# SIDEBAR (dark clean)
# ============================================================
COR_SIDEBAR = "#0b1220"
COR_SIDEBAR_HOVER = "#162033"
COR_SIDEBAR_ATIVO = "#2563eb"
COR_SIDEBAR_TEXTO = "#9fb0c9"
COR_SIDEBAR_TEXTO_ATIVO = "#ffffff"
COR_SIDEBAR_SUB = "#64748b"

LARGURA_SIDEBAR = 240

# ============================================================
# TIPOGRAFIA
# ============================================================
FONTE_TITULO = ("Segoe UI", 26, "bold")
FONTE_SUBTITULO = ("Segoe UI", 13)
FONTE_PADRAO = ("Segoe UI", 12)
FONTE_PEQUENA = ("Segoe UI", 11)
FONTE_BOTAO = ("Segoe UI", 12, "bold")
FONTE_MENU = ("Segoe UI", 13)
FONTE_CARD_TITULO = ("Segoe UI", 14, "bold")
FONTE_CARD_DESC = ("Segoe UI", 12)

# ============================================================
# LAYOUT
# ============================================================
RAIO_CARD = 14
PADDING_PADRAO = 20


def aplicar_tema():
    """Configura aparência global do CustomTkinter."""
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")


# Alias compatível
aplicar_tema_global = aplicar_tema
