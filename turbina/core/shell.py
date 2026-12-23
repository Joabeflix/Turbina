from __future__ import annotations

import base64
import codecs
import ctypes
import json
import re
import subprocess
import threading
from collections.abc import Callable
from dataclasses import dataclass

Log = Callable[[str], None]


@dataclass
class Result:
    code: int
    output: str

    @property
    def ok(self) -> bool:
        return self.code == 0


def oem_encoding() -> str:
    return f"cp{ctypes.windll.kernel32.GetOEMCP()}"


def _is_noise(line: str) -> bool:
    text = line.strip()
    if not text or set(text) <= set("-\\|/ "):
        return True
    # Barras de progresso do winget e cabeçalhos CLIXML do PowerShell.
    return text[0] in "█▒▓░" or text.startswith(("#< CLIXML", "<Objs"))


def run(
    args: list[str] | str,
    *,
    log: Log | None = None,
    encoding: str | None = None,
    timeout: float | None = None,
    merge_stderr: bool = True,
) -> Result:
    try:
        process = subprocess.Popen(
            args,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT if merge_stderr else subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except OSError as exc:
        if log:
            log(f"Não foi possível executar: {exc}")
        return Result(-1, str(exc))

    timer = threading.Timer(timeout, process.kill) if timeout else None
    if timer:
        timer.start()
    decoder = codecs.getincrementaldecoder(encoding or oem_encoding())(errors="replace")
    lines: list[str] = []
    pending = ""

    def emit(line: str) -> None:
        line = line.rstrip()
        if not _is_noise(line):
            lines.append(line)
            if log:
                log(line)

    try:
        with process:
            assert process.stdout is not None
            while chunk := process.stdout.read1(4096):
                pending += decoder.decode(chunk)
                *complete, pending = re.split(r"[\r\n]", pending)
                for line in complete:
                    emit(line)
            emit(pending + decoder.decode(b"", final=True))
            code = process.wait()
    finally:
        if timer:
            timer.cancel()
    return Result(code, "\n".join(lines))


def cmd(command: str, **kwargs) -> Result:
    return run(f'cmd.exe /d /s /c "{command}"', **kwargs)


def ps_quote(value: str) -> str:
    return "'" + value.replace("'", "''") + "'"


def powershell_args(script: str) -> list[str]:
    prelude = "$ProgressPreference='SilentlyContinue';[Console]::OutputEncoding=[Text.Encoding]::UTF8;"
    encoded = base64.b64encode((prelude + script).encode("utf-16-le")).decode("ascii")
    return [
        "powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
        "-OutputFormat", "Text", "-EncodedCommand", encoded,
    ]


def powershell(script: str, **kwargs) -> Result:
    kwargs.setdefault("encoding", "utf-8")
    return run(powershell_args(script), **kwargs)


def powershell_json(script: str, timeout: float = 90):
    """Executa um script que termina em ConvertTo-Json e devolve o objeto (ou None)."""
    result = powershell(script, timeout=timeout, merge_stderr=False)
    text = result.output.strip().lstrip("\ufeff")
    start = min((i for i in (text.find("{"), text.find("[")) if i >= 0), default=-1)
    if start < 0:
        return None
    try:
        return json.loads(text[start:])
    except json.JSONDecodeError:
        return None
