"""
Ponto de entrada da versão CustomTkinter do app.
"""
import sys
import os
import tkinter as tk
from tkinter import messagebox

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from core.config import carregar_config
from core.database import inicializar_banco
from core.migracoes import aplicar_migracoes

from ui_ctk.tema import aplicar_tema
from ui_ctk.janela_principal import JanelaPrincipalCTK


def _set_app_user_model_id():
    """Força o Windows a usar o ícone do .exe na barra de tarefas."""
    try:
        import ctypes
        myappid = "Bistecao.SistemaCompras.App.1"
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
    except Exception:
        pass


def _aplicar_icone_janela(app):
    """Aplica o ícone na janela (barra de tarefas + título)."""
    import sys
    from pathlib import Path

    if getattr(sys, 'frozen', False):
        raiz = Path(sys.executable).parent
    else:
        raiz = Path(__file__).resolve().parent

    caminho_ico = raiz / "icone.ico"

    if not caminho_ico.exists():
        return

    # 1. Método iconbitmap padrão (título da janela)
    try:
        app.iconbitmap(default=str(caminho_ico))
    except Exception:
        try:
            app.iconbitmap(str(caminho_ico))
        except Exception:
            pass

    # 2. Método wm_iconbitmap (mais baixo nível, pega melhor)
    try:
        app.wm_iconbitmap(str(caminho_ico))
    except Exception:
        pass

    # 3. Método via tk call direto
    try:
        app.tk.call('wm', 'iconbitmap', app._w, '-default', str(caminho_ico))
    except Exception:
        pass


def main():
    _set_app_user_model_id()   # ← PRIMEIRA coisa

    try:
        config = carregar_config()
    except Exception as e:
        root = tk.Tk(); root.withdraw()
        messagebox.showerror("Erro ao carregar config", str(e))
        return

    try:
        inicializar_banco()
        aplicar_migracoes()
    except Exception as e:
        root = tk.Tk(); root.withdraw()
        messagebox.showerror("Erro ao inicializar banco", str(e))
        return

    aplicar_tema()

    app = JanelaPrincipalCTK(config)

    # ===== Aplica o ícone em vários momentos =====
    _aplicar_icone_janela(app)
    app.after(50,   lambda: _aplicar_icone_janela(app))
    app.after(200,  lambda: _aplicar_icone_janela(app))
    app.after(500,  lambda: _aplicar_icone_janela(app))
    app.after(1000, lambda: _aplicar_icone_janela(app))
    app.after(2000, lambda: _aplicar_icone_janela(app))

    app.mainloop()


if __name__ == "__main__":
    main()