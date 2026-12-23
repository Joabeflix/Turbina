"""Regras "inteligentes": o que recomendar para esta máquina e como está a saúde do PC."""

from __future__ import annotations

from dataclasses import dataclass

from .models import Tweak
from .sysinfo import SystemInfo


def applicable(tweak: Tweak, info: SystemInfo) -> bool:
    return tweak.min_build <= info.build <= tweak.max_build


def warnings_for(tweak: Tweak, info: SystemInfo) -> list[str]:
    """Motivos para NÃO incluir o tweak automaticamente nesta máquina."""
    notes = []
    for requirement in tweak.requires:
        if requirement == "ssd" and info.is_ssd is not True:
            notes.append("Disco HDD detectado: não recomendado." if info.is_ssd is False
                         else "Não foi possível confirmar que o disco é SSD.")
        elif requirement == "desktop" and info.is_laptop:
            notes.append("Notebook detectado: aumenta o consumo de bateria ou remove recursos úteis.")
        elif requirement == "no_printer" and info.has_printer is not False:
            notes.append("Impressora detectada: não recomendado." if info.has_printer
                         else "Não foi possível confirmar que não há impressora.")
        elif requirement == "no_bluetooth" and info.has_bluetooth is not False:
            notes.append("Bluetooth detectado: não recomendado." if info.has_bluetooth
                         else "Não foi possível confirmar que não há Bluetooth.")
    return notes


def profile_ids(profile: str, tweaks: tuple[Tweak, ...], info: SystemInfo) -> set[str]:
    """Todo perfil parte dos recomendados e soma os tweaks marcados com o perfil.

    Itens avançados nunca entram sozinhos.
    """
    return {
        t.id for t in tweaks
        if (t.level == "recomendado" or profile in t.profiles)
        and t.level != "avancado"
        and applicable(t, info)
        and not warnings_for(t, info)
    }


@dataclass
class Suggestion:
    text: str
    page: str
    penalty: int


def health(
    info: SystemInfo,
    ram_percent: int,
    pending_recommended: int | None = None,
    startup_enabled: int | None = None,
    junk_bytes: int | None = None,
) -> tuple[int, list[Suggestion]]:
    """Nota de 0 a 100 e as ações que mais melhorariam a máquina."""
    found: list[Suggestion] = []
    free_ratio = info.disk_free_gb / info.disk_total_gb if info.disk_total_gb else 1
    if free_ratio < 0.10:
        found.append(Suggestion(f"Disco quase cheio: só {info.disk_free_gb:.0f} GB livres.", "cleanup", 20))
    elif free_ratio < 0.20:
        found.append(Suggestion(f"Pouco espaço livre: {info.disk_free_gb:.0f} GB.", "cleanup", 10))
    if junk_bytes is not None and junk_bytes > 1024**3:
        found.append(Suggestion(f"{junk_bytes / 1024**3:.1f} GB de arquivos temporários para limpar.",
                                "cleanup", 8))
    if pending_recommended:
        found.append(Suggestion(f"{pending_recommended} otimizações recomendadas ainda não aplicadas.",
                                "tweaks", min(25, pending_recommended)))
    if startup_enabled is not None and startup_enabled > 8:
        found.append(Suggestion(f"{startup_enabled} programas iniciam junto com o Windows.", "startup", 10))
    if info.pending_reboot:
        found.append(Suggestion("Há uma reinicialização pendente.", "", 7))
    if info.uptime_days > 7:
        found.append(Suggestion(f"PC ligado há {info.uptime_days:.0f} dias. Reinicie de vez em quando.", "", 5))
    if ram_percent > 85:
        found.append(Suggestion(f"Memória em {ram_percent}% de uso.", "startup", 8))
    if info.ram_gb and info.ram_gb < 7.5:
        found.append(Suggestion(f"Apenas {info.ram_gb:.0f} GB de RAM. Um upgrade faria diferença.", "", 8))
    if info.is_ssd is False:
        found.append(Suggestion("O Windows está em um HDD. Trocar por SSD é o maior ganho possível.", "", 15))
    found.sort(key=lambda s: -s.penalty)
    return max(0, 100 - sum(s.penalty for s in found)), found
