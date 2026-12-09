"""Sichere Verbindungen zu Geräten mit selbstsigniertem HTTPS (Agents, Proxmox, Sensor-Dienst).

Prinzip wie bei SSH-Host-Schlüsseln ("trust on first use"): Beim ersten Kontakt merkt sich Hangar das Zertifikat
des Geräts in /data/tls-pins.json. Danach wird jede Verbindung abgebrochen, wenn das Gerät ein anderes Zertifikat
zeigt, noch bevor ein Token gesendet wird. Wer sich im Netz dazwischenschaltet, bekommt also kein Token.
Ändert sich das Zertifikat absichtlich (Neuinstallation), bestätigt man es im Einrichtungsassistenten neu.
"""
import asyncio
import hashlib
import json
import logging
import os
import socket
import ssl
import threading
import time
from urllib.parse import urlparse

import httpx

log = logging.getLogger("dashboard")
PIN_FILE = os.environ.get("TLS_PINS", "/data/tls-pins.json")
_lock = threading.Lock()
_ctx_cache = {}
_tls_probe = {}          # http://-Adresse -> (Zeit, spricht TLS?)
PROBE_TTL = 600
# Ablaufdatum ignorieren: Das gemerkte Zertifikat muss exakt übereinstimmen, das Datum schützt dann nichts mehr,
# würde aber z. B. Proxmox nach zwei Jahren ohne Grund aussperren.
_NO_CHECK_TIME = 0x200000
_PARTIAL_CHAIN = getattr(ssl, "VERIFY_X509_PARTIAL_CHAIN", 0x80000)


class CertChanged(httpx.ConnectError):
    """Das Gerät zeigt ein anderes Zertifikat als beim ersten Kontakt (zählt wie "nicht erreichbar")."""

    def __init__(self, key, fp):
        super().__init__(f"Das HTTPS-Zertifikat von {key} hat sich geändert. Hangar sendet dorthin nichts mehr, "
                         "bis du es im Einrichtungsassistenten (Selbsttest > Zertifikate) neu bestätigst.")
        self.key, self.fp = key, fp


def key_of(url):
    p = urlparse(url)
    return f"{p.hostname}:{p.port or (443 if p.scheme == 'https' else 80)}"


def load():
    try:
        with open(PIN_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _save(pins):
    os.makedirs(os.path.dirname(PIN_FILE) or ".", exist_ok=True)
    tmp = PIN_FILE + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(pins, f, indent=1)
    os.replace(tmp, PIN_FILE)


def fingerprint(pem):
    d = hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest().upper()
    return ":".join(d[i:i + 2] for i in range(0, len(d), 2))


def _peer_cert(host, port, timeout=5):
    """Zertifikat abholen, ohne es zu prüfen (nur für den allerersten Kontakt)."""
    ctx = ssl.create_default_context()
    ctx.check_hostname = False
    ctx.verify_mode = ssl.CERT_NONE
    with socket.create_connection((host, port), timeout=timeout) as s, ctx.wrap_socket(s, server_hostname=host) as t:
        return ssl.DER_cert_to_PEM_cert(t.getpeercert(binary_form=True))


def context_for(pem):
    """SSL-Kontext, der genau dieses eine Zertifikat akzeptiert (Hostname egal, es zählt das Zertifikat)."""
    ctx = _ctx_cache.get(pem)
    if ctx is None:
        ctx = ssl.create_default_context(cadata=pem)
        ctx.check_hostname = False
        flags = int(ctx.verify_flags) | _PARTIAL_CHAIN | _NO_CHECK_TIME
        flags &= ~int(getattr(ssl, "VERIFY_X509_STRICT", 0))   # Python 3.13: alte Proxmox-Zertifikate sind nicht "strict"
        ctx.verify_flags = flags
        _ctx_cache[pem] = ctx
    return ctx


def remember(url, pem):
    key = key_of(url)
    with _lock:
        pins = load()
        if key not in pins:
            pins[key] = {"pem": pem, "sha256": fingerprint(pem), "added": int(time.time())}
            _save(pins)
            log.warning("HTTPS-Zertifikat von %s gemerkt (SHA-256 %s)", key, pins[key]["sha256"])
        return pins[key]


def replace(url, pem):
    """Zertifikat setzen, das Hangar selbst erzeugt hat (Agent über den Assistenten installiert)."""
    key = key_of(url)
    with _lock:
        pins = load()
        pins[key] = {"pem": pem, "sha256": fingerprint(pem), "added": int(time.time())}
        _save(pins)
        log.warning("HTTPS-Zertifikat von %s gesetzt (SHA-256 %s)", key, pins[key]["sha256"])


def forget(key):
    with _lock:
        pins = load()
        if pins.pop(key, None) is None:
            return False
        _save(pins)
        return True


def listing():
    return [{"key": k, "sha256": v.get("sha256"), "added": v.get("added")} for k, v in sorted(load().items())]


async def verify_for(url):
    """Wert für httpx' verify=: bei https:// das gemerkte (oder jetzt gemerkte) Zertifikat."""
    p = urlparse(url)
    if p.scheme != "https":
        return True
    entry = load().get(key_of(url))
    if entry is None:
        pem = await asyncio.to_thread(_peer_cert, p.hostname, p.port or 443)
        entry = remember(url, pem)
    return context_for(entry["pem"])


async def _check_changed(url):
    """Nach einem Zertifikatsfehler: hat das Gerät wirklich ein anderes Zertifikat? -> CertChanged."""
    p = urlparse(url)
    entry = load().get(key_of(url))
    if not entry:
        return
    try:
        now = await asyncio.to_thread(_peer_cert, p.hostname, p.port or 443)
    except OSError:
        return
    if fingerprint(now) != entry["sha256"]:
        raise CertChanged(key_of(url), fingerprint(now))


class PinnedClient(httpx.AsyncClient):
    """httpx-Client für genau ein Ziel: Zertifikat gemerkt, keine Weiterleitungen (sonst ginge das Token mit)."""

    def __init__(self, url, verify, **kw):
        super().__init__(verify=verify, follow_redirects=False, **kw)
        self._pin_url = url

    async def send(self, request, **kw):
        try:
            return await super().send(request, **kw)
        except httpx.ConnectError as e:
            if isinstance(e.__context__, ssl.SSLCertVerificationError) or "CERTIFICATE_VERIFY_FAILED" in str(e):
                await _check_changed(self._pin_url)
            raise


async def client(url, **kw):
    """Client für ein Gerät, das Geheimnisse (Token) bekommt. https:// = Zertifikat gemerkt, http:// = unverschlüsselt."""
    return PinnedClient(url, await verify_for(url), **kw)


# ---------------------------------------------------------------- Agents: http:// automatisch auf https:// heben
def _speaks_tls(host, port):
    try:
        _peer_cert(host, port, timeout=3)
        return True
    except (OSError, ssl.SSLError):
        return False


async def agent_base(url):
    """Agent-Adresse ohne / am Ende. Steht in der Konfiguration noch http://, der Agent spricht aber schon HTTPS
    (neue Agents tun das von selbst), wird https:// benutzt. Das prüft Hangar ohne Token zu senden."""
    url = url.rstrip("/")
    if not url.startswith("http://"):
        return url
    now = time.time()
    hit = _tls_probe.get(url)
    if not hit or now - hit[0] > PROBE_TTL:
        p = urlparse(url)
        hit = (now, await asyncio.to_thread(_speaks_tls, p.hostname, p.port or 80))
        _tls_probe[url] = hit
    return "https://" + url[len("http://"):] if hit[1] else url


def agent_probe_reset(url):
    _tls_probe.pop(url.rstrip("/"), None)


async def agent_request(url, method, path, token, timeout=5, **kw):
    base = await agent_base(url)
    try:
        async with await client(base, timeout=timeout) as c:
            return await c.request(method, base + path, headers={"X-Agent-Token": token}, **kw)
    except httpx.HTTPError:
        agent_probe_reset(url)   # vielleicht wurde der Agent gerade auf HTTPS umgestellt
        raise


def is_private_transport(url):
    """True, wenn ein Token über diese Adresse nicht im Klartext durchs Heimnetz geht:
    HTTPS, localhost oder eine Tailscale-Adresse (dort verschlüsselt WireGuard)."""
    import ipaddress
    p = urlparse(url)
    if p.scheme == "https":
        return True
    host = p.hostname or ""
    if host in ("localhost",) or host.endswith(".ts.net"):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return False
    return ip.is_loopback or ip in ipaddress.ip_network("100.64.0.0/10") or ip in ipaddress.ip_network("fd7a:115c:a1e0::/48")


async def proxmox_verify(pve):
    """Proxmox: verify_ssl true (Standard) = normale Prüfung, false = selbstsigniert -> Zertifikat merken."""
    if pve.get("verify_ssl", True) is not False:
        return True
    return await verify_for(pve["url"])
