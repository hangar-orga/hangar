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

from . import notify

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
           "disk": "{n}: Speicher {d} zu {p} % voll (Grenze {l} %)", "temp": "{n}: {t} °C (Grenze {l} °C)", "ok": "Wieder in Ordnung (vorher: {m})",
           "problem": "Problem", "resolved": "Behoben", "test": "Test von Hangar: Benachrichtigungen funktionieren.",
           "ping_down": "{n} ({a}) antwortet nicht auf Ping ({f} Versuche)", "ping_slow": "{n} ({a}): Ping dauert {ms} ms (Grenze {l} ms)",
           "ping_in": "{n} wurde {c}× angepingt (ca. {r}/min, zuletzt {s} s lang beobachtet)"},
    "en": {"host_off": "{n} is offline", "node_off": "Proxmox {n} is unreachable", "svc": "{n} is unreachable",
           "smart_fail": "{n}: SMART reports a failure – back up your data!", "smart_sectors": "{n}: {c} bad or reallocated sectors",
           "smart_wear": "{n}: SSD almost worn out ({p} % left)", "smart_test_fail": "{n}: last SMART self-test failed",
           "test_done": "SMART self-test {n} finished: {r}",
           "ram": "{n}: RAM at {p} % (limit {l} %, for {m} min)", "cpu": "{n}: CPU at {p} % (limit {l} %, for {m} min)",
           "volt": "{n}: undervoltage – check the power supply", "guest": "{k} {n} is no longer running ({s})",
           "reboot": "{n} was restarted", "locked": "Sign-in locked: too many failed attempts from {ip}", "event": "Notice",
           "ct_stop": "Container {n} on {h} is not running ({s})", "ct_health": "Container {n} on {h} is unhealthy",
           "disk": "{n}: storage {d} is {p} % full (limit {l} %)", "temp": "{n}: {t} °C (limit {l} °C)", "ok": "Back to normal (was: {m})",
           "problem": "Problem", "resolved": "Resolved", "test": "Test from Hangar: notifications work.",
           "ping_down": "{n} ({a}) does not answer ping ({f} attempts)", "ping_slow": "{n} ({a}): ping takes {ms} ms (limit {l} ms)",
           "ping_in": "{n} was pinged {c}× (about {r}/min, observed for {s} s)"},
}


DEFAULTS = {"delay_seconds": 10, "disk_percent": 80, "temp_c": 70, "node_temp_c": 80, "disk_temp_c": 55, "ram_percent": 80, "ram_minutes": 5,
            "cpu_percent": 90, "cpu_minutes": 10, **notify.ENGINE_DEFAULTS}
HYSTERESIS = 3  # an open alert only clears once the value is this far below the limit


def settings(cfg):
    return {**DEFAULTS, **(cfg or {})}


def problems(snap, cfg, active=()):
    """All current problems as {key: message}. "active" are keys already reported (for hysteresis)."""
    c_ = settings(cfg)
    lang = TXT.get(c_.get("lang"), TXT["en"])
    ignore = set(c_.get("ignore") or [])
    off = set(c_["rules_off"] if c_.get("rules_off") is not None else notify.RULE_OFF_BY_DEFAULT)
    out = {}

    def on(rule):
        return rule not in off

    def over(key, value, limit):
        return value >= (limit - HYSTERESIS if key in active else limit)

    def load(name, key_name, cpu, mem_used, mem_total):
        if on("ram") and mem_total and over(f"ram:{key_name}", 100 * mem_used / mem_total, c_["ram_percent"]):
            out[f"ram:{key_name}"] = lang["ram"].format(n=name, p=round(100 * mem_used / mem_total),
                                                        l=c_["ram_percent"], m=c_["ram_minutes"])
        if on("cpu") and cpu is not None and over(f"cpu:{key_name}", cpu, c_["cpu_percent"]):
            out[f"cpu:{key_name}"] = lang["cpu"].format(n=name, p=round(cpu), l=c_["cpu_percent"], m=c_["cpu_minutes"])

    def disk(name, key_name, label, used, total):
        key = f"disk:{key_name}:{label}"
        if on("disk") and total and over(key, 100 * used / total, c_["disk_percent"]):
            out[key] = lang["disk"].format(n=name, d=label, p=round(100 * used / total), l=c_["disk_percent"])

    for h in snap.get("hosts") or []:
        n = h["name"]
        if n in ignore:
            continue
        if not h.get("online"):
            if on("host"):
                out[f"host:{n}"] = lang["host_off"].format(n=n)
            continue
        s = h.get("stats") or {}
        for c in (s.get("containers") or []) if on("container") else []:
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
        if on("temp") and s.get("temp") is not None and over(f"temp:{n}", s["temp"], c_["temp_c"]):
            out[f"temp:{n}"] = lang["temp"].format(n=n, t=round(s["temp"]), l=c_["temp_c"])
        if on("undervoltage") and s.get("undervoltage"):
            out[f"volt:{n}"] = lang["volt"].format(n=n)
    for d in snap.get("devices") or []:  # Geräte ohne Agent (aus dem Einrichtungsassistenten): nur an/aus
        if on("host") and d["name"] not in ignore and not d.get("online"):
            out[f"host:{d['name']}"] = lang["host_off"].format(n=d["name"])
    for node in snap.get("proxmox") or []:
        name = node.get("label") or node["name"]
        if node["name"] in ignore or name in ignore:
            continue
        if not node.get("online"):
            if on("node"):
                out[f"node:{node['name']}"] = lang["node_off"].format(n=name)
            continue
        key = "pve/" + node["name"]
        sens = node.get("sensors") or {}
        if on("node_temp") and sens.get("cpu_temp") is not None and over(f"temp:{key}", sens["cpu_temp"], c_["node_temp_c"]):
            out[f"temp:{key}"] = lang["temp"].format(n=name, t=round(sens["cpu_temp"]), l=c_["node_temp_c"])
        for d in sens.get("disks") or []:
            smart_on = on("smart")
            base, dn = f"smart:{key}:{d['disk']}", f"{d.get('model') or d['disk']} ({d['disk']})"
            if d["disk"] in ignore:
                continue
            if smart_on and d.get("passed") is False:
                out[base + ":health"] = lang["smart_fail"].format(n=dn)
            bad = (d.get("reallocated") or 0) + (d.get("pending") or 0) + (d.get("uncorrectable") or 0)
            if smart_on and bad:
                out[base + ":sectors"] = lang["smart_sectors"].format(n=dn, c=bad)
            if smart_on and d.get("life_left") is not None and d["life_left"] <= c_["smart_wear_percent"]:
                out[base + ":wear"] = lang["smart_wear"].format(n=dn, p=d["life_left"])
            if smart_on and (d.get("tests") or [{}])[0].get("passed") is False:
                out[base + ":test"] = lang["smart_test_fail"].format(n=dn)
            limit = c_["disk_temp_c"] + (15 if d.get("kind") == "nvme" else 0)
            if on("disk_temp") and d.get("temp") is not None and over(base + ":temp", d["temp"], limit):
                out[base + ":temp"] = lang["temp"].format(n=dn, t=d["temp"], l=limit)
        load(name, key, node.get("cpu"), node.get("mem_used", 0), node.get("mem_total", 0))
        for st in node.get("storage") or []:
            disk(name, key, st["name"], st.get("used", 0), st.get("total", 0))
    for svc in (snap.get("services") or []) if on("service") else []:
        if not svc.get("up") and svc["name"] not in ignore:
            out[f"svc:{svc['name']}"] = lang["svc"].format(n=svc["name"])
    for p in (snap.get("pings") or []) if on("ping") else []:       # Ping-Überwachung (Einstellungen > Benachrichtigungen)
        if p["name"] in ignore:
            continue
        if p.get("up") is False:
            out[f"ping:{p['name']}"] = lang["ping_down"].format(n=p["name"], a=p["address"], f=p["need"])
        elif p.get("slow"):
            out[f"pinglat:{p['name']}"] = lang["ping_slow"].format(n=p["name"], a=p["address"], ms=round(p["ms"]), l=p["limit"])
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
        self.icmp = {}        # host -> [(Zeit, Zähler eingehender Pings)] der letzten 60 s
        self.icmp_alert = {}  # host -> wann zuletzt gemeldet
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
        off = set(cfg["rules_off"] if cfg.get("rules_off") is not None else notify.RULE_OFF_BY_DEFAULT)
        out = {}
        machines = [(h["name"], h["name"], (h.get("stats") or {}).get("uptime")) for h in snap.get("hosts") or [] if h.get("online")]
        machines += [("pve/" + n["name"], n.get("label") or n["name"], n.get("uptime"))
                     for n in snap.get("proxmox") or [] if n.get("online")]
        for key, name, up in machines:
            if up is None:
                continue
            if up + 60 < self.uptime.get(key, 0) and name not in ignore and "reboot" not in off:
                self.queue.append(lang["reboot"].format(n=name))
            self.uptime[key] = up
        for node in snap.get("proxmox") or []:
            for g in node.get("guests") or []:
                key = f"guest:{node['name']}:{g['vmid']}"
                if g.get("status") == "running":
                    self.running[key] = True
                elif g.get("name") in ignore or "guest" in off:
                    continue
                elif self.running.get(key) and (g.get("status") != "unknown" or key in self.sent):
                    kind = "LXC" if g.get("type") == "lxc" else "VM"
                    out[key] = self.sent.get(key) or lang["guest"].format(k=kind, n=g.get("name"), s=g.get("status"))
        return out

    def _incoming(self, snap, c_, lang, t):
        """Wie oft wurde ein Rechner in der letzten Minute angepingt? (Zähler InEchos der Agents; die Quelle kennt der Kernel nicht.)"""
        ignore = set(c_.get("ignore") or [])
        for h in snap.get("hosts") or []:
            n, cnt = h["name"], (h.get("stats") or {}).get("icmp_in")
            if not h.get("online") or cnt is None or n in ignore:
                continue
            win = self.icmp.setdefault(n, [])
            if win and cnt < win[-1][1]:
                win.clear()                       # Zähler zurückgesetzt (Neustart)
            win.append((t, cnt))
            while len(win) > 2 and t - win[1][0] >= 60:
                win.pop(0)
            seen, n_pings = t - win[0][0], cnt - win[0][1]
            if (n_pings >= c_["incoming_ping_count"] and seen > 0
                    and t - self.icmp_alert.get(n, 0) >= c_["incoming_ping_cooldown_min"] * 60):
                self.icmp_alert[n] = t
                self.queue.append(lang["ping_in"].format(n=n, c=n_pings, r=round(n_pings / seen * 60), s=round(seen)))

    async def check(self, snap, cfg, events=()):
        cfg = cfg or {}
        if not notify.configured(cfg):
            return
        if not self.loaded:
            self._load()
        c_ = settings(cfg)
        lang = TXT.get(c_.get("lang"), TXT["en"])
        off = set(c_["rules_off"] if c_.get("rules_off") is not None else notify.RULE_OFF_BY_DEFAULT)
        t = time.time()
        known = (len(self.running), sorted(self.uptime))
        now = problems(snap, cfg, active=set(self.sent))
        now.update(self._restarts_and_guests(snap, c_, lang))
        if "locked" not in off:
            self.queue += [lang["locked"].format(ip=ip) for ip in events]
        if "incoming_ping" in off:
            self.icmp.clear()
        else:
            self._incoming(snap, c_, lang, t)
        for node in snap.get("proxmox") or []:
            for d in (node.get("sensors") or {}).get("disks") or []:
                key = f"{node['name']}:{d['disk']}"
                if d.get("running"):
                    self.testing.add(key)
                elif key in self.testing and not d.get("standby"):
                    self.testing.discard(key)
                    last = (d.get("tests") or [{}])[0]
                    if "selftest" not in off:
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
                if "resolved" in off:               # "Behoben"-Meldungen abgeschaltet: still abhaken
                    del self.sent[k]
                    changed = True
                elif await send(cfg, lang["resolved"], msg, "white_check_mark"):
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
        return {**{n: notify.channel_ready(cfg, n) for n in notify.CHANNELS},
                **{k: c_[k] for k in DEFAULTS},
                "open": list(self.sent.values()), "log": list(reversed(self.log[-10:]))}


async def send(cfg, title, msg, tag, high=False):
    """Push über alle eingerichteten Kanäle (ntfy, Pushover, E-Mail, Webhook). True, wenn mindestens einer die Meldung angenommen hat."""
    return any(err is None for err in (await notify.deliver(cfg, title, msg, tag, high)).values())


async def test(cfg):
    lang = TXT.get((cfg or {}).get("lang"), TXT["en"])
    return await send(cfg or {}, "Test", lang["test"], "tada")
