"""Updates: Docker-Container auf allen Hosts und Hangar-Agents, von Hand oder zu einer eingestellten Uhrzeit.

Einstellungen (setup.json "updates"): enabled (automatisch an/aus), time "HH:MM" (Zeitzone des Servers, TZ),
containers {"host|name": true} (welche Container automatisch), agents (Agent-Code automatisch nachziehen).
Protokoll und "Update verfügbar" liegen in updates.json neben setup.json.
"""
import asyncio
import json
import logging
import os
import random
import re
import time

import httpx

from . import alerts, hoststats, selfupdate, setup, tlspin, version

log = logging.getLogger("hangar.updates")

FILE = os.path.join(setup.DATA_DIR, "updates.json")
AGENT = "@agent"          # "Name" des Code-Updates eines Agents
MAX_LOG = 100
DEFAULTS = {"enabled": False, "time": "04:00", "containers": {}, "agents": False}
TIME_RE = re.compile(r"^([01]\d|2[0-3]):[0-5]\d$")

_job = {"running": False, "done": 0, "total": 0, "current": ""}
_lock = asyncio.Lock()


# ---------------------------------------------------------------- Speicher
def settings():
    s = {**DEFAULTS, **(setup.load().get("updates") or {})}
    s["time"] = s["time"] if TIME_RE.match(str(s["time"])) else DEFAULTS["time"]
    s["containers"] = {k: True for k, v in (s.get("containers") or {}).items() if v}
    return s


def save_settings(enabled, at, containers, agents):
    if not TIME_RE.match(at or ""):
        raise ValueError("Uhrzeit bitte als HH:MM angeben (24 Stunden).")
    sel = {k: True for k, v in (containers or {}).items() if v and "|" in k and len(k) < 200}
    setup.update(lambda d: d.__setitem__("updates", {"enabled": bool(enabled), "time": at, "containers": sel, "agents": bool(agents)}))


def _load():
    try:
        with open(FILE) as f:
            d = json.load(f)
        return d if isinstance(d, dict) else {}
    except (FileNotFoundError, ValueError, OSError):
        return {}


def _save(d):
    os.makedirs(os.path.dirname(FILE) or ".", exist_ok=True)
    tmp = FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(d, f)
    os.replace(tmp, FILE)


def _record(entries, avail=None, last_auto=None):
    d = _load()
    d["log"] = ((d.get("log") or []) + entries)[-MAX_LOG:]
    if avail:
        d.setdefault("avail", {}).update(avail)
    if last_auto:
        d["last_auto"] = last_auto
    _save(d)


_mem = {"log": [], "avail": {}}       # Demo: nichts auf die Platte schreiben


def state():
    d = _mem if _job.get("demo") or _mem["log"] else _load()
    return {"log": (d.get("log") or [])[-30:], "avail": d.get("avail") or {}, "job": dict(_job)}


# ---------------------------------------------------------------- Ausführen
def _msg(e):
    if isinstance(e, httpx.HTTPStatusError):
        try:
            return str(e.response.json().get("detail") or e.response.text)[:300]
        except ValueError:
            return f"HTTP {e.response.status_code}"
    return str(e)[:300] or type(e).__name__


async def _one(host, name, check, token, demo):
    """Ein Container oder (name == AGENT) ein Agent-Code-Update. Gibt ein Ergebnis-dict zurück, wirft bei Fehlern."""
    if demo:
        await asyncio.sleep(0.8)
        if name == AGENT:
            return {"updated": True, "to": version.VERSION}
        hit = random.random() < 0.5
        return {"update": hit, "updated": hit and not check, "to": "a1b2c3d4e5f6", "image": "demo"}
    if name == AGENT:
        data = await asyncio.to_thread(selfupdate.build_tar)
        pub, sig = await asyncio.to_thread(selfupdate.sign, data)
        r = await tlspin.agent_request(host["agent"], "POST", "/agent/update", token, timeout=60, content=data,
                                       headers={"Content-Type": "application/gzip", "X-Update-Key": pub, "X-Update-Sig": sig})
        if r.status_code >= 400:
            raise httpx.HTTPStatusError("agent", request=r.request, response=r)
        return {"updated": True, "to": r.json().get("version")}
    if host.get("local"):
        return await asyncio.to_thread(hoststats.container_update, name, check)
    r = await tlspin.agent_request(host["agent"], "POST", f"/agent/containers/{name}/update?check={'true' if check else 'false'}",
                                   token, timeout=1800)
    if r.status_code >= 400:
        raise httpx.HTTPStatusError("agent", request=r.request, response=r)
    return r.json()


async def run(items, hosts_cfg, token, check=False, demo=False, auto=False):
    """items: [(host_name, name)]. Nacheinander (ein Lauf zur Zeit). Gibt die Protokolleinträge zurück, None wenn schon einer läuft."""
    if _lock.locked():
        return None
    async with _lock:
        _job.update(running=True, done=0, total=len(items), current="")
        by = {h["name"]: h for h in hosts_cfg}
        entries, avail = [], {}
        try:
            for hn, name in items:
                _job["current"] = f"{hn}: {'Agent' if name == AGENT else name}"
                now = int(time.time())
                e = {"t": now, "host": hn, "name": name, "mode": "check" if check else "update", "auto": auto}
                try:
                    res = await _one(by.get(hn) or {"name": hn}, name, check, token, demo)
                    if name == AGENT:
                        e.update(result="updated", detail=str(res.get("to") or ""))
                    elif check:
                        e.update(result="available" if res.get("update") else "current")
                        avail[f"{hn}|{name}"] = {"t": now, "update": bool(res.get("update"))}
                    else:
                        e.update(result="updated" if res.get("updated") else "current",
                                 detail=", ".join(res.get("dependents") or []))
                        avail[f"{hn}|{name}"] = {"t": now, "update": False}
                except Exception as ex:  # noqa: BLE001  ein Fehler stoppt nicht die anderen
                    e.update(result="failed", detail=_msg(ex))
                    log.warning("Update %s/%s: %s", hn, name, e["detail"])
                entries.append(e)
                _job["done"] += 1
        finally:
            _job.update(running=False, current="")
        if demo:
            _mem["log"] = (_mem["log"] + entries)[-MAX_LOG:]
            _mem["avail"].update(avail)
        else:
            await asyncio.to_thread(_record, entries, avail)
        return entries


def auto_items(hosts_snap, s):
    """Was zur eingestellten Zeit läuft: gewählte Container (nur wo der Host Updates erlaubt), danach Agents."""
    items = []
    for h in hosts_snap:
        if not h.get("online") or "updates" not in (h.get("actions") or []):
            continue
        names = {c["name"] for c in (h.get("stats") or {}).get("containers") or [] if not c.get("protected")}
        items += [(h["name"], n) for n in sorted(names) if s["containers"].get(f"{h['name']}|{n}")]
    if s["agents"]:
        cur = version.parse(version.VERSION)
        items += [(h["name"], AGENT) for h in hosts_snap
                  if h.get("online") and not h.get("local") and "updates" in (h.get("actions") or [])
                  and version.parse((h.get("stats") or {}).get("version")) and version.parse(h["stats"]["version"]) < cur]
    return items


def due(s, now=None):
    """True, wenn heute noch nicht automatisch aktualisiert wurde und die Uhrzeit erreicht ist (bis 3 Stunden danach)."""
    if not s["enabled"]:
        return False
    t = time.localtime(now or time.time())
    today = time.strftime("%Y-%m-%d", t)
    if _load().get("last_auto") == today:
        return False
    hh, mm = map(int, s["time"].split(":"))
    mins = t.tm_hour * 60 + t.tm_min - (hh * 60 + mm)
    return 0 <= mins < 180


async def scheduler(get_cfg, get_snapshot, token, demo):
    await asyncio.sleep(120)
    while True:
        try:
            s = await asyncio.to_thread(settings)
            if due(s):
                today = time.strftime("%Y-%m-%d")
                await asyncio.to_thread(_record, [], None, today)       # nur einmal pro Tag, auch bei Fehlern
                items = auto_items((get_snapshot() or {}).get("hosts", []), s)
                if items:
                    entries = await run(items, (get_cfg() or {}).get("hosts", []), token, demo=demo, auto=True)
                    await _notify(get_cfg(), entries or [])
        except Exception as e:  # noqa: BLE001
            log.warning("Automatische Updates: %r", e)
        await asyncio.sleep(60)


async def _notify(cfg, entries):
    ac = (cfg or {}).get("alerts") or {}
    if not entries or not (ac.get("ntfy") or ac.get("webhook")):
        return
    done = [e for e in entries if e["result"] == "updated"]
    bad = [e for e in entries if e["result"] == "failed"]
    if not done and not bad:
        return
    lines = [f"{e['host']}: {e['name']}" for e in done] + [f"{e['host']}: {e['name']} – {e['detail']}" for e in bad]
    await alerts.send(ac, "Updates" if not bad else "Updates (mit Fehlern)",
                      f"{len(done)} aktualisiert, {len(bad)} fehlgeschlagen\n" + "\n".join(lines[:15]),
                      "arrow_up" if not bad else "warning", high=bool(bad))
