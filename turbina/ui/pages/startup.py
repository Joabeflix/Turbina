from __future__ import annotations

from ...core import startup
from ..widgets import Page, Row, Scroll, button, hbox, label


class StartupPage(Page):
    title = "Inicialização"
    subtitle = ("Desmarque o que não precisa abrir junto com o Windows. "
                "O efeito é o mesmo do Gerenciador de Tarefas e pode ser desfeito a qualquer momento.")

    def __init__(self, app):
        super().__init__(app)
        self.scroll = Scroll()
        self.body.addWidget(self.scroll, 1)
        self.count = label("", muted=True, wrap=False)
        self.body.addLayout(hbox(self.count, None, button("Atualizar", self.refresh, icon="\uE72C")))

    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        self.scroll.clear()
        self.items = startup.list_items()
        for item in self.items:
            row = Row(item.name, item.command)
            row.add_badge(item.source.label)
            row.check.setChecked(item.enabled)
            row.check.toggled.connect(lambda value, i=item, r=row: self._toggle(i, r, value))
            self.scroll.add(row)
        if not self.items:
            self.scroll.add(label("Nenhum programa de inicialização encontrado.", muted=True))
        self._update_count()

    def _toggle(self, item, row, enabled: bool) -> None:
        try:
            startup.set_enabled(item, enabled)
            self.app.log(f"{'✔ Ativado' if enabled else '✖ Desativado'} na inicialização: {item.name}")
        except OSError as exc:
            row.check.blockSignals(True)
            row.check.setChecked(not enabled)
            row.check.blockSignals(False)
            self.app.notify("Não foi possível alterar",
                            f"{item.name}: {exc}\n\nItens de 'Todos os usuários' exigem administrador.")
        self._update_count()

    def _update_count(self) -> None:
        self.count.setText(f"{sum(i.enabled for i in self.items)} ativos de {len(self.items)}")
