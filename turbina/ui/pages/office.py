from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QGridLayout

from ... import paths
from ...core import office
from ...data.apps import OFFICE
from ..widgets import Card, Page, Scroll, TextDialog, button, hbox, label


class OfficePage(Page):
    title = "Pacote Office"
    subtitle = "Instalação pela ferramenta oficial da Microsoft (Office Deployment Tool), do jeito que você escolher."

    def __init__(self, app):
        super().__init__(app)
        scroll = Scroll()
        self.body.addWidget(scroll, 1)

        version = Card("1. Versão")
        self.product = QComboBox()
        for product in office.PRODUCTS:
            self.product.addItem(product.name, product)
        self.arch = QComboBox()
        self.arch.addItem("64 bits (recomendado)", "64")
        self.arch.addItem("32 bits", "32")
        self.language = QComboBox()
        for code, name in office.LANGUAGES:
            self.language.addItem(name, code)
        version.body.addLayout(hbox(self.product, self.arch, self.language, None))
        self.license = label("", muted=True)
        version.body.addWidget(self.license)
        self.product.currentIndexChanged.connect(self._show_license)
        self._show_license()
        scroll.add(version)

        applications = Card("2. Aplicativos")
        grid = QGridLayout()
        grid.setVerticalSpacing(10)
        self.checks = {}
        for index, (app_id, name, default) in enumerate(office.APPS):
            self.checks[app_id] = QCheckBox(name)
            self.checks[app_id].setChecked(default)
            grid.addWidget(self.checks[app_id], index // 4, index % 4)
        applications.body.addLayout(grid)
        self.remove_msi = QCheckBox("Remover versões antigas do Office instaladas por MSI")
        self.remove_msi.setChecked(True)
        applications.body.addSpacing(6)
        applications.body.addWidget(self.remove_msi)
        scroll.add(applications)

        notes = Card("Sobre a ativação")
        notes.body.addWidget(label(
            "O download vem dos servidores da Microsoft e precisa de uma assinatura Microsoft 365 ou de uma "
            "chave de produto válida para ativar. Sem licença, use uma das alternativas gratuitas.", muted=True))
        notes.body.addLayout(hbox(
            button("Resgatar chave em office.com/setup",
                   lambda: QDesktopServices.openUrl(QUrl("https://office.com/setup")), "link"),
            button("Alternativas gratuitas (LibreOffice, ONLYOFFICE)",
                   lambda: app.navigate("apps").show_category(OFFICE), "link"),
            None,
        ))
        scroll.add(notes)

        self.body.addLayout(hbox(
            button("Ver configuração (XML)", self._show_xml, icon="\uE943"),
            button("Baixar instalador offline…", self._offline, icon="\uE74E"),
            None,
            button("Instalar Office", self._install, "primary", "\uE896"),
        ))

    def _show_license(self) -> None:
        product = self.product.currentData()
        self.license.setText(f"Licença necessária: {product.license}")

    def _config(self) -> str:
        return office.build_config(
            self.product.currentData(),
            {app_id for app_id, check in self.checks.items() if check.isChecked()},
            language=self.language.currentData(),
            arch=self.arch.currentData(),
            remove_msi=self.remove_msi.isChecked(),
        )

    def _show_xml(self) -> None:
        TextDialog(self, "configuration.xml", self._config()).exec()

    def _install(self) -> None:
        name = self.product.currentText()
        if self.app.confirm("Instalar Office", f"Instalar {name}?",
                            "Feche os programas do Office antes. O download tem alguns GB."):
            config = self._config()
            self.app.run_task("Instalação do Office", lambda log: office.install(config, log),
                              lambda ok: ok is False and self.app.notify("Office", "A instalação falhou. Veja o log."))

    def _offline(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Pasta para o instalador offline",
                                                  str(paths.downloads_dir()))
        if folder:
            config, target = self._config(), Path(folder) / "Office_offline"
            self.app.run_task("Download offline do Office",
                              lambda log: office.download_offline(config, target, log))
