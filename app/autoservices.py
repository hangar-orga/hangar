"""Dienste automatisch erkennen und aktuell halten.

Statt services: von Hand in config.yml zu pflegen, leitet Hangar die Dienste aus dem ab, was es ohnehin weiß:
die Weboberflächen (offene Ports, die eine Webseite liefern) auf jedem Host mit Agent. Der Name kommt vom Container,
der den Port veröffentlicht, sonst vom Seitentitel. Neue Container erscheinen von selbst, entfernte verschwinden.
Gespeichert wird nichts in config.yml (die bleibt von Hand und gewinnt), nur die Einstellung und ausgeblendete
Einträge in setup.json ("services_auto": {"enabled", "hidden"}).
"""
from . import netinfo, setup


def settings():
    s = setup.load().get("services_auto") or {}
    return {"enabled": bool(s.get("enabled")), "hidden": [u for u in s.get("hidden") or [] if isinstance(u, str)][:500]}


def save(enabled=None, hide=None, unhide=None, reset=False):
    def apply(d):
        cur = d.setdefault("services_auto", {})
        if enabled is not None:
            cur["enabled"] = bool(enabled)
        hid = [] if reset else list(cur.get("hidden") or [])
        if hide and hide not in hid and len(hid) < 500:
            hid.append(hide)
        if unhide in hid:
            hid.remove(unhide)
        cur["hidden"] = hid
    setup.update(apply)


def _addr(stats):
    ips = stats.get("ips") or []
    for kind in ("lan", "tailscale"):
        for i in ips:
            if i.get("kind") == kind:
                return i["ip"]
    return None


def discover(hosts, configured, hidden=()):
    """hosts: Momentaufnahme der Hosts; configured: die Dienste aus config.yml. Gibt neue Dienste zurück (ohne up/ms)."""
    taken = set()
    for s in configured:
        taken.add(s["url"].rstrip("/"))
        try:
            h = netinfo.host_of(s["url"])
            from urllib.parse import urlsplit
            u = urlsplit(s["url"])
            taken.add((h, u.port or (443 if u.scheme == "https" else 80)))
        except ValueError:
            pass
    out, hid = [], set(hidden)
    for h in hosts:
        st = h.get("stats") if h.get("online") else None
        ip = _addr(st or {})
        if not st or not ip:
            continue
        names = {}
        protected = set()
        for c in st.get("containers") or []:
            ports = [p for p in c.get("web") or []] + [p.get("public") for p in c.get("ports") or [] if p.get("public")]
            for p in ports:
                (protected.add(p) if c.get("protected") else names.setdefault(p, c["name"]))
        for w in st.get("web") or []:
            port = w["port"]
            if port in protected:
                continue
            url = f"{w.get('scheme', 'http')}://{ip}:{port}"
            if url in hid or (ip, port) in taken or (h["name"].lower(), port) in taken or url in taken:
                continue
            out.append({"name": names.get(port) or w.get("title") or f"Port {port}", "url": url, "group": h["name"],
                        "host": h["name"], "auto": True})
    return out


def yaml_of(services):
    """services: als YAML-Block zum Einfügen in config.yml (wer sie festschreiben will)."""
    lines = ["services:"]
    for s in services:
        name = str(s["name"]).replace('"', "'")
        lines.append(f'  - {{ name: "{name}", url: {s["url"]}, group: "{s.get("group", "")}", host: "{s.get("host", "")}" }}'
                     if s.get("host") else f'  - {{ name: "{name}", url: {s["url"]} }}')
    return "\n".join(lines) + "\n"
