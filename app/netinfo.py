"""Adressen und Weboberflächen von Maschinen ohne Agent (Proxmox-Node, VMs/Container, Geräte aus dem Assistenten).

Damit der Netzwerk-Reiter grundsätzlich alles zeigt, was Hangar kennt, nicht nur Hosts mit Agent."""
import asyncio
import ipaddress
import time
from urllib.parse import urlsplit

TTL = 300
# Übliche Weboberflächen: Proxmox, Home Assistant, Router/NAS/Drucker ...
WEB_PORTS = (80, 443, 8006, 8123, 5000, 5001, 8080, 8443, 9000, 3000)
HTTPS_PORTS = {443, 8006, 8443, 5001}
_cache = {}      # Schlüssel -> (Zeit, Wert)


def ip_kind(ip):
    """lan | tailscale | docker; None für Adressen, die man nicht anzeigen will (Loopback, Link-Local, IPv6)."""
    try:
        a = ipaddress.ip_address(ip)
    except ValueError:
        return None
    if a.version != 4 or a.is_loopback or a.is_link_local or a.is_unspecified:
        return None
    if a in ipaddress.ip_network("100.64.0.0/10"):
        return "tailscale"
    if a in ipaddress.ip_network("172.16.0.0/12"):
        return "docker"
    return "lan"


def ips_of(*addresses):
    """Doppelte raus, Hostnamen (z. B. foo.ts.net) bleiben als Hinweis erhalten, wenn keine IP bekannt ist."""
    out, seen = [], set()
    for ad in addresses:
        ad = (ad or "").strip()
        k = ip_kind(ad)
        if k and ad not in seen:
            seen.add(ad)
            out.append({"ip": ad, "kind": k})
    order = {"lan": 0, "tailscale": 1, "docker": 2}
    return sorted(out, key=lambda r: (order[r["kind"]], r["ip"]))


def host_of(url_or_addr):
    s = str(url_or_addr or "")
    return (urlsplit(s if "//" in s else f"//{s}").hostname or "").lower()


async def _port_open(address, port, timeout=1.2):
    try:
        _r, w = await asyncio.wait_for(asyncio.open_connection(address, port), timeout)
        w.close()
        return True
    except (asyncio.TimeoutError, OSError):
        return False


async def web_ports(address, extra=()):
    """Welche der üblichen Web-Ports antworten? Ergebnis 5 Minuten gemerkt (kein Port-Scan bei jeder Abfrage)."""
    if not ip_kind(address):
        return []
    hit = _cache.get(("web", address))
    if hit and time.time() - hit[0] < TTL:
        return hit[1]
    ports = tuple(dict.fromkeys((*extra, *WEB_PORTS)))
    res = await asyncio.gather(*(_port_open(address, p) for p in ports))
    out = [{"port": p, "scheme": "https" if p in HTTPS_PORTS else "http", "title": ""} for p, ok in zip(ports, res) if ok]
    _cache[("web", address)] = (time.time(), out)
    return out


async def guest_ips(get, node, kind, vmid):
    """IP-Adressen einer laufenden VM (QEMU-Gast-Agent) oder eines Containers über die Proxmox-API; leer, wenn
    nichts zu erfahren ist (kein Gast-Agent, fehlende Rechte). Fehler sind hier nie ein Problem."""
    key = ("guest", node, vmid)
    hit = _cache.get(key)
    if hit and time.time() - hit[0] < TTL:
        return hit[1]
    found = []
    try:
        if kind == "vm":
            data = await get(f"/nodes/{node}/qemu/{vmid}/agent/network-get-interfaces")
            for nic in (data or {}).get("result", []):
                for a in nic.get("ip-addresses", []):
                    if a.get("ip-address-type") == "ipv4":
                        found.append(a.get("ip-address"))
        else:
            for nic in await get(f"/nodes/{node}/lxc/{vmid}/interfaces") or []:
                found.append((nic.get("inet") or "").split("/")[0])
    except Exception:  # noqa: BLE001
        found = []
    out = [i for i in ips_of(*found) if i["kind"] != "docker"]
    _cache[key] = (time.time(), out)
    return out
