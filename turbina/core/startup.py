"""Programas de inicialização, com o mesmo mecanismo do Gerenciador de Tarefas."""

from __future__ import annotations

import os
import struct
import time
from dataclasses import dataclass

from . import registry

_RUN = r"Software\Microsoft\Windows\CurrentVersion\Run"
_APPROVED = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved"


@dataclass(frozen=True)
class Source:
    label: str
    approved_key: str
    run_key: str = ""
    folder: str = ""


SOURCES = (
    Source("Usuário (registro)", rf"HKCU\{_APPROVED}\Run", run_key=rf"HKCU\{_RUN}"),
    Source("Todos (registro)", rf"HKLM\{_APPROVED}\Run", run_key=rf"HKLM\{_RUN}"),
    Source("Todos (32 bits)", rf"HKLM\{_APPROVED}\Run32",
           run_key=r"HKLM\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Run"),
    Source("Usuário (pasta)", rf"HKCU\{_APPROVED}\StartupFolder",
           folder=r"%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup"),
    Source("Todos (pasta)", rf"HKLM\{_APPROVED}\StartupFolder",
           folder=r"%ProgramData%\Microsoft\Windows\Start Menu\Programs\StartUp"),
)


@dataclass
class Item:
    name: str
    command: str
    source: Source
    enabled: bool


def is_enabled(approved_key: str, name: str) -> bool:
    value = registry.read(approved_key, name)
    # Primeiro byte par = ativado; ímpar = desativado pelo usuário.
    return not value or not value[0] or value[0][0] % 2 == 0


def list_items(sources: tuple[Source, ...] = SOURCES) -> list[Item]:
    items: list[Item] = []
    for source in sources:
        if source.run_key:
            entries = [(name, str(value)) for name, value, _ in registry.values(source.run_key) if name]
        else:
            folder = os.path.expandvars(source.folder)
            names = os.listdir(folder) if os.path.isdir(folder) else []
            entries = [(n, os.path.join(folder, n)) for n in names if n.lower() != "desktop.ini"]
        items += [Item(n, c, source, is_enabled(source.approved_key, n)) for n, c in entries]
    return sorted(items, key=lambda i: i.name.lower())


def set_enabled(item: Item, enabled: bool) -> None:
    if enabled:
        data = struct.pack("<I8x", 2)
    else:
        filetime = int((time.time() + 11_644_473_600) * 10_000_000)
        data = struct.pack("<IQ", 3, filetime)
    registry.write(item.source.approved_key, item.name, data, registry.KINDS["binary"])
    item.enabled = enabled
