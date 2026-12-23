from __future__ import annotations

import os
import sys
from pathlib import Path


def app_root() -> Path:
    if getattr(sys, "frozen", False):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def _ensure(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    return path


def data_dir() -> Path:
    return _ensure(Path(os.environ.get("APPDATA") or Path.home()) / "Turbina")


def scripts_dir() -> Path:
    return _ensure(app_root() / "scripts")


def downloads_dir() -> Path:
    return _ensure(Path.home() / "Downloads" / "Turbina")
