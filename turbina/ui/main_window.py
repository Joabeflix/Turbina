"""Janela principal: barra lateral, páginas e console de atividades."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QApplication, QButtonGroup, QFrame, QMainWindow, QMessageBox, QPlainTextEdit,
                               QProgressBar, QPushButton, QSplitter, QStackedWidget, QVBoxLayout, QWidget)

from .. import APP_NAME, AUTHOR, VERSION, paths
from ..core import admin, sysinfo
from ..core.engine import Engine, Journal
from .pages import PAGES
from .tasks import TaskRunner
from .widgets import app_icon, badge, button, glyph_icon, hbox, label


class Console(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 6, 20, 10)
        self.status = label("Pronto.", muted=True, wrap=False)
        self.progress = QProgressBar(textVisible=False)
        self.progress.setRange(0, 0)
        self.progress.setFixedWidth(160)
        self.progress.hide()
        self.output = QPlainTextEdit(readOnly=True)
        self.output.setMaximumBlockCount(5000)
        self.output.setPlaceholderText("Os detalhes de tudo que o Turbina executar aparecem aqui.")
        layout.addLayout(hbox(
            self.status, self.progress, None,
            button("Copiar log", lambda: QApplication.clipboard().setText(self.output.toPlainText()), kind="link"),
            button("Limpar", self.output.clear, kind="link"),
        ))
        layout.addWidget(self.output)


class MainWindow(QMainWindow):
    details_loaded = Signal()

    def __init__(self, journal_file=None, load_details: bool = True):
        super().__init__()
        self.setWindowTitle(f"{APP_NAME} — por {AUTHOR}")
        self.setWindowIcon(app_icon())
        self.resize(1280, 840)
        self.setMinimumSize(1080, 700)
        self.info = sysinfo.quick_info()
        self.details_ready = False
        self.journal = Journal(journal_file or paths.data_dir() / "historico.json")
        self.engine = Engine(self.journal)
        self.is_admin = admin.is_admin()
        self._log_file = paths.data_dir() / "turbina.log"

        self.tasks = TaskRunner(self)
        self.tasks.log.connect(self.log)
        self.tasks.busy_changed.connect(self._set_busy)

        self.console = Console()
        self.stack = QStackedWidget()
        self.pages = {}
        self.nav = {}
        sidebar = self._build_sidebar()

        splitter = QSplitter(Qt.Orientation.Vertical)
        splitter.addWidget(self.stack)
        splitter.addWidget(self.console)
        splitter.setStretchFactor(0, 1)
        splitter.setSizes([660, 160])
        splitter.setCollapsible(0, False)

        central = QWidget()
        central.setObjectName("page")
        layout = hbox(sidebar, spacing=0)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(splitter, 1)
        central.setLayout(layout)
        self.setCentralWidget(central)
        self.navigate("home")

        if load_details:
            self.tasks.query(lambda: sysinfo.load_details(self.info), self._on_details)

    def _build_sidebar(self) -> QFrame:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(224)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(12, 18, 12, 12)
        layout.setSpacing(2)
        layout.addWidget(label(f"⚡ {APP_NAME}", "brand"))
        layout.addWidget(label(f"por {AUTHOR}", "creator"))
        layout.addSpacing(14)
        group = QButtonGroup(self)
        for page_id, text, icon, factory in PAGES:
            page = factory(self)
            self.pages[page_id] = page
            self.stack.addWidget(page)
            entry = QPushButton(f"  {text}")
            entry.setObjectName("nav")
            entry.setCheckable(True)
            entry.setIcon(glyph_icon(icon))
            entry.setCursor(Qt.CursorShape.PointingHandCursor)
            entry.clicked.connect(lambda _=False, target=page_id: self.navigate(target))
            group.addButton(entry)
            self.nav[page_id] = entry
            layout.addWidget(entry)
        layout.addStretch()
        if self.is_admin:
            layout.addWidget(badge("✔ Administrador", "success"))
        else:
            layout.addWidget(badge("Sem administrador", "warning"))
            layout.addWidget(button("Reabrir como admin", self.elevate, icon="\uE7EF"))
        layout.addWidget(label(f"versão {VERSION}", muted=True))
        return sidebar

    def navigate(self, page_id: str):
        page = self.pages[page_id]
        self.stack.setCurrentWidget(page)
        self.nav[page_id].setChecked(True)
        page.on_show()
        return page

    def _on_details(self, info) -> None:
        self.info = info
        self.details_ready = True
        self.details_loaded.emit()

    def log(self, line: str) -> None:
        self.console.output.appendPlainText(line)
        try:
            with open(self._log_file, "a", encoding="utf-8") as file:
                file.write(f"{datetime.now():%Y-%m-%d %H:%M:%S} {line}\n")
        except OSError:
            pass  # o log em arquivo é só um apoio; o console continua funcionando

    def _set_busy(self, count: int, title: str) -> None:
        self.console.progress.setVisible(count > 0)
        queued = f"  (+{count - 1} na fila)" if count > 1 else ""
        self.console.status.setText(f"Executando: {title}{queued}" if count else "Pronto.")

    def run_task(self, title: str, work, on_done=None) -> None:
        self.log(f"━━ {title}")
        self.tasks.run(title, work, on_done)

    def confirm(self, title: str, message: str, details: str = "") -> bool:
        box = QMessageBox(QMessageBox.Icon.Question, title, message, parent=self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        if details:
            box.setInformativeText(details)
        yes = box.addButton("Sim, continuar", QMessageBox.ButtonRole.AcceptRole)
        box.addButton("Cancelar", QMessageBox.ButtonRole.RejectRole)
        box.exec()
        return box.clickedButton() is yes

    def notify(self, title: str, message: str) -> None:
        box = QMessageBox(QMessageBox.Icon.Information, title, message, parent=self)
        box.setTextFormat(Qt.TextFormat.PlainText)
        box.exec()

    def elevate(self) -> None:
        if self.tasks.busy:
            self.notify("Aguarde", "Há uma operação em andamento.")
        elif admin.relaunch_as_admin([]):
            self.close()

    def closeEvent(self, event) -> None:
        if self.tasks.busy and not self.confirm(
                "Operação em andamento",
                "Fechar a janela? A operação termina em segundo plano, sem mostrar o progresso."):
            event.ignore()
            return
        super().closeEvent(event)
