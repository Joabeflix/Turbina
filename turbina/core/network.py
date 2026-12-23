"""DNS: consulta dos adaptadores, troca de servidores e teste de velocidade."""

from __future__ import annotations

import random
import socket
import statistics
import struct
import time
from concurrent.futures import ThreadPoolExecutor

from . import shell
from .shell import Log

DNS_PROVIDERS: dict[str, tuple[str, str]] = {
    "Cloudflare": ("1.1.1.1", "1.0.0.1"),
    "Google": ("8.8.8.8", "8.8.4.4"),
    "Quad9 (bloqueia malware)": ("9.9.9.9", "149.112.112.112"),
    "AdGuard (bloqueia anúncios)": ("94.140.14.14", "94.140.15.15"),
    "OpenDNS": ("208.67.222.222", "208.67.220.220"),
    "Cloudflare Família (bloqueia adulto)": ("1.1.1.3", "1.0.0.3"),
}
AUTOMATIC = "Automático (do roteador)"
_TEST_NAMES = ("www.google.com", "www.microsoft.com", "www.youtube.com", "www.wikipedia.org")


def build_query(name: str, query_id: int) -> bytes:
    header = struct.pack(">HHHHHH", query_id, 0x0100, 1, 0, 0, 0)
    question = b"".join(bytes([len(p)]) + p.encode("ascii") for p in name.split(".")) + b"\x00"
    return header + question + struct.pack(">HH", 1, 1)


def query_time(server: str, name: str, timeout: float = 1.5) -> float | None:
    query_id = random.randrange(65536)
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.settimeout(timeout)
        start = time.perf_counter()
        try:
            sock.sendto(build_query(name, query_id), (server, 53))
            while True:
                data, _ = sock.recvfrom(512)
                if len(data) >= 2 and struct.unpack(">H", data[:2])[0] == query_id:
                    return (time.perf_counter() - start) * 1000
        except OSError:
            return None


def benchmark(providers: dict[str, tuple[str, str]] = DNS_PROVIDERS) -> list[tuple[str, float | None]]:
    """(provedor, mediana em ms), do mais rápido para o mais lento."""
    def measure(item):
        label, (primary, _) = item
        times = [t for t in (query_time(primary, n) for n in _TEST_NAMES) if t is not None]
        return label, statistics.median(times) if times else None

    with ThreadPoolExecutor(max_workers=6) as pool:
        results = list(pool.map(measure, providers.items()))
    return sorted(results, key=lambda r: (r[1] is None, r[1] or 0))


def adapters() -> list[dict]:
    return shell.powershell_json(
        "ConvertTo-Json -Compress -InputObject @(Get-NetAdapter -Physical | Where-Object Status -eq 'Up' | "
        "ForEach-Object { @{ index = $_.ifIndex; name = $_.Name; speed = $_.LinkSpeed; "
        "dns = @((Get-DnsClientServerAddress -InterfaceIndex $_.ifIndex -AddressFamily IPv4).ServerAddresses) } })"
    ) or []


def set_dns(indexes: list[int], provider: str, log: Log) -> bool:
    servers = DNS_PROVIDERS.get(provider)
    success = True
    for index in indexes:
        action = ("-ResetServerAddresses" if servers is None
                  else f"-ServerAddresses ({','.join(shell.ps_quote(s) for s in servers)})")
        result = shell.powershell(f"Set-DnsClientServerAddress -InterfaceIndex {int(index)} {action} "
                                  "-ErrorAction Stop", log=log)
        success &= result.ok
    shell.run(["ipconfig.exe", "/flushdns"])
    log(f"  {'✔' if success else '✖'} DNS: {provider}")
    return success
