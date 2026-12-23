from __future__ import annotations

from dataclasses import dataclass

LEVELS = {"recomendado": "Recomendado", "opcional": "Opcional", "avancado": "Avançado"}


@dataclass(frozen=True)
class Tweak:
    id: str
    name: str
    description: str
    category: str
    level: str
    actions: tuple
    warning: str = ""
    restart: str = ""  # "explorer", "logoff" ou "reboot"
    profiles: tuple[str, ...] = ()
    requires: tuple[str, ...] = ()  # "ssd", "desktop", "no_printer", "no_bluetooth"
    min_build: int = 0
    max_build: int = 999_999
