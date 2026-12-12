import json
import re
"""Hangar. MODE=dashboard (Standard) sammelt alles und liefert die Weboberfläche,
MODE=agent liefert nur die Systemwerte des eigenen Hosts unter /agent/stats."""
import asyncio
import base64
import hashlib
import hmac
import logging
import os
import re
import socket
import time
from collections import deque
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

import httpx
from pydantic import BaseModel
import yaml
from fastapi import FastAPI, Header, HTTPException, Request, WebSocket
from fastapi.responses import FileResponse, JSONResponse, StreamingResponse
from starlette.exceptions import HTTPException as StarletteHTTPException
from fastapi.staticfiles import StaticFiles

from . import alerts, autoservices, auth, demo, hoststats, i18n, netinfo, notify, power, selfupdate, sensors, setup, speedtest, terminal, tlspin, updates, version, widgetcfg
from .auth import COOKIE, ELEV_COOKIE, LOCK_COOKIE, AuthStore, make_router, require_elevated, set_cookie
from .historydb import HistoryDB

log = logging.getLogger("dashboard")
MODE = os.environ.get("MODE", "dashboard")
AGENT_TOKEN = os.environ.get("AGENT_TOKEN", "")
# Agent: welche Aktionen dieser Host zulässt (Opt-in auf dem Host selbst), z. B. AGENT_ACTIONS=containers
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
AGENT_ACTIONS = sorted(a for a in os.environ.get("AGENT_ACTIONS", "").replace(" ", "").split(",") if a)
DEMO = os.environ.get("DEMO", "0") == "1"
STATIC = Path(__file__).parent / "static"
SPARK = 60          # Punkte in der kleinen Verlaufskurve auf der Übersicht
FINE_MAX = 400      # jede Messung, reicht bei 10 s Intervall für gut 1 h
COARSE_STEP = 60    # Minutenmittel für den Langzeit-Verlauf (SQLite)
METRICS = ("cpu", "mem", "temp", "power", "rx", "tx")
HISTORY_DB = os.environ.get("HISTORY_DB", "/data/history.db")
RANGES = {"15m": 900, "1h": 3600, "6h": 21600, "24h": 86400, "7d": 7 * 86400, "30d": 30 * 86400}


def _csp():
    """Skripte nur von der eigenen Seite plus das eine Inline-Skript in index.html (per Hash, sonst nichts Inline)."""
    html = (Path(__file__).parent / "static" / "index.html").read_text(encoding="utf-8")
    hashes = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(m.encode()).digest()).decode() + "'"
                      for m in re.findall(r"<script>(.*?)</script>", html, re.S))
    return (f"script-src 'self' {hashes}; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'")


def _expand_env(text):
    """Nur ${NAME} aus der Umgebung einsetzen (unbekannte bleiben stehen); ein einzelnes $ in Passwörtern bleibt unberührt."""
    return re.sub(r"\$\{([A-Za-z_][A-Za-z0-9_]*)\}", lambda m: os.environ.get(m.group(1), m.group(0)), text)


CSP = _csp()


def load_config():
    """config.yml (optional) + Einstellungen aus dem Einrichtungsassistenten (data/setup.json).
    Fehlt config.yml (oder hat Docker an ihrer Stelle einen leeren Ordner angelegt), startet Hangar trotzdem."""
    path = os.environ.get("CONFIG", "config.yml")
    if os.path.isfile(path):
        with open(path) as f:
            raw = yaml.safe_load(_expand_env(f.read())) or {}
        if not isinstance(raw, dict):
            raise ValueError("config.yml: oberste Ebene muss aus Schlüsseln bestehen (title:, hosts: …)")
    else:
        raw = {"title": "Hangar (Demo)", "poll_interval": 3} if DEMO else {}
    return setup.merge_config(raw)


# ---------------------------------------------------------------- Sammler
async def fetch_agent(client, host):
    if host.get("local"):
        return {**await asyncio.to_thread(hoststats.collect), "version": version.VERSION}
    r = await tlspin.agent_request(host["agent"], "GET", "/agent/stats", AGENT_TOKEN, timeout=5)
    r.raise_for_status()
    return r.json()


_guest_macs = {}        # (url, node, vmid) -> (Zeit, MACs)
MAC_IN_CONFIG = re.compile(r"(?i)(?:[0-9a-f]{2}:){5}[0-9a-f]{2}")


async def guest_macs(get, url, node, kind, vmid):
    """Netzwerkkarten einer VM / eines Containers: damit erkennt Hangar, welcher Agent in welcher VM läuft."""
    key = (url, node, vmid)
    hit = _guest_macs.get(key)
    if hit and time.time() - hit[0] < 300:
        return hit[1]
    try:
        conf = await get(f"/nodes/{node}/{'qemu' if kind == 'vm' else 'lxc'}/{vmid}/config")
        macs = [m.lower() for k, v in conf.items() if re.match(r"^net\d+$", k) for m in MAC_IN_CONFIG.findall(str(v))]
    except Exception:  # noqa: BLE001  nur Komfort, nie ein Fehler
        macs = []
    _guest_macs[key] = (time.time(), macs)
    return macs


async def fetch_proxmox(cfg):
    pve = cfg.get("proxmox")
    if not pve:
        return None
    headers = {"Authorization": f"PVEAPIToken={pve['token_id']}={pve['token_secret']}"}
    base = pve["url"].rstrip("/") + "/api2/json"
    # Adressen des Nodes: Heimnetz-Adresse aus ssh/url, dazu die Tailscale-Adresse, falls url darauf zeigt
    ips_node = netinfo.ips_of(netinfo.host_of((pve.get("ssh") or {}).get("host")), netinfo.host_of(pve["url"]))
    async with tlspin.PinnedClient(pve["url"], await tlspin.proxmox_verify(pve), headers=headers, timeout=5) as c:
        async def get(path):
            r = await c.get(base + path)
            r.raise_for_status()
            return r.json()["data"]

        nodes = []
        all_nodes = await get("/nodes")
        for n in all_nodes:
            label = pve.get("label") if len(all_nodes) == 1 and pve.get("label") else n["node"]
            name = n["node"]
            if n.get("status") != "online":
                nodes.append({"name": name, "label": label, "online": False, "guests": [], "storage": []})
                continue
            qemu, lxc, storage = await asyncio.gather(
                get(f"/nodes/{name}/qemu"), get(f"/nodes/{name}/lxc"), get(f"/nodes/{name}/storage"))
            guests = [{
                "vmid": g["vmid"], "name": g.get("name", str(g["vmid"])), "type": kind,
                "status": g.get("status"), "cpu": round(g.get("cpu", 0) * 100, 1),
                "cpus": g.get("cpus"), "mem_used": g.get("mem", 0), "mem_total": g.get("maxmem", 0),
                "uptime": g.get("uptime", 0),
            } for kind, lst in (("vm", qemu), ("lxc", lxc)) for g in lst if not g.get("template")]
            for g, macs in zip(guests, await asyncio.gather(
                    *(guest_macs(get, base, name, g["type"], g["vmid"]) for g in guests))):
                g["macs"] = macs
            for g, ips in zip(guests, await asyncio.gather(
                    *(netinfo.guest_ips(get, name, g["type"], g["vmid"]) if g["status"] == "running" else asyncio.sleep(0, [])
                      for g in guests))):
                g["ips"] = ips
            nodes.append({
                "name": name, "label": label, "online": True,
                "cpu": round(n.get("cpu", 0) * 100, 1), "cores": n.get("maxcpu"),
                "mem_used": n.get("mem", 0), "mem_total": n.get("maxmem", 0), "uptime": n.get("uptime", 0),
                "guests": sorted(guests, key=lambda g: g["vmid"]),
                "ips": ips_node, "web": [{"port": 8006, "scheme": "https", "title": "Proxmox VE"}] if ips_node else [],
                "storage": [{"name": s["storage"], "type": s.get("type"), "used": s.get("used", 0),
                             "total": s.get("total", 0)} for s in storage if s.get("active")],
            })
        return nodes


async def fetch_power(client, spec):
    """Echte Leistung (Watt) von einer smarten Steckdose oder aus Home Assistant."""
    kind, url = spec.get("type"), spec["url"].rstrip("/")
    if kind == "shelly":  # Gen2/Plus, sonst Gen1
        r = await client.get(f"{url}/rpc/Switch.GetStatus", params={"id": spec.get("channel", 0)}, timeout=4)
        if r.status_code == 200:
            return float(r.json()["apower"])
        r = await client.get(f"{url}/status", timeout=4)
        return float(r.json()["meters"][spec.get("channel", 0)]["power"])
    if kind == "tasmota":
        r = await client.get(f"{url}/cm", params={"cmnd": "Status 8"}, timeout=4)
        return float(r.json()["StatusSNS"]["ENERGY"]["Power"])
    if kind == "homeassistant":
        async with await tlspin.client(url, timeout=4) as c:  # Token: nur an das gemerkte Zertifikat
            r = await c.get(f"{url}/api/states/{spec['entity']}", headers={"Authorization": f"Bearer {spec['token']}"})
        r.raise_for_status()
        return float(r.json()["state"])
    raise ValueError(f"unbekannter Strom-Typ: {kind}")


async def fetch_host(client, host):
    stats = await fetch_agent(client, host)
    if host.get("power"):
        try:
            stats["power"] = round(await fetch_power(client, host["power"]), 1)
            stats["power_source"] = "plug"
        except Exception as e:  # Steckdose aus/weg: Host trotzdem anzeigen
            log.warning("Strom für %s: %r", host["name"], e)
    return stats


DEMO_DEVICES = [
    {"name": "NAS", "address": "192.168.178.20", "mac": "a8:a1:59:aa:bb:01", "os": "linux", "source": "scan",
     "ssh": {"user": "admin", "port": 22, "host": "192.168.178.20"}, "managed": True, "lan_ip": "192.168.178.20",
     "caps": {"wol": setup.res("ok", "rwol_on", nic="eth0"), "power": setup.res("ok", "rpower_sudo"),
              "smart": setup.res("ok", "rsmart_sudo"), "fans": setup.res("partial", "rfans_read", n=2),
              "docker": setup.res("ok", "rdocker_ok")}},
    {"name": "Gaming-PC", "address": "192.168.178.30", "mac": "a8:a1:59:aa:bb:02", "os": "windows", "source": "tailscale",
     "managed": True, "caps": {}},
]


async def probe_device(d):
    if DEMO:
        return d["name"] != "Gaming-PC", 3
    port = int((d.get("ssh") or {}).get("port") or 22)
    return await setup.reach(d["address"], tuple(dict.fromkeys((port, 22, 80, 443))))


def device_snapshot(cfg, d, res, web=None):
    """Gerät ohne Agent: Status per TCP-Ping, Aktionen nur, wenn die Prüfung sie bestätigt hat."""
    feats = cfg.get("features") or {}
    caps = d.get("caps") or {}
    online, ms = res if not isinstance(res, Exception) else (False, None)
    acts = []
    if feats.get("power_actions") and (d.get("ssh") or {}).get("user") and (caps.get("power") or {}).get("state") == "ok":
        acts.append("power")
    return {"name": d["name"], "address": d.get("address"), "online": bool(online), "ms": ms, "mac": d.get("mac"),
            "ips": netinfo.ips_of(d.get("lan_ip"), d.get("address")), "web": web or [],
            "wol_na": setup.no_wol_reason(d.get("mac"), d.get("virtual")),
            "tailscale_only": setup.is_tailscale(d.get("address")) and not d.get("lan_ip"),
            "os": d.get("os") or "", "source": d.get("source"), "ssh": bool((d.get("ssh") or {}).get("user")),
            "caps": caps, "actions": acts, "managed": bool(d.get("managed"))}


async def check_service(client, svc):
    t0 = time.perf_counter()
    try:
        r = await client.get(svc["url"], timeout=4)
        up = r.status_code < 500  # 401/403 heißt: Dienst läuft, will nur Login
        code = r.status_code
    except httpx.HTTPError:
        up, code = False, None
    return {**svc, "up": up, "code": code, "ms": round((time.perf_counter() - t0) * 1000)}


# ---------------------------------------------------------------- Zustand
class Series:
    """Verlauf eines Hosts im Speicher: die letzten Messungen (Mini-Verlauf, Rückfall ohne Datenbank).
    Jede volle Minute wird ihr Mittelwert an on_minute übergeben (-> SQLite)."""

    def __init__(self):
        self.fine = deque(maxlen=FINE_MAX)
        self._bucket, self._acc = None, []

    def add(self, t, point, on_minute=None):
        self.fine.append((t, point))
        bucket = int(t // COARSE_STEP)
        if self._bucket is not None and bucket != self._bucket and self._acc:
            if on_minute:
                on_minute(self._bucket * COARSE_STEP, _mean(self._acc))
            self._acc = []
        self._bucket = bucket
        self._acc.append(point)

    def spark(self):
        pts = list(self.fine)[-SPARK:]
        return {"cpu": [p["cpu"] for _, p in pts], "mem": [p["mem"] for _, p in pts]}

    def range(self, seconds):  # nur ohne Datenbank: was im Speicher ist
        since = time.time() - seconds
        pts = [(t, p) for t, p in self.fine if t >= since]
        return {"step": 0, "t": [round(t) for t, _ in pts], **{m: [p.get(m) for _, p in pts] for m in METRICS}}


def _mean(points):
    out = {}
    for m in METRICS:
        vals = [p[m] for p in points if p.get(m) is not None]
        out[m] = round(sum(vals) / len(vals), 1) if vals else None
    return out


def _point(stats):
    return {"cpu": round(stats["cpu"], 1),
            "mem": round(100 * stats["mem_used"] / max(stats["mem_total"], 1), 1),
            "temp": stats.get("temp"), "power": stats.get("power"),
            "rx": stats.get("net_rx"), "tx": stats.get("net_tx")}


class State:
    def __init__(self):
        self.cfg = {}
        self.last_pve = None
        self.pve_perms = None
        self.perm_checked = 0
        self.alerter = alerts.Alerter()
        self.pings = notify.PingMonitor()
        self._ping_task = None
        self.snapshot = {"hosts": [], "proxmox": None, "services": [], "errors": [], "updated": 0}
        self.history = {}
        self.db = None
        self.pending = []  # Messungen dieser Runde, gehen gesammelt in die Datenbank

    def open_db(self):
        try:
            self.db = HistoryDB(HISTORY_DB)
            if DEMO and not self.db.has("pi-ha"):
                demo.backfill(self.db)
            for key, t, p in self.db.recent(time.time() - 3600):  # Mini-Verläufe nach Neustart wieder füllen
                self.history.setdefault(key, Series()).fine.append((t, p))
        except Exception:
            log.exception("Verlaufs-Datenbank nicht nutzbar, Verlauf nur im Speicher")
            self.db = None

    def remember(self, key, point):
        series = self.history.setdefault(key, Series())
        t = time.time()
        series.add(t, point, (lambda bt, avg: self.db.add_minute(key, bt, avg)) if self.db else None)
        self.pending.append((key, t, point))
        return series.spark()

    def flush(self):
        rows, self.pending = self.pending, []
        if self.db and rows:
            try:
                self.db.add_samples(rows)
            except Exception:
                log.exception("Verlauf speichern fehlgeschlagen")

    def remember_proxmox(self, nodes):
        blank = {"temp": None, "power": None, "rx": None, "tx": None}
        for n in nodes or []:
            if not n.get("online"):
                continue
            n["history"] = self.remember(f"pve:{n['name']}", {**blank, "cpu": n["cpu"], "temp": n.get("temp"),
                                                "mem": round(100 * n["mem_used"] / max(n["mem_total"], 1), 1)})
            for g in n["guests"]:
                if g["status"] == "running":
                    self.remember(f"vm:{n['name']}:{g['vmid']}", {**blank, "cpu": g["cpu"], "mem": round(
                        100 * g["mem_used"] / max(g["mem_total"], 1), 1)})

    async def poll_once(self):
        if DEMO:
            snap = demo.snapshot()
            for h in snap["hosts"]:
                h["history"] = self.remember(h["name"], _point(h["stats"]))
            for n in snap["proxmox"]:
                n["sensors"] = sensors.demo(demo._w)
                n["temp"] = n["sensors"]["cpu_temp"]
            self.remember_proxmox(snap["proxmox"])
            devs = self.cfg.get("devices") or DEMO_DEVICES
            devices = [device_snapshot(self.cfg, d, await probe_device(d)) for d in devs]
            self.snapshot = {**snap, "title": self.cfg.get("title", "Hangar"), "updated": time.time(),
                             "devices": devices, "setup": setup_info(self.cfg),
                             "power": {"wol_enabled": True, "actions_enabled": True, "smart_tests": True, "fan_control": True, "pve": {"node": True, "vm": True},
                                       "wol": {k: {"mac": v["mac"], "ip": v.get("ip")} for k, v in (power.load_settings().get("wol") or {}).items()}}}
            mods = self.cfg.get("modules") or {}
            self.snapshot["modules"] = mods
            asup = autoservices.settings()
            self.snapshot["services_auto"] = {"enabled": asup["enabled"], "hidden": len(asup["hidden"])}
            if asup["enabled"]:       # Demo: dieselbe Erkennung auf den Demo-Hosts
                found = autoservices.discover([{"name": h["name"], "online": h.get("online"), "stats": h.get("stats")} for h in self.snapshot["hosts"]],
                                              self.snapshot.get("services", []), asup["hidden"])
                self.snapshot["services"] = list(self.snapshot.get("services", [])) + [
                    {**f, "up": True, "code": 200, "ms": 20 + len(f["name"])} for f in found]
            for feat, key in (("wol", "wol_enabled"), ("power_actions", "actions_enabled")):
                if mods.get(feat) is False:
                    self.snapshot["power"][key] = False
            if mods.get("container_actions") is False:
                for h in self.snapshot["hosts"]:
                    h["actions"] = [a for a in h.get("actions", []) if a != "containers"]
            return

        errors = []
        hosts_cfg = self.cfg.get("hosts", [])
        devs_cfg = self.cfg.get("devices") or []
        # Dienst-Checks und Steckdosen ohne Token: hier reicht "antwortet etwas". Alles mit Token läuft über tlspin.
        async with httpx.AsyncClient(verify=False, follow_redirects=False) as client:  # nosec B501  keine Weiterleitungen: sonst Blind-SSRF auf interne Ziele
            host_res, pve_res, svc_res, dev_res = await asyncio.gather(
                asyncio.gather(*(fetch_host(client, h) for h in hosts_cfg), return_exceptions=True),
                asyncio.gather(fetch_proxmox(self.cfg), return_exceptions=True),
                asyncio.gather(*(check_service(client, s) for s in self.cfg.get("services", []))),
                asyncio.gather(*(probe_device(d) for d in devs_cfg), return_exceptions=True),
            )
        auto = []
        if (self.cfg.get("modules") or {}).get("services") is not False:
            asup = autoservices.settings()
            if asup["enabled"]:
                seen = [{"name": h["name"], "online": not isinstance(r, Exception), "stats": None if isinstance(r, Exception) else r}
                        for h, r in zip(hosts_cfg, host_res)]
                auto = autoservices.discover(seen, self.cfg.get("services", []), asup["hidden"])
        if auto:
            async with httpx.AsyncClient(verify=False, follow_redirects=False) as client:  # nosec B501  keine Weiterleitungen: sonst Blind-SSRF auf interne Ziele
                svc_res = list(svc_res) + list(await asyncio.gather(*(check_service(client, s) for s in auto)))
        dev_web = await asyncio.gather(*(netinfo.web_ports(d.get("lan_ip") or d.get("address")) for d in devs_cfg),
                                       return_exceptions=True)
        hosts = []
        for h, res in zip(hosts_cfg, host_res):
            if isinstance(res, Exception):
                errors.append({"source": h["name"], "code": error_code(res), "detail": repr(res)[:200]})
                hosts.append({"name": h["name"], "online": False, "vmid": h.get("vmid"), "parent": h.get("parent"),
                              "mac": h.get("mac")})
            else:
                hosts.append({"name": h["name"], "online": True, "vmid": h.get("vmid"), "parent": h.get("parent"),
                              "mac": h.get("mac"),
                              "local": bool(h.get("local")), "stats": res, "actions": host_actions(self.cfg, h, res),
                              "history": self.remember(h["name"], _point(res))})
        proxmox = pve_res[0]
        if isinstance(proxmox, Exception):
            errors.append({"source": (self.cfg.get("proxmox") or {}).get("label", "Proxmox"), "code": error_code(proxmox),
                           "detail": repr(proxmox)[:200]})
            # Node aus (z. B. heruntergefahren): bekannte Nodes als offline zeigen, damit man ihn aufwecken kann
            proxmox = [{"name": n["name"], "label": n.get("label"), "online": False, "unreachable": True,
                        "guests": [{**g, "status": "unknown", "cpu": 0, "mem_used": 0, "uptime": 0} for g in n.get("guests", [])],
                        "storage": []} for n in (self.last_pve or [])] or None
        elif proxmox:
            self.last_pve = proxmox
        await self.add_sensors(proxmox, errors)
        self.remember_proxmox(proxmox)
        devices = [device_snapshot(self.cfg, d, r, None if isinstance(w, Exception) else w)
                   for d, r, w in zip(devs_cfg, dev_res, dev_web)]
        self.snapshot = {"title": self.cfg.get("title", "Hangar"), "hosts": hosts, "proxmox": proxmox,
                         "services": svc_res, "errors": errors, "updated": time.time(), "devices": devices,
                         "setup": setup_info(self.cfg), "power": await self.power_info(proxmox),
                         "modules": self.cfg.get("modules") or {},
                         "services_auto": {"enabled": autoservices.settings()["enabled"],
                                           "hidden": len(autoservices.settings()["hidden"])}}

    async def add_sensors(self, nodes, errors):
        """Temperaturen, Lüfter und SMART vom Sensor-Dienst auf dem Proxmox-Host."""
        pve = self.cfg.get("proxmox") or {}
        url = pve.get("sensors")
        online = [n for n in nodes or [] if n.get("online")]
        if not url or not online:
            return
        node = next((n for n in online if n["name"] == pve.get("sensors_node")), online[0])
        try:
            async with await tlspin.client(url) as client:
                node["sensors"] = await sensors.fetch(client, url)
            node["temp"] = node["sensors"].get("cpu_temp")
        except Exception as e:  # noqa: BLE001
            node.pop("sensors", None)
            node.pop("temp", None)
            errors.append({"source": "Hangar Sensors", "code": error_code(e), "detail": repr(e)[:200]})

    async def power_info(self, nodes):
        """Was die Oberfläche an Energie-Knöpfen zeigen darf."""
        feats = self.cfg.get("features") or {}
        pve = self.cfg.get("proxmox")
        perms = None
        if pve and feats.get("power_actions") and nodes and any(n.get("online") for n in nodes):
            if time.time() - self.perm_checked > 300 or self.pve_perms is None:
                try:
                    self.pve_perms = await power.pve_permissions(pve)
                except Exception as e:  # noqa: BLE001
                    log.warning("Proxmox-Rechte nicht lesbar: %s", e)
                    self.pve_perms = {"node": False, "vm": False}
                self.perm_checked = time.time()
            perms = self.pve_perms
        elif pve and feats.get("power_actions"):
            perms = self.pve_perms
        wol_ok = bool(feats.get("wol")) and not setup.cap_off(setup.local_caps(), "wol")
        return {"wol_enabled": wol_ok, "wol_blocked": bool(feats.get("wol")) and not wol_ok,
                "actions_enabled": bool(feats.get("power_actions")),
                "smart_tests": bool(feats.get("smart_tests")), "fan_control": bool(feats.get("fan_control")),
                "wol": {k: {"mac": v["mac"], "ip": v.get("ip")} for k, v in (power.load_settings().get("wol") or {}).items()},
                "pve": perms}

    async def loop(self):
        self.wake = asyncio.Event()
        while True:
            try:
                self.cfg = load_config()  # jedes Mal neu: Config-Änderungen ohne Neustart
                await self.poll_once()
                try:
                    targets = (self.cfg.get("alerts") or {}).get("ping_targets") or []
                    if not DEMO and (self._ping_task is None or self._ping_task.done()):
                        # im Hintergrund: ein Ziel, das nicht antwortet, darf die Abfrage und die Alarme nie aufhalten
                        self._ping_task = asyncio.create_task(self.pings.update(targets))
                    self.snapshot["pings"] = self.pings.snapshot(targets)
                    events, auth.LOCKOUTS[:] = list(auth.LOCKOUTS), []
                    await self.alerter.check(self.snapshot, self.cfg.get("alerts"), events)
                except Exception as e:  # noqa: BLE001  Benachrichtigungen dürfen den Abruf nie stören
                    log.warning("Alerts: %s", e)
                await asyncio.to_thread(self.flush)
            except Exception:
                log.exception("Abfrage fehlgeschlagen")
            self.wake.clear()
            try:  # schlafen bis zum nächsten Intervall oder bis eine Aktion neu abfragen lässt
                await asyncio.wait_for(self.wake.wait(), self.cfg.get("poll_interval", 10))
            except asyncio.TimeoutError:
                pass


state = State()


def error_code(e):
    """Technische Ausnahme -> kurzer Code, den die Oberfläche übersetzt."""
    if isinstance(e, tlspin.CertChanged):
        return "tls_changed"
    if isinstance(e, httpx.TimeoutException):
        return "timeout"
    if isinstance(e, (httpx.ConnectError, OSError)):
        return "unreachable"
    if isinstance(e, httpx.HTTPStatusError):
        return "auth" if e.response.status_code in (401, 403) else "http"
    return "other"


def host_actions(cfg, h, stats):
    """Erlaubte Aktionen: global in config.yml (features) UND auf dem Host (lokal: config, Agent: AGENT_ACTIONS).
    Lokal zusätzlich nur, wenn der Selbsttest nicht ergeben hat, dass es auf diesem Host gar nicht geht."""
    feats = cfg.get("features") or {}
    have = h.get("actions", []) if h.get("local") else (stats or {}).get("actions", [])
    allowed = {"containers": feats.get("container_actions", False), "power": feats.get("power_actions", False),
               "updates": feats.get("updates", False)}
    out = [a for a in have if allowed.get(a)]
    if h.get("local"):
        caps = setup.local_caps()
        out = [a for a in out if not setup.cap_off(caps, {"containers": "docker", "power": "power", "updates": "docker"}[a])]
    return out


def setup_info(cfg):
    """Für die Oberfläche: Stand des Assistenten und was der Selbsttest auf diesem Host ergeben hat."""
    meta = cfg.get("_setup") or {}
    return {"completed": meta.get("completed", False), "managed_hosts": meta.get("managed_hosts", False),
            "local_caps": {k: v.get("state") for k, v in setup.local_caps().items() if isinstance(v, dict)}}


def widget_summary(snap, en=False):
    pct = lambda u, t: round(100 * u / t) if t else 0
    hosts, problems = [], []
    for h in snap.get("hosts", []):
        if not h.get("online"):
            hosts.append({"name": h["name"], "online": False})
            problems.append(f"{h['name']} offline")
            continue
        s = h["stats"]
        hosts.append({"name": h["name"], "online": True, "cpu": round(s["cpu"]),
                      "mem": pct(s["mem_used"], s["mem_total"]),
                      "disk": max([pct(d["used"], d["total"]) for d in s.get("disks") or []]
                                  or [pct(s["disk_used"], s["disk_total"])]),
                      "temp": s.get("temp"), "uptime": s.get("uptime"), "power": s.get("power")})
        for c in s.get("containers") or []:
            clean_exit = c["state"] == "exited" and c.get("status", "").startswith("Exited (0)")  # einmalige Jobs
            if (c["state"] != "running" and not clean_exit) or c.get("health") == "unhealthy":
                problems.append(f"{c['name']} ({h['name']}): {c['health'] or c['state']}")
    problems += [f"{d['name']} offline" for d in snap.get("devices") or [] if not d.get("online")]
    services = snap.get("services", [])
    problems += [f"{s['name']} {'unreachable' if en else 'nicht erreichbar'}" for s in services if not s.get("up")]
    cts = [c for h in snap.get("hosts", []) for c in (h.get("stats") or {}).get("containers") or []]
    guests = [g for n in snap.get("proxmox") or [] for g in n.get("guests", [])]
    return {
        "title": snap.get("title", "Hangar"),
        "updated": snap.get("updated", 0),
        "ok": not problems,
        "problems": problems,
        "hosts": hosts,
        "services": {"up": sum(1 for s in services if s.get("up")), "total": len(services),
                     "list": [{"name": s["name"], "up": s.get("up"), "ms": s.get("ms")} for s in services]},
        "containers": {"running": sum(1 for c in cts if c["state"] == "running"), "total": len(cts)},
        "guests": {"running": sum(1 for g in guests if g["status"] == "running"), "total": len(guests)}
        if snap.get("proxmox") else None,
    }


@asynccontextmanager
async def lifespan(_app):
    task = None
    if MODE == "dashboard":
        await asyncio.to_thread(state.open_db)
        task = asyncio.create_task(state.loop())
        asyncio.create_task(initial_selftest())
        asyncio.create_task(speed_scheduler())
        asyncio.create_task(updates.scheduler(lambda: state.cfg, lambda: state.snapshot, AGENT_TOKEN, DEMO))
    yield
    if task:
        task.cancel()


async def speed_scheduler():
    """Geplante Geschwindigkeitstests (Abstand unter Netzwerk einstellbar, Standard aus)."""
    await asyncio.sleep(90)
    while True:
        try:
            if await asyncio.to_thread(speedtest.due):
                await speedtest.run((state.cfg or {}).get("hosts", []), AGENT_TOKEN, "all", DEMO)
        except Exception as e:  # noqa: BLE001
            log.warning("Geplanter Speedtest: %r", e)
        await asyncio.sleep(120)


async def initial_selftest():
    """Beim Start einmal prüfen, was dieser Host kann (für die Freigabe der Knöpfe)."""
    try:
        st = await asyncio.to_thread(setup.selftest)
        await asyncio.to_thread(setup.update, lambda d: d.__setitem__("selftest", st))
    except Exception as e:  # noqa: BLE001
        log.warning("Selbsttest beim Start: %r", e)


# Der Agent verrät seine Schnittstelle nicht: die Dokumentation (/docs, /openapi.json) gibt es nur im Dashboard.
_docs = None if MODE == "agent" else "/docs"
app = FastAPI(title="Hangar", lifespan=lifespan, docs_url=_docs,
              redoc_url=None if MODE == "agent" else "/redoc",
              openapi_url=None if MODE == "agent" else "/openapi.json")


@app.exception_handler(StarletteHTTPException)
async def translated_http_error(request: Request, exc: StarletteHTTPException):
    """Fehlermeldungen auf Englisch, wenn die Oberfläche Englisch spricht (Header X-Lang: en)."""
    detail = exc.detail
    if i18n.wants_en(request.headers):
        detail = {**detail, "message": i18n.to_en(detail.get("message"))} if isinstance(detail, dict) else i18n.to_en(detail)
    return JSONResponse({"detail": detail}, status_code=exc.status_code, headers=getattr(exc, "headers", None))


@app.get("/agent/stats")
def agent_stats(x_agent_token: str = Header(default="")):
    if MODE != "agent":
        raise HTTPException(404)
    if not AGENT_TOKEN or not hmac.compare_digest(x_agent_token, AGENT_TOKEN):
        raise HTTPException(401, "falsches oder fehlendes Token")
    extra = {"install_id": os.environ["AGENT_INSTALL_ID"]} if os.environ.get("AGENT_INSTALL_ID") else {}
    return {**hoststats.collect(), "actions": AGENT_ACTIONS, "version": version.VERSION, **extra}


@app.get("/agent/capabilities")
def agent_capabilities(x_agent_token: str = Header(default="")):
    """Selbsttest dieses Hosts (für den Einrichtungsassistenten des Dashboards)."""
    if MODE != "agent":
        raise HTTPException(404)
    if not setup.agent_token_ok(x_agent_token, AGENT_TOKEN):
        raise HTTPException(401, "falsches oder fehlendes Token")
    return {**setup.selftest(), "actions": AGENT_ACTIONS}


def _agent_auth(token):
    if MODE != "agent":
        raise HTTPException(404)
    if not AGENT_TOKEN or not hmac.compare_digest(token, AGENT_TOKEN):
        raise HTTPException(401, "falsches oder fehlendes Token")


@app.get("/agent/speed/down")
def agent_speed_down(mb: int = 8, x_agent_token: str = Header(default="")):
    """Gegenstelle für den Geschwindigkeitstest: liefert mb Megabyte Zufallsdaten."""
    _agent_auth(x_agent_token)
    n, body = speedtest.stream_down(mb)
    return StreamingResponse(body, media_type="application/octet-stream", headers={"Content-Length": str(n * 1024 * 1024)})


SPEED_UP_MAX_BYTES = 64 * 1024 * 1024   # Speedtest-Upload: mehr als 64 MB braucht niemand
SPEED_UP_MAX_SECONDS = 60


@app.post("/agent/speed/up")
async def agent_speed_up(request: Request, x_agent_token: str = Header(default="")):
    _agent_auth(x_agent_token)
    # Der Inhalt wird nur gezählt und verworfen. Ohne Grenzen könnte ein Token-Inhaber die Leitung und
    # eine Verbindung unbegrenzt lange binden (Befund "unbegrenzter Upload", Pentest 0.2.22).
    declared = request.headers.get("content-length")
    if declared and declared.isdigit() and int(declared) > SPEED_UP_MAX_BYTES:
        raise HTTPException(413, "Upload zu groß")
    n = 0
    try:
        async with asyncio.timeout(SPEED_UP_MAX_SECONDS):
            async for chunk in request.stream():
                n += len(chunk)
                if n > SPEED_UP_MAX_BYTES:
                    raise HTTPException(413, "Upload zu groß")
    except TimeoutError:
        raise HTTPException(408, "Upload hat zu lange gedauert")
    return {"bytes": n}


@app.post("/agent/containers/{name}/update")
def agent_container_update(name: str, check: bool = False, x_agent_token: str = Header(default="")):
    _agent_auth(x_agent_token)
    if "updates" not in AGENT_ACTIONS:
        raise HTTPException(403, "Updates sind auf diesem Host aus (AGENT_ACTIONS=updates setzen).")
    try:
        return hoststats.container_update(name, check)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except LookupError as e:
        raise HTTPException(404, str(e))
    except PermissionError as e:
        raise HTTPException(403, str(e))
    except (RuntimeError, httpx.HTTPError, OSError) as e:
        raise HTTPException(502, str(e))


@app.post("/agent/update")
async def agent_code_update(request: Request, x_agent_token: str = Header(default=""),
                            x_update_key: str = Header(default=""), x_update_sig: str = Header(default="")):
    """Neuen Hangar-Code vom Dashboard annehmen und neu starten (siehe selfupdate.py)."""
    _agent_auth(x_agent_token)
    if "updates" not in AGENT_ACTIONS:
        raise HTTPException(403, "Updates sind auf diesem Host aus (AGENT_ACTIONS=updates setzen).")
    data = b""
    async for chunk in request.stream():
        data += chunk
        if len(data) > selfupdate.MAX_BYTES:
            raise HTTPException(413, "Update-Paket zu groß.")
    try:
        await asyncio.to_thread(selfupdate.verify, data, x_update_key, x_update_sig)
        new = await asyncio.to_thread(selfupdate.apply, data)
    except ValueError as e:
        raise HTTPException(409, str(e))
    asyncio.get_running_loop().call_later(1.5, os._exit, 0)      # Docker startet den Agent neu (restart: unless-stopped)
    return {"ok": True, "version": new}


@app.post("/agent/containers/{name}/{action}")
def agent_container_action(name: str, action: str, x_agent_token: str = Header(default="")):
    if MODE != "agent":
        raise HTTPException(404)
    if not AGENT_TOKEN or not hmac.compare_digest(x_agent_token, AGENT_TOKEN):
        raise HTTPException(401, "falsches oder fehlendes Token")
    if "containers" not in AGENT_ACTIONS:
        raise HTTPException(403, "Container-Aktionen sind auf diesem Host aus (AGENT_ACTIONS=containers setzen).")
    return run_container_action(name, action)


@app.post("/agent/power/{action}")
def agent_power(action: str, x_agent_token: str = Header(default="")):
    if MODE != "agent":
        raise HTTPException(404)
    if not AGENT_TOKEN or not hmac.compare_digest(x_agent_token, AGENT_TOKEN):
        raise HTTPException(401, "falsches oder fehlendes Token")
    if "power" not in AGENT_ACTIONS:
        raise HTTPException(403, "Neustart/Herunterfahren ist auf diesem Host aus (AGENT_ACTIONS=power setzen).")
    try:
        return power.host_power(action)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except (RuntimeError, OSError) as e:
        raise HTTPException(502, str(e))


def run_container_action(name, action):
    try:
        return hoststats.container_action(name, action)
    except (ValueError, LookupError) as e:
        raise HTTPException(404 if isinstance(e, LookupError) else 400, str(e))
    except PermissionError as e:
        raise HTTPException(403, str(e))
    except (RuntimeError, httpx.HTTPError, OSError) as e:
        raise HTTPException(502, f"Docker: {e}")


if MODE == "dashboard":
    auth_store = AuthStore()

    def auth_enabled():
        # Standard: an. Ausschalten nur bewusst mit "auth: {enabled: false}" in config.yml
        cfg = state.cfg or load_config()
        return (cfg.get("auth") or {}).get("enabled", True) is not False

    app.include_router(make_router(auth_store, auth_enabled))
    state.reload = lambda: setattr(state, "cfg", load_config())
    app.include_router(setup.make_router(state, auth_store, auth_enabled, lambda: AGENT_TOKEN))

    PUBLIC_PATHS = {"/", "/sw.js", "/favicon.ico", "/apple-touch-icon.png", "/apple-touch-icon-precomposed.png"}

    @app.middleware("http")
    async def revalidate_app_files(request: Request, call_next):
        # Ohne diese Angabe cachen Browser nach eigenem Ermessen und mischen nach Updates alte und neue Dateien
        response = await call_next(request)
        if request.scope["path"] == "/" or request.scope["path"].startswith("/static/"):
            response.headers.setdefault("Cache-Control", "no-cache")
        return response

    @app.middleware("http")
    async def require_login(request: Request, call_next):
        # scope["path"] ist der Pfad, den das Routing wirklich nutzt. request.url wird aus dem (fälschbaren)
        # Host-Header neu zusammengesetzt und darf nie über "öffentlich" entscheiden.
        path = request.scope["path"]
        if (path in PUBLIC_PATHS or path.startswith("/static/") or path.startswith("/api/auth/")
                or not auth_enabled()):
            return await call_next(request)
        if path == "/api/widget":  # Widgets: eigenes Token (nur Lesen)
            token = request.query_params.get("token") or request.headers.get("authorization", "").removeprefix("Bearer ")
            if token and hmac.compare_digest(token, auth_store.data["widget_token"]):
                return await call_next(request)
        if auth_store.check_session(request.cookies.get(COOKIE)):
            if auth_store.locked(request.cookies.get(LOCK_COOKIE)):
                return JSONResponse({"detail": i18n.tr("Die App ist gesperrt.", i18n.wants_en(request.headers)),
                                     "locked": True}, status_code=423)
            response = await call_next(request)
            if auth_store.mode("app") != "off":     # solange die App offen ist, bleibt sie entsperrt
                set_cookie(request, response, LOCK_COOKIE, auth_store.make_unlock(), auth_store.policy()["lock_after"] * 60)
            return response
        return JSONResponse({"detail": i18n.tr("nicht angemeldet", i18n.wants_en(request.headers)),
                             "setup_needed": not auth_store.user}, status_code=401)

    SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}

    @app.middleware("http")
    async def same_origin_only(request: Request, call_next):
        # SameSite=Strict schützt nur vor fremden *Sites*. Andere Dienste auf derselben IP (anderer Port) oder unter
        # derselben Domain (jellyfin.example.de neben hangar.example.de) zählen als "same-site" und bekämen die Cookies
        # mitgeschickt. Ändernde Anfragen deshalb nur von der eigenen Seite (Origin) annehmen.
        if request.method not in SAFE_METHODS:
            site = request.headers.get("sec-fetch-site")
            origin = request.headers.get("origin")
            if site is not None:
                bad = site not in ("same-origin", "none")
            elif origin:  # ältere Browser ohne Sec-Fetch-Site: Origin mit Host vergleichen (wie beim Terminal-WebSocket)
                bad = origin.split("://", 1)[-1].rstrip("/") != request.headers.get("host", "")
            else:
                bad = False  # kein Browser (curl, Skripte): Cookie wird ohnehin verlangt
            if bad:
                return JSONResponse({"detail": i18n.tr("Anfrage von einer fremden Seite abgelehnt.",
                                                       i18n.wants_en(request.headers))}, status_code=403)
        return await call_next(request)

    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "no-referrer")
        response.headers.setdefault("Content-Security-Policy", CSP)
        return response

    def _widget_source(request):
        src = open(os.path.join(os.path.dirname(__file__), "scriptable-widget.js"), encoding="utf-8").read()
        proto = request.headers.get("x-forwarded-proto") or request.url.scheme
        base = f"{proto}://{request.headers.get('host') or request.url.netloc}"
        src = re.sub(r'^const DEFAULT_URL = .*$', lambda m: f"const DEFAULT_URL = {json.dumps(base)};", src, count=1, flags=re.M)
        return re.sub(r'^const WIDGET_TOKEN = .*$', lambda m: f"const WIDGET_TOKEN = {json.dumps(auth_store.data['widget_token'])};",
                      src, count=1, flags=re.M)

    @app.get("/api/widget-script.scriptable")
    def widget_script_file(request: Request):
        """Importdatei für Scriptable (öffnen → "In Scriptable öffnen")."""
        from fastapi.responses import Response as Resp
        doc = {"always_run_in_app": False, "icon": {"color": "blue", "glyph": "server"}, "name": "Hangar",
               "script": _widget_source(request), "share_sheet_inputs": []}
        return Resp(json.dumps(doc), media_type="application/octet-stream",
                    headers={"Content-Disposition": 'attachment; filename="Hangar.scriptable"', "Cache-Control": "no-store"})

    @app.get("/api/widget-script")
    def widget_script(request: Request):
        """Scriptable-Skript mit eingetragener Adresse und Token (nur angemeldet, siehe Middleware)."""
        from fastapi.responses import PlainTextResponse
        return PlainTextResponse(_widget_source(request), media_type="text/plain; charset=utf-8", headers={"Cache-Control": "no-store"})

    # ------------------------------------------------------------ Energie
    class PowerReq(BaseModel):
        machine: str
        action: str = ""

    class SmartReq(BaseModel):
        disk: str
        type: str

    class FanReq(BaseModel):
        id: str
        action: str
        points: list = []

    async def sensors_action(feature, off_message, path, body, request):
        who = request.client.host if request.client else "?"
        log.warning("Sensor-Aktion %s %s (von %s)", path, body, who)
        if DEMO:
            sensors.demo_action(path, body)
        else:
            if not _feats().get(feature):
                raise HTTPException(403, off_message)
            url = ((state.cfg or {}).get("proxmox") or {}).get("sensors")
            if not url:
                raise HTTPException(400, "Sensor-Dienst ist nicht eingerichtet (proxmox.sensors).")
            problem = await sensors.post(url, path, body)
            if problem:
                raise HTTPException(502, problem)
        if state.wake:
            state.wake.set()
        return {"ok": True}

    @app.post("/api/sensors/smart")
    async def smart_test(body: SmartReq, request: Request):
        return await sensors_action("smart_tests", "SMART-Tests sind in config.yml aus (features.smart_tests).",
                                    "/smart/test", {"disk": body.disk, "type": body.type}, request)

    @app.post("/api/sensors/fans")
    async def fan_control(body: FanReq, request: Request):
        require_elevated(auth_store, request, auth_enabled, "power")
        return await sensors_action("fan_control", "Lüftersteuerung ist in config.yml aus (features.fan_control).",
                                    "/fans", {"id": body.id, "action": body.action, "points": body.points}, request)

    class PveSetup(BaseModel):
        username: str = "root@pam"
        password: str
        otp: str = ""

    def _cfg_host(name):
        return next((h for h in (state.cfg or {}).get("hosts", []) if h["name"] == name), None)

    def _snap_host(name):
        return next((h for h in (state.snapshot or {}).get("hosts", []) if h["name"] == name), None)

    def _feats():
        return (state.cfg or {}).get("features") or {}

    def _cfg_device(name):
        return next((d for d in (state.cfg or {}).get("devices", []) if d["name"] == name), None)

    def _parse_machine(mid):
        """host:<name> | node:<name> | vm:<node>:<vmid> | dev:<name> (Gerät ohne Agent)"""
        kind, _, rest = mid.partition(":")
        if kind not in ("host", "node", "vm", "dev") or not rest:
            raise HTTPException(400, "unbekannte Maschine")
        return kind, rest

    async def _lan_ip(mid):
        kind, rest = _parse_machine(mid)
        if kind == "node":
            pve = (state.cfg or {}).get("proxmox")
            if not pve:
                raise HTTPException(400, "Proxmox ist nicht eingerichtet.")
            try:
                return await power.pve_lan_ip(pve, rest)
            except RuntimeError as e:
                raise HTTPException(502, str(e))
        if kind == "host":
            h = _snap_host(rest)
            ips = ((h or {}).get("stats") or {}).get("ips") or []
            return next((i["ip"] for i in ips if i["kind"] == "lan"), None)
        if kind == "dev":
            d = _cfg_device(rest)
            if not d:
                raise HTTPException(404, "Gerät nicht gefunden.")
            if d.get("lan_ip"):
                return d["lan_ip"]
            try:
                return await asyncio.to_thread(socket.gethostbyname, d["address"])
            except OSError:
                return None
        raise HTTPException(400, "VMs werden über Proxmox gestartet, nicht per Wake-on-LAN.")

    @app.post("/api/power/wol/detect")
    async def wol_detect(body: PowerReq):
        if not _feats().get("wol") and not DEMO:
            raise HTTPException(403, "Wake-on-LAN ist ausgeschaltet. Einschalten unter Einstellungen → Einrichtung → Selbsttest.")
        if DEMO:
            entry = {"mac": "a8:a1:59:12:34:56", "ip": "192.168.178.5", "broadcast": "192.168.178.255", "detected": int(time.time())}
        else:
            ip = await _lan_ip(body.machine)
            try:
                entry = await asyncio.to_thread(power.detect_mac, ip)
            except (ValueError, LookupError) as e:
                raise HTTPException(400, str(e))
        power.set_wol_entry(body.machine, entry)
        log.warning("Wake-on-LAN eingerichtet für %s: %s (%s)", body.machine, entry["mac"], entry["ip"])
        if getattr(state, "wake", None):
            state.wake.set()
        return entry

    @app.post("/api/power/wol/forget")
    async def wol_forget(body: PowerReq):
        power.set_wol_entry(body.machine, None)
        if getattr(state, "wake", None):
            state.wake.set()
        return {"ok": True}

    @app.post("/api/power/wake")
    async def wol_wake(body: PowerReq, request: Request):
        entry = power.wol_entry(body.machine)
        if not entry:
            raise HTTPException(400, "Für diese Maschine ist noch keine MAC-Adresse hinterlegt.")
        log.warning("Wake-on-LAN: %s (%s) von %s", body.machine, entry["mac"], request.client.host if request.client else "?")
        if DEMO:
            return {"ok": True, "demo": True}
        try:
            return await asyncio.to_thread(power.send_wol, entry["mac"], entry.get("broadcast"))
        except (ValueError, OSError) as e:
            raise HTTPException(502, f"Senden fehlgeschlagen: {e}")

    @app.post("/api/power/action")
    async def power_action(body: PowerReq, request: Request):
        require_elevated(auth_store, request, auth_enabled, "power")
        kind, rest = _parse_machine(body.machine)
        who = request.client.host if request.client else "?"
        log.warning("Energie-Aktion: %s auf %s (von %s)", body.action, body.machine, who)
        if DEMO:
            return {"ok": True, "demo": True}
        if not _feats().get("power_actions"):
            raise HTTPException(403, "Neustart/Herunterfahren ist ausgeschaltet. Einschalten unter Einstellungen → Einrichtung → Selbsttest.")
        pve = (state.cfg or {}).get("proxmox")
        try:
            if kind == "node":
                if not pve:
                    raise HTTPException(400, "Proxmox ist nicht eingerichtet.")
                return await power.pve_node_power(pve, rest, body.action)
            if kind == "vm":
                node, _, vmid = rest.partition(":")
                n = next((x for x in (state.snapshot.get("proxmox") or []) if x["name"] == node), None)
                g = next((x for x in (n or {}).get("guests", []) if str(x["vmid"]) == vmid), None)
                if not pve or not g:
                    raise HTTPException(404, "VM nicht gefunden.")
                return await power.pve_guest_power(pve, node, g["type"], vmid, body.action)
            if kind == "dev":
                d = _cfg_device(rest)
                snap_d = next((x for x in state.snapshot.get("devices") or [] if x["name"] == rest), None)
                if not d or "power" not in (snap_d or {}).get("actions", []):
                    raise HTTPException(403, "Für dieses Gerät nicht freigegeben (SSH-Rechte für Neustart fehlen).")
                try:
                    return await setup.ssh_power(setup.ssh_target(d), body.action, d.get("caps") or {})
                except (ValueError, RuntimeError):
                    raise
                except Exception as e:  # noqa: BLE001  SSH-Fehler verständlich melden
                    raise HTTPException(502, terminal.explain(e))
            ch, sh = _cfg_host(rest), _snap_host(rest)
            if not ch or "power" not in (sh or {}).get("actions", []):
                raise HTTPException(403, "Für diesen Host nicht freigegeben (actions: [power]).")
            if ch.get("local"):
                return await asyncio.to_thread(power.host_power, body.action)
            r = await tlspin.agent_request(ch["agent"], "POST", f"/agent/power/{body.action}", AGENT_TOKEN, timeout=20)
            if r.status_code >= 400:
                raise HTTPException(502, r.json().get("detail", r.text) if "json" in r.headers.get("content-type", "") else r.text)
            return r.json()
        except ValueError as e:
            raise HTTPException(400, str(e))
        except (RuntimeError, OSError, httpx.HTTPError) as e:
            raise HTTPException(502, str(e))
        finally:
            if getattr(state, "wake", None):
                state.wake.set()

    @app.post("/api/power/pve-setup")
    async def pve_setup(body: PveSetup, request: Request):
        """Einmalig: Energie-Rechte für den Dashboard-Token anlegen. Das Admin-Passwort wird nicht gespeichert."""
        require_elevated(auth_store, request, auth_enabled, "power")
        pve = (state.cfg or {}).get("proxmox")
        if not pve:
            raise HTTPException(400, "Proxmox ist nicht eingerichtet.")
        try:
            res = await power.pve_setup_power_role(pve, body.username.strip(), body.password, body.otp.strip())
        except PermissionError as e:
            raise HTTPException(401, str(e))
        except (RuntimeError, httpx.HTTPError) as e:
            raise HTTPException(502, str(e))
        state.perm_checked = 0
        if getattr(state, "wake", None):
            state.wake.set()
        log.warning("Proxmox-Energie-Rechte eingerichtet (von %s)", request.client.host if request.client else "?")
        return res

    # ------------------------------------------------------------ Terminal
    DEFAULT_COMMANDS = [
        {"name": "Überblick", "cmd": "uptime; free -h; df -h -x tmpfs -x devtmpfs -x overlay -x squashfs"},
        {"name": "Container", "cmd": "docker ps -a --format 'table {{.Names}}\\t{{.Status}}\\t{{.Ports}}'"},
        {"name": "Prozesse", "cmd": "htop || top"},
        {"name": "System-Log", "cmd": "journalctl -n 80 -f"},
        {"name": "Netz", "cmd": "ip -br addr; tailscale status 2>/dev/null | head -20"},
        {"name": "Updates", "cmd": "sudo apt update && apt list --upgradable"},
    ]
    PVE_COMMANDS = [
        {"name": "VMs", "cmd": "qm list; pct list"},
        {"name": "Speicher", "cmd": "pvesm status; lsblk -o NAME,SIZE,TYPE,MOUNTPOINT"},
        {"name": "Version", "cmd": "pveversion -v | head -20"},
    ]

    def terminal_targets():
        cfg = state.cfg or {}
        out = []
        for h in cfg.get("hosts", []):
            sc = h.get("ssh")
            if not sc or not sc.get("user"):
                continue
            host = sc.get("host") or ("127.0.0.1" if h.get("local") else (httpx.URL(h["agent"]).host if h.get("agent") else None))
            if host:
                out.append({"machine": f"host:{h['name']}", "label": h["name"], "user": sc["user"], "host": host,
                            "port": int(sc.get("port", 22)), "commands": DEFAULT_COMMANDS + (h.get("commands") or [])})
        for d in cfg.get("devices", []):
            sc = d.get("ssh") or {}
            if sc.get("user") and d.get("address"):
                out.append({"machine": f"dev:{d['name']}", "label": d["name"], "user": sc["user"], "host": d["address"],
                            "port": int(sc.get("port", 22)), "commands": DEFAULT_COMMANDS})
        pve = cfg.get("proxmox") or {}
        sc = pve.get("ssh")
        if sc and sc.get("user") and sc.get("host"):
            nodes = state.last_pve or (state.snapshot.get("proxmox") or [])
            node = sc.get("node") or (nodes[0]["name"] if nodes else "pve")
            out.append({"machine": f"node:{node}", "label": pve.get("label", node), "user": sc["user"], "host": sc["host"],
                        "port": int(sc.get("port", 22)), "commands": DEFAULT_COMMANDS[:1] + PVE_COMMANDS + DEFAULT_COMMANDS[2:5] + (pve.get("commands") or [])})
        return out

    def terminal_target(mid):
        if not _feats().get("terminal") and not (DEMO and _feats().get("terminal") is not False):
            raise HTTPException(403, "Das Terminal ist ausgeschaltet. Einschalten unter Einstellungen → Einrichtung → Selbsttest.")
        tg = next((x for x in terminal_targets() if x["machine"] == mid), None)
        if not tg:
            raise HTTPException(404, "Für diese Maschine ist kein SSH-Zugang eingetragen (ssh: {user: …}).")
        return tg

    def _speed_info():
        cfg = state.cfg or {}
        names = [h["name"] for h in cfg.get("hosts", []) if h.get("agent") and not h.get("local")]
        if DEMO:
            names = [h["name"] for h in (state.snapshot or {}).get("hosts", [])]
        return {"settings": speedtest.settings(), "running": speedtest.running(), "intervals": list(speedtest.INTERVALS_H),
                "results": (speedtest.load_results() if not DEMO else getattr(state, "demo_speed", []))[-60:], "hosts": names}

    @app.get("/api/speedtest")
    def speedtest_info():
        return _speed_info()

    class SpeedRun(BaseModel):
        scope: str = "all"

    @app.post("/api/speedtest/run")
    async def speedtest_run(body: SpeedRun):
        if body.scope not in ("all", "internet", "devices"):
            raise HTTPException(400, "Unbekannter Test.")
        hosts = [{"name": n} for n in _speed_info()["hosts"]] if DEMO else (state.cfg or {}).get("hosts", [])
        new = await speedtest.run(hosts, AGENT_TOKEN, body.scope, DEMO)
        if new is None:
            raise HTTPException(409, "Es läuft schon ein Geschwindigkeitstest.")
        if DEMO:
            state.demo_speed = (getattr(state, "demo_speed", []) + new)[-60:]
        return {"new": new}

    class SpeedSettings(BaseModel):
        interval_h: int
        internet: bool = True
        devices: bool = True

    @app.post("/api/speedtest/settings")
    def speedtest_settings(body: SpeedSettings, request: Request):
        require_elevated(auth_store, request, auth_enabled)
        try:
            speedtest.save_settings(body.interval_h, body.internet, body.devices)
        except ValueError as e:
            raise HTTPException(400, str(e))
        return _speed_info()

    # ---- Dienste automatisch erkennen
    class AutoSvc(BaseModel):
        enabled: Optional[bool] = None
        hide: Optional[str] = None
        unhide: Optional[str] = None
        reset: bool = False

    @app.post("/api/services/auto")
    def services_auto(body: AutoSvc):
        autoservices.save(body.enabled, body.hide, body.unhide, body.reset)
        if getattr(state, "wake", None):
            state.wake.set()
        return autoservices.settings()

    @app.get("/api/services/auto/yaml")
    def services_auto_yaml():
        svcs = [s for s in (state.snapshot or {}).get("services", []) if s.get("auto")]
        return {"yaml": autoservices.yaml_of(svcs), "count": len(svcs)}

    # ---- Updates (Container aller Hosts, Hangar-Agents), von Hand oder zur eingestellten Uhrzeit
    def _updates_info():
        cfg, snap = state.cfg or {}, state.snapshot or {}
        st = updates.state()
        cur = version.parse(version.VERSION)
        hosts = []
        for h in snap.get("hosts", []):
            stats = h.get("stats") or {}
            ok = "updates" in (h.get("actions") or []) or DEMO
            v = stats.get("version")
            hosts.append({"name": h["name"], "online": h.get("online"), "local": h.get("local"), "allowed": ok, "version": v,
                          "outdated": bool(not h.get("local") and h.get("online") and (not v or version.parse(v) < cur)),
                          "containers": [{"name": c["name"], "image": c.get("image", ""), "state": c.get("state"),
                                          "key": f"{h['name']}|{c['name']}"} for c in stats.get("containers") or [] if not c.get("protected")]})
        return {"settings": updates.settings(), "version": version.VERSION, "hosts": hosts, "enabled": bool(_feats().get("updates")) or DEMO, **st}

    @app.get("/api/updates")
    def updates_info():
        return _updates_info()

    class UpdateRun(BaseModel):
        items: list[list[str]] = []        # [[host, container | "@agent"], ...]; leer = alles, was geht
        check: bool = False

    @app.post("/api/updates/run")
    async def updates_run(body: UpdateRun, request: Request):
        require_elevated(auth_store, request, auth_enabled, "containers")
        if not _feats().get("updates") and not DEMO:
            raise HTTPException(403, "Updates sind ausgeschaltet. Einschalten unter Einstellungen → Funktionen.")
        info = _updates_info()
        ok_hosts = {h["name"]: h for h in info["hosts"] if h["allowed"] or DEMO}
        items = [(a, b) for a, b in (tuple(i[:2]) for i in body.items if len(i) >= 2) if a in ok_hosts]
        if not body.items:
            items = [(h["name"], c["name"]) for h in ok_hosts.values() if h["online"] for c in h["containers"]]
            if not body.check:
                items += [(h["name"], updates.AGENT) for h in ok_hosts.values() if h["outdated"] and h["online"]]
        if not items:
            if not ok_hosts:
                raise HTTPException(400, "Updates sind auf keinem Host erlaubt. Agents brauchen AGENT_ACTIONS=updates und ein neu gebautes Hangar (mind. 0.2.16).")
            raise HTTPException(400, "Nichts zu aktualisieren: Auf den erlaubten Hosts gibt es keine Container außer Hangar selbst (das aktualisierst du per Deploy).")
        if updates._lock.locked():
            raise HTTPException(409, "Es läuft schon ein Update.")
        asyncio.create_task(updates.run(items, (state.cfg or {}).get("hosts", []), AGENT_TOKEN, check=body.check, demo=DEMO))
        return {"started": True, "total": len(items)}

    class UpdateSettings(BaseModel):
        enabled: bool
        time: str = "04:00"
        containers: dict = {}
        agents: bool = False

    @app.post("/api/updates/settings")
    def updates_settings(body: UpdateSettings, request: Request):
        require_elevated(auth_store, request, auth_enabled, "containers")
        try:
            updates.save_settings(body.enabled, body.time, body.containers, body.agents)
        except ValueError as e:
            raise HTTPException(400, str(e))
        return _updates_info()

    @app.get("/api/alerts")
    def alerts_info():
        return state.alerter.info(state.cfg.get("alerts"))

    @app.post("/api/alerts/test")
    async def alerts_test():
        cfg = state.cfg.get("alerts") or {}
        if not notify.configured(cfg):
            raise HTTPException(400, "Benachrichtigungen sind nicht eingerichtet (Einstellungen > Benachrichtigungen).")
        if not await alerts.test(cfg):
            raise HTTPException(502, "Senden fehlgeschlagen: kein Kanal hat die Nachricht angenommen.")
        return {"ok": True}

    @app.get("/api/terminal/info")
    def terminal_info():
        enabled = bool(_feats().get("terminal")) or (DEMO and _feats().get("terminal") is not False)
        known = terminal._known() if enabled else {}
        return {"enabled": enabled, "pubkey": terminal.public_key() if enabled else None,
                "targets": [{**{k: v for k, v in tg.items()}, "known": f"{tg['host']}:{tg['port']}" in known}
                            for tg in (terminal_targets() if enabled else [])]}

    @app.post("/api/terminal/test")
    async def terminal_test(body: PowerReq, request: Request):
        require_elevated(auth_store, request, auth_enabled, "terminal")
        tg = terminal_target(body.machine)
        try:
            return await terminal.test(tg)
        except Exception as e:  # noqa: BLE001
            raise HTTPException(502, terminal.explain(e))

    @app.post("/api/terminal/forget")
    async def terminal_forget(body: PowerReq, request: Request):
        require_elevated(auth_store, request, auth_enabled, "terminal")
        tg = terminal_target(body.machine)
        terminal.forget_host(tg["host"], tg["port"])
        log.warning("Host-Schlüssel vergessen: %s", tg["host"])
        return {"ok": True}

    @app.websocket("/api/terminal/ws")
    async def terminal_ws(ws: WebSocket, machine: str = "", c: int = 80, r: int = 24, lang: str = "de"):
        # Die HTTP-Middleware gilt nicht für WebSockets: hier selbst prüfen
        origin, host = ws.headers.get("origin", ""), ws.headers.get("host", "")
        if origin and origin.split("://", 1)[-1].rstrip("/") != host:  # nur von der eigenen Seite
            await ws.close(code=4403)
            return
        if auth_enabled():
            if (not auth_store.check_session(ws.cookies.get(COOKIE)) or auth_store.locked(ws.cookies.get(LOCK_COOKIE))
                    or not auth_store.confirmed("terminal", ws.cookies.get(ELEV_COOKIE))):
                await ws.close(code=4401)
                return
        try:
            tg = terminal_target(machine)
        except HTTPException as e:
            await ws.accept()
            await ws.send_text(json.dumps({"t": "error", "d": i18n.tr(e.detail, lang == "en")}))
            await ws.close()
            return
        await ws.accept()
        who = ws.headers.get("x-forwarded-for") or (ws.client.host if ws.client else "?")
        sess = ws.cookies.get(COOKIE)
        # Sitzung weiter gültig? (Logout, Passwortwechsel und "überall abmelden" beenden das Terminal)
        alive = (lambda: auth_store.check_session(sess)) if auth_enabled() else None
        await terminal.session(ws, tg, c, r, label=tg["label"], who=who, en=lang == "en", alive=alive)
        try:
            await ws.close()
        except Exception:  # noqa: BLE001
            pass

    @app.post("/api/hosts/{host}/containers/{name}/{action}")
    async def container_action(host: str, name: str, action: str, request: Request):
        require_elevated(auth_store, request, auth_enabled, "containers")
        if not NAME_RE.match(name) or action not in ("start", "stop", "restart"):
            raise HTTPException(400, "Ungültiger Container oder ungültige Aktion.")
        snap_host = next((h for h in (state.snapshot or {}).get("hosts", []) if h["name"] == host), None)
        cfg_host = next((h for h in (state.cfg or {}).get("hosts", []) if h["name"] == host), None)
        if DEMO:
            log.info("[Demo] %s %s auf %s", action, name, host)
            return {"ok": True, "demo": True}
        if not snap_host or not cfg_host:
            raise HTTPException(404, "Host unbekannt")
        if "containers" not in snap_host.get("actions", []):
            raise HTTPException(403, "Container-Aktionen sind für diesen Host nicht freigegeben.")
        ip = request.client.host if request.client else "?"
        log.warning("Aktion: %s %s auf %s (von %s)", action, name, host, ip)
        if cfg_host.get("local"):
            res = await asyncio.to_thread(run_container_action, name, action)
        else:
            r = await tlspin.agent_request(cfg_host["agent"], "POST", f"/agent/containers/{name}/{action}", AGENT_TOKEN, timeout=70)
            if r.status_code >= 400:
                detail = r.json().get("detail") if r.headers.get("content-type", "").startswith("application/json") else r.text
                raise HTTPException(r.status_code if r.status_code in (400, 403, 404) else 502, detail or f"Agent: HTTP {r.status_code}")
            res = r.json()
        if getattr(state, "wake", None):
            state.wake.set()  # gleich neu abfragen, damit der Status stimmt
        return res

    @app.get("/api/overview")
    def overview():
        return state.snapshot

    @app.get("/api/history/{key}")
    def history(key: str, range: str = "1h"):
        seconds = RANGES.get(range)
        if not seconds:
            raise HTTPException(400, "range: " + ", ".join(RANGES))
        if state.db and state.db.has(key):
            return {"key": key, "range": range, **state.db.query(key, seconds)}
        series = state.history.get(key)
        if not series:  # z. B. gestoppte VM: leerer Verlauf statt Fehler
            return {"key": key, "range": range, "step": 0, **{k: [] for k in ("t",) + METRICS}}
        return {"key": key, "range": range, **series.range(seconds)}

    @app.get("/api/widget")
    def widget(request: Request, lang: str = ""):
        """Kompakte Zusammenfassung für Homebildschirm-Widgets (Scriptable u. a.)."""
        data = widget_summary(state.snapshot, en=(lang == "en") if lang else i18n.wants_en(request.headers))
        return {**data, "style": widgetcfg.style()}

    # Editor: nur mit Anmeldung (das Widget-Token darf nur /api/widget lesen)
    @app.get("/api/widget-config")
    def widget_config():
        return {"config": widgetcfg.load(), "themes": widgetcfg.THEMES}

    @app.post("/api/widget-config")
    async def widget_config_save(request: Request):
        require_elevated(auth_store, request, auth_enabled)
        try:
            body = await request.json()
        except ValueError:
            raise HTTPException(400, "Ungültige Daten.")
        return {"config": widgetcfg.save(body)}

    @app.get("/sw.js")
    def service_worker():
        # Muss unter / liegen, damit der Service Worker die ganze App abdeckt
        return FileResponse(STATIC / "sw.js", media_type="text/javascript",
                            headers={"Cache-Control": "no-cache"})

    @app.get("/favicon.ico")
    def favicon():
        return FileResponse(STATIC / "icons" / "favicon-32.png", media_type="image/png")

    @app.get("/apple-touch-icon.png")
    @app.get("/apple-touch-icon-precomposed.png")
    def apple_icon():
        return FileResponse(STATIC / "icons" / "apple-touch-icon.png", media_type="image/png")

    app.mount("/static", StaticFiles(directory=STATIC), name="static")

    @app.get("/")
    def index():
        return FileResponse(STATIC / "index.html")
