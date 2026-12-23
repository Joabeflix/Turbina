from __future__ import annotations

from datetime import datetime

from ...data.tweaks import TWEAKS
from ..widgets import Page, Row, Scroll, button, hbox, label

_BY_ID = {t.id: t for t in TWEAKS}


def _when(value: str) -> str:
    return datetime.fromisoformat(value).strftime("%d/%m/%Y %H:%M")


class HistoryPage(Page):
    title = "Histórico"
    subtitle = "Tudo que o Turbina alterou, com o estado original guardado para desfazer."

    def __init__(self, app):
        super().__init__(app)
        self.scroll = Scroll()
        self.body.addWidget(self.scroll, 1)
        self.revert_all = button("Reverter tudo", self._revert_all, "danger", "\uE7A7")
        self.body.addLayout(hbox(button("Atualizar", self.refresh, icon="\uE72C"), None, self.revert_all))

    def on_show(self) -> None:
        self.refresh()

    def refresh(self) -> None:
        self.scroll.clear()
        entries = self.app.journal.entries
        for entry in reversed(entries):
            reverted = entry.get("reverted")
            text = f"Aplicado em {_when(entry['date'])}"
            if reverted:
                text += f" · revertido em {_when(reverted)}"
            row = Row(entry["name"], text, checkable=False)
            row.add_badge("Revertido" if reverted else "Ativo", "neutral" if reverted else "success")
            if not reverted and entry["tweak_id"] in _BY_ID:
                row.add_side(button("Reverter", lambda t=_BY_ID[entry["tweak_id"]]: self._revert([t]), "link"))
            self.scroll.add(row)
        if not entries:
            self.scroll.add(label("Nenhuma alteração ainda.", muted=True))
        self.revert_all.setEnabled(any(not e.get("reverted") for e in entries))

    def _revert_all(self) -> None:
        active = [e["tweak_id"] for e in reversed(self.app.journal.entries) if not e.get("reverted")]
        self._revert([_BY_ID[i] for i in active if i in _BY_ID])

    def _revert(self, tweaks: list) -> None:
        if not tweaks or not self.app.confirm(
                "Reverter", f"Voltar {len(tweaks)} ajuste(s) ao estado anterior?"):
            return
        engine = self.app.engine
        self.app.run_task("Revertendo ajustes", lambda log: [engine.revert(t, log) for t in tweaks],
                          lambda _: self.refresh())
