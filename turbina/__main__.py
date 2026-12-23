"""Ponto de entrada: `python -m turbina`."""

from __future__ import annotations

import argparse
import sys


def selftest() -> int:
    """Monta e desenha todas as páginas sem exibir a janela. Usado para validar o .exe."""
    import tempfile
    import traceback
    from pathlib import Path

    from PySide6.QtWidgets import QApplication

    from turbina.ui.main_window import MainWindow
    from turbina.ui.pages import PAGES
    from turbina.ui.theme import stylesheet

    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setStyleSheet(stylesheet())
    try:
        with tempfile.TemporaryDirectory() as folder:
            window = MainWindow(journal_file=Path(folder) / "historico.json", load_details=False)
            for page_id, *_ in PAGES:
                window.navigate(page_id)
                window.grab()  # força o desenho: erros de pintura aparecem aqui
    except Exception:  # no .exe, uma exceção solta abriria um diálogo e travaria a automação
        if sys.stderr:
            traceback.print_exc()
        return 1
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="turbina", description="Otimizador de Windows por Joabe Alves.")
    parser.add_argument("--sem-admin", action="store_true", help=argparse.SUPPRESS)
    parser.add_argument("--selftest", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args(argv)
    if sys.platform != "win32":
        print("O Turbina só funciona no Windows.")
        return 1

    from turbina import APP_NAME, paths
    from turbina.core import admin

    if args.selftest:
        return selftest()
    instance = admin.acquire_single_instance()
    if instance is None:
        admin.focus_existing_window()
        return 0
    if sys.stderr is None:  # pythonw/.exe: sem console, então os erros vão para um arquivo
        sys.stderr = open(paths.data_dir() / "erros.log", "a", encoding="utf-8", buffering=1)

    from PySide6.QtWidgets import QApplication

    from turbina.ui.main_window import MainWindow
    from turbina.ui.theme import stylesheet
    from turbina.ui.widgets import app_icon

    app = QApplication(sys.argv[:1])
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    app.setStyleSheet(stylesheet())
    app.setWindowIcon(app_icon())
    window = MainWindow()
    window.show()
    code = app.exec()
    window.tasks.wait_operations()
    return code


if __name__ == "__main__":
    sys.exit(main())
