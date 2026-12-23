"""Limpeza de arquivos temporários. Nunca segue links simbólicos nem junções."""

from __future__ import annotations

import ctypes
import glob
import os
import sys
from ctypes import wintypes
from dataclasses import dataclass
from pathlib import Path

from . import shell
from .shell import Log


@dataclass(frozen=True)
class Target:
    id: str
    name: str
    description: str
    folders: tuple[str, ...] = ()  # aceita variáveis de ambiente e curingas
    pattern: str = ""  # se preenchido, apaga só os arquivos que casam com o padrão
    selected: bool = True
    services: tuple[str, ...] = ()  # parados durante a limpeza


_CHROMIUM = tuple(
    rf"%LOCALAPPDATA%\{vendor}\User Data\*\{cache}"
    for vendor in (r"Google\Chrome", r"Microsoft\Edge", r"BraveSoftware\Brave-Browser")
    for cache in ("Cache", "Code Cache", "GPUCache")
)

TARGETS = (
    Target("user_temp", "Temporários do usuário", "Pasta %TEMP%.", (r"%TEMP%",)),
    Target("win_temp", "Temporários do Windows", r"C:\Windows\Temp.", (r"%SystemRoot%\Temp",)),
    Target("update_cache", "Cache do Windows Update", "Instaladores de atualizações já aplicadas.",
           (r"%SystemRoot%\SoftwareDistribution\Download",), services=("wuauserv", "bits")),
    Target("delivery", "Otimização de Entrega", "Cache P2P de atualizações.",
           (r"%SystemRoot%\ServiceProfiles\NetworkService\AppData\Local\Microsoft\Windows"
            r"\DeliveryOptimization\Cache",), services=("dosvc",)),
    Target("thumbnails", "Miniaturas e ícones", "São recriados automaticamente.",
           (r"%LOCALAPPDATA%\Microsoft\Windows\Explorer",), pattern="*cache_*.db"),
    Target("shaders", "Cache de shaders DirectX", "Jogos recriam na próxima execução.",
           (r"%LOCALAPPDATA%\D3DSCache",)),
    Target("dumps", "Relatórios de erro e despejos", "Arquivos de travamentos antigos.",
           (r"%LOCALAPPDATA%\CrashDumps", r"%SystemRoot%\Minidump",
            r"%ProgramData%\Microsoft\Windows\WER\ReportArchive",
            r"%ProgramData%\Microsoft\Windows\WER\ReportQueue")),
    Target("browsers", "Cache dos navegadores", "Chrome, Edge, Brave e Firefox. Feche-os antes.",
           _CHROMIUM + (r"%LOCALAPPDATA%\Mozilla\Firefox\Profiles\*\cache2",), selected=False),
    Target("recycle", "Lixeira", "Esvazia a lixeira de todos os discos.", selected=False),
)


def is_link(path: str) -> bool:
    return os.path.islink(path) or os.path.isjunction(path)


def is_own_folder(path: str) -> bool:
    """Pasta de onde o .exe está rodando (fica em %TEMP%): apagá-la quebraria o programa."""
    own = getattr(sys, "_MEIPASS", None)
    try:
        return own is not None and os.path.samefile(path, own)
    except OSError:
        return False


def _expand(target: Target) -> list[str]:
    found: list[str] = []
    for folder in target.folders:
        expanded = os.path.expandvars(folder)
        if "%" in expanded:  # variável inexistente: melhor não arriscar
            continue
        matches = glob.glob(expanded) if "*" in expanded else [expanded]
        found += [m for m in matches if os.path.isdir(m) and not is_link(m) and is_safe_root(m)]
    return found


def is_safe_root(folder: str) -> bool:
    """Recusa raízes amplas demais (disco, perfil, Windows, AppData)."""
    path = Path(os.path.abspath(folder))
    forbidden = {os.environ.get(name, "") for name in (
        "SystemRoot", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "ProgramData", "ProgramFiles")}
    return len(path.parts) > 2 and os.path.normcase(path) not in {
        os.path.normcase(os.path.abspath(f)) for f in forbidden if f}


def _walk_files(folder: str, pattern: str):
    if pattern:
        yield from (p for p in glob.glob(os.path.join(glob.escape(folder), pattern)) if os.path.isfile(p))
        return
    stack = [folder]
    while stack:
        try:
            with os.scandir(stack.pop()) as entries:
                for entry in entries:
                    if is_link(entry.path):
                        continue
                    if entry.is_dir(follow_symlinks=False):
                        if not is_own_folder(entry.path):
                            stack.append(entry.path)
                    else:
                        yield entry.path
        except OSError:
            continue


class _RecycleInfo(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("i64Size", ctypes.c_int64), ("i64NumItems", ctypes.c_int64)]


def recycle_bin_size() -> int:
    info = _RecycleInfo(cbSize=ctypes.sizeof(_RecycleInfo))
    failed = ctypes.windll.shell32.SHQueryRecycleBinW(None, ctypes.byref(info))
    return 0 if failed else info.i64Size


def size_of(target: Target) -> int:
    if target.id == "recycle":
        return recycle_bin_size()
    total = 0
    for folder in _expand(target):
        for path in _walk_files(folder, target.pattern):
            try:
                total += os.lstat(path).st_size
            except OSError:
                pass
    return total


def remove_contents(folder: str) -> tuple[int, int]:
    """Apaga o conteúdo de `folder` (não a pasta). Devolve (bytes liberados, itens em uso)."""
    freed = skipped = 0
    try:
        entries = list(os.scandir(folder))
    except OSError:
        return 0, 1
    for entry in entries:
        try:
            if is_link(entry.path):
                # Remove somente o link, nunca o conteúdo apontado.
                (os.rmdir if os.path.isdir(entry.path) else os.remove)(entry.path)
            elif entry.is_dir(follow_symlinks=False):
                if is_own_folder(entry.path):
                    continue
                inner_freed, inner_skipped = remove_contents(entry.path)
                freed, skipped = freed + inner_freed, skipped + inner_skipped
                if not inner_skipped:
                    os.rmdir(entry.path)
            else:
                size = entry.stat(follow_symlinks=False).st_size
                os.remove(entry.path)
                freed += size
        except OSError:
            skipped += 1
    return freed, skipped


def clean(target: Target, log: Log, known_size: int = 0) -> int:
    """Devolve os bytes liberados. `known_size` evita medir a Lixeira de novo (é lento)."""
    log(f"▶ Limpando: {target.name}")
    if target.id == "recycle":
        # SHERB_NOCONFIRMATION | SHERB_NOPROGRESSUI | SHERB_NOSOUND
        ctypes.windll.shell32.SHEmptyRecycleBinW(None, None, 7)
        log(f"  Lixeira esvaziada{f' ({format_size(known_size)})' if known_size else ''}")
        return known_size
    stopped = [s for s in target.services if shell.run(["net.exe", "stop", s, "/y"]).ok]
    freed = skipped = 0
    try:
        for folder in _expand(target):
            if target.pattern:
                for path in list(_walk_files(folder, target.pattern)):
                    try:
                        size = os.lstat(path).st_size
                        os.remove(path)
                        freed += size
                    except OSError:
                        skipped += 1
            else:
                folder_freed, folder_skipped = remove_contents(folder)
                freed, skipped = freed + folder_freed, skipped + folder_skipped
    finally:
        for service in stopped:
            shell.run(["net.exe", "start", service])
    log(f"  Liberado: {format_size(freed)}" + (f" ({skipped} itens em uso foram mantidos)" if skipped else ""))
    return freed


def format_size(size: float) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024:
            return f"{size:.0f} {unit}" if unit in ("B", "KB") else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} TB"
