"""Geschwindigkeitstests: Internet (Download/Upload/Latenz) und zwischen Hangar und den Agenten.

Läuft nie dauerhaft: nur auf Knopfdruck oder im selbst gewählten Abstand (Standard: aus).
Ergebnisse (die letzten MAX_KEEP) liegen in speedtest.json neben setup.json.
"""
import asyncio
import json
import logging
import os
import random
import statistics
import time

import httpx

from . import setup, tlspin

log = logging.getLogger("hangar.speedtest")

RESULTS_FILE = os.path.join(setup.DATA_DIR, "speedtest.json")
MAX_KEEP = 200
INTERVALS_H = (0, 1, 6, 12, 24, 168)       # 0 = nur auf Abruf
DEFAULTS = {"interval_h": 0, "internet": True, "devices": True}
# Öffentlicher Test-Endpunkt ohne Anmeldung; es werden nur Zufallsbytes übertragen, keine Daten über dich.
INTERNET_BASE = os.environ.get("SPEEDTEST_URL", "https://speed.cloudflare.com")
INTERNET_DOWN_MB, INTERNET_UP_MB = 25, 10
DEVICE_MB = 24
MAX_AGENT_MB = 64
_CHUNK = os.urandom(1024 * 1024)

_state = {"running": None}


def settings():
    s = {**DEFAULTS, **(setup.load().get("speedtest") or {})}
    s["interval_h"] = s["interval_h"] if s["interval_h"] in INTERVALS_H else 0
    return s


def save_settings(interval_h, internet, devices):
    if interval_h not in INTERVALS_H:
        raise ValueError("Ungültiger Abstand.")
    setup.update(lambda d: d.__setitem__("speedtest", {"interval_h": interval_h, "internet": bool(internet), "devices": bool(devices)}))


def load_results():
    try:
        with open(RESULTS_FILE) as f:
            r = json.load(f)
        return r if isinstance(r, list) else []
    except (FileNotFoundError, ValueError, OSError):
        return []


def _store(new):
    res = (load_results() + new)[-MAX_KEEP:]
    os.makedirs(os.path.dirname(RESULTS_FILE) or ".", exist_ok=True)
    tmp = RESULTS_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(res, f)
    os.replace(tmp, RESULTS_FILE)


def mbit(nbytes, secs):
    return round(nbytes * 8 / 1e6 / max(secs, 1e-6), 1)


def gen_bytes(mb):
    """Zufällige Bytes zum Hochladen (ein Block wird wiederholt; Verkehr ist nicht komprimierbar genug zum Schummeln)."""
    for _ in range(mb):
        yield _CHUNK


async def agen_bytes(mb):
    for _ in range(mb):
        yield _CHUNK


# ---------------------------------------------------------------- Messungen
async def _ping(c, url, n=5):
    times = []
    for _ in range(n):
        t0 = time.perf_counter()
        try:
            r = await c.get(url)
            r.raise_for_status()
        except httpx.HTTPError:
            continue
        times.append((time.perf_counter() - t0) * 1000)
    return round(statistics.median(times), 1) if times else None


async def measure(c, down_url, up_url, up_headers, mb_up, up_method="POST"):
    """Download und Upload über einen offenen httpx-Client; Ergebnis in Mbit/s."""
    got, t0 = 0, time.perf_counter()
    async with c.stream("GET", down_url) as r:
        r.raise_for_status()
        async for chunk in r.aiter_bytes():
            got += len(chunk)
    down = mbit(got, time.perf_counter() - t0)
    t0 = time.perf_counter()
    r = await c.request(up_method, up_url, content=agen_bytes(mb_up), headers=up_headers)
    r.raise_for_status()
    up = mbit(mb_up * 1024 * 1024, time.perf_counter() - t0)
    return down, up


async def test_internet():
    now = int(time.time())
    try:
        async with httpx.AsyncClient(timeout=60, follow_redirects=True) as c:
            ping = await _ping(c, f"{INTERNET_BASE}/__down?bytes=0")
            down, up = await measure(c, f"{INTERNET_BASE}/__down?bytes={INTERNET_DOWN_MB * 1024 * 1024}",
                                     f"{INTERNET_BASE}/__up", {"Content-Type": "application/octet-stream"}, INTERNET_UP_MB)
        return {"t": now, "kind": "internet", "down": down, "up": up, "ping": ping}
    except (httpx.HTTPError, OSError) as e:
        return {"t": now, "kind": "internet", "error": type(e).__name__}


async def test_device(host, token):
    now = int(time.time())
    base = {"t": now, "kind": "device", "host": host["name"]}
    try:
        b = await tlspin.agent_base(host["agent"])
        async with await tlspin.client(b, timeout=60) as c:
            h = {"X-Agent-Token": token}
            c.headers.update(h)
            ping = await _ping(c, f"{b}/agent/speed/down?mb=0")
            down, up = await measure(c, f"{b}/agent/speed/down?mb={DEVICE_MB}", f"{b}/agent/speed/up",
                                     {"Content-Type": "application/octet-stream"}, DEVICE_MB)
        return {**base, "down": down, "up": up, "ping": ping}
    except httpx.HTTPStatusError as e:
        return {**base, "error": "agent_old" if e.response.status_code == 404 else f"HTTP {e.response.status_code}"}
    except (httpx.HTTPError, OSError) as e:
        return {**base, "error": type(e).__name__}


def demo_results(hosts):
    now, out = int(time.time()), []
    out.append({"t": now, "kind": "internet", "down": round(random.uniform(180, 260), 1), "up": round(random.uniform(35, 50), 1),
                "ping": round(random.uniform(8, 16), 1)})
    for h in hosts:
        out.append({"t": now, "kind": "device", "host": h, "down": round(random.uniform(850, 940), 1),
                    "up": round(random.uniform(850, 940), 1), "ping": round(random.uniform(0.3, 1.5), 1)})
    return out


async def run(cfg_hosts, token, scope="all", demo=False):
    """Führt die Tests aus (nie zwei gleichzeitig). Gibt die neuen Ergebnisse zurück, None wenn schon einer läuft."""
    if _state["running"]:
        return None
    s = settings()
    _state["running"] = scope
    try:
        new = []
        remote = [h for h in cfg_hosts if h.get("agent") and not h.get("local")]
        if demo:
            await asyncio.sleep(1.5)
            new = demo_results([h["name"] for h in cfg_hosts if not h.get("local")])
        else:
            if scope in ("all", "internet") and (scope == "internet" or s["internet"]):
                new.append(await test_internet())
            if scope in ("all", "devices") and (scope == "devices" or s["devices"]):
                for h in remote:          # nacheinander, damit sich die Messungen nicht gegenseitig bremsen
                    new.append(await test_device(h, token))
        if not demo:
            await asyncio.to_thread(_store, new)
        return new
    finally:
        _state["running"] = None


def running():
    return _state["running"]


def due():
    s = settings()
    if not s["interval_h"]:
        return False
    res = load_results()
    last = max((r["t"] for r in res), default=0)
    return time.time() - last >= s["interval_h"] * 3600


# ---------------------------------------------------------------- Gegenstelle (Agent)
def stream_down(mb):
    mb = max(0, min(int(mb), MAX_AGENT_MB))
    return mb, gen_bytes(mb)
