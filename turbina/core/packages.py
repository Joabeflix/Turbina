"""Instalação de programas pelo winget, com download oficial como alternativa."""

from __future__ import annotations

import json
import os
import shutil
import tempfile
import urllib.request
from pathlib import Path

from .. import paths
from ..data.apps import App
from . import shell
from .shell import Log

_AGENT = "Turbina/1.0 (+Windows)"
# Códigos do winget que significam "já está instalado / já está atualizado".
_ALREADY = {0x8A15002B, 0x8A150061}
_WINGET_FLAGS = ["--accept-source-agreements", "--disable-interactivity"]


def has_winget() -> bool:
    return shutil.which("winget") is not None


def _winget(args: list[str], log: Log | None = None) -> shell.Result:
    return shell.run(["winget", *args], log=log, encoding="utf-8")


def installed_ids() -> set[str]:
    """IDs instalados. Usa `winget export`, que gera JSON e não depende do idioma."""
    if not has_winget():
        return set()
    with tempfile.TemporaryDirectory() as folder:
        target = Path(folder) / "apps.json"
        _winget(["export", "-o", str(target), *_WINGET_FLAGS])
        try:
            data = json.loads(target.read_text(encoding="utf-8-sig"))
        except (OSError, json.JSONDecodeError):
            return set()
    return {p["PackageIdentifier"].lower()
            for source in data.get("Sources", []) for p in source.get("Packages", [])}


def install_command(app: App) -> list[str]:
    source = "msstore" if app.id.startswith("9") and app.id.isalnum() else "winget"
    return ["install", "--id", app.id, "--exact", "--source", source, "--silent",
            "--accept-package-agreements", *_WINGET_FLAGS]


def _install_as_user(app: App, log: Log) -> bool:
    script = paths.downloads_dir() / f"instalar_{app.id}.cmd"
    script.write_text(f"@echo off\r\nwinget {' '.join(install_command(app))}\r\npause\r\n", encoding="ascii")
    # O explorer.exe abre o script com o token normal do usuário (sem elevação).
    shell.run(["explorer.exe", str(script)])
    log(f"  {app.name}: instalação aberta em uma janela separada (sem administrador).")
    return True


def install(app: App, log: Log) -> bool:
    log(f"▶ Instalando {app.name}")
    if app.in_winget and has_winget():
        if app.as_user:
            return _install_as_user(app, log)
        result = _winget(install_command(app), log)
        code = result.code & 0xFFFFFFFF
        if result.ok or code in _ALREADY:
            log(f"  ✔ {app.name} pronto.")
            return True
        log(f"  winget falhou (código 0x{code:08X}).")
    if app.direct_url or app.github:
        return direct_install(app, log)
    log(f"  ✖ Baixe manualmente em {app.homepage}")
    return False


def uninstall(app: App, log: Log) -> bool:
    log(f"▶ Desinstalando {app.name}")
    if not app.in_winget or not has_winget():
        log("  ✖ Desinstale pelo painel 'Programas e Recursos'.")
        return False
    return _winget(["uninstall", "--id", app.id, "--exact", "--silent", *_WINGET_FLAGS], log).ok


def upgrade_all(log: Log) -> bool:
    log("▶ Atualizando todos os programas pelo winget")
    return _winget(["upgrade", "--all", "--silent", "--accept-package-agreements", *_WINGET_FLAGS], log).ok


def _open_url(url: str):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": _AGENT}), timeout=60)


def download(url: str, target: Path, log: Log) -> Path:
    log(f"  Baixando {url}")
    partial = target.with_name(target.name + ".part")
    with _open_url(url) as response, open(partial, "wb") as output:
        total = int(response.headers.get("Content-Length") or 0)
        done, next_step = 0, 25
        while chunk := response.read(256 * 1024):
            output.write(chunk)
            done += len(chunk)
            if total and done * 100 // total >= next_step:
                log(f"  {done * 100 // total}% ({done / 1024**2:.1f} MB)")
                next_step += 25
    os.replace(partial, target)
    return target


def signature(path: Path) -> tuple[bool, str]:
    data = shell.powershell_json(
        f"$s = Get-AuthenticodeSignature -LiteralPath {shell.ps_quote(str(path))}; "
        "@{status = [string]$s.Status; subject = [string]$s.SignerCertificate.Subject} | ConvertTo-Json -Compress"
    ) or {}
    return data.get("status") == "Valid", data.get("subject", "")


def require_signature(path: Path, log: Log, publisher: str = "") -> bool:
    valid, subject = signature(path)
    if valid and publisher.lower() in subject.lower():
        log(f"  Assinatura digital válida: {subject.split(',')[0]}")
        return True
    log("  ✖ Assinatura digital inválida ou inesperada. O arquivo não será executado.")
    path.unlink(missing_ok=True)
    return False


def _github_asset(repo: str, suffix: str) -> str:
    with _open_url(f"https://api.github.com/repos/{repo}/releases/latest") as response:
        release = json.load(response)
    for asset in release.get("assets", []):
        if asset["name"].endswith(suffix) and "sciter" not in asset["name"]:
            return asset["browser_download_url"]
    raise RuntimeError(f"Nenhum arquivo '{suffix}' na última release de {repo}.")


def direct_install(app: App, log: Log) -> bool:
    try:
        url = app.direct_url or _github_asset(app.github, app.asset_suffix)
        target = download(url, paths.downloads_dir() / f"{app.name.replace(' ', '_')}_setup.exe", log)
        if not require_signature(target, log):
            return False
        os.startfile(target)
        log(f"  ✔ Instalador do {app.name} aberto. Conclua na janela dele.")
        return True
    except (OSError, RuntimeError, ValueError) as exc:
        log(f"  ✖ Falha no download: {exc}. Site oficial: {app.homepage}")
        return False


def install_winget(log: Log) -> bool:
    log("▶ Instalando o winget (Instalador de Aplicativo da Microsoft)")
    try:
        bundle = download("https://aka.ms/getwinget", paths.downloads_dir() / "winget.msixbundle", log)
    except OSError as exc:
        log(f"  ✖ {exc}")
        return False
    return shell.powershell(f"Add-AppxPackage -Path {shell.ps_quote(str(bundle))}", log=log).ok
