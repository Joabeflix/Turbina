"""Publica uma nova versão: testa, cria a tag e envia ao GitHub.

O GitHub Actions (.github/workflows/build.yml) compila o Turbina.exe e o anexa em "Releases".

Uso: publicar.bat          (pergunta a versão)
     publicar.bat 1.2.0
"""

import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from turbina import VERSION

ROOT = Path(__file__).resolve().parent
VERSION_FILE = ROOT / "turbina" / "__init__.py"


def run(*args: str) -> None:
    if subprocess.run(args, cwd=ROOT).returncode:
        raise SystemExit(f"Falhou: {' '.join(args)}")


def output(*args: str) -> str:
    result = subprocess.run(args, cwd=ROOT, capture_output=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise SystemExit(result.stderr.strip() or f"Falhou: {' '.join(args)}")
    return result.stdout.rstrip()


def tag_exists(tag: str) -> bool:
    return bool(output("git", "tag", "--list", tag)
                or output("git", "ls-remote", "--tags", "origin", f"refs/tags/{tag}"))


def suggested_version() -> str:
    if not tag_exists(f"v{VERSION}"):
        return VERSION
    major, minor, patch = VERSION.split(".")
    return f"{major}.{minor}.{int(patch) + 1}"


def set_version(version: str) -> None:
    text = VERSION_FILE.read_text(encoding="utf-8")
    VERSION_FILE.write_text(re.sub(r'VERSION = ".*?"', f'VERSION = "{version}"', text), encoding="utf-8")


def watch_build(tag: str) -> None:
    if not shutil.which("gh"):
        print("\nEnviado. Acompanhe a compilação pela aba Actions do repositório.")
        return
    print("\nAguardando o GitHub compilar o executável...")
    for _ in range(20):
        time.sleep(3)
        run_id = output("gh", "run", "list", "--branch", tag, "--limit", "1",
                        "--json", "databaseId", "--jq", ".[0].databaseId")
        if run_id:
            run("gh", "run", "watch", run_id, "--exit-status")
            print("\nPublicado: " + output("gh", "release", "view", tag, "--json", "url", "--jq", ".url"))
            return
    print("A compilação ainda não apareceu; acompanhe pela aba Actions do repositório.")


def main() -> int:
    if output("git", "branch", "--show-current") != "main":
        raise SystemExit("Publique a partir do branch main.")
    suggestion = suggested_version()
    version = sys.argv[1] if len(sys.argv) > 1 else input(f"Versão a publicar [{suggestion}]: ").strip()
    version = (version or suggestion).removeprefix("v")
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit("Use o formato 1.2.3.")
    tag = f"v{version}"
    if tag_exists(tag):
        raise SystemExit(f"A versão {version} já foi publicada.")

    run(sys.executable, "-m", "unittest", "discover", "-s", "tests", "-t", ".")

    changes = output("git", "status", "--short")
    if changes:
        print(f"\nEstas alterações entram na versão {version}:\n{changes}")
    if input(f"\nPublicar a versão {version}? [s/N] ").strip().lower() != "s":
        print("Cancelado.")
        return 1

    set_version(version)
    if output("git", "status", "--porcelain"):
        run("git", "add", "--all")
        run("git", "commit", "-m", f"Versão {version}")
    run("git", "tag", "--annotate", tag, "--message", f"Turbina {version}")
    if subprocess.run(["git", "push", "--atomic", "origin", "main", tag], cwd=ROOT).returncode:
        run("git", "tag", "--delete", tag)
        raise SystemExit("Não foi possível enviar. Rode 'git pull --rebase' e tente de novo.")
    watch_build(tag)
    return 0


if __name__ == "__main__":
    sys.exit(main())
