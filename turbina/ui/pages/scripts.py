from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFileDialog, QListWidget, QListWidgetItem, QPlainTextEdit, QSplitter

from ... import paths
from ...core import shell
from ..widgets import Page, button, hbox

EXTENSIONS = (".bat", ".cmd", ".ps1", ".reg")


def read_script(path: Path) -> str:
    data = path.read_bytes()[:200_000]
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16", errors="replace")
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", errors="replace")


class ScriptsPage(Page):
    title = "Meus scripts"
    subtitle = "Coloque seus .bat, .cmd, .ps1 ou .reg na pasta de scripts e rode daqui, com pré-visualização."

    def __init__(self, app):
        super().__init__(app)
        self.files = QListWidget()
        self.preview = QPlainTextEdit(readOnly=True)
        self.preview.setLineWrapMode(QPlainTextEdit.LineWrapMode.NoWrap)
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.addWidget(self.files)
        splitter.addWidget(self.preview)
        splitter.setSizes([280, 700])
        self.body.addWidget(splitter, 1)
        self.files.currentItemChanged.connect(lambda *_: self._show_preview())
        self.body.addLayout(hbox(
            button("Adicionar arquivo…", self._add, icon="\uE710"),
            button("Abrir pasta", lambda: os.startfile(paths.scripts_dir()), icon="\uE838"),
            button("Atualizar", self.refresh, icon="\uE72C"),
            None,
            button("Executar", self._execute, "primary", "\uE768"),
        ))

    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        current = self._current()
        self.files.clear()
        for path in sorted(paths.scripts_dir().iterdir()):
            if path.is_file() and path.suffix.lower() in EXTENSIONS:
                item = QListWidgetItem(path.name)
                item.setData(Qt.ItemDataRole.UserRole, str(path))
                self.files.addItem(item)
                if current == path:
                    self.files.setCurrentItem(item)
        if self.files.currentItem() is None and self.files.count():
            self.files.setCurrentRow(0)
        self._show_preview()

    def _current(self) -> Path | None:
        item = self.files.currentItem()
        return Path(item.data(Qt.ItemDataRole.UserRole)) if item else None

    def _show_preview(self) -> None:
        path = self._current()
        try:
            self.preview.setPlainText(read_script(path) if path else "Nenhum script na pasta.")
        except OSError as exc:
            self.preview.setPlainText(str(exc))

    def _add(self) -> None:
        source, _ = QFileDialog.getOpenFileName(self, "Adicionar script", "", "Scripts (*.bat *.cmd *.ps1 *.reg)")
        if not source:
            return
        target = paths.scripts_dir() / Path(source).name
        if target.exists() and not self.app.confirm("Substituir", f"{target.name} já existe. Substituir?"):
            return
        try:
            shutil.copyfile(source, target)
        except (OSError, shutil.SameFileError) as exc:
            self.app.notify("Erro", str(exc))
        self.refresh()

    def _execute(self) -> None:
        path = self._current()
        if not path or not self.app.confirm(
                "Executar script", f"Executar {path.name}?",
                "Só execute scripts em que você confia. Confira o conteúdo na pré-visualização."):
            return
        suffix = path.suffix.lower()
        if suffix == ".reg":
            self.app.run_task(f"Importando {path.name}",
                              lambda log: shell.run(["reg.exe", "import", str(path)], log=log).ok)
            return
        command = (["powershell.exe", "-NoExit", "-ExecutionPolicy", "Bypass", "-File", str(path)]
                   if suffix == ".ps1" else f'cmd.exe /d /s /k ""{path}""')
        self.app.log(f"▶ Executando {path.name} em uma nova janela")
        subprocess.Popen(command, cwd=path.parent, creationflags=subprocess.CREATE_NEW_CONSOLE)
