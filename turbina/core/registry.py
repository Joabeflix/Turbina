from __future__ import annotations

import winreg

HIVES = {
    "HKLM": winreg.HKEY_LOCAL_MACHINE,
    "HKCU": winreg.HKEY_CURRENT_USER,
    "HKCR": winreg.HKEY_CLASSES_ROOT,
    "HKU": winreg.HKEY_USERS,
}

KINDS = {
    "dword": winreg.REG_DWORD,
    "qword": winreg.REG_QWORD,
    "sz": winreg.REG_SZ,
    "expand": winreg.REG_EXPAND_SZ,
    "binary": winreg.REG_BINARY,
    "multi": winreg.REG_MULTI_SZ,
}

_VIEW = winreg.KEY_WOW64_64KEY


def split(path: str) -> tuple[int, str]:
    hive, _, subkey = path.partition("\\")
    return HIVES[hive.upper()], subkey


def _open(path: str, access: int = winreg.KEY_READ):
    root, subkey = split(path)
    return winreg.OpenKey(root, subkey, 0, access | _VIEW)


def read(path: str, name: str) -> tuple[object, int] | None:
    try:
        with _open(path) as key:
            return winreg.QueryValueEx(key, name)
    except FileNotFoundError:
        return None


def key_exists(path: str) -> bool:
    try:
        with _open(path):
            return True
    except FileNotFoundError:
        return False


def missing_keys(path: str) -> list[str]:
    """Chaves que ainda não existem, da mais profunda para a mais rasa."""
    missing: list[str] = []
    while "\\" in path and not key_exists(path):
        missing.append(path)
        path = path.rsplit("\\", 1)[0]
    return missing


def write(path: str, name: str, value: object, kind: int) -> None:
    root, subkey = split(path)
    with winreg.CreateKeyEx(root, subkey, 0, winreg.KEY_SET_VALUE | _VIEW) as key:
        winreg.SetValueEx(key, name, 0, kind, value)


def delete_value(path: str, name: str) -> None:
    try:
        with _open(path, winreg.KEY_SET_VALUE) as key:
            winreg.DeleteValue(key, name)
    except FileNotFoundError:
        pass


def subkeys(path: str) -> list[str]:
    try:
        with _open(path) as key:
            count = winreg.QueryInfoKey(key)[0]
            return [winreg.EnumKey(key, i) for i in range(count)]
    except FileNotFoundError:
        return []


def values(path: str) -> list[tuple[str, object, int]]:
    try:
        with _open(path) as key:
            count = winreg.QueryInfoKey(key)[1]
            return [winreg.EnumValue(key, i) for i in range(count)]
    except FileNotFoundError:
        return []


def delete_tree(path: str) -> None:
    for child in subkeys(path):
        delete_tree(f"{path}\\{child}")
    root, subkey = split(path)
    try:
        winreg.DeleteKeyEx(root, subkey, _VIEW, 0)
    except FileNotFoundError:
        pass


def delete_if_empty(path: str) -> None:
    try:
        with _open(path) as key:
            keys, value_count, _ = winreg.QueryInfoKey(key)
    except FileNotFoundError:
        return
    if not keys and not value_count:
        delete_tree(path)
