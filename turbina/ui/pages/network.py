from __future__ import annotations

from PySide6.QtWidgets import QComboBox

from ...core import network, shell
from ..widgets import Card, Page, Row, Scroll, button, hbox, label


class NetworkPage(Page):
    title = "Rede e DNS"
    subtitle = "Um DNS mais rápido melhora o carregamento de sites. Também dá para bloquear anúncios ou malware."

    def __init__(self, app):
        super().__init__(app)
        self.adapter_list: list[dict] = []
        scroll = Scroll()
        self.body.addWidget(scroll, 1)

        adapters = Card("Adaptadores conectados")
        self.adapters = label("Consultando…", muted=True)
        adapters.body.addWidget(self.adapters)
        self.provider = QComboBox()
        for name in (*network.DNS_PROVIDERS, network.AUTOMATIC):
            self.provider.addItem(name)
        adapters.body.addLayout(hbox(
            label("DNS:", wrap=False), self.provider,
            button("Aplicar DNS", lambda: self._set_dns(self.provider.currentText()), "primary"), None,
        ))
        scroll.add(adapters)

        speed = Card("Teste de velocidade dos DNS")
        speed.body.addWidget(label("Mede o tempo de resposta real de cada servidor a partir da sua conexão.",
                                   muted=True))
        self.test = button("Testar agora", self._benchmark, icon="\uEC4A")
        speed.body.addLayout(hbox(self.test, None))
        scroll.add(speed)
        self.result_rows: list[Row] = []
        self.results_card = Card()
        self.results_card.hide()
        scroll.add(self.results_card)

        actions = Card("Problemas de conexão")
        actions.body.addLayout(hbox(
            button("Limpar cache DNS", lambda: self._commands("Limpar cache DNS", ("ipconfig /flushdns",))),
            button("Renovar IP", lambda: self._commands("Renovar IP", ("ipconfig /release", "ipconfig /renew"))),
            button("Resetar rede", self._reset, "danger"),
            None,
        ))
        scroll.add(actions)

    def on_show(self) -> None:
        self.app.tasks.query(network.adapters, self._set_adapters)

    def _set_adapters(self, adapters: list[dict]) -> None:
        self.adapter_list = adapters
        lines = []
        for adapter in adapters:
            servers = adapter.get("dns") or []
            servers = [servers] if isinstance(servers, str) else servers
            lines.append(f"{adapter['name']}  ·  {adapter.get('speed', '')}  ·  DNS: "
                         f"{', '.join(servers) or 'automático'}")
        self.adapters.setText("\n".join(lines) or "Nenhum adaptador físico conectado.")

    def _set_dns(self, provider: str) -> None:
        if not self.adapter_list:
            self.app.notify("Rede", "Nenhum adaptador conectado foi encontrado.")
            return
        indexes = [a["index"] for a in self.adapter_list]
        self.app.run_task(f"DNS: {provider}", lambda log: network.set_dns(indexes, provider, log),
                          lambda _: self.on_show())

    def _benchmark(self) -> None:
        self.test.setEnabled(False)
        self.test.setText("Testando…")
        self.app.tasks.query(network.benchmark, self._show_results)

    def _show_results(self, results: list) -> None:
        self.test.setEnabled(True)
        self.test.setText("Testar novamente")
        for row in self.result_rows:
            row.hide()
            row.deleteLater()
        self.result_rows = []
        for position, (name, milliseconds) in enumerate(results):
            text = "sem resposta" if milliseconds is None else f"{milliseconds:.0f} ms"
            row = Row(name, " / ".join(network.DNS_PROVIDERS[name]), checkable=False)
            row.add_badge(text, "success" if position == 0 and milliseconds is not None else "neutral")
            if milliseconds is not None:
                row.add_side(button("Usar", lambda n=name: self._set_dns(n), "link"))
            self.results_card.body.addWidget(row)
            self.result_rows.append(row)
        self.results_card.show()

    def _commands(self, title: str, commands: tuple[str, ...]) -> None:
        self.app.run_task(title, lambda log: all([shell.cmd(c, log=log).ok for c in commands]),
                          lambda _: self.on_show())

    def _reset(self) -> None:
        if self.app.confirm("Resetar rede", "Resetar Winsock e a pilha IP?",
                            "Configurações manuais de IP e DNS podem ser perdidas. Reinicie depois."):
            self._commands("Resetar rede", ("netsh winsock reset", "netsh int ip reset", "ipconfig /flushdns"))
