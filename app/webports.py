"""Welche offenen Ports dieses Hosts liefern eine Weboberfläche?

Container im Host-Netz melden Docker keine Ports. Deshalb: lauschende Ports aus /proc lesen und jeden kurz selbst
aufrufen (nur auf diesem Host, ohne Anmeldedaten, nur GET /). Läuft im Hintergrund und wird zwischengespeichert."""
import ipaddress
import os
import re
import socket
import struct
import threading
import time

import httpx

TTL = 600            # gefundene Weboberflächen alle 10 Minuten bestätigen
RETRY = 20           # noch keine Antwort (Dienst fährt gerade hoch): bald wieder, dann in doppelten Abständen bis TTL
# Bekannte Nicht-Web-Dienste gar nicht erst ansprechen (SSH, Mail, DNS, SMB, Datenbanken, MQTT ...)
SKIP = {21, 22, 23, 25, 53, 110, 111, 139, 143, 445, 465, 587, 993, 995, 1883, 2049, 3306, 5432, 6379, 8883, 27017}
_cache = {}          # port -> (nächste Prüfung, Ergebnis oder None, Wartezeit)
_busy = threading.Lock()


def _addr(hexaddr):
    raw = bytes.fromhex(hexaddr)
    raw = b"".join(struct.pack(">I", struct.unpack("<I", raw[i:i + 4])[0]) for i in range(0, len(raw), 4))
    return ipaddress.ip_address(socket.inet_ntop(socket.AF_INET if len(raw) == 4 else socket.AF_INET6, raw))


def parse_listening(text):
    """{port: Adresse zum Anklopfen} aus /proc/net/tcp bzw. tcp6; nur was nicht bloß intern (127.x) lauscht."""
    out = {}
    for line in text.splitlines()[1:]:
        f = line.split()
        if len(f) < 4 or f[3] != "0A":
            continue
        hexaddr, hexport = f[1].split(":")
        a, port = _addr(hexaddr), int(hexport, 16)
        a = getattr(a, "ipv4_mapped", None) or a
        if a.is_loopback or a.is_link_local:
            continue
        if a.is_unspecified:
            out[port] = "127.0.0.1"
        elif a.version == 4 and port < 32768:    # hohe Ports an einzelner Adresse sind intern (z. B. Tailscale)
            out.setdefault(port, str(a))
    return out


def listening(proc):
    ports = {}
    for name in ("tcp6", "tcp"):       # IPv4 zuletzt: gewinnt beim Anklopfen
        try:
            with open(f"{proc}/1/net/{name}") as f:
                ports.update(parse_listening(f.read()))
        except (OSError, ValueError):
            pass
    return ports


def probe(address, port):
    for scheme in ("http", "https"):
        try:
            # verify=False: Selbstgespräch mit dem eigenen Host, es wird nichts Vertrauliches gesendet
            with httpx.Client(verify=False, timeout=1.5, trust_env=False) as c:  # nosec B501
                with c.stream("GET", f"{scheme}://{address}:{port}/", headers={"Accept": "text/html"}) as r:
                    html = "text/html" in r.headers.get("content-type", "")
                    if not (r.status_code in (301, 302, 303, 307, 308, 401) or (html and r.status_code < 500)):
                        if r.status_code == 400 and scheme == "http":
                            continue            # typisch: HTTPS-Port mit HTTP angesprochen
                        return None
                    body = b""
                    if html:
                        for chunk in r.iter_bytes():
                            body += chunk
                            if len(body) > 20000:
                                break
            m = re.search(rb"<title[^>]*>([^<]{1,200})", body, re.I)
            title = " ".join(m.group(1).decode("utf-8", "replace").split())[:40] if m else ""
            return {"port": port, "scheme": scheme, "title": title}
        except (httpx.HTTPError, OSError):
            continue
    return None


def _refresh(ports):
    try:
        for port, address in ports:
            result = probe(address, port)
            wait = TTL if result else min(TTL, _cache.get(port, (0, None, RETRY / 2))[2] * 2)
            _cache[port] = (time.time() + wait, result, wait)
    finally:
        _busy.release()


def web_ports(proc):
    """Bekannte Weboberflächen; neue oder veraltete Ports werden nebenbei geprüft (erscheinen kurz danach)."""
    now = listening(proc)
    for port in set(_cache) - set(now):
        del _cache[port]
    todo = [(p, a) for p, a in sorted(now.items()) if p not in SKIP and time.time() >= _cache.get(p, (0,))[0]][:40]
    if todo and _busy.acquire(blocking=False):
        threading.Thread(target=_refresh, args=(todo,), daemon=True).start()
    return [_cache[p][1] for p in sorted(_cache) if _cache[p][1]]


def assign(containers, web):
    """Ordnet Containern im Host-Netz ihre Web-Ports zu: eigenes Label, eigener Port von Hangar, sonst die im Image
    angegebenen Ports. Beanspruchen mehrere denselben Port, wird nicht geraten."""
    found = {w["port"] for w in web}
    claims, fixed = {}, {}
    for c in containers:
        hint = c.pop("_exposed", [])
        own = c.pop("_own_port", None)
        label = c.pop("_label_port", None)
        c["web"] = []
        if c.get("net_mode") != "host" or c.get("state") != "running":
            continue
        port = label or own
        if port:
            fixed[port] = c
        else:
            for p in hint:
                claims.setdefault(p, []).append(c)
    for port, c in fixed.items():
        if port in found:
            c["web"].append(port)
    for port, who in claims.items():
        if port in found and port not in fixed and len(who) == 1:
            who[0]["web"].append(port)
