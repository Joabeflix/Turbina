from __future__ import annotations

from . import shell
from .shell import Log

_RESTORE = r"""
$ErrorActionPreference = 'Stop'
try {
    Enable-ComputerRestore -Drive "$env:SystemDrive\"
    $key = 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion\SystemRestore'
    $name = 'SystemRestorePointCreationFrequency'
    $old = (Get-ItemProperty $key -Name $name -ErrorAction SilentlyContinue).$name
    # O Windows ignora pontos criados há menos de 24 h; libera só para este.
    Set-ItemProperty $key -Name $name -Value 0 -Type DWord
    try { Checkpoint-Computer -Description 'Turbina' -RestorePointType MODIFY_SETTINGS }
    finally {
        if ($null -eq $old) { Remove-ItemProperty $key -Name $name }
        else { Set-ItemProperty $key -Name $name -Value $old -Type DWord }
    }
} catch { Write-Output $_.Exception.Message; exit 1 }
"""


def create_restore_point(log: Log) -> bool:
    log("▶ Criando ponto de restauração (pode levar um minuto)")
    result = shell.powershell(_RESTORE, log=log)
    log("  ✔ Ponto de restauração criado." if result.ok else "  ✖ Não foi possível criar o ponto de restauração.")
    return result.ok


def restart_explorer(log: Log) -> None:
    log("▶ Reiniciando o Explorador de Arquivos")
    shell.run(["taskkill.exe", "/f", "/im", "explorer.exe"])
    # O Windows costuma reabrir o shell sozinho; abre apenas se isso não acontecer.
    shell.powershell("Start-Sleep -Seconds 2; "
                     "if (-not (Get-Process explorer -ErrorAction SilentlyContinue)) { Start-Process explorer }")
