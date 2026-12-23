from __future__ import annotations

from ...core import debloat
from ...data.bloatware import BLOATWARE
from ..widgets import Page, Row, Scroll, button, hbox, label


class DebloatPage(Page):
    title = "Remover bloatware"
    subtitle = ("Apps que vêm de fábrica e quase ninguém usa. Só aparecem os instalados neste PC; "
                "tudo pode ser reinstalado pela Microsoft Store.")

    def __init__(self, app):
        super().__init__(app)
        self.rows: dict[str, tuple] = {}
        self._loading = False
        self.scroll = Scroll()
        self.body.addWidget(self.scroll, 1)
        self.count = label("", muted=True, wrap=False)
        self.body.addLayout(hbox(
            self.count,
            button("Selecionar sugeridos", self._select_suggested, "link"),
            button("Limpar seleção", lambda: self._select(set()), "link"),
            None,
            button("Atualizar lista", self.refresh, icon="\uE72C"),
            button("Remover selecionados", self._remove, "primary", "\uE74D"),
        ))
        self._loaded = False

    def on_show(self) -> None:
        if not self._loaded:
            self.refresh()

    def refresh(self) -> None:
        if self._loading:
            return
        self._loading = True
        self.count.setText("Procurando apps instalados…")
        self.app.tasks.query(debloat.installed_packages, self._populate)

    def _populate(self, installed: list[str]) -> None:
        self._loading, self._loaded = False, bool(installed)
        self.scroll.clear()
        self.rows = {}
        for bloat_id, name, suggested in BLOATWARE:
            matches = debloat.match(installed, bloat_id)
            if not matches:
                continue
            row = Row(name, ", ".join(matches))
            row.add_badge("sugerido", "success") if suggested else row.add_badge("opcional", "info")
            row.set_checked(suggested)
            row.check.toggled.connect(self._update_count)
            self.scroll.add(row)
            self.rows[bloat_id] = (row, name, matches, suggested)
        if not self.rows:
            text = ("Nenhum bloatware conhecido encontrado. 🎉" if installed
                    else "Não foi possível listar os apps instalados.")
            self.scroll.add(label(text, muted=True))
        self._update_count()

    def _update_count(self) -> None:
        chosen = sum(row.checked for row, *_ in self.rows.values())
        self.count.setText(f"{chosen} de {len(self.rows)} selecionados")

    def _select(self, ids: set[str]) -> None:
        for bloat_id, (row, *_) in self.rows.items():
            row.set_checked(bloat_id in ids)

    def _select_suggested(self) -> None:
        self._select({bloat_id for bloat_id, (*_, suggested) in self.rows.items() if suggested})

    def _remove(self) -> None:
        chosen = [(name, matches) for row, name, matches, _ in self.rows.values() if row.checked]
        if not chosen:
            self.app.notify("Nada selecionado", "Marque pelo menos um app.")
            return
        if not self.app.confirm("Remover apps", f"Remover {len(chosen)} app(s)?",
                                ", ".join(name for name, _ in chosen)):
            return
        names = [package for _, matches in chosen for package in matches]

        def done(_):
            self._loading = False
            self.refresh()

        self.app.run_task("Removendo bloatware", lambda log: debloat.remove(names, log), done)
