"""Gera dist\\Turbina.exe (arquivo único, não precisa de Python no PC de destino).

Uso: compilar.bat, ou
     venv\\Scripts\\python.exe -m pip install -r requirements-dev.txt
     venv\\Scripts\\python.exe build.py
"""

import os
import subprocess
import sys
from pathlib import Path

from turbina import APP_NAME, AUTHOR, VERSION

ROOT = Path(__file__).resolve().parent

# Propriedades exibidas pelo Windows em "Detalhes" do arquivo .exe.
VERSION_INFO = """VSVersionInfo(
  ffi=FixedFileInfo(filevers={numbers}, prodvers={numbers}),
  kids=[
    StringFileInfo([StringTable('041604B0', [
      StringStruct('CompanyName', '{author}'),
      StringStruct('FileDescription', '{name} - Otimizador de Windows'),
      StringStruct('FileVersion', '{version}'),
      StringStruct('LegalCopyright', '{author} - GPL-3.0'),
      StringStruct('OriginalFilename', '{name}.exe'),
      StringStruct('ProductName', '{name}'),
      StringStruct('ProductVersion', '{version}')])]),
    VarFileInfo([VarStruct('Translation', [1046, 1200])])
  ]
)
"""


def make_icon(target: Path) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    from PySide6.QtGui import QGuiApplication

    from turbina.ui.widgets import app_icon

    _app = QGuiApplication.instance() or QGuiApplication([])
    if not app_icon().pixmap(256, 256).save(str(target), "ICO"):
        raise SystemExit("Não foi possível gerar o ícone.")


def make_version_file(target: Path) -> None:
    numbers = tuple(int(part) for part in VERSION.split(".")) + (0,)
    target.write_text(VERSION_INFO.format(numbers=numbers, version=VERSION, name=APP_NAME, author=AUTHOR),
                      encoding="utf-8")


def main() -> int:
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    icon, version_file = build / "turbina.ico", build / "version_info.txt"
    make_icon(icon)
    make_version_file(version_file)
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
        "--name", APP_NAME, "--icon", str(icon), "--version-file", str(version_file),
        "--specpath", str(build), "turbina.pyw",
    ]
    return subprocess.run(command, cwd=ROOT).returncode


if __name__ == "__main__":
    sys.exit(main())
