from __future__ import annotations

from pathlib import Path

from PySide6.QtCore import QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtWidgets import QComboBox, QFileDialog, QHBoxLayout, QLineEdit, QWidget

from ... import paths
from ...core import exporter, packages
from ...data.apps import APPS, BUNDLES
from ..widgets import Grid, Page, Row, Scroll, button, hbox, label


class AppsPage(Page):
    title = "Programas"
    subtitle = "Instale, atualize e remova programas direto das fontes oficiais (winget e sites dos fabricantes)."

    def __init__(self, app):
        super().__init__(app)
        self.installed: set[str] | None = None
        self._loading = False

        self.banner = QWidget()
        banner = QHBoxLayout(self.banner)
        banner.setContentsMargins(0, 0, 0, 0)
        banner.addWidget(label("O winget não foi encontrado. Sem ele, só os itens com download direto "
                               "podem ser instalados.", "banner"), 1)
        banner.addWidget(button("Instalar winget", self._install_winget, "primary"))
        self.body.addWidget(self.banner)

        kits = hbox(label("Kits:", muted=True, wrap=False))
        for name in BUNDLES:
            kits.addWidget(button(name, lambda n=name: self.select_bundle(n),
                                  tooltip=", ".join(a.name for a in APPS if a.id in BUNDLES[name])))
        kits.addStretch()
        self.body.addLayout(kits)

        self.search = QLineEdit(placeholderText="Buscar programa…", clearButtonEnabled=True)
        self.category = QComboBox()
        self.category.addItem("Todas as categorias", "")
        for name in dict.fromkeys(a.category for a in APPS):
            self.category.addItem(name, name)
        bar = hbox(self.category)
        bar.insertWidget(0, self.search, 1)
        self.body.addLayout(bar)
        self.search.textChanged.connect(self._filter)
        self.category.currentIndexChanged.connect(self._filter)

        scroll = Scroll()
        self.body.addWidget(scroll, 1)
        self.rows, self.badges, self.sections = {}, {}, {}
        for category in dict.fromkeys(a.category for a in APPS):
            rows = [self._build_row(a) for a in APPS if a.category == category]
            section = label(category, "section")
            grid = Grid(rows, 2)
            scroll.add(section)
            scroll.add(grid)
            self.sections[category] = (section, grid)

        self.count = label("", muted=True, wrap=False)
        self.body.addLayout(hbox(
            self.count, button("Limpar seleção", lambda: self._select(()), "link"), None,
            button("Verificar instalados", self.refresh, "link", "\uE72C"),
        ))
        self.body.addLayout(hbox(
            button("Salvar perfil", self._save_profile, icon="\uE74E"),
            button("Carregar perfil", self._load_profile, icon="\uE8E5"),
            button("Atualizar tudo", self._upgrade, icon="\uE777"),
            None,
            button("Desinstalar", self._uninstall, "danger", "\uE74D"),
            button("Instalar selecionados", self._install, "primary", "\uE896"),
        ))
        self._update_count()

    def _build_row(self, app) -> Row:
        row = Row(app.name, app.description)
        if not app.in_winget:
            row.add_badge("site oficial", "info")
        self.badges[app.id] = row.add_badge("✔ Instalado", "success")
        self.badges[app.id].hide()
        if app.homepage:
            row.add_side(button("Site", lambda url=app.homepage: QDesktopServices.openUrl(QUrl(url)), "link"))
        row.check.toggled.connect(self._update_count)
        self.rows[app.id] = row
        return row

    def on_show(self) -> None:
        has_winget = packages.has_winget()
        self.banner.setVisible(not has_winget)
        if has_winget and self.installed is None:
            self.refresh()

    def refresh(self) -> None:
        if self._loading:
            return
        self._loading = True
        self.count.setText("Verificando programas instalados…")
        self.app.tasks.query(packages.installed_ids, self._set_installed)

    def _set_installed(self, installed: set[str]) -> None:
        self._loading = False
        self.installed = installed
        for app_id, badge in self.badges.items():
            badge.setVisible(app_id.lower() in installed)
        self._update_count()

    def _filter(self) -> None:
        query = self.search.text().strip().lower()
        category = self.category.currentData()
        for name, (section, grid) in self.sections.items():
            visible = [
                self.rows[a.id] for a in APPS
                if a.category == name and (not category or category == name)
                and (not query or query in f"{a.name} {a.description}".lower())
            ]
            grid.show_only(visible)
            section.setVisible(bool(visible))

    def show_category(self, category: str) -> None:
        self.search.clear()
        self.category.setCurrentIndex(max(0, self.category.findData(category)))

    def _select(self, ids) -> None:
        for app_id, row in self.rows.items():
            row.set_checked(app_id in ids)

    def select_bundle(self, name: str) -> None:
        installed = self.installed or set()
        self._select({i for i in BUNDLES[name] if i.lower() not in installed})
        self.app.log(f"Kit '{name}' selecionado. Revise e clique em 'Instalar selecionados'.")

    def selected(self) -> list:
        return [a for a in APPS if self.rows[a.id].checked]

    def _update_count(self) -> None:
        self.count.setText(f"{len(self.selected())} selecionados")

    def _require_selection(self) -> list:
        chosen = self.selected()
        if not chosen:
            self.app.notify("Nada selecionado", "Marque pelo menos um programa.")
        return chosen

    def _batch(self, title: str, action, chosen: list) -> None:
        def work(log):
            return [a.name for a in chosen if not action(a, log)]

        def done(failed):
            self._loading = False
            self.refresh()
            if failed:
                self.app.notify(title, "Não foi possível concluir:\n• " + "\n• ".join(failed))

        self.app.run_task(title, work, done)

    def _install(self) -> None:
        chosen = self._require_selection()
        if chosen and self.app.confirm(
                "Instalar programas", f"Instalar {len(chosen)} programa(s)?",
                ", ".join(a.name for a in chosen) + "\n\nVocê concorda com as licenças de cada fabricante."):
            self._batch("Instalação de programas", packages.install, chosen)

    def _uninstall(self) -> None:
        chosen = self._require_selection()
        if chosen and self.app.confirm("Desinstalar", f"Desinstalar {len(chosen)} programa(s)?",
                                       ", ".join(a.name for a in chosen)):
            self._batch("Desinstalação", packages.uninstall, chosen)

    def _upgrade(self) -> None:
        if self.app.confirm("Atualizar tudo", "Atualizar todos os programas que o winget reconhece?"):
            self.app.run_task("Atualização de programas", packages.upgrade_all, lambda _: self.refresh())

    def _install_winget(self) -> None:
        self.app.run_task("Instalando winget", packages.install_winget, lambda _: self.on_show())

    def _save_profile(self) -> None:
        chosen = self._require_selection()
        if not chosen:
            return
        target, _ = QFileDialog.getSaveFileName(
            self, "Salvar perfil", str(paths.downloads_dir() / "meu_perfil.json"), "Perfil (*.json)")
        if target:
            try:
                exporter.save_profile(Path(target), app_ids=[a.id for a in chosen])
            except (OSError, ValueError) as exc:
                self.app.notify("Erro", str(exc))

    def _load_profile(self) -> None:
        source, _ = QFileDialog.getOpenFileName(
            self, "Carregar perfil", str(paths.downloads_dir()), "Perfil (*.json)")
        if not source:
            return
        try:
            self._select(set(exporter.load_profile(Path(source))["apps"]))
        except (OSError, ValueError) as exc:
            self.app.notify("Erro", str(exc))
