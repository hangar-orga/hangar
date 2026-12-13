"""Benachrichtigungen, die man im Dashboard einstellt: Kanäle, Regeln mit Grenzwerten und Ping-Überwachung.

Gespeichert wird in data/setup.json unter "notify". effective() macht daraus die flache alerts-Config, die
alerts.py (die Alarm-Engine) schon immer liest. Werte aus config.yml bleiben der Unterbau: was im Dashboard
gespeichert ist, überschreibt sie Schlüssel für Schlüssel. Geheimnisse (Tokens, Passwörter, Themen) verlassen
den Server nie wieder: die Oberfläche bekommt nur "gesetzt: ja/nein" und die letzten vier Zeichen.
"""
import asyncio
import errno
import ipaddress
import logging
import os
import re
import smtplib
import socket
import ssl
import struct
import time
from email.message import EmailMessage
from urllib.parse import urlsplit

import httpx

log = logging.getLogger("hangar.notify")

CHANNELS = ("ntfy", "pushover", "email", "webhook")
# Felder je Kanal: (Schlüssel, geheim?)
FIELDS = {
    "ntfy": (("url", True), ("token", True)),
    "pushover": (("token", True), ("user", True)),
    "email": (("host", False), ("port", False), ("security", False), ("user", False), ("password", True),
              ("from", False), ("to", False)),
    "webhook": (("url", True),),
}
LEVELS = ("all", "high")          # "high": nur wichtige Meldungen (Ausfälle, Defekte), keine Hinweise
SECURITIES = ("starttls", "ssl", "none")

# id -> {Parametername: (Engine-Schlüssel, Standard, Minimum, Maximum)}; "on" ist immer dabei
RULE_DEFS = {
    "host": {}, "node": {}, "service": {}, "container": {}, "guest": {},
    "disk": {"limit": ("disk_percent", 80, 1, 99)},
    "temp": {"limit": ("temp_c", 70, 20, 120)},
    "node_temp": {"limit": ("node_temp_c", 80, 20, 120)},
    "disk_temp": {"limit": ("disk_temp_c", 55, 20, 100)},
    "ram": {"limit": ("ram_percent", 80, 1, 99), "minutes": ("ram_minutes", 5, 0, 1440)},
    "cpu": {"limit": ("cpu_percent", 90, 1, 100), "minutes": ("cpu_minutes", 10, 0, 1440)},
    "smart": {"wear": ("smart_wear_percent", 10, 1, 50)},
    "undervoltage": {}, "reboot": {}, "locked": {}, "selftest": {}, "resolved": {},
    "ping": {},
    "incoming_ping": {"count": ("incoming_ping_count", 5, 1, 100000), "cooldown": ("incoming_ping_cooldown_min", 10, 1, 1440)},
}
RULE_OFF_BY_DEFAULT = ("incoming_ping",)    # sonst melden schon Hangars eigene Ping-Checks
ENGINE_DEFAULTS = {eng: d for p in RULE_DEFS.values() for (eng, d, _, _) in p.values()}

HOST_RE = re.compile(r"^[A-Za-z0-9]([A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")
MAIL_RE = re.compile(r"^[^\s@<>,;\"']{1,64}@[A-Za-z0-9]([A-Za-z0-9.-]{0,251}[A-Za-z0-9])?$")
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,39}$")
MAX_TARGETS = 30


# ---------------------------------------------------------------- Eingaben prüfen und speichern
def _obj(x, what="Eingabe"):
    """Ein Objekt (dict) oder nichts. Alles andere ist eine ungültige Eingabe (400 statt Absturz)."""
    if x is None:
        return {}
    if not isinstance(x, dict):
        raise ValueError(f"{what}: ungültiges Format.")
    return x


def _int(v, lo, hi, what):
    try:
        n = int(float(v))
    except (TypeError, ValueError):
        raise ValueError(f"{what}: bitte eine Zahl eingeben.")
    if not lo <= n <= hi:
        raise ValueError(f"{what}: erlaubt sind {lo} bis {hi}.")
    return n


def _text(v, what, maxlen=300, allow_empty=True):
    s = (v or "").strip() if isinstance(v, str) else ""
    if len(s) > maxlen or any(ord(c) < 32 for c in s):
        raise ValueError(f"{what}: ungültige Zeichen oder zu lang.")
    if not s and not allow_empty:
        raise ValueError(f"{what}: darf nicht leer sein.")
    return s


def reject_internal_target(host, what="Adresse"):
    """Kein Loopback/Link-Local (z. B. 127.0.0.1, 169.254.169.254) als Ziel für ausgehende Benachrichtigungen:
    sonst könnte, wer einen Kanal einrichtet, den Server zwingen, sich selbst oder interne Dienste anzusprechen
    (SSRF). Private Heimnetz-Adressen bleiben erlaubt (eigener ntfy-/Webhook-Server im LAN ist ein echter Fall)."""
    if not host:
        return
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
    except ValueError:
        try:
            infos = socket.getaddrinfo(host, None)
        except (socket.gaierror, UnicodeError):
            return  # unauflösbar: scheitert ohnehin beim Versand, nichts zu verbieten
        ips = [ipaddress.ip_address(info[4][0]) for info in infos]
    else:
        ips = [ip]
    for ip in ips:
        if ip.is_loopback or ip.is_link_local or ip.is_unspecified:
            raise ValueError(f"{what}: Diese Adresse zeigt auf das Gerät selbst oder sein eigenes Netzwerk-"
                             f"Interface, das ist für Benachrichtigungsziele nicht erlaubt.")


def _url(v, what):
    s = _text(v, what, 500)
    if s and not re.match(r"^https?://[^\s]+$", s):
        raise ValueError(f"{what}: muss mit http:// oder https:// beginnen.")
    if s:
        reject_internal_target(urlsplit(s).hostname, what)
    return s


def valid_address(a):
    """Hostname oder IP-Adresse (nie etwas, das ein Programm als Option lesen könnte)."""
    if not isinstance(a, str) or not a or len(a) > 253:
        return False
    try:
        ipaddress.ip_address(a)
        return True
    except ValueError:
        return bool(HOST_RE.match(a))


def validate(body, old):
    """Eingabe aus dem Dashboard -> neuer gespeicherter Zustand. Leere Geheimnisfelder behalten den alten Wert."""
    old = old or {}
    body = _obj(body)
    out = {"channels": {}, "rules": {}}
    channels_in = _obj(body.get("channels"), "Kanäle")
    for name in CHANNELS:
        src = channels_in.get(name)
        prev = (old.get("channels") or {}).get(name) or {}
        if src is None:
            if name in (old.get("channels") or {}):
                out["channels"][name] = prev
            continue
        src = _obj(src, name)
        c = {"on": bool(src.get("on")), "level": src.get("level") if src.get("level") in LEVELS else "all"}
        for key, secret in FIELDS[name]:
            raw = src.get(key)
            if key == "port":
                c[key] = _int(raw if raw not in (None, "") else prev.get(key, 587), 1, 65535, "E-Mail-Port")
            elif key == "security":
                c[key] = raw if raw in SECURITIES else prev.get(key, "starttls")
            elif key == "url":
                c[key] = _url(raw, "Adresse") or (prev.get(key, "") if secret and raw in (None, "") else "")
            elif secret:
                c[key] = _text(raw, key) or prev.get(key, "")
            elif key in ("from", "to"):
                c[key] = _text(raw, "E-Mail-Adresse", 400)
            else:
                c[key] = _text(raw, key, 253)
        if name == "email":
            for fld in ("from",):
                if c[fld] and not MAIL_RE.match(c[fld]):
                    raise ValueError("Absender: keine gültige E-Mail-Adresse.")
            to = [x.strip() for x in c["to"].split(",") if x.strip()]
            if len(to) > 5 or any(not MAIL_RE.match(x) for x in to):
                raise ValueError("Empfänger: bis zu 5 gültige E-Mail-Adressen, mit Komma getrennt.")
            c["to"] = ", ".join(to)
            if c["host"] and not valid_address(c["host"]):
                raise ValueError("E-Mail-Server: kein gültiger Servername.")
            if c["host"]:
                reject_internal_target(c["host"], "E-Mail-Server")
        if c["on"]:
            _need(name, c)
        out["channels"][name] = c
    rules = _obj(body.get("rules"), "Regeln")
    for rid, params in RULE_DEFS.items():
        r = rules.get(rid)
        if r is None:
            if rid in (old.get("rules") or {}):
                out["rules"][rid] = old["rules"][rid]
            continue
        r = _obj(r, rid)
        entry = {"on": bool(r.get("on"))}
        for p, (_, default, lo, hi) in params.items():
            entry[p] = _int(r.get(p, default), lo, hi, f"{rid}/{p}")
        out["rules"][rid] = entry
    out["delay_seconds"] = _int(body.get("delay_seconds", old.get("delay_seconds", 10)), 0, 3600, "Verzögerung")
    out["lang"] = body.get("lang") if body.get("lang") in ("de", "en") else old.get("lang", "de")
    ignore = body.get("ignore", old.get("ignore", []))
    if not isinstance(ignore, list) or len(ignore) > 50:
        raise ValueError("Ausnahmen: höchstens 50 Namen.")
    out["ignore"] = [_text(x, "Ausnahme", 60, allow_empty=False) for x in ignore]
    targets = _obj(body.get("ping"), "Ping").get("targets", (old.get("ping") or {}).get("targets", []))
    if not isinstance(targets, list) or len(targets) > MAX_TARGETS:
        raise ValueError(f"Ping-Ziele: höchstens {MAX_TARGETS}.")
    seen, clean = set(), []
    for tg in targets:
        tg = tg if isinstance(tg, dict) else {}
        name = _text(tg.get("name"), "Ping-Name", 40, allow_empty=False)
        if not NAME_RE.match(name) or name.lower() in seen:
            raise ValueError(f"Ping-Name „{name}“: 1–40 Zeichen (Buchstaben, Ziffern, Leerzeichen, . _ -), jeder Name nur einmal.")
        seen.add(name.lower())
        addr = _text(tg.get("address"), "Ping-Adresse", 253, allow_empty=False)
        if not valid_address(addr):
            raise ValueError(f"Ping-Adresse „{addr}“: bitte Hostname oder IP-Adresse.")
        clean.append({"name": name, "address": addr, "fails": _int(tg.get("fails", 3), 1, 100, "Fehlversuche"),
                      "interval": _int(tg.get("interval", 30), 5, 3600, "Intervall"),
                      "latency_ms": _int(tg.get("latency_ms", 0), 0, 60000, "Latenz-Grenze")})
    out["ping"] = {"targets": clean}
    return out


def _need(name, c):
    """Ein eingeschalteter Kanal braucht seine Pflichtangaben."""
    missing = {"ntfy": [] if c.get("url") else ["Adresse mit Thema"],
               "pushover": [x for x, k in (("App-Token", "token"), ("User Key", "user")) if not c.get(k)],
               "email": [x for x, k in (("Server", "host"), ("Absender", "from"), ("Empfänger", "to")) if not c.get(k)],
               "webhook": [] if c.get("url") else ["Adresse"]}[name]
    if missing:
        raise ValueError(f"{name}: es fehlt noch {', '.join(missing)}.")


def public(notify, base=None):
    """Was die Oberfläche sehen darf: alles außer den Geheimnissen (nur gesetzt ja/nein und die letzten 4 Zeichen)."""
    nf = notify or {}
    eff = effective(base or {}, nf)
    chans = {}
    for name in CHANNELS:
        saved = (nf.get("channels") or {}).get(name)
        c = saved if saved is not None else _channel_from_flat(name, base or {})
        view = {"on": bool(c.get("on")), "level": c.get("level", "all"), "from_config": saved is None and bool(c.get("on"))}
        for key, secret in FIELDS[name]:
            v = c.get(key, "")
            if secret:
                view[key + "_set"] = bool(v)
                # Adressen mit Thema/Schlüssel verraten nur den Server, Tokens die letzten 4 Zeichen
                view[key + "_hint"] = ("" if not v else (urlsplit(str(v)).netloc or "…") if key == "url" else "…" + str(v)[-4:])
            else:
                view[key] = v if v != "" else ({"port": 587, "security": "starttls"}.get(key, ""))
        chans[name] = view
    rules = {}
    for rid, params in RULE_DEFS.items():
        saved = (nf.get("rules") or {}).get(rid) or {}
        r = {"on": rid not in eff["rules_off"]}
        for p, (eng, default, _, _) in params.items():
            r[p] = saved.get(p, (base or {}).get(eng, default))
        rules[rid] = r
    return {"channels": chans, "rules": rules, "delay_seconds": nf.get("delay_seconds", (base or {}).get("delay_seconds", 10)),
            "lang": nf.get("lang", (base or {}).get("lang", "de")), "ignore": nf.get("ignore", (base or {}).get("ignore", [])),
            "ping": {"targets": (nf.get("ping") or {}).get("targets", [])}}


def _channel_from_flat(name, flat):
    """Kanal, wie er in config.yml (flach) steht, als Kanal-Eintrag."""
    if name == "ntfy":
        return {"on": bool(flat.get("ntfy")), "url": flat.get("ntfy", ""), "token": flat.get("ntfy_token", "")}
    if name == "pushover":
        return {"on": bool(flat.get("pushover_token") and flat.get("pushover_user")), "token": flat.get("pushover_token", ""),
                "user": flat.get("pushover_user", "")}
    if name == "email":
        e = flat.get("email") or {}
        return {"on": bool(e.get("host")), **e}
    return {"on": bool(flat.get("webhook")), "url": flat.get("webhook", "")}


# ---------------------------------------------------------------- aus Einstellungen die Engine-Config machen
def effective(base, nf):
    """config.yml-alerts (flach) + im Dashboard gespeicherte Einstellungen -> flache Config für alerts.py."""
    out = dict(base or {})
    nf = nf or {}
    levels = {}
    for name in CHANNELS:
        c = (nf.get("channels") or {}).get(name)
        if c is None:
            continue
        for k in {"ntfy": ("ntfy", "ntfy_token"), "pushover": ("pushover_token", "pushover_user"),
                  "email": ("email",), "webhook": ("webhook",)}[name]:
            out.pop(k, None)
        if not c.get("on"):
            continue
        if name == "ntfy":
            out["ntfy"] = c["url"]
            if c.get("token"):
                out["ntfy_token"] = c["token"]
        elif name == "pushover":
            out["pushover_token"], out["pushover_user"] = c["token"], c["user"]
        elif name == "email":
            out["email"] = {k: c.get(k) for k in ("host", "port", "security", "user", "password", "from", "to")}
        else:
            out["webhook"] = c["url"]
        levels[name] = c.get("level", "all")
    out["levels"] = levels
    off = []
    for rid, params in RULE_DEFS.items():
        r = (nf.get("rules") or {}).get(rid)
        on = r["on"] if r else rid not in RULE_OFF_BY_DEFAULT
        if not on:
            off.append(rid)
        for p, (eng, default, _, _) in params.items():
            if r and p in r:
                out[eng] = r[p]
    out["rules_off"] = off
    for k in ("delay_seconds", "lang", "ignore"):
        if k in nf:
            out[k] = nf[k]
    out["ping_targets"] = list((nf.get("ping") or {}).get("targets") or [])
    return out


def configured(cfg):
    """Gibt es mindestens einen Kanal, über den etwas rausgehen kann?"""
    return any(channel_ready(cfg or {}, n) for n in CHANNELS)


def channel_ready(cfg, name):
    if name == "ntfy":
        return bool(cfg.get("ntfy"))
    if name == "pushover":
        return bool(cfg.get("pushover_token") and cfg.get("pushover_user"))
    if name == "email":
        e = cfg.get("email") or {}
        return bool(e.get("host") and e.get("from") and e.get("to"))
    return bool(cfg.get("webhook"))


# ---------------------------------------------------------------- Versand
def _clean(e):
    return re.sub(r"\s+", " ", str(e))[:200]


def _send_mail(e, subject, body):
    msg = EmailMessage()
    msg["Subject"] = subject.replace("\r", " ").replace("\n", " ")[:200]
    msg["From"] = e["from"]
    msg["To"] = e["to"]
    msg.set_content(body)
    host, port, mode = e["host"], int(e.get("port") or 587), e.get("security") or "starttls"
    ctx = ssl.create_default_context()
    if mode == "ssl":
        s = smtplib.SMTP_SSL(host, port, timeout=15, context=ctx)
    else:
        s = smtplib.SMTP(host, port, timeout=15)
    with s:
        if mode == "starttls":
            s.starttls(context=ctx)
        if e.get("user"):
            s.login(e["user"], e.get("password") or "")
        s.send_message(msg)


async def deliver(cfg, title, msg, tag, high=False, only=None):
    """Schickt über alle eingerichteten Kanäle. {Kanal: None bei Erfolg, sonst Fehlertext}; übersprungene fehlen."""
    results = {}
    levels = cfg.get("levels") or {}
    async with httpx.AsyncClient(timeout=10) as c:
        for name in CHANNELS:
            if only and name != only:
                continue
            if not channel_ready(cfg, name) or (levels.get(name) == "high" and not high and not only):
                continue
            try:
                if name == "ntfy":
                    # Titel als Query-Parameter: Header dürfen kein UTF-8 (Umlaute)
                    params = {"title": f"Hangar: {title}", "tags": tag, "priority": "high" if high else "default"}
                    headers = {"Authorization": f"Bearer {cfg['ntfy_token']}"} if cfg.get("ntfy_token") else {}
                    r = await c.post(cfg["ntfy"], content=msg.encode("utf-8"), params=params, headers=headers)
                elif name == "pushover":
                    r = await c.post("https://api.pushover.net/1/messages.json", data={
                        "token": cfg["pushover_token"], "user": cfg["pushover_user"],
                        "title": f"Hangar: {title}", "message": msg, "priority": 1 if high else 0})
                elif name == "webhook":
                    r = await c.post(cfg["webhook"], json={"title": f"Hangar: {title}", "message": msg,
                                                           "content": f"**Hangar: {title}** {msg}", "text": f"Hangar: {title} – {msg}"})
                else:
                    await asyncio.to_thread(_send_mail, cfg["email"], f"Hangar: {title}", msg)
                    results[name] = None
                    continue
                results[name] = None if r.status_code < 300 else f"HTTP {r.status_code}"
            except (httpx.HTTPError, OSError, smtplib.SMTPException, ssl.SSLError, ValueError) as e:
                log.warning("%s failed: %s", name, _clean(e))
                results[name] = _clean(e)
    return results


# ---------------------------------------------------------------- Ping
_ICMP_OK = None   # None = noch nicht probiert, False = geht in diesem Container nicht


def _checksum(data):
    if len(data) % 2:
        data += b"\0"
    s = sum(struct.unpack("!%dH" % (len(data) // 2), data))
    s = (s >> 16) + (s & 0xFFFF)
    s += s >> 16
    return ~s & 0xFFFF


async def icmp_ping(addr, timeout=2.0):
    """Ein echter ICMP-Ping ohne Root (unprivilegierter Socket). Millisekunden oder None; PermissionError, wenn der Kernel es nicht erlaubt."""
    loop = asyncio.get_running_loop()
    infos = await loop.getaddrinfo(addr, None, family=socket.AF_INET, type=socket.SOCK_DGRAM)
    ip = infos[0][4][0]
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_ICMP)
    s.setblocking(False)
    try:
        seq = int(time.time()) & 0xFFFF
        head = struct.pack("!BBHHH", 8, 0, 0, 0, seq)
        pkt = struct.pack("!BBHHH", 8, 0, _checksum(head + b"hangar"), 0, seq) + b"hangar"
        t0 = time.perf_counter()
        await loop.sock_sendto(s, pkt, (ip, 0))
        deadline = t0 + timeout
        while True:
            left = deadline - time.perf_counter()
            if left <= 0:
                return None
            try:
                data, _ = await asyncio.wait_for(loop.sock_recvfrom(s, 1024), left)
            except asyncio.TimeoutError:
                return None
            if data and data[0] >> 4 == 4:           # macOS/BSD liefern den IP-Kopf mit, Linux nicht
                data = data[(data[0] & 15) * 4:]
            if len(data) >= 8 and data[0] == 0 and struct.unpack("!H", data[6:8])[0] == seq:   # Echo Reply auf unseren Ping
                return round((time.perf_counter() - t0) * 1000, 1)
    finally:
        s.close()


async def tcp_ping(addr, timeout=2.0, ports=(443, 80, 22, 53)):
    """Rückfall ohne ICMP: wer eine Verbindung annimmt oder aktiv ablehnt, ist erreichbar."""
    for port in ports:
        t0 = time.perf_counter()
        try:
            _, w = await asyncio.wait_for(asyncio.open_connection(addr, port), timeout)
            w.close()
            return round((time.perf_counter() - t0) * 1000, 1)
        except ConnectionRefusedError:
            return round((time.perf_counter() - t0) * 1000, 1)
        except (asyncio.TimeoutError, OSError):
            continue
    return None


async def probe(addr):
    """-> (Millisekunden oder None, Methode)"""
    global _ICMP_OK
    if _ICMP_OK is not False:
        try:
            ms = await icmp_ping(addr)
            _ICMP_OK = True
            return ms, "icmp"
        except socket.gaierror:
            return None, "icmp"            # Name nicht auflösbar: nicht erreichbar
        except OSError as e:
            if isinstance(e, PermissionError) or e.errno in (errno.EACCES, errno.EPERM, errno.EPROTONOSUPPORT,
                                                              errno.EAFNOSUPPORT, errno.ENOPROTOOPT):
                _ICMP_OK = False           # kein ICMP erlaubt: ab jetzt TCP
            else:
                return None, "icmp"
    return await tcp_ping(addr), "tcp"


class PingMonitor:
    """Pingt die eingestellten Ziele im eigenen Takt. Ein Ziel gilt als weg, wenn die letzten N Pings alle fehlschlugen."""

    def __init__(self):
        self.state = {}

    async def update(self, targets):
        names = {t["name"] for t in targets}
        self.state = {k: v for k, v in self.state.items() if k in names}
        now = time.time()
        due = [t for t in targets if now - self.state.get(t["name"], {}).get("t", 0) >= t.get("interval", 30)]

        async def one(t):
            ms, method = await probe(t["address"])
            st = self.state.setdefault(t["name"], {"fails": 0, "up": None})
            st.update(t=time.time(), ms=ms, method=method)
            st["fails"] = 0 if ms is not None else st["fails"] + 1
            if ms is not None:
                st["up"] = True
            elif st["fails"] >= t.get("fails", 3):
                st["up"] = False
        await asyncio.gather(*(one(t) for t in due), return_exceptions=True)

    def snapshot(self, targets):
        out = []
        for t in targets:
            st = self.state.get(t["name"]) or {}
            lim = t.get("latency_ms") or 0
            out.append({"name": t["name"], "address": t["address"], "up": st.get("up"), "ms": st.get("ms"),
                        "fails": st.get("fails", 0), "method": st.get("method"), "need": t.get("fails", 3),
                        "slow": bool(lim and st.get("ms") and st["ms"] > lim), "limit": lim, "t": st.get("t")})
        return out


def icmp_echos(proc="/proc"):
    """Wie oft dieser Rechner seit dem Start angepingt wurde (Zähler InEchos aus /proc/net/snmp)."""
    try:
        with open(os.path.join(proc, "net/snmp")) as f:
            lines = [ln.split() for ln in f if ln.startswith("Icmp:")]
        head, vals = lines[0], lines[1]
        return int(vals[head.index("InEchos")])
    except (OSError, ValueError, IndexError):
        return None
