"""Instalação do Office pela Office Deployment Tool oficial da Microsoft."""

from __future__ import annotations

import subprocess
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from .. import paths
from . import packages, shell
from .shell import Log

ODT_URL = "https://officecdn.microsoft.com/pr/wsus/setup.exe"


@dataclass(frozen=True)
class Product:
    id: str
    name: str
    channel: str
    license: str


PRODUCTS = (
    Product("O365HomePremRetail", "Microsoft 365 Personal / Family", "Current", "Assinatura pessoal"),
    Product("O365BusinessRetail", "Microsoft 365 Apps para empresas (Business)", "Current", "Assinatura Business"),
    Product("O365ProPlusRetail", "Microsoft 365 Apps para grandes empresas", "Current", "Assinatura E3/E5"),
    Product("Home2024Retail", "Office Home 2024", "Current", "Chave de produto (compra única)"),
    Product("HomeBusiness2024Retail", "Office Home & Business 2024", "Current", "Chave de produto (compra única)"),
    Product("Professional2021Retail", "Office Professional 2021", "Current", "Chave de produto (compra única)"),
    Product("ProPlus2024Volume", "Office LTSC Professional Plus 2024", "PerpetualVL2024", "Licença por volume"),
    Product("Standard2024Volume", "Office LTSC Standard 2024", "PerpetualVL2024", "Licença por volume"),
)

# (ID do ExcludeApp, nome, marcado por padrão)
APPS = (
    ("Word", "Word", True), ("Excel", "Excel", True), ("PowerPoint", "PowerPoint", True),
    ("Outlook", "Outlook (clássico)", True), ("OneNote", "OneNote", False), ("Access", "Access", False),
    ("Publisher", "Publisher", False), ("Teams", "Teams", False), ("OneDrive", "OneDrive", False),
    ("OutlookForWindows", "Novo Outlook", False), ("Lync", "Skype for Business", False),
    ("Bing", "Extensão de busca Bing", False),
)

LANGUAGES = (("pt-br", "Português (Brasil)"), ("en-us", "English (US)"), ("es-es", "Español"),
             ("pt-pt", "Português (Portugal)"))


def build_config(
    product: Product,
    include: set[str],
    language: str = "pt-br",
    arch: str = "64",
    remove_msi: bool = True,
    source_path: str = "",
) -> str:
    root = ET.Element("Configuration")
    add = ET.SubElement(root, "Add", OfficeClientEdition=arch, Channel=product.channel)
    if source_path:
        add.set("SourcePath", source_path)
    item = ET.SubElement(add, "Product", ID=product.id)
    ET.SubElement(item, "Language", ID=language)
    for app_id, _, _ in APPS:
        if app_id not in include:
            ET.SubElement(item, "ExcludeApp", ID=app_id)
    if remove_msi:
        ET.SubElement(root, "RemoveMSI")
    ET.SubElement(root, "Display", Level="Full", AcceptEULA="TRUE")
    ET.SubElement(root, "Updates", Enabled="TRUE")
    ET.indent(root)
    return ET.tostring(root, encoding="unicode") + "\n"


def _fetch_tool(folder: Path, log: Log) -> Path | None:
    folder.mkdir(parents=True, exist_ok=True)
    try:
        tool = packages.download(ODT_URL, folder / "setup.exe", log)
    except OSError as exc:
        log(f"  ✖ Falha ao baixar a ferramenta da Microsoft: {exc}")
        return None
    return tool if packages.require_signature(tool, log, "Microsoft") else None


def install(config_xml: str, log: Log) -> bool:
    log("▶ Instalando o Office (o download tem alguns GB, aguarde)")
    folder = paths.downloads_dir() / "Office"
    tool = _fetch_tool(folder, log)
    if not tool:
        return False
    config = folder / "configuration.xml"
    config.write_text(config_xml, encoding="utf-8")
    result = shell.run([str(tool), "/configure", str(config)], log=log)
    log("  ✔ Instalação concluída." if result.ok else f"  ✖ O instalador retornou o código {result.code}.")
    return result.ok


def download_offline(config_xml: str, folder: Path, log: Log) -> bool:
    """Baixa os arquivos para instalar em outros PCs sem internet."""
    log(f"▶ Baixando instalador offline do Office para {folder}")
    tool = _fetch_tool(folder, log)
    if not tool:
        return False
    config = folder / "configuration.xml"
    config.write_text(config_xml, encoding="utf-8")
    (folder / "instalar.cmd").write_text(
        '@echo off\r\ncd /d "%~dp0"\r\nsetup.exe /configure configuration.xml\r\n', encoding="ascii")
    process = subprocess.run([str(tool), "/download", str(config)], cwd=folder,
                             creationflags=subprocess.CREATE_NO_WINDOW)
    ok = process.returncode == 0
    log("  ✔ Pronto. Execute instalar.cmd como administrador no outro PC." if ok
        else f"  ✖ Código {process.returncode}.")
    return ok
