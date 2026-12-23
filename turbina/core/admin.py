from __future__ import annotations

import ctypes
import os
import subprocess
import sys
from pathlib import Path

from .. import paths


def is_admin() -> bool:
    return bool(ctypes.windll.shell32.IsUserAnAdmin())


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
