from __future__ import annotations

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QGridLayout, QHBoxLayout, QVBoxLayout, QWidget

from ...core import advisor, cleanup, startup, sysinfo, system
from ...core.engine import PARTIAL, PENDING
from ...data.tweaks import TWEAKS
from ..widgets import Card, Meter, Page, ScoreRing, Scroll, button, hbox, label


class HomePage(Page):
    title = "Visão geral"

    def __init__(self, app):
        super().__init__(app)
        info = app.info
        self.subtitle_label.setText(f"{info.computer} · {info.os_name} {info.version} (build {info.build})")
        self.header_actions.addWidget(button("Criar ponto de restauração", self._restore_point, icon="\uE81C"))
        self.header_actions.addWidget(button("Ver recomendações", self._recommended, "primary", "\uE945"))
        scroll = Scroll()
        self.body.addWidget(scroll)

        health = Card("Saúde do PC")
        self.ring = ScoreRing()
        self.suggestions = QVBoxLayout()
        self.suggestions.setAlignment(Qt.AlignmentFlag.AlignTop)
        row = QHBoxLayout()
        row.addWidget(self.ring, 0, Qt.AlignmentFlag.AlignTop)
        row.addSpacing(18)
        row.addLayout(self.suggestions, 1)
        health.body.addLayout(row)
        scroll.add(health)

        meters = QWidget()
        layout = QHBoxLayout(meters)
        layout.setContentsMargins(0, 0, 0, 0)
        self.cpu = Meter("Processador")
        self.ram = Meter("Memória")
        self.disk = Meter(f"Disco {sysinfo.system_drive()}")
        for meter in (self.cpu, self.ram, self.disk):
            layout.addWidget(meter)
        scroll.add(meters)

        specs = Card("Seu computador")
        grid = QGridLayout()
        grid.setHorizontalSpacing(24)
        grid.setColumnStretch(1, 1)
        grid.setColumnStretch(3, 1)
        self.specs = {}
        names = ("Sistema", "Modelo", "Processador", "Placa de vídeo", "Memória RAM", "Armazenamento",
                 "Tipo", "Ligado há")
        for index, name in enumerate(names):
            self.specs[name] = label("…")
            grid.addWidget(label(name, muted=True, wrap=False), index // 2, index % 2 * 2)
            grid.addWidget(self.specs[name], index // 2, index % 2 * 2 + 1)
        specs.body.addLayout(grid)
        scroll.add(specs)

        shortcuts = Card("Atalhos")
        shortcuts.body.addLayout(hbox(
            button("Limpar arquivos", lambda: app.navigate("cleanup"), icon="\uEA99"),
            button("Instalar programas", lambda: app.navigate("apps"), icon="\uE896"),
            button("Instalar Office", lambda: app.navigate("office"), icon="\uE8A5"),
            button("Reparar o Windows", lambda: app.navigate("tools"), icon="\uE90F"),
            None,
        ))
        scroll.add(shortcuts)

        self._cpu_meter = sysinfo.CpuMeter()
        self._analyzing = False
        self._timer = QTimer(self, interval=2000)
        self._timer.timeout.connect(self._tick)
        self._timer.start()
        app.details_loaded.connect(self._on_details)
        self._fill_specs()
        self._message("Analisando o computador…")

    def on_show(self) -> None:
        self._tick()
        self._analyze()

    def _on_details(self) -> None:
        self._fill_specs()
        self._analyze()

    def _fill_specs(self) -> None:
        info = self.app.info
        disk_kind = {True: "SSD", False: "HDD", None: "Disco"}[info.is_ssd]
        uptime = f"{info.uptime_days:.0f} dias" if info.uptime_days >= 1 else f"{info.uptime_days * 24:.0f} horas"
        values = {
            "Sistema": f"{info.os_name} {info.version}",
            "Modelo": info.model or "—",
            "Processador": f"{info.cpu} ({info.threads} threads)",
            "Placa de vídeo": ", ".join(info.gpus) or ("—" if self.app.details_ready else "…"),
            "Memória RAM": f"{info.ram_gb:.0f} GB",
            "Armazenamento": f"{disk_kind} · {info.disk_total_gb:.0f} GB",
            "Tipo": "Notebook" if info.is_laptop else "Desktop",
            "Ligado há": uptime,
        }
        for name, value in values.items():
            self.specs[name].setText(value)

    def _tick(self) -> None:
        if not self.isVisible():
            return
        info = self.app.info
        self.cpu.set(self._cpu_meter.percent(), f"{info.threads} threads")
        percent, used, total = sysinfo.memory_status()
        self.ram.set(percent, f"{used:.1f} de {total:.1f} GB em uso")
        used_disk = info.disk_total_gb - info.disk_free_gb
        self.disk.set(round(100 * used_disk / info.disk_total_gb) if info.disk_total_gb else 0,
                      f"{info.disk_free_gb:.0f} GB livres de {info.disk_total_gb:.0f} GB")

    def _analyze(self) -> None:
        if not self.app.details_ready or self._analyzing:
            return
        self._analyzing = True
        self.app.tasks.query(self._collect, self._show_health)

    def _collect(self):
        fresh = sysinfo.quick_info()
        ids = advisor.profile_ids("recomendado", TWEAKS, self.app.info)
        pending = sum(self.app.engine.state(t) in (PENDING, PARTIAL) for t in TWEAKS if t.id in ids)
        startup_enabled = sum(item.enabled for item in startup.list_items())
        junk = sum(cleanup.size_of(t) for t in cleanup.TARGETS if t.id in ("user_temp", "win_temp"))
        return fresh, pending, startup_enabled, junk

    def _show_health(self, result) -> None:
        self._analyzing = False
        fresh, pending, startup_enabled, junk = result
        info = self.app.info
        info.disk_free_gb, info.uptime_days = fresh.disk_free_gb, fresh.uptime_days
        info.pending_reboot = fresh.pending_reboot
        score, suggestions = advisor.health(info, sysinfo.memory_status()[0], pending, startup_enabled, junk)
        self.ring.set_score(score)
        if not suggestions:
            self._message("Tudo em ordem! Nada urgente para fazer. 🎉")
            return
        self._message("")
        for suggestion in suggestions[:5]:
            row = QWidget()
            layout = QHBoxLayout(row)
            layout.setContentsMargins(0, 0, 0, 0)
            layout.addWidget(label(f"•  {suggestion.text}"), 1)
            if suggestion.page:
                layout.addWidget(button("Resolver", lambda s=suggestion: self._solve(s.page), "link"))
            self.suggestions.addWidget(row)

    def _message(self, text: str) -> None:
        while item := self.suggestions.takeAt(0):
            item.widget().hide()
            item.widget().deleteLater()
        if text:
            self.suggestions.addWidget(label(text, muted=True))

    def _solve(self, page: str) -> None:
        if page == "tweaks":
            self._recommended()
        else:
            self.app.navigate(page)

    def _recommended(self) -> None:
        self.app.navigate("tweaks").select_profile("recomendado")

    def _restore_point(self) -> None:
        self.app.run_task("Ponto de restauração", system.create_restore_point)
