from __future__ import annotations

import os

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices

from ... import APP_NAME, AUTHOR, VERSION, paths
from ..widgets import Card, Page, Scroll, button, hbox, label

_CREDITS = (
    ("AFaustini/OtimizeWindows", "Ideia e base dos ajustes (GPL-3.0).",
     "https://github.com/AFaustini/OtimizeWindows"),
    ("ChrisTitusTech/winutil", "Referência de ajustes e boas práticas (MIT).",
     "https://github.com/ChrisTitusTech/winutil"),
    ("Raphire/Win11Debloat", "Referência da lista de bloatware (MIT).",
     "https://github.com/Raphire/Win11Debloat"),
)


class AboutPage(Page):
    title = "Sobre"

    def __init__(self, app):
        super().__init__(app)
        scroll = Scroll()
        self.body.addWidget(scroll, 1)

        about = Card()
        about.body.addWidget(label(f"⚡ {APP_NAME} {VERSION}", "brand"))
        about.body.addWidget(label(f"Criado por {AUTHOR}", "cardTitle"))
        about.body.addWidget(label(
            "Central para otimizar, limpar, reparar e preparar computadores com Windows 10 e 11.", muted=True))
        about.body.addLayout(hbox(
            button("Abrir pasta de dados e logs", lambda: os.startfile(paths.data_dir()), icon="\uE838"),
            button("Abrir pasta de downloads", lambda: os.startfile(paths.downloads_dir()), icon="\uE896"),
            None,
        ))
        scroll.add(about)

        credits = Card("Créditos")
        for name, description, url in _CREDITS:
            credits.body.addLayout(hbox(
                button(name, lambda u=url: QDesktopServices.openUrl(QUrl(u)), "link"),
                label(description, muted=True, wrap=False), None))
        scroll.add(credits)

        notice = Card("Aviso")
        notice.body.addWidget(label(
            "Ajustes alteram configurações do Windows. Mantenha o ponto de restauração ativado, leia os avisos "
            "antes de aplicar itens avançados e use o Histórico para desfazer.", muted=True))
        scroll.add(notice)
