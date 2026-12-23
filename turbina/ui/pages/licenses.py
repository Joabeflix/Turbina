from __future__ import annotations

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QApplication, QLineEdit

from ...core import licensing
from ...data.apps import OFFICE
from ..widgets import Card, Page, Scroll, badge, button, hbox, label, set_badge


def _open(url: str):
    return lambda: QDesktopServices.openUrl(QUrl(url))


class LicensesPage(Page):
    title = "Licenças"
    subtitle = "Situação da ativação do Windows e do Office, usando apenas os meios oficiais da Microsoft."

    def __init__(self, app):
        super().__init__(app)
        self.oem_key = ""
        self._queried = False
        scroll = Scroll()
        self.body.addWidget(scroll, 1)

        windows = Card("Windows")
        self.status = badge("Consultando…")
        windows.body.addLayout(hbox(self.status, None, button("Atualizar", self.refresh, "link", "\uE72C")))
        self.details = label("", muted=True)
        windows.body.addWidget(self.details)
        self.oem = label("", wrap=False)
        self.show_key = button("Mostrar", self._toggle_key, "link")
        self.copy_key = button("Copiar", lambda: QApplication.clipboard().setText(self.oem_key), "link")
        windows.body.addLayout(hbox(label("Chave de fábrica (BIOS):", muted=True, wrap=False),
                                    self.oem, self.show_key, self.copy_key, None))
        windows.body.addLayout(hbox(
            button("Ativar licença instalada", self._activate_windows, "primary", "\uE8D7"),
            button("Configurações de ativação / solucionador", _open("ms-settings:activation"), icon="\uE713"),
            None,
        ))
        scroll.add(windows)

        activate = Card("Ativar com a sua chave")
        activate.body.addWidget(label("Use uma chave comprada ou a chave de fábrica do seu computador.", muted=True))
        self.key = QLineEdit(placeholderText="XXXXX-XXXXX-XXXXX-XXXXX-XXXXX", maxLength=29)
        self.key.setFixedWidth(330)
        activate.body.addLayout(hbox(self.key, button("Ativar", self._activate, "primary", "\uE8D7"), None))
        scroll.add(activate)

        office = Card("Office")
        office.body.addLayout(hbox(
            button("Ver status do Office", lambda: app.run_task("Status do Office", licensing.office_status)),
            button("Ativar licença instalada", self._activate_office, "primary", "\uE8D7"),
            button("Resgatar chave (office.com/setup)", _open("https://office.com/setup")),
            None,
        ))
        office.body.addWidget(label("Para uma compra avulsa, informe sua chave; para Microsoft 365, entre no "
                                    "Office com a conta que possui a assinatura.", muted=True))
        self.office_key = QLineEdit(placeholderText="XXXXX-XXXXX-XXXXX-XXXXX-XXXXX", maxLength=29)
        self.office_key.setFixedWidth(330)
        office.body.addLayout(hbox(
            self.office_key,
            button("Instalar chave e ativar", self._activate_office_key, icon="\uE8D7"),
            None,
        ))
        scroll.add(office)

        free = Card("Sem licença de Office?")
        free.body.addWidget(label("LibreOffice e ONLYOFFICE são gratuitos e abrem arquivos do Word, Excel e "
                                  "PowerPoint.", muted=True))
        free.body.addLayout(hbox(
            button("Instalar alternativas gratuitas", lambda: app.navigate("apps").show_category(OFFICE)), None))
        scroll.add(free)
        self._show_key_controls()

    def on_show(self) -> None:
        if not self._queried:
            self.refresh()

    def refresh(self) -> None:
        self._queried = True
        set_badge(self.status, "Consultando…", "neutral")
        self.app.tasks.query(licensing.windows_status, self._set_status)

    def _set_status(self, data: dict) -> None:
        code = data.get("status")
        if code is None:
            set_badge(self.status, "Não foi possível consultar", "warning")
        else:
            set_badge(self.status, licensing.status_text(code), "success" if code == 1 else "danger")
        partial = data.get("partial_key")
        self.details.setText("\n".join(filter(None, (
            data.get("name"), f"Chave instalada termina em {partial}" if partial else ""))))
        self.oem_key = data.get("oem_key") or ""
        self._show_key_controls()

    def _show_key_controls(self) -> None:
        self.oem.setText(f"•••••-•••••-•••••-•••••-{self.oem_key[-5:]}" if self.oem_key else "não encontrada")
        self.show_key.setText("Mostrar")
        self.show_key.setVisible(bool(self.oem_key))
        self.copy_key.setVisible(bool(self.oem_key))

    def _toggle_key(self) -> None:
        if self.show_key.text() == "Mostrar":
            self.oem.setText(self.oem_key)
            self.show_key.setText("Ocultar")
        else:
            self._show_key_controls()

    def _activate(self) -> None:
        key = licensing.normalize_key(self.key.text())
        if not key:
            self.app.notify("Chave inválida", "Use o formato XXXXX-XXXXX-XXXXX-XXXXX-XXXXX.")
            return
        if not self._require_admin():
            return
        if not self.app.confirm("Ativar Windows", "Instalar esta chave e ativar nos servidores da Microsoft?"):
            return
        self.key.clear()

        def done(ok):
            self.refresh()
            self.app.notify("Ativação", "Comando concluído com sucesso." if ok
                            else "A ativação falhou. Veja o log ou use o solucionador de problemas.")

        self.app.run_task("Ativação do Windows", lambda log: licensing.activate_with_key(key, log), done)

    def _require_admin(self) -> bool:
        if self.app.is_admin:
            return True
        self.app.notify(
            "Administrador necessário",
            "A ativação altera licenças do Windows. Use o botão “Reabrir como admin” na barra lateral e tente de novo.")
        return False

    def _activation_finished(self, product: str, ok: bool) -> None:
        self.app.notify(product, "Comando concluído com sucesso." if ok
                        else "A ativação falhou. Veja o log e confira se a licença existe e está válida.")
        if product == "Ativação do Windows":
            self.refresh()

    def _activate_windows(self) -> None:
        if not self._require_admin():
            return
        if not self.app.confirm(
                "Ativar Windows",
                "Tentar ativar a licença já instalada nos servidores oficiais da Microsoft?"):
            return
        self.app.run_task(
            "Ativação do Windows",
            licensing.activate_windows,
            lambda ok: self._activation_finished("Ativação do Windows", ok),
        )

    def _activate_office(self) -> None:
        self._run_office_activation("")

    def _activate_office_key(self) -> None:
        key = licensing.normalize_key(self.office_key.text())
        if not key:
            self.app.notify("Chave inválida", "Use o formato XXXXX-XXXXX-XXXXX-XXXXX-XXXXX.")
            return
        self.office_key.clear()
        self._run_office_activation(key)

    def _run_office_activation(self, key: str) -> None:
        if not self._require_admin():
            self.office_key.setText(key)
            return
        message = ("Instalar esta chave do Office e tentar ativar nos servidores da Microsoft?"
                   if key else
                   "Tentar ativar a licença do Office já instalada nos servidores da Microsoft?")
        if not self.app.confirm("Ativar Office", message):
            return
        self.app.run_task(
            "Ativação do Office",
            lambda log: licensing.activate_office(log, key),
            lambda ok: self._activation_finished("Ativação do Office", ok),
        )
