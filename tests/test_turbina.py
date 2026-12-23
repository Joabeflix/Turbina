"""Testes do Turbina. Só escrevem em uma chave temporária de HKCU e em pastas temporárias."""

import ctypes
import os
import subprocess
import sys
import tempfile
import unittest
import uuid
import xml.etree.ElementTree as ET
from collections import Counter
from dataclasses import replace
from pathlib import Path
from unittest import mock

from turbina.core import actions, admin, advisor, cleanup, exporter, licensing, office, registry, shell, startup
from turbina.core.actions import Command, Reg
from turbina.core.engine import APPLIED, PENDING, Engine, Journal
from turbina.core.models import LEVELS, Tweak
from turbina.core.sysinfo import SystemInfo
from turbina.data.apps import APPS, BUNDLES
from turbina.data.tweaks import PROFILES, TWEAKS

ROOT_KEY = r"HKCU\Software\TurbinaTest"


def quiet(_line):
    pass


def make_tweak(*tweak_actions, name="Teste"):
    return Tweak("teste", name, "", "Testes", "opcional", tweak_actions)


def junction(link: Path, target: Path):
    subprocess.run(["cmd", "/c", "mklink", "/J", str(link), str(target)], check=True, capture_output=True)


class SandboxTestCase(unittest.TestCase):
    def setUp(self):
        self.key = rf"{ROOT_KEY}\{uuid.uuid4().hex}"
        self.addCleanup(registry.delete_if_empty, ROOT_KEY)
        self.addCleanup(registry.delete_tree, self.key)
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)


class EngineTests(SandboxTestCase):
    def engine(self):
        return Engine(Journal(self.folder / "historico.json"))

    def test_revert_removes_values_and_keys_it_created(self):
        engine, tweak = self.engine(), make_tweak(Reg(self.key + r"\Sub", "Flag", 1))
        self.assertEqual(engine.state(tweak), PENDING)
        self.assertTrue(engine.apply(tweak, quiet))
        self.assertEqual(engine.state(tweak), APPLIED)
        self.assertTrue(engine.revert(tweak, quiet))
        self.assertFalse(registry.key_exists(self.key))

    def test_reapplying_in_a_new_session_keeps_the_original_backup(self):
        registry.write(self.key, "Numero", 7, registry.KINDS["dword"])
        registry.write(self.key, "Bytes", b"\x01\x02", registry.KINDS["binary"])
        tweak = make_tweak(Reg(self.key, "Numero", 1), Reg(self.key, "Bytes", b"\x00", "binary"))
        self.engine().apply(tweak, quiet)
        registry.write(self.key, "Numero", 5, registry.KINDS["dword"])
        engine = self.engine()
        engine.apply(tweak, quiet)
        engine.revert(tweak, quiet)
        self.assertEqual(registry.read(self.key, "Numero")[0], 7)
        self.assertEqual(registry.read(self.key, "Bytes")[0], b"\x01\x02")

    def test_revert_without_history_restores_windows_default(self):
        registry.write(self.key, "Flag", 1, registry.KINDS["dword"])
        self.assertTrue(self.engine().revert(make_tweak(Reg(self.key, "Flag", 1)), quiet))
        self.assertIsNone(registry.read(self.key, "Flag"))

    def test_failed_command_is_reported(self):
        with mock.patch.object(shell, "cmd", return_value=shell.Result(1, "")):
            self.assertFalse(self.engine().apply(make_tweak(Command("falha", "desfaz")), quiet))

    def test_scheduled_task_state_reads_only_the_settings_block(self):
        xml = "<Triggers><Enabled>false</Enabled></Triggers><Settings><Enabled>{}</Enabled></Settings>"
        for flag, expected in (("true", True), ("false", False)):
            with mock.patch.object(shell, "run", return_value=shell.Result(0, xml.format(flag))):
                self.assertIs(actions.task_enabled(r"\Tarefa"), expected)


class ExporterTests(SandboxTestCase):
    def test_exported_bat_writes_tricky_values_exactly(self):
        value = 'com "aspas", espaço e 100%'
        tweak = make_tweak(Reg(self.key, "Texto", value, "sz"), Reg(self.key, "", "", "sz"),
                           Reg(self.key, "Bytes", b"\x90\x12", "binary"), Reg(self.key, "Numero", 3))
        lines = [line for line in exporter.bat_script([tweak]).splitlines() if line.startswith("reg add")]
        script = self.folder / "aplicar.bat"
        script.write_bytes("\r\n".join(["@echo off", "chcp 65001 >nul", *lines]).encode("utf-8"))
        subprocess.run(["cmd", "/c", str(script)], check=True, capture_output=True)
        self.assertEqual([a.is_applied() for a in tweak.actions], [True] * 4)

    def test_export_creates_apply_and_revert_files(self):
        tweak = make_tweak(Reg(self.key, "Flag", 1), name="A & B")
        apply_file, undo_file = exporter.export_bat([tweak], self.folder / "meus.bat")
        self.assertIn("echo A ^& B", apply_file.read_text(encoding="utf-8"))
        self.assertIn("reg delete", undo_file.read_text(encoding="utf-8"))

    def test_profile_keeps_other_section_and_rejects_bad_files(self):
        target = self.folder / "perfil.json"
        exporter.save_profile(target, tweak_ids=["b", "a"])
        exporter.save_profile(target, app_ids=["Google.Chrome"])
        self.assertEqual(exporter.load_profile(target), {"tweaks": ["a", "b"], "apps": ["Google.Chrome"]})
        for content in ("[1]", "não é json"):
            target.write_text(content, encoding="utf-8")
            with self.assertRaises(ValueError):
                exporter.load_profile(target)


class CleanupTests(SandboxTestCase):
    def test_junctions_are_removed_without_touching_their_targets(self):
        precious, junk = self.folder / "importante", self.folder / "temp"
        precious.mkdir()
        junk.mkdir()
        (precious / "foto.txt").write_text("manter")
        (junk / "lixo.tmp").write_bytes(b"abc")
        junction(junk / "atalho", precious)
        self.assertEqual(cleanup.size_of(cleanup.Target("t", "t", "", (str(junk),))), 3)
        self.assertEqual(cleanup.remove_contents(str(junk)), (3, 0))
        self.assertEqual(list(junk.iterdir()), [])
        self.assertTrue((precious / "foto.txt").exists())

    def test_a_target_that_is_a_junction_is_ignored(self):
        precious, link = self.folder / "importante", self.folder / "atalho"
        precious.mkdir()
        (precious / "foto.txt").write_text("manter")
        junction(link, precious)
        cleanup.clean(cleanup.Target("t", "t", "", (str(link),)), quiet)
        self.assertTrue((precious / "foto.txt").exists())

    def test_the_folder_of_the_running_exe_is_kept(self):
        own = self.folder / "_MEI123"
        own.mkdir()
        (own / "qt.dll").write_bytes(b"dll")
        (self.folder / "lixo.tmp").write_bytes(b"abc")
        with mock.patch.object(sys, "_MEIPASS", str(own), create=True):
            self.assertEqual(cleanup.remove_contents(str(self.folder)), (3, 0))
        self.assertTrue((own / "qt.dll").exists())

    def test_broad_folders_are_refused(self):
        for folder in ("C:\\", os.environ["USERPROFILE"], os.environ["LOCALAPPDATA"], os.environ["SystemRoot"]):
            self.assertFalse(cleanup.is_safe_root(folder), folder)
        self.assertTrue(cleanup.is_safe_root(os.environ["TEMP"]))


class StartupTests(SandboxTestCase):
    def test_disable_and_enable_like_task_manager(self):
        source = startup.Source("teste", self.key + r"\Approved", run_key=self.key + r"\Run")
        registry.write(source.run_key, "App", "app.exe", registry.KINDS["sz"])
        for enabled in (False, True):
            startup.set_enabled(startup.list_items((source,))[0], enabled)
            self.assertIs(startup.list_items((source,))[0].enabled, enabled)


class RulesTests(unittest.TestCase):
    def test_office_config_excludes_unchecked_apps(self):
        ltsc = next(p for p in office.PRODUCTS if p.id == "ProPlus2024Volume")
        root = ET.fromstring(office.build_config(ltsc, {"Word", "Excel"}))
        excluded = {e.get("ID") for e in root.iter("ExcludeApp")}
        self.assertEqual(excluded, {app_id for app_id, *_ in office.APPS} - {"Word", "Excel"})
        self.assertEqual(root.find("Add").get("Channel"), "PerpetualVL2024")

    def test_profiles_respect_the_hardware(self):
        laptop = SystemInfo(build=26100, is_ssd=True, is_laptop=True, has_printer=None, has_bluetooth=True)
        by_id = {t.id: t for t in TWEAKS}
        chosen = advisor.profile_ids("gamer", TWEAKS, laptop)
        self.assertNotIn("ultimate_plan", chosen)
        self.assertTrue(all(by_id[i].level != "avancado" for i in chosen))
        self.assertIn("ultimate_plan", advisor.profile_ids("gamer", TWEAKS, replace(laptop, is_laptop=False)))
        self.assertTrue(advisor.warnings_for(by_id["print_spooler"], laptop))

    def test_catalogs_are_consistent(self):
        for items in (TWEAKS, APPS):
            self.assertEqual([i for i, count in Counter(x.id for x in items).items() if count > 1], [])
        for tweak in TWEAKS:
            self.assertIn(tweak.level, LEVELS, tweak.id)
            self.assertLessEqual(set(tweak.profiles), set(PROFILES), tweak.id)
        known = {a.id for a in APPS}
        for name, ids in BUNDLES.items():
            self.assertLessEqual(set(ids), known, name)

    def test_product_key_format(self):
        self.assertEqual(licensing.normalize_key(" abcde-12345-fghij-67890-klmno "),
                         "ABCDE-12345-FGHIJ-67890-KLMNO")
        self.assertIsNone(licensing.normalize_key("abcde-12345 & calc"))

    def test_official_activation_uses_only_microsoft_scripts(self):
        with mock.patch.object(shell, "run", return_value=shell.Result(0, "")) as run:
            self.assertTrue(licensing.activate_windows(quiet))
        self.assertTrue(run.call_args.args[0][0].endswith("cscript.exe"))
        self.assertEqual(run.call_args.args[0][-1], "/ato")
        self.assertIn("slmgr.vbs", run.call_args.args[0][2])

        with mock.patch.object(licensing, "office_script", return_value=Path(r"C:\Office\ospp.vbs")), \
                mock.patch.object(shell, "run", return_value=shell.Result(0, "")) as run:
            self.assertTrue(licensing.activate_office(quiet))
            self.assertTrue(licensing.activate_office(quiet, "ABCDE-12345-FGHIJ-67890-KLMNO"))
        commands = [call.args[0] for call in run.call_args_list]
        self.assertEqual(commands[0][-1], "/act")
        self.assertEqual(commands[1][-1], "/inpkey:ABCDE-12345-FGHIJ-67890-KLMNO")
        self.assertEqual(commands[2][-1], "/act")

    def test_cmd_wrapper_keeps_exit_code_and_quotes(self):
        result = shell.cmd('echo "a b" & exit /b 3')
        self.assertEqual((result.code, result.output), (3, '"a b"'))


class InterfaceTests(unittest.TestCase):
    def test_only_one_interface_can_start(self):
        first = admin.acquire_single_instance()
        try:
            self.assertIsNotNone(first)
            self.assertIsNone(admin.acquire_single_instance())
        finally:
            if first:
                ctypes.windll.kernel32.CloseHandle(first)

    def test_every_page_builds_and_paints(self):
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.dict(os.environ, {"APPDATA": folder, "QT_QPA_PLATFORM": "offscreen"}):
            from turbina.__main__ import selftest

            self.assertEqual(selftest(), 0)


if __name__ == "__main__":
    unittest.main()
