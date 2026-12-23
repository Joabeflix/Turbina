"""Ações atômicas que compõem um tweak.

Cada ação sabe detectar se já está aplicada, tirar um backup do estado atual,
aplicar, voltar ao padrão do Windows e gerar o comando equivalente em .bat.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from . import registry, shell
from .shell import Log

_REG_TYPES = {
    "dword": "REG_DWORD", "qword": "REG_QWORD", "sz": "REG_SZ",
    "expand": "REG_EXPAND_SZ", "binary": "REG_BINARY", "multi": "REG_MULTI_SZ",
}


def _native(value):
    return list(value) if isinstance(value, tuple) else value


def _encode(value):
    return {"hex": value.hex()} if isinstance(value, bytes) else value


def _decode(value):
    return bytes.fromhex(value["hex"]) if isinstance(value, dict) else value


def _bat_quote(value: str) -> str:
    return '"' + value.replace("%", "%%").replace('"', '\\"') + '"'


def _bat_target(name: str) -> str:
    return "/ve" if name == "" else f"/v {_bat_quote(name)}"


def _reg_add(path: str, name: str, value, kind: str) -> str:
    if kind == "binary":
        data = value.hex()
    elif kind in ("dword", "qword"):
        data = str(value)
    elif kind == "multi":
        data = _bat_quote("\\0".join(value))
    else:
        data = _bat_quote(value)
    return f'reg add "{path}" {_bat_target(name)} /t {_REG_TYPES[kind]} /d {data} /f'


@dataclass(frozen=True)
class Reg:
    path: str
    name: str
    value: object
    kind: str = "dword"
    default: object = None  # None = o padrão do Windows é o valor não existir
    remove_key: str = ""  # chave a remover ao voltar ao padrão

    @property
    def key(self) -> str:
        return f"reg:{self.path}:{self.name}"

    def is_applied(self) -> bool:
        current = registry.read(self.path, self.name)
        if current is None:
            return False
        value, kind = current
        return kind == registry.KINDS[self.kind] and value == _native(self.value)

    def snapshot(self) -> dict:
        current = registry.read(self.path, self.name)
        data = {"type": "reg", "path": self.path, "name": self.name, "existed": current is not None,
                "created_keys": registry.missing_keys(self.path)}
        if current is not None:
            data["value"] = _encode(current[0])
            data["kind"] = current[1]
        return data

    def apply(self, log: Log) -> None:
        registry.write(self.path, self.name, _native(self.value), registry.KINDS[self.kind])
        log(f"  Registro: {self.path} → {self.name or '(padrão)'}")

    def reset(self, log: Log) -> None:
        if self.remove_key:
            registry.delete_tree(self.remove_key)
        elif self.default is None:
            registry.delete_value(self.path, self.name)
        else:
            registry.write(self.path, self.name, _native(self.default), registry.KINDS[self.kind])
        log(f"  Registro restaurado: {self.path} → {self.name or '(padrão)'}")

    def to_bat(self) -> list[str]:
        return [_reg_add(self.path, self.name, self.value, self.kind)]

    def undo_bat(self) -> list[str]:
        if self.remove_key:
            return [f'reg delete "{self.remove_key}" /f']
        if self.default is None:
            return [f'reg delete "{self.path}" {_bat_target(self.name)} /f']
        return [_reg_add(self.path, self.name, self.default, self.kind)]


_SERVICES = r"HKLM\SYSTEM\CurrentControlSet\Services"


def service_start(name: str) -> str | None:
    """Tipo de inicialização no formato do `sc config`, ou None se o serviço não existe."""
    current = registry.read(f"{_SERVICES}\\{name}", "Start")
    if current is None:
        return None
    if current[0] == 2:
        delayed = registry.read(f"{_SERVICES}\\{name}", "DelayedAutostart")
        return "delayed-auto" if delayed and delayed[0] == 1 else "auto"
    return {0: "boot", 1: "system", 3: "demand", 4: "disabled"}.get(current[0])


def _set_service(name: str, start: str, log: Log) -> None:
    result = shell.run(["sc.exe", "config", name, "start=", start])
    if not result.ok:
        raise RuntimeError(f"Falha ao configurar o serviço {name}: {result.output.strip()}")
    log(f"  Serviço {name} → {start}")


@dataclass(frozen=True)
class Service:
    name: str
    start: str = "disabled"
    default: str = "demand"

    @property
    def key(self) -> str:
        return f"service:{self.name}"

    def is_applied(self) -> bool | None:
        current = service_start(self.name)
        return None if current is None else current == self.start

    def snapshot(self) -> dict:
        return {"type": "service", "name": self.name, "start": service_start(self.name)}

    def apply(self, log: Log) -> None:
        _set_service(self.name, self.start, log)
        if self.start == "disabled":
            shell.run(["sc.exe", "stop", self.name])

    def reset(self, log: Log) -> None:
        _set_service(self.name, self.default, log)

    def to_bat(self) -> list[str]:
        lines = [f"sc config {self.name} start= {self.start}"]
        if self.start == "disabled":
            lines.append(f"sc stop {self.name}")
        return lines

    def undo_bat(self) -> list[str]:
        return [f"sc config {self.name} start= {self.default}"]


def task_enabled(path: str) -> bool | None:
    result = shell.run(["schtasks.exe", "/Query", "/TN", path, "/XML"], merge_stderr=False)
    if not result.ok:
        return None
    settings = re.search(r"<Settings>(.*?)</Settings>", result.output, re.S)
    return not (settings and "<Enabled>false</Enabled>" in settings.group(1))


def _set_task(path: str, enabled: bool, log: Log) -> None:
    switch = "/Enable" if enabled else "/Disable"
    result = shell.run(["schtasks.exe", "/Change", "/TN", path, switch])
    if not result.ok:
        raise RuntimeError(f"Falha na tarefa {path}: {result.output.strip()}")
    log(f"  Tarefa {'ativada' if enabled else 'desativada'}: {path}")


@dataclass(frozen=True)
class Task:
    path: str

    @property
    def key(self) -> str:
        return f"task:{self.path}"

    def is_applied(self) -> bool | None:
        enabled = task_enabled(self.path)
        return None if enabled is None else not enabled

    def snapshot(self) -> dict:
        return {"type": "task", "path": self.path, "enabled": task_enabled(self.path)}

    def apply(self, log: Log) -> None:
        _set_task(self.path, False, log)

    def reset(self, log: Log) -> None:
        _set_task(self.path, True, log)

    def to_bat(self) -> list[str]:
        return [f'schtasks /Change /TN "{self.path}" /Disable']

    def undo_bat(self) -> list[str]:
        return [f'schtasks /Change /TN "{self.path}" /Enable']


def _run_command(command: str, log: Log) -> None:
    log(f"  > {command}")
    result = shell.cmd(command, log=log)
    if not result.ok:
        raise RuntimeError(f"Comando terminou com código {result.code}: {command}")


@dataclass(frozen=True)
class Command:
    apply_cmd: str
    undo_cmd: str
    probe: Reg | None = None  # valor de registro que indica se o comando já foi aplicado

    @property
    def key(self) -> str:
        return f"cmd:{self.apply_cmd}"

    def is_applied(self) -> bool:
        return self.probe.is_applied() if self.probe else False

    def snapshot(self) -> dict:
        return {"type": "cmd", "undo": self.undo_cmd}

    def apply(self, log: Log) -> None:
        _run_command(self.apply_cmd, log)

    def reset(self, log: Log) -> None:
        _run_command(self.undo_cmd, log)

    def to_bat(self) -> list[str]:
        return [self.apply_cmd]

    def undo_bat(self) -> list[str]:
        return [self.undo_cmd]


def restore(snapshot: dict, log: Log) -> None:
    """Devolve o sistema ao estado salvo por `snapshot()`."""
    kind = snapshot["type"]
    if kind == "reg":
        if snapshot["existed"]:
            registry.write(snapshot["path"], snapshot["name"], _decode(snapshot["value"]), snapshot["kind"])
        else:
            registry.delete_value(snapshot["path"], snapshot["name"])
            for key in snapshot.get("created_keys", []):
                registry.delete_if_empty(key)
        log(f"  Registro restaurado: {snapshot['path']} → {snapshot['name'] or '(padrão)'}")
    elif kind == "service":
        if snapshot["start"]:
            _set_service(snapshot["name"], snapshot["start"], log)
    elif kind == "task":
        if snapshot["enabled"] is not None:
            _set_task(snapshot["path"], snapshot["enabled"], log)
    elif kind == "cmd":
        _run_command(snapshot["undo"], log)
