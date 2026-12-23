"""Aplica e reverte tweaks, mantendo um diário com o estado original de cada item."""

from __future__ import annotations

import json
import os
import threading
from datetime import datetime
from pathlib import Path

from .actions import restore
from .models import Tweak
from .shell import Log

APPLIED, PARTIAL, PENDING, UNAVAILABLE = "aplicado", "parcial", "pendente", "indisponível"


class Journal:
    def __init__(self, file: Path):
        self.file = file
        self._lock = threading.RLock()
        try:
            self.entries: list[dict] = json.loads(file.read_text(encoding="utf-8"))
        except FileNotFoundError:
            self.entries = []
        except (json.JSONDecodeError, UnicodeDecodeError):
            # Preserva o arquivo corrompido para não perder backups silenciosamente.
            file.replace(file.with_suffix(".corrompido.json"))
            self.entries = []

    def save(self) -> None:
        with self._lock:
            temp = self.file.with_suffix(".tmp")
            temp.write_text(json.dumps(self.entries, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temp, self.file)

    def active(self, tweak_id: str) -> dict | None:
        return next((e for e in reversed(self.entries)
                     if e["tweak_id"] == tweak_id and not e.get("reverted")), None)


class Engine:
    def __init__(self, journal: Journal):
        self.journal = journal

    def state(self, tweak: Tweak) -> str:
        try:
            results = [r for r in (a.is_applied() for a in tweak.actions) if r is not None]
        except OSError:  # ex.: chave sem permissão de leitura
            return UNAVAILABLE
        if not results:
            return UNAVAILABLE
        if all(results):
            return APPLIED
        return PARTIAL if any(results) else PENDING

    def apply(self, tweak: Tweak, log: Log) -> bool:
        log(f"▶ {tweak.name}")
        entry = self.journal.active(tweak.id)
        if entry is None:
            entry = {"tweak_id": tweak.id, "name": tweak.name,
                     "date": datetime.now().isoformat(timespec="seconds"), "backups": {}}
        success = True
        for action in tweak.actions:
            try:
                applied = action.is_applied()
                if applied is None:
                    log(f"  Não existe neste Windows, ignorado: {action.key.split(':', 1)[1]}")
                    continue
                # O primeiro backup é o original: nunca é sobrescrito por reaplicações.
                if not applied and action.key not in entry["backups"]:
                    entry["backups"][action.key] = action.snapshot()
                    if entry not in self.journal.entries:
                        self.journal.entries.append(entry)
                    self.journal.save()
                action.apply(log)
            except (OSError, RuntimeError) as exc:
                log(f"  ✖ {exc}")
                success = False
        return success

    def revert(self, tweak: Tweak, log: Log) -> bool:
        log(f"↩ {tweak.name}")
        entry = self.journal.active(tweak.id)
        backups = entry["backups"] if entry else {}
        success = True
        for action in reversed(tweak.actions):
            try:
                if action.key in backups:
                    restore(backups[action.key], log)
                elif action.is_applied():
                    action.reset(log)
            except (OSError, RuntimeError) as exc:
                log(f"  ✖ {exc}")
                success = False
        if entry and success:
            entry["reverted"] = datetime.now().isoformat(timespec="seconds")
            self.journal.save()
        return success
