from __future__ import annotations

from ...core import cleanup
from ..widgets import Page, Row, Scroll, button, hbox, label, set_badge


class CleanupPage(Page):
    title = "Limpeza"
    subtitle = "Libere espaço apagando arquivos temporários. Arquivos em uso são mantidos."

    def __init__(self, app):
        super().__init__(app)
        self.sizes: dict[str, int] = {}
        self._pending: set[str] = set()
        scroll = Scroll()
        self.body.addWidget(scroll, 1)
        self.rows, self.badges = {}, {}
        for target in cleanup.TARGETS:
            row = Row(target.name, target.description)
            self.badges[target.id] = row.add_badge("", "info")
            row.set_checked(target.selected)
            row.check.toggled.connect(self._update_total)
            scroll.add(row)
            self.rows[target.id] = row
        self.total = label("", "cardTitle", wrap=False)
        self.body.addLayout(hbox(
            self.total, None,
            button("Analisar novamente", self.analyze, icon="\uE72C"),
            button("Limpar selecionados", self._clean, "primary", "\uEA99"),
        ))

    def on_show(self) -> None:
        if not self.sizes:
            self.analyze()

    def analyze(self) -> None:
        # Uma consulta por item: a Lixeira pode demorar e não deve segurar o resto.
        for target in cleanup.TARGETS:
            if target.id in self._pending:
                continue
            self._pending.add(target.id)
            set_badge(self.badges[target.id], "calculando…", "neutral")
            self.app.tasks.query(lambda t=target: (t.id, cleanup.size_of(t)), self._set_size)
        self._update_total()

    def _set_size(self, result: tuple[str, int]) -> None:
        target_id, size = result
        self._pending.discard(target_id)
        self.sizes[target_id] = size
        set_badge(self.badges[target_id], cleanup.format_size(size), "info")
        self._update_total()

    def _update_total(self) -> None:
        total = sum(size for target_id, size in self.sizes.items() if self.rows[target_id].checked)
        more = " (calculando…)" if self._pending else ""
        self.total.setText(f"Selecionado: {cleanup.format_size(total)}{more}")

    def _clean(self) -> None:
        targets = [t for t in cleanup.TARGETS if self.rows[t.id].checked]
        if not targets:
            self.app.notify("Nada selecionado", "Marque pelo menos um item.")
            return
        warnings = []
        if any(t.id == "browsers" for t in targets):
            warnings.append("Feche os navegadores antes de limpar o cache deles.")
        if any(t.id == "recycle" for t in targets):
            warnings.append("A Lixeira será esvaziada de forma permanente.")
        if not self.app.confirm("Limpeza", f"Limpar {len(targets)} item(ns)?", "\n".join(warnings)):
            return

        def done(freed):
            self.analyze()
            if freed is not None:
                self.app.notify("Limpeza concluída", f"Espaço liberado: {cleanup.format_size(freed)}")

        sizes = dict(self.sizes)
        self.app.run_task("Limpeza",
                          lambda log: sum(cleanup.clean(t, log, sizes.get(t.id, 0)) for t in targets), done)
