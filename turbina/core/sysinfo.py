"""Detecção de hardware e do Windows."""

from __future__ import annotations

import ctypes
import os
import platform
import shutil
from ctypes import wintypes
from dataclasses import dataclass, field

from . import registry, shell

_CURRENT_VERSION = r"HKLM\SOFTWARE\Microsoft\Windows NT\CurrentVersion"
_BIOS = r"HKLM\HARDWARE\DESCRIPTION\System\BIOS"


@dataclass
class SystemInfo:
    build: int = 0
    os_name: str = "Windows"
    version: str = ""
    computer: str = ""
    model: str = ""
    cpu: str = ""
    threads: int = 0
    ram_gb: float = 0.0
    disk_total_gb: float = 0.0
    disk_free_gb: float = 0.0
    is_laptop: bool = False
    uptime_days: float = 0.0
    pending_reboot: bool = False
    # Preenchidos por `load_details` (consultas mais lentas); None = desconhecido.
    gpus: list[str] = field(default_factory=list)
    is_ssd: bool | None = None
    has_bluetooth: bool | None = None
    has_printer: bool | None = None
    vbs_running: bool | None = None


def _reg_text(path: str, name: str) -> str:
    value = registry.read(path, name)
    return str(value[0]).strip() if value else ""


class _MemoryStatus(ctypes.Structure):
    _fields_ = [("dwLength", wintypes.DWORD), ("dwMemoryLoad", wintypes.DWORD)] + [
        (name, ctypes.c_uint64) for name in (
            "ullTotalPhys", "ullAvailPhys", "ullTotalPageFile", "ullAvailPageFile",
            "ullTotalVirtual", "ullAvailVirtual", "ullAvailExtendedVirtual")
    ]


class _PowerStatus(ctypes.Structure):
    _fields_ = [("ACLineStatus", ctypes.c_byte), ("BatteryFlag", ctypes.c_ubyte),
                ("BatteryLifePercent", ctypes.c_byte), ("SystemStatusFlag", ctypes.c_byte),
                ("BatteryLifeTime", wintypes.DWORD), ("BatteryFullLifeTime", wintypes.DWORD)]


def memory_status() -> tuple[int, float, float]:
    """(percentual usado, GB usados, GB totais)."""
    status = _MemoryStatus()
    status.dwLength = ctypes.sizeof(status)
    ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(status))
    total = status.ullTotalPhys / 1024**3
    return status.dwMemoryLoad, total - status.ullAvailPhys / 1024**3, total


class CpuMeter:
    def __init__(self):
        self._last = self._times()

    @staticmethod
    def _times() -> tuple[int, int]:
        idle, kernel, user = (ctypes.c_uint64() for _ in range(3))
        ctypes.windll.kernel32.GetSystemTimes(ctypes.byref(idle), ctypes.byref(kernel), ctypes.byref(user))
        return idle.value, kernel.value + user.value

    def percent(self) -> int:
        idle, total = self._times()
        idle_delta, total_delta = idle - self._last[0], total - self._last[1]
        self._last = (idle, total)
        return 0 if total_delta <= 0 else round(100 * (total_delta - idle_delta) / total_delta)


def system_drive() -> str:
    return os.environ.get("SystemDrive", "C:") + "\\"


def quick_info() -> SystemInfo:
    info = SystemInfo()
    info.build = int(_reg_text(_CURRENT_VERSION, "CurrentBuildNumber") or 0)
    edition = _reg_text(_CURRENT_VERSION, "ProductName")
    # O registro do Windows 11 ainda diz "Windows 10".
    if info.build >= 22000:
        edition = edition.replace("Windows 10", "Windows 11")
    info.os_name = edition or "Windows"
    info.version = _reg_text(_CURRENT_VERSION, "DisplayVersion")
    info.computer = platform.node()
    info.model = " ".join(filter(None, (_reg_text(_BIOS, "SystemManufacturer"),
                                        _reg_text(_BIOS, "SystemProductName"))))
    info.cpu = _reg_text(r"HKLM\HARDWARE\DESCRIPTION\System\CentralProcessor\0", "ProcessorNameString")
    info.threads = os.cpu_count() or 0
    info.ram_gb = round(memory_status()[2], 1)
    usage = shutil.disk_usage(system_drive())
    info.disk_total_gb, info.disk_free_gb = usage.total / 1024**3, usage.free / 1024**3
    power = _PowerStatus()
    ctypes.windll.kernel32.GetSystemPowerStatus(ctypes.byref(power))
    info.is_laptop = power.BatteryFlag not in (128, 255)
    ctypes.windll.kernel32.GetTickCount64.restype = ctypes.c_uint64
    info.uptime_days = ctypes.windll.kernel32.GetTickCount64() / 86_400_000
    info.pending_reboot = any(registry.key_exists(path) for path in (
        r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing\RebootPending",
        r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update\RebootRequired",
    ))
    return info


_DETAILS = r"""
$r = @{}
try { $r.gpus = @(Get-CimInstance Win32_VideoController | ForEach-Object Name) } catch {}
try { $r.media = [string](Get-Partition -DriveLetter $env:SystemDrive[0] | Get-Disk | Get-PhysicalDisk).MediaType } catch {}
try { $r.bluetooth = @(Get-PnpDevice -Class Bluetooth -PresentOnly -ErrorAction Stop).Count -gt 0 }
catch { if ($_.CategoryInfo.Category -eq 'ObjectNotFound') { $r.bluetooth = $false } }
try { $r.printer = @(Get-Printer -ErrorAction Stop | Where-Object { $_.PortName -notmatch 'PORTPROMPT|SHRFAX|nul|OneNote|XPS' -and $_.DriverName -notmatch 'PDF|XPS|OneNote|Fax' }).Count -gt 0 } catch {}
try { $r.vbs = (Get-CimInstance -Namespace root\Microsoft\Windows\DeviceGuard -ClassName Win32_DeviceGuard).VirtualizationBasedSecurityStatus -eq 2 } catch {}
$r | ConvertTo-Json -Compress
"""


def load_details(info: SystemInfo) -> SystemInfo:
    data = shell.powershell_json(_DETAILS) or {}
    gpus = data.get("gpus") or []
    info.gpus = [gpus] if isinstance(gpus, str) else gpus
    info.is_ssd = {"SSD": True, "HDD": False}.get(data.get("media"))
    info.has_bluetooth = data.get("bluetooth")
    info.has_printer = data.get("printer")
    info.vbs_running = data.get("vbs")
    return info
