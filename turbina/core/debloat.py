"""Remoção de apps pré-instalados (AppX)."""

from __future__ import annotations

from . import shell
from .shell import Log


def installed_packages() -> list[str]:
    data = shell.powershell_json(
        "ConvertTo-Json -Compress -InputObject @(Get-AppxPackage | Select-Object -ExpandProperty Name)")
    return data or []


def match(installed: list[str], bloat_id: str) -> list[str]:
    target = bloat_id.lower()
    return [name for name in installed
            if name.lower() == target or name.lower().endswith("." + target)]


def remove(names: list[str], log: Log) -> bool:
    success = True
    for name in names:
        log(f"▶ Removendo {name}")
        quoted = shell.ps_quote(name)
        result = shell.powershell(
            "$ErrorActionPreference='Stop'; "
            f"Get-AppxPackage -Name {quoted} | Remove-AppxPackage; "
            # Também tira da imagem para não voltar em usuários novos.
            f"Get-AppxProvisionedPackage -Online | Where-Object DisplayName -eq {quoted} | "
            "Remove-AppxProvisionedPackage -Online | Out-Null",
            log=log)
        success &= result.ok
        log("  ✔ Removido" if result.ok else "  ✖ Não foi possível remover")
    return success
