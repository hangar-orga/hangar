"""Push notifications when something breaks (and when it is fine again).

config.yml:
  alerts:
    ntfy: https://ntfy.sh/your-secret-topic   # ntfy app on the phone, subscribe to the same topic
    webhook: https://…                         # optional: JSON POST (Discord, Gotify, Home Assistant, n8n …)
    lang: en                                   # de | en
    delay_seconds: 10                          # a problem has to last this long (and be gone this long)
    disk_percent: 80                           # host disks and Proxmox storage
    temp_c: 70
    ram_percent: 80
    ram_minutes: 5                             # RAM has to stay that high for this long
    cpu_percent: 90
    cpu_minutes: 10
    node_temp_c: 80                            # Proxmox CPU (needs Hangar sensors)
    disk_temp_c: 55                            # disks (NVMe: +15)
    ignore: [some-container]                   # names (hosts, containers, services) to never alert on

Also reported: unexpected restarts, stopped VMs/LXCs, Pi undervoltage, locked-out sign-ins.
A problem only alerts once; when it disappears a "resolved" message follows. What was already
reported survives restarts (data/alerts.json), so a container update does not spam the phone.
"""
import json
import logging
import os
import time

import httpx

log = logging.getLogger("hangar.alerts")
STATE_FILE = os.environ.get("ALERTS_FILE", "/data/alerts.json")

TXT = {
    "de": {"host_off": "{n} ist offline", "node_off": "Proxmox {n} ist nicht erreichbar", "svc": "{n} ist nicht erreichbar",
           "smart_fail": "{n}: SMART meldet einen Defekt – Daten sichern!", "smart_sectors": "{n}: {c} defekte oder ersetzte Sektoren",
           "smart_wear": "{n}: SSD fast verschlissen ({p} % Rest)", "smart_test_fail": "{n}: letzter SMART-Selbsttest fehlgeschlagen",
           "test_done": "SMART-Selbsttest {n} beendet: {r}",
           "ram": "{n}: RAM bei {p} % (Grenze {l} %, seit {m} min)", "cpu": "{n}: CPU bei {p} % (Grenze {l} %, seit {m} min)",
           "volt": "{n}: Unterspannung – Netzteil prüfen", "guest": "{k} {n} läuft nicht mehr ({s})",
           "reboot": "{n} wurde neu gestartet", "locked": "Anmeldung gesperrt: zu viele Fehlversuche von {ip}", "event": "Hinweis",
           "ct_stop": "Container {n} auf {h} läuft nicht ({s})", "ct_health": "Container {n} auf {h} ist gestört",
           "disk": "{n}: Speicher {d} zu {p} % voll (Grenze {l} %)", "temp": "{n}: {t} °C (Grenze {l} °C)", "ok": "Wieder in Ordnung: {m}",
           "problem": "Problem", "resolved": "Behoben", "test": "Test von Hangar: Benachrichtigungen funktionieren."},
    "en": {"host_off": "{n} is offline", "node_off": "Proxmox {n} is unreachable", "svc": "{n} is unreachable",
           "smart_fail": "{n}: SMART reports a failure – back up your data!", "smart_sectors": "{n}: {c} bad or reallocated sectors",
           "smart_wear": "{n}: SSD almost worn out ({p} % left)", "smart_test_fail": "{n}: last SMART self-test failed",
           "test_done": "SMART self-test {n} finished: {r}",
           "ram": "{n}: RAM at {p} % (limit {l} %, for {m} min)", "cpu": "{n}: CPU at {p} % (limit {l} %, for {m} min)",
           "volt": "{n}: undervoltage – check the power supply", "guest": "{k} {n} is no longer running ({s})",
           "reboot": "{n} was restarted", "locked": "Sign-in locked: too many failed attempts from {ip}", "event": "Notice",
           "ct_stop": "Container {n} on {h} is not running ({s})", "ct_health": "Container {n} on {h} is unhealthy",
           "disk": "{n}: storage {d} is {p} % full (limit {l} %)", "temp": "{n}: {t} °C (limit {l} °C)", "ok": "Back to normal: {m}",
           "problem": "Problem", "resolved": "Resolved", "test": "Test from Hangar: notifications work."},
}


DEFAULTS = {"delay_seconds": 10, "disk_percent": 80, "temp_c": 70, "node_temp_c": 80, "disk_temp_c": 55, "ram_percent": 80, "ram_minutes": 5,
            "cpu_percent": 90, "cpu_minutes": 10}
HYSTERESIS = 3  # an open alert only clears once the value is this far below the limit


def settings(cfg):
    return {**DEFAULTS, **(cfg or {})}


def problems(snap, cfg, active=()):
    """All current problems as {key: message}. "active" are keys already reported (for hysteresis)."""
    c_ = settings(cfg)
    lang = TXT.get(c_.get("lang"), TXT["en"])
    ignore = set(c_.get("ignore") or [])
    out = {}

    def over(key, value, limit):
        return value >= (limit - HYSTERESIS if key in active else limit)

    def load(name, key_name, cpu, mem_used, mem_total):
        if mem_total and over(f"ram:{key_name}", 100 * mem_used / mem_total, c_["ram_percent"]):
            out[f"ram:{key_name}"] = lang["ram"].format(n=name, p=round(100 * mem_used / mem_total),
                                                        l=c_["ram_percent"], m=c_["ram_minutes"])
        if cpu is not None and over(f"cpu:{key_name}", cpu, c_["cpu_percent"]):
            out[f"cpu:{key_name}"] = lang["cpu"].format(n=name, p=round(cpu), l=c_["cpu_percent"], m=c_["cpu_minutes"])

    def disk(name, key_name, label, used, total):
        key = f"disk:{key_name}:{label}"
        if total and over(key, 100 * used / total, c_["disk_percent"]):
            out[key] = lang["disk"].format(n=name, d=label, p=round(100 * used / total), l=c_["disk_percent"])

    for h in snap.get("hosts") or []:
        n = h["name"]
        if n in ignore:
            continue
        if not h.get("online"):
            out[f"host:{n}"] = lang["host_off"].format(n=n)
            continue
        s = h.get("stats") or {}
        for c in s.get("containers") or []:
            if c["name"] in ignore:
                continue
            clean_exit = c["state"] == "exited" and str(c.get("status", "")).startswith("Exited (0)")
            if c["state"] != "running" and not clean_exit:
                out[f"ct:{n}:{c['name']}"] = lang["ct_stop"].format(n=c["name"], h=n, s=c["state"])
            elif c.get("health") == "unhealthy":
                out[f"cth:{n}:{c['name']}"] = lang["ct_health"].format(n=c["name"], h=n)
        for d in s.get("disks") or [{"mount": "/", "used": s.get("disk_used", 0), "total": s.get("disk_total", 0)}]:
            disk(n, n, d.get("mount") or "/", d.get("used", 0), d.get("total", 0))
        load(n, n, s.get("cpu"), s.get("mem_used", 0), s.get("mem_total", 0))
        if s.get("temp") is not None and over(f"temp:{n}", s["temp"], c_["temp_c"]):
            out[f"temp:{n}"] = lang["temp"].format(n=n, t=round(s["temp"]), l=c_["temp_c"])
        if s.get("undervoltage"):
            out[f"volt:{n}"] = lang["volt"].format(n=n)
    for d in snap.get("devices") or []:  # Geräte ohne Agent (aus dem Einrichtungsassistenten): nur an/aus
        if d["name"] not in ignore and not d.get("online"):
            out[f"host:{d['name']}"] = lang["host_off"].format(n=d["name"])
    for node in snap.get("proxmox") or []:
        name = node.get("label") or node["name"]
        if node["name"] in ignore or name in ignore:
            continue
        if not node.get("online"):
            out[f"node:{node['name']}"] = lang["node_off"].format(n=name)
            continue
        key = "pve/" + node["name"]
        sens = node.get("sensors") or {}
        if sens.get("cpu_temp") is not None and over(f"temp:{key}", sens["cpu_temp"], c_["node_temp_c"]):
            out[f"temp:{key}"] = lang["temp"].format(n=name, t=round(sens["cpu_temp"]), l=c_["node_temp_c"])
        for d in sens.get("disks") or []:
            base, dn = f"smart:{key}:{d['disk']}", f"{d.get('model') or d['disk']} ({d['disk']})"
            if d["disk"] in ignore:
                continue
            if d.get("passed") is False:
                out[base + ":health"] = lang["smart_fail"].format(n=dn)
            bad = (d.get("reallocated") or 0) + (d.get("pending") or 0) + (d.get("uncorrectable") or 0)
            if bad:
                out[base + ":sectors"] = lang["smart_sectors"].format(n=dn, c=bad)
            if d.get("life_left") is not None and d["life_left"] <= 10:
                out[base + ":wear"] = lang["smart_wear"].format(n=dn, p=d["life_left"])
            if (d.get("tests") or [{}])[0].get("passed") is False:
                out[base + ":test"] = lang["smart_test_fail"].format(n=dn)
            limit = c_["disk_temp_c"] + (15 if d.get("kind") == "nvme" else 0)
            if d.get("temp") is not None and over(base + ":temp", d["temp"], limit):
                out[base + ":temp"] = lang["temp"].format(n=dn, t=d["temp"], l=limit)
        load(name, key, node.get("cpu"), node.get("mem_used", 0), node.get("mem_total", 0))
        for st in node.get("storage") or []:
            disk(name, key, st["name"], st.get("used", 0), st.get("total", 0))
    for svc in snap.get("services") or []:
        if not svc.get("up") and svc["name"] not in ignore:
            out[f"svc:{svc['name']}"] = lang["svc"].format(n=svc["name"])
    return out


def _unknown_now(snap):
    """Key prefixes we cannot judge right now: values of an unreachable machine are not "resolved"."""
    names = [h["name"] for h in snap.get("hosts") or [] if not h.get("online")]
    names += ["pve/" + n["name"] for n in snap.get("proxmox") or [] if not n.get("online")]
    kinds = ("ct", "cth", "disk", "ram", "cpu", "temp", "volt")
    out = [f"{k}:{n}{end}" for n in names for k in kinds + ("smart",) for end in (":", "\0")]
    # node reachable but no sensor data right now: disk and temperature alerts stay open
    out += [f"{k}:pve/{n['name']}{end}" for n in snap.get("proxmox") or [] if not n.get("sensors")
            for k in ("temp", "smart") for end in (":", "\0")]
    return tuple(out)


class Alerter:
    def __init__(self):
        self.since = {}       # key -> when the problem was first seen
        self.gone = {}        # key -> when a reported problem disappeared
        self.sent = {}        # key -> message that was pushed
        self.uptime = {}      # machine -> last uptime, to notice restarts
        self.running = {}     # guest key -> True once seen running
        self.testing = set()  # disks with a self-test in progress
        self.log = []         # recent events for the UI
        self.queue = []       # one-off events still to push
        self.loaded = False

    def _load(self):
        self.loaded = True
        try:
            with open(STATE_FILE) as f:
                d = json.load(f)
            self.sent, self.log = d.get("sent", {}), d.get("log", [])[-30:]
            self.uptime, self.running = d.get("uptime", {}), d.get("running", {})
        except (OSError, ValueError):
            pass

    def _save(self):
        try:
            tmp = STATE_FILE + ".tmp"
            with open(tmp, "w") as f:
                json.dump({"sent": self.sent, "log": self.log[-30:], "uptime": self.uptime, "running": self.running}, f)
            os.replace(tmp, STATE_FILE)
        except OSError as e:
            log.warning("alerts state not saved: %s", e)

    def _restarts_and_guests(self, snap, cfg, lang):
        """Restarts are one-off events; a VM/LXC only counts as a problem if it was running before."""
        ignore = set(cfg.get("ignore") or [])
        out = {}
        machines = [(h["name"], h["name"], (h.get("stats") or {}).get("uptime")) for h in snap.get("hosts") or [] if h.get("online")]
        machines += [("pve/" + n["name"], n.get("label") or n["name"], n.get("uptime"))
                     for n in snap.get("proxmox") or [] if n.get("online")]
        for key, name, up in machines:
            if up is None:
                continue
            if up + 60 < self.uptime.get(key, 0) and name not in ignore:
                self.queue.append(lang["reboot"].format(n=name))
            self.uptime[key] = up
        for node in snap.get("proxmox") or []:
            for g in node.get("guests") or []:
                key = f"guest:{node['name']}:{g['vmid']}"
                if g.get("status") == "running":
                    self.running[key] = True
                elif g.get("name") in ignore:
                    continue
                elif self.running.get(key) and (g.get("status") != "unknown" or key in self.sent):
                    kind = "LXC" if g.get("type") == "lxc" else "VM"
                    out[key] = self.sent.get(key) or lang["guest"].format(k=kind, n=g.get("name"), s=g.get("status"))
        return out

    async def check(self, snap, cfg, events=()):
        cfg = cfg or {}
        if not (cfg.get("ntfy") or cfg.get("webhook")):
            return
        if not self.loaded:
            self._load()
        c_ = settings(cfg)
        lang = TXT.get(c_.get("lang"), TXT["en"])
        t = time.time()
        known = (len(self.running), sorted(self.uptime))
        now = problems(snap, cfg, active=set(self.sent))
        now.update(self._restarts_and_guests(snap, c_, lang))
        self.queue += [lang["locked"].format(ip=ip) for ip in events]
        for node in snap.get("proxmox") or []:
            for d in (node.get("sensors") or {}).get("disks") or []:
                key = f"{node['name']}:{d['disk']}"
                if d.get("running"):
                    self.testing.add(key)
                elif key in self.testing and not d.get("standby"):
                    self.testing.discard(key)
                    last = (d.get("tests") or [{}])[0]
                    self.queue.append(lang["test_done"].format(n=f"{d.get('model')} ({d['disk']})", r=last.get("result") or "?"))
        changed = known != (len(self.running), sorted(self.uptime))

        for msg in list(self.queue):
            if await send(cfg, lang["event"], msg, "information_source"):
                self.queue.remove(msg)
                self.log.append({"t": t, "kind": "problem", "msg": msg})
                changed = True
        self.queue = self.queue[-10:]

        delay = float(c_["delay_seconds"])
        self.since = {k: self.since.get(k, t) for k in now}
        for k, msg in now.items():
            wait = c_["ram_minutes"] * 60 if k.startswith("ram:") else c_["cpu_minutes"] * 60 if k.startswith("cpu:") else delay
            if k not in self.sent and t - self.since[k] >= wait:
                if await send(cfg, lang["problem"], msg, "warning", high=k.startswith(("host:", "node:", "volt:", "smart:"))):
                    self.sent[k] = msg
                    self.log.append({"t": t, "kind": "problem", "msg": msg})
                    changed = True

        unknown = _unknown_now(snap)
        gone = [k for k in self.sent if k not in now and not (k + "\0").startswith(unknown or ("\1",))]
        self.gone = {k: self.gone.get(k, t) for k in gone}
        for k in gone:
            if t - self.gone[k] >= delay:
                msg = lang["ok"].format(m=self.sent[k])
                if await send(cfg, lang["resolved"], msg, "white_check_mark"):
                    del self.sent[k]
                    self.log.append({"t": t, "kind": "resolved", "msg": msg})
                    changed = True
        # uptime changes every poll; writing it every 5 minutes is enough to notice restarts
        if changed or t - getattr(self, "_saved", 0) > 300:
            self._saved = t
            self.log = self.log[-30:]
            self._save()

    def info(self, cfg):
        cfg = cfg or {}
        c_ = settings(cfg)
        if not self.loaded:
            self._load()
        return {"ntfy": bool(cfg.get("ntfy")), "webhook": bool(cfg.get("webhook")),
                **{k: c_[k] for k in DEFAULTS},
                "open": list(self.sent.values()), "log": list(reversed(self.log[-10:]))}


async def send(cfg, title, msg, tag, high=False):
    """Push via ntfy and/or webhook. True if at least one channel accepted it."""
    ok = False
    async with httpx.AsyncClient(timeout=10) as c:
        if cfg.get("ntfy"):
            try:
                # Titel als Query-Parameter: Header dürfen kein UTF-8 (Umlaute)
                params = {"title": f"Hangar: {title}", "tags": tag, "priority": "high" if high else "default"}
                headers = {"Authorization": f"Bearer {cfg['ntfy_token']}"} if cfg.get("ntfy_token") else {}
                r = await c.post(cfg["ntfy"], content=msg.encode("utf-8"), params=params, headers=headers)
                ok |= r.status_code < 300
            except httpx.HTTPError as e:
                log.warning("ntfy failed: %s", e)
        if cfg.get("webhook"):
            try:
                r = await c.post(cfg["webhook"], json={"title": f"Hangar: {title}", "message": msg,
                                                       "content": f"**Hangar: {title}** {msg}", "text": f"Hangar: {title} – {msg}"})
                ok |= r.status_code < 300
            except httpx.HTTPError as e:
                log.warning("webhook failed: %s", e)
    return ok


async def test(cfg):
    lang = TXT.get((cfg or {}).get("lang"), TXT["en"])
    return await send(cfg or {}, "Test", lang["test"], "tada")
