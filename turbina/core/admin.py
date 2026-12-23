from __future__ import annotations

import ctypes
import os
import subprocess
import sys
from pathlib import Path

from .. import paths

_INSTANCE_MUTEX = r"Local\Turbina-JoabeAlves"
_WINDOW_TITLE = "Turbina — por Joabe Alves"


def is_admin() -> bool:
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


def acquire_single_instance() -> int | None:
    """Reserva a sessão para uma única interface. Devolve None se ela já estiver aberta."""
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateMutexW.argtypes = (ctypes.c_void_p, ctypes.c_bool, ctypes.c_wchar_p)
    kernel.CreateMutexW.restype = ctypes.c_void_p
    handle = kernel.CreateMutexW(None, False, _INSTANCE_MUTEX)
    if not handle:
        raise ctypes.WinError(ctypes.get_last_error())
    if ctypes.get_last_error() == 183:  # ERROR_ALREADY_EXISTS
        kernel.CloseHandle(handle)
        return None
    return handle


def focus_existing_window() -> None:
    """Traz a janela existente para frente quando o usuário abre o Turbina outra vez."""
    user32 = ctypes.WinDLL("user32")
    enum_proc = ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    found = ctypes.c_void_p()

    @enum_proc
    def inspect(window, _value):
        length = user32.GetWindowTextLengthW(window)
        if length < len("Turbina") or not user32.IsWindowVisible(window):
            return True
        buffer = ctypes.create_unicode_buffer(length + 1)
        user32.GetWindowTextW(window, buffer, len(buffer))
        if buffer.value == _WINDOW_TITLE:
            found.value = window
            return False
        return True

    user32.EnumWindows(inspect, 0)
    if found.value:
        user32.ShowWindow(found.value, 9)  # SW_RESTORE
        user32.SetForegroundWindow(found.value)


def relaunch_as_admin(args: list[str]) -> bool:
    """Abre uma nova instância elevada. False se o usuário recusar o UAC."""
    if getattr(sys, "frozen", False):
        executable, params = sys.executable, args
        # Sem isto a nova instância do .exe reaproveitaria a pasta temporária desta, que será apagada.
        os.environ["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    else:
        windowless = Path(sys.executable).with_name("pythonw.exe")
        executable = str(windowless if windowless.exists() else sys.executable)
        params = ["-m", "turbina", *args]
    result = ctypes.windll.shell32.ShellExecuteW(
        None, "runas", executable, subprocess.list2cmdline(params), str(paths.app_root()), 1)
    return result > 32
