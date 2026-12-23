"""Status e ativação de licenças pelos meios oficiais da Microsoft."""

from __future__ import annotations

import os
import re
from pathlib import Path

from . import shell
from .shell import Log

_WINDOWS_APP_ID = "55c92734-d682-4d71-983e-d6ec3f16059f"
_STATUS = {0: "Sem licença", 1: "Ativado", 2: "Período de carência", 3: "Período de carência (hardware)",
           4: "Carência por não ser original", 5: "Modo de notificação", 6: "Carência estendida"}
_KEY = re.compile(r"^[A-Z0-9]{5}(-[A-Z0-9]{5}){4}$")


def status_text(code: int) -> str:
    return _STATUS.get(code, "Desconhecido")


def windows_status() -> dict:
    """{'name', 'status', 'partial_key', 'oem_key'}; vazio se a consulta falhar."""
    data = shell.powershell_json(
        "$p = Get-CimInstance SoftwareLicensingProduct -Filter "
        f"\"ApplicationID='{_WINDOWS_APP_ID}' AND PartialProductKey IS NOT NULL\" | Select-Object -First 1; "
        "$s = Get-CimInstance SoftwareLicensingService; "
        "@{name = $p.Name; status = $p.LicenseStatus; partial_key = $p.PartialProductKey; "
        "oem_key = $s.OA3xOriginalProductKey} | ConvertTo-Json -Compress")
    return data or {}


def normalize_key(key: str) -> str | None:
    key = key.strip().upper()
    return key if _KEY.match(key) else None


def _slmgr(*args: str, log: Log) -> bool:
    script = os.path.expandvars(r"%SystemRoot%\System32\slmgr.vbs")
    return shell.run(["cscript.exe", "//nologo", script, *args], log=log).ok


def activate_with_key(key: str, log: Log) -> bool:
    normalized = normalize_key(key)
    if not normalized:
        log("✖ Chave em formato inválido.")
        return False
    log(f"▶ Instalando a chave terminada em {normalized[-5:]} e ativando nos servidores da Microsoft")
    return _slmgr("/ipk", normalized, log=log) and _slmgr("/ato", log=log)


def activate_windows(log: Log) -> bool:
    """Ativa a licença do Windows que já está instalada, nos servidores da Microsoft."""
    log("▶ Ativando a licença do Windows já instalada")
    return _slmgr("/ato", log=log)


def office_script() -> Path | None:
    for base in ("ProgramFiles", "ProgramFiles(x86)"):
        root = Path(os.environ.get(base, "")) / "Microsoft Office"
        for name in ("Office16", "root", "Office15"):
            for candidate in (root / name / "ospp.vbs", root / name / "Office16" / "ospp.vbs"):
                if candidate.is_file():
                    return candidate
    return None


def office_status(log: Log) -> bool:
    script = office_script()
    if not script:
        log("Nenhuma instalação do Office (Click-to-Run) encontrada.")
        return False
    log("▶ Status das licenças do Office")
    return shell.run(["cscript.exe", "//nologo", str(script), "/dstatus"], log=log).ok


def activate_office(log: Log, key: str = "") -> bool:
    """Instala opcionalmente uma chave do usuário e ativa o Office oficialmente."""
    script = office_script()
    if not script:
        log("✖ Nenhuma instalação do Office foi encontrada.")
        return False
    command = ["cscript.exe", "//nologo", str(script)]
    if key:
        normalized = normalize_key(key)
        if not normalized:
            log("✖ Chave do Office em formato inválido.")
            return False
        log(f"▶ Instalando a chave terminada em {normalized[-5:]}")
        if not shell.run([*command, "/inpkey:" + normalized], log=log).ok:
            return False
    log("▶ Ativando a licença do Office já instalada")
    return shell.run([*command, "/act"], log=log).ok
