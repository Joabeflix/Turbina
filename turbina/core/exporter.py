"""Exporta a seleção como .bat (aplicar/reverter) e salva/carrega perfis."""

from __future__ import annotations

import json
from pathlib import Path

from .. import APP_NAME, AUTHOR
from .models import Tweak


def bat_script(tweaks: list[Tweak], revert: bool = False) -> str:
    title = "Reverter" if revert else "Aplicar"
    lines = [
        "@echo off",
        "chcp 65001 >nul",
        f"REM {title} otimizacoes - gerado pelo {APP_NAME}, criado por {AUTHOR}",
    ]
    if revert:
        lines.append("REM Volta ao padrao do Windows (nao ao estado anterior da sua maquina).")
    lines += [
        "net session >nul 2>&1 || (echo Execute como administrador. & pause & exit /b 1)",
        "",
    ]
    for tweak in tweaks:
        lines += [f"echo {tweak.name.replace('&', '^&').replace('|', '^|')}", ]
        actions = reversed(tweak.actions) if revert else tweak.actions
        for action in actions:
            lines += action.undo_bat() if revert else action.to_bat()
        lines.append("")
    lines += ["echo.", "echo Concluido. Reinicie o computador.", "pause"]
    return "\r\n".join(lines) + "\r\n"


def export_bat(tweaks: list[Tweak], target: Path) -> list[Path]:
    """Grava o .bat de aplicar e, ao lado, o de reverter."""
    undo = target.with_name(f"{target.stem}_reverter.bat")
    target.write_bytes(bat_script(tweaks).encode("utf-8"))
    undo.write_bytes(bat_script(tweaks, revert=True).encode("utf-8"))
    return [target, undo]


def save_profile(target: Path, tweak_ids: list[str] | None = None, app_ids: list[str] | None = None) -> None:
    """Atualiza só as partes informadas, preservando o restante do perfil."""
    data = load_profile(target) if target.exists() else {"tweaks": [], "apps": []}
    if tweak_ids is not None:
        data["tweaks"] = sorted(tweak_ids)
    if app_ids is not None:
        data["apps"] = sorted(app_ids)
    target.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def load_profile(source: Path) -> dict[str, list[str]]:
    try:
        data = json.loads(source.read_text(encoding="utf-8-sig"))
        return {key: [str(v) for v in data.get(key, [])] for key in ("tweaks", "apps")}
    except (AttributeError, TypeError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"Arquivo de perfil inválido: {source.name}") from exc
