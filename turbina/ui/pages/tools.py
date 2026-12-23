from __future__ import annotations

import os
import subprocess

from PySide6.QtWidgets import QWidget

from ...core import shell
from ...data import tools
from ..widgets import Grid, Page, Row, Scroll, button, label


class ToolsPage(Page):
    title = "Ferramentas"
    subtitle = "Reparo do Windows, atalhos para as ferramentas do sistema e utilitários da comunidade."

    def __init__(self, app):
        super().__init__(app)
        scroll = Scroll()
        self.body.addWidget(scroll, 1)

        scroll.add(label("Reparo e manutenção", "section"))
        repairs = []
        for repair in tools.REPAIRS:
            row = Row(repair.name, repair.description, checkable=False)
            if repair.warning:
                row.add_warning(repair.warning)
            row.add_side(button("Executar", lambda r=repair: self._repair(r)))
            repairs.append(row)
        scroll.add(Grid(repairs, 2))

        scroll.add(label("Ferramentas do Windows", "section"))
        scroll.add(Grid([button(name, lambda c=command: self._open(c)) for name, command in tools.SHORTCUTS], 4))

        scroll.add(label("Ferramentas externas", "section"))
        externals: list[QWidget] = []
        for name, description, command in tools.EXTERNAL:
            row = Row(name, description, checkable=False)
            row.add_side(button("Abrir", lambda n=name, c=command: self._external(n, c)))
            externals.append(row)
        scroll.add(Grid(externals, 2))

    def _repair(self, repair) -> None:
        if not self.app.confirm(repair.name, f"Executar '{repair.name}'?", repair.warning or repair.description):
            return
        encoding = repair.encoding or None
        self.app.run_task(repair.name, lambda log: all(
            [shell.cmd(command, log=log, encoding=encoding).ok for command in repair.commands]))

    def _open(self, command: str) -> None:
        try:
            if command.startswith("shell:"):
                subprocess.Popen(["explorer.exe", command])
            else:
                os.startfile(command)
        except OSError as exc:
            self.app.notify("Não foi possível abrir", f"{command}: {exc}\n\nPode não existir nesta edição.")

    def _external(self, name: str, command: str) -> None:
        if not self.app.confirm(
                name, "Isto baixa e executa um script de terceiros, com os mesmos privilégios do Turbina.",
                f"Comando oficial do projeto:\n{command}"):
            return
        self.app.log(f"▶ Abrindo {name} em uma nova janela: {command}")
        subprocess.Popen(["powershell.exe", "-NoExit", "-ExecutionPolicy", "Bypass", "-Command", command],
                         creationflags=subprocess.CREATE_NEW_CONSOLE)
