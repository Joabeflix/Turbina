from __future__ import annotations

from pathlib import Path

from PySide6.QtWidgets import QCheckBox, QComboBox, QFileDialog, QLineEdit

from ... import paths
from ...core import advisor, exporter, system
from ...core.engine import APPLIED, PARTIAL, PENDING, UNAVAILABLE
from ...core.models import LEVELS
from ...data.tweaks import PROFILES, TWEAKS
from ..widgets import Page, Row, Scroll, TextDialog, button, hbox, label, set_badge

_LEVEL_TONES = {"recomendado": "success", "opcional": "info", "avancado": "danger"}
_RESTART = {"explorer": "reinicia o Explorer", "logoff": "requer logoff", "reboot": "requer reiniciar"}
_STATES = {APPLIED: ("✔ Aplicado", "success"), PARTIAL: ("Parcial", "warning"),
           PENDING: ("Não aplicado", "neutral"), UNAVAILABLE: ("Indisponível", "neutral")}


class TweaksPage(Page):
    title = "Otimizações"
    subtitle = ("Cada ajuste guarda o estado anterior e pode ser revertido. "
                "Escolha um perfil ou marque o que quiser.")

    def __init__(self, app):
        super().__init__(app)
        self.tweaks = [t for t in TWEAKS if advisor.applicable(t, app.info)]
        self.states: dict[str, str] = {}
        self._refreshing = False

        self.search = QLineEdit(placeholderText="Buscar ajuste…", clearButtonEnabled=True)
        self.category = QComboBox()
        self.category.addItem("Todas as categorias", "")
        for name in dict.fromkeys(t.category for t in self.tweaks):
            self.category.addItem(name, name)
        self.level = QComboBox()
        self.level.addItem("Todos os níveis", "")
        for key, name in LEVELS.items():
            self.level.addItem(name, key)
        self.profile = QComboBox()
        self.profile.addItem("Selecionar perfil…", "")
        for key, name in PROFILES.items():
            self.profile.addItem(name, key)
        bar = hbox(self.profile, self.category, self.level)
        bar.insertWidget(0, self.search, 1)
        self.body.addLayout(bar)
        self.search.textChanged.connect(self._filter)
        self.category.currentIndexChanged.connect(self._filter)
        self.level.currentIndexChanged.connect(self._filter)
        self.profile.activated.connect(lambda _: self.select_profile(self.profile.currentData()))

        scroll = Scroll()
        self.body.addWidget(scroll, 1)
        self.sections, self.rows, self.badges, self.notes = {}, {}, {}, {}
        for tweak in self.tweaks:
            if tweak.category not in self.sections:
                self.sections[tweak.category] = label(tweak.category, "section")
                scroll.add(self.sections[tweak.category])
            scroll.add(self._build_row(tweak))

        self.count = label("", muted=True, wrap=False)
        self.restore = QCheckBox("Criar ponto de restauração antes")
        self.restore.setChecked(True)
        self.body.addLayout(hbox(
            self.count, button("Limpar seleção", self.clear_selection, "link"), None, self.restore,
        ))
        self.body.addLayout(hbox(
            button("Salvar perfil", self._save_profile, icon="\uE74E"),
            button("Carregar perfil", self._load_profile, icon="\uE8E5"),
            button("Exportar .bat", self._export, icon="\uE943"),
            None,
            button("Reverter selecionados", self._revert, "danger", "\uE7A7"),
            button("Aplicar selecionados", self._apply, "primary", "\uE945"),
        ))
        self._update_count()
        app.details_loaded.connect(self._update_notes)
        self._update_notes()

    def _build_row(self, tweak) -> Row:
        row = Row(tweak.name, tweak.description)
        row.add_badge(LEVELS[tweak.level], _LEVEL_TONES[tweak.level])
        if tweak.restart:
            row.add_badge(_RESTART[tweak.restart])
        self.badges[tweak.id] = row.add_badge("")
        if tweak.warning:
            row.add_warning(tweak.warning)
        self.notes[tweak.id] = label("", "warning")
        self.notes[tweak.id].hide()
        row.lines.addWidget(self.notes[tweak.id])
        row.add_side(button("Ver comandos", lambda t=tweak: self._show_commands(t), "link"))
        row.check.toggled.connect(self._update_count)
        self.rows[tweak.id] = row
        return row

    def on_show(self) -> None:
        self.refresh_states()

    def refresh_states(self) -> None:
        if self._refreshing:
            return
        self._refreshing = True
        engine = self.app.engine
        self.app.tasks.query(lambda: {t.id: engine.state(t) for t in self.tweaks}, self._set_states)

    def _set_states(self, states: dict) -> None:
        self._refreshing = False
        self.states = states
        for tweak_id, state in states.items():
            set_badge(self.badges[tweak_id], *_STATES[state])
            row = self.rows[tweak_id]
            row.check.setEnabled(state != UNAVAILABLE)
            if state == UNAVAILABLE:
                row.check.setChecked(False)
        self._update_count()

    def _update_notes(self) -> None:
        if not self.app.details_ready:
            return
        for tweak in self.tweaks:
            text = " ".join(advisor.warnings_for(tweak, self.app.info))
            self.notes[tweak.id].setText(f"💡 {text}")
            self.notes[tweak.id].setVisible(bool(text))

    def _filter(self) -> None:
        query = self.search.text().strip().lower()
        category, level = self.category.currentData(), self.level.currentData()
        visible_categories = set()
        for tweak in self.tweaks:
            visible = ((not query or query in f"{tweak.name} {tweak.description}".lower())
                       and (not category or tweak.category == category)
                       and (not level or tweak.level == level))
            self.rows[tweak.id].setVisible(visible)
            if visible:
                visible_categories.add(tweak.category)
        for name, section in self.sections.items():
            section.setVisible(name in visible_categories)

    def select_profile(self, profile: str) -> None:
        if not profile:
            return
        self.profile.setCurrentIndex(self.profile.findData(profile))
        self._select(advisor.profile_ids(profile, tuple(self.tweaks), self.app.info))

    def _select(self, ids) -> None:
        for tweak_id, row in self.rows.items():
            if row.check.isEnabled():
                row.check.setChecked(tweak_id in ids)

    def clear_selection(self) -> None:
        self.profile.setCurrentIndex(0)
        self._select(())

    def selected(self) -> list:
        return [t for t in self.tweaks if self.rows[t.id].checked]

    def _update_count(self) -> None:
        chosen = self.selected()
        applied = sum(self.states.get(t.id) == APPLIED for t in chosen)
        text = f"{len(chosen)} selecionados"
        self.count.setText(f"{text} · {applied} já aplicados" if applied else text)

    def _require_selection(self) -> list:
        chosen = self.selected()
        if not chosen:
            self.app.notify("Nada selecionado", "Marque pelo menos um ajuste ou escolha um perfil.")
        return chosen

    def _apply(self) -> None:
        chosen = self._require_selection()
        if not chosen:
            return
        risky = []
        for tweak in chosen:
            notes = [tweak.warning, *advisor.warnings_for(tweak, self.app.info)]
            if tweak.level == "avancado" or any(notes):
                risky.append(f"• {tweak.name}: {' '.join(filter(None, notes)) or 'ajuste avançado.'}")
        message = f"Aplicar {len(chosen)} ajuste(s)?"
        if risky:
            message += "\n\nAtenção a estes:"
        if not self.app.confirm("Aplicar otimizações", message, "\n".join(risky[:15])):
            return
        engine, restore = self.app.engine, self.restore.isChecked()

        def work(log):
            restored = system.create_restore_point(log) if restore else True
            if not restored:
                log("  Seguindo sem ponto de restauração; o Histórico continua permitindo reverter.")
            return [t.name for t in chosen if not engine.apply(t, log)], restored

        self.app.run_task("Aplicando otimizações", work, lambda result: self._finished(chosen, result))

    def _revert(self) -> None:
        chosen = self._require_selection()
        if not chosen or not self.app.confirm(
                "Reverter ajustes", f"Voltar {len(chosen)} ajuste(s) ao estado anterior?",
                "Ajustes sem histórico voltam ao padrão do Windows."):
            return
        engine = self.app.engine

        def work(log):
            return [t.name for t in chosen if not engine.revert(t, log)], True

        self.app.run_task("Revertendo ajustes", work, lambda result: self._finished(chosen, result))

    def _finished(self, chosen, result) -> None:
        self._refreshing = False
        self.refresh_states()
        if result is None:
            return
        failed, restored = result
        if failed:
            hint = "" if self.app.is_admin else "\n\nDica: reabra o Turbina como administrador."
            self.app.notify("Concluído com falhas",
                            "Não foi possível alterar tudo em:\n• " + "\n• ".join(failed[:12]) + hint)
        elif not restored:
            self.app.notify("Concluído", "Ajustes feitos, mas o ponto de restauração não pôde ser criado.")
        restarts = {t.restart for t in chosen}
        if "reboot" in restarts or "logoff" in restarts:
            self.app.notify("Quase lá", "Reinicie o computador para concluir todos os ajustes.")
        elif "explorer" in restarts and self.app.confirm(
                "Reiniciar o Explorer", "Reiniciar o Explorador de Arquivos agora para aplicar o visual?"):
            self.app.run_task("Reiniciando o Explorer", system.restart_explorer)

    def _show_commands(self, tweak) -> None:
        text = (f"REM ===== APLICAR =====\r\n{exporter.bat_script([tweak])}\r\n"
                f"REM ===== REVERTER =====\r\n{exporter.bat_script([tweak], revert=True)}")
        TextDialog(self, tweak.name, text.replace("\r\n", "\n")).exec()

    def _export(self) -> None:
        chosen = self._require_selection()
        if not chosen:
            return
        target, _ = QFileDialog.getSaveFileName(
            self, "Exportar .bat", str(paths.downloads_dir() / "otimizacao.bat"), "Script (*.bat)")
        if target:
            files = exporter.export_bat(chosen, Path(target))
            self.app.notify("Exportado", "Arquivos criados:\n" + "\n".join(str(f) for f in files))

    def _save_profile(self) -> None:
        chosen = self._require_selection()
        if not chosen:
            return
        target, _ = QFileDialog.getSaveFileName(
            self, "Salvar perfil", str(paths.downloads_dir() / "meu_perfil.json"), "Perfil (*.json)")
        if target:
            try:
                exporter.save_profile(Path(target), tweak_ids=[t.id for t in chosen])
            except (OSError, ValueError) as exc:
                self.app.notify("Erro", str(exc))

    def _load_profile(self) -> None:
        source, _ = QFileDialog.getOpenFileName(
            self, "Carregar perfil", str(paths.downloads_dir()), "Perfil (*.json)")
        if not source:
            return
        try:
            ids = set(exporter.load_profile(Path(source))["tweaks"])
        except (OSError, ValueError) as exc:
            self.app.notify("Erro", str(exc))
            return
        self.profile.setCurrentIndex(0)
        self._select(ids)
