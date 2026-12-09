"""Energie: Wake-on-LAN, Neustart und Herunterfahren.

- Wake-on-LAN: MAC-Adresse wird automatisch ermittelt (IP aus Proxmox bzw. Agent -> ARP-Tabelle des Hosts,
  auf dem das Dashboard läuft) und in /data/settings.json gespeichert. Gesendet wird ein Magic Packet an die
  Broadcast-Adresse des passenden Netzes (Dashboard muss dafür im Host-Netz laufen: network_mode: host).
- Proxmox: Node neu starten/herunterfahren, VMs/LXCs starten/stoppen über die API. Dafür braucht der Token
  die Rechte Sys.PowerMgmt und VM.PowerMgmt (Rolle "DashboardPower", per Knopf einrichtbar).
- Lokaler Host bzw. Agent-Host: Signal an systemd (PID 1) für sauberen Neustart/Herunterfahren.
"""
import ipaddress
import json
import os
import re
import signal
import socket
import struct
import threading
import time

import httpx

from . import tlspin

SETTINGS_FILE = os.environ.get("SETTINGS_FILE", os.path.join(os.path.dirname(os.environ.get("AUTH_FILE", "/data/auth.json")), "settings.json"))
HOST_PROC = "/host/proc" if os.path.isdir("/host/proc") else "/proc"
POWER_ROLE = "DashboardPower"
POWER_PRIVS = "Sys.PowerMgmt VM.PowerMgmt"
MAC_RE = re.compile(r"^([0-9a-f]{2}:){5}[0-9a-f]{2}$")

_lock = threading.Lock()


# ---------------------------------------------------------------- Einstellungen (vom Dashboard verwaltet)
def load_settings():
    try:
        with open(SETTINGS_FILE) as f:
            return json.load(f)
    except (FileNotFoundError, ValueError):
        return {}


def save_settings(data):
    with _lock:
        os.makedirs(os.path.dirname(SETTINGS_FILE) or ".", exist_ok=True)
        tmp = SETTINGS_FILE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(data, f, indent=1)
        os.replace(tmp, SETTINGS_FILE)


def wol_entry(machine_id):
    return (load_settings().get("wol") or {}).get(machine_id)


def set_wol_entry(machine_id, entry):
    s = load_settings()
    s.setdefault("wol", {})
    if entry:
        s["wol"][machine_id] = entry
    else:
        s["wol"].pop(machine_id, None)
    save_settings(s)


# ---------------------------------------------------------------- Netz: Routen, ARP, Magic Packet
def _routes():
    """IPv4-Routen des Hosts: [(netz, maske, iface)] aus /proc/<1>/net/route."""
    out = []
    try:
        lines = open(f"{HOST_PROC}/1/net/route").read().splitlines()[1:]
    except OSError:
        return out
    for line in lines:
        f = line.split()
        if len(f) < 8:
            continue
        net = socket.inet_ntoa(struct.pack("<I", int(f[1], 16)))
        mask = socket.inet_ntoa(struct.pack("<I", int(f[7], 16)))
        if mask == "0.0.0.0":  # nosec B104
            continue
        out.append((ipaddress.ip_network(f"{net}/{mask}", strict=False), f[0]))
    return out


def broadcast_for(ip):
    a = ipaddress.ip_address(ip)
    for net, _iface in sorted(_routes(), key=lambda r: -r[0].prefixlen):
        if a in net:
            return str(net.broadcast_address)
    return None


def arp_lookup(ip):
    try:
        lines = open(f"{HOST_PROC}/1/net/arp").read().splitlines()[1:]
    except OSError:
        return None
    for line in lines:
        f = line.split()
        if len(f) >= 4 and f[0] == ip and f[3] != "00:00:00:00:00:00" and MAC_RE.match(f[3].lower()):
            return f[3].lower()
    return None


def _poke(ip):
    """Einmal ansprechen, damit der Host die MAC per ARP lernt."""
    for port in (8006, 22, 80, 443):
        try:
            with socket.create_connection((ip, port), timeout=0.8):
                return
        except OSError:
            pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.sendto(b"\0", (ip, 9))
    except OSError:
        pass


def detect_mac(ip):
    if not ip:
        raise ValueError("Keine IP-Adresse im Heimnetz bekannt.")
    if ipaddress.ip_address(ip) in ipaddress.ip_network("100.64.0.0/10"):
        raise ValueError(f"{ip} ist eine Tailscale-Adresse. Wake-on-LAN braucht die Adresse aus dem Heimnetz: "
                         "das Gerät in der Einrichtung bearbeiten und die Heimnetz-IP eintragen.")
    if not broadcast_for(ip):
        raise ValueError(f"{ip} liegt nicht in einem Netz, an dem dieser Host hängt (Wake-on-LAN geht nur im selben Netz).")
    mac = arp_lookup(ip)
    if not mac:
        _poke(ip)
        for _ in range(10):
            time.sleep(0.2)
            mac = arp_lookup(ip)
            if mac:
                break
    if not mac:
        raise LookupError(f"Keine MAC-Adresse für {ip} gefunden. Ist die Maschine gerade an?")
    return {"mac": mac, "ip": ip, "broadcast": broadcast_for(ip), "detected": int(time.time())}


def send_wol(mac, broadcast=None):
    mac = mac.lower().replace("-", ":")
    if not MAC_RE.match(mac):
        raise ValueError("ungültige MAC-Adresse")
    packet = b"\xff" * 6 + bytes.fromhex(mac.replace(":", "")) * 16
    targets = {t for t in (broadcast, "255.255.255.255") if t}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        for _ in range(3):
            for tgt in targets:
                for port in (9, 7):
                    s.sendto(packet, (tgt, port))
            time.sleep(0.1)
    return {"ok": True, "sent_to": sorted(targets)}


# ---------------------------------------------------------------- Lokaler Host: systemd
def host_power(action):
    """Neustart/Herunterfahren dieses Hosts. Läuft über den Helfer (nur der darf Signale an systemd schicken)."""
    from . import hoststats
    if hoststats.use_helper() or (os.path.exists(hoststats.HELPER_SOCK) and os.getuid() != 0):
        if action not in ("reboot", "shutdown"):
            raise ValueError("unbekannte Aktion")
        try:
            return hoststats.helper_call("POST", f"/power/{action}", timeout=20)
        except PermissionError as e:
            raise RuntimeError(str(e))
        except LookupError as e:
            raise RuntimeError(str(e))
    return host_power_direct(action)


def host_power_direct(action):
    """Sauberer Neustart/Herunterfahren über systemd (PID 1 im Host, braucht pid: host und root)."""
    sig = {"reboot": signal.SIGRTMIN + 5, "shutdown": signal.SIGRTMIN + 4}.get(action)
    if sig is None:
        raise ValueError("unbekannte Aktion")
    comm = open(f"{HOST_PROC}/1/comm").read().strip() if os.path.exists(f"{HOST_PROC}/1/comm") else ""
    if comm != "systemd":
        raise RuntimeError(f"PID 1 ist '{comm or '?'}', nicht systemd. Läuft der Container mit pid: host?")
    os.kill(1, sig)
    return {"ok": True, "action": action}


# ---------------------------------------------------------------- Proxmox
async def _pve_client(pve, auth_headers=None, **kw):
    """Client für die Proxmox-API. Selbstsigniertes Zertifikat (verify_ssl: false): beim ersten Mal gemerkt."""
    headers = {"Authorization": f"PVEAPIToken={pve['token_id']}={pve['token_secret']}"} if auth_headers is None else auth_headers
    return tlspin.PinnedClient(pve["url"], await tlspin.proxmox_verify(pve), base_url=pve["url"].rstrip("/") + "/api2/json",
                               headers=headers, timeout=20, **kw)


def _pve_error(r):
    try:
        d = r.json()
        msg = d.get("message") or json.dumps(d.get("errors") or d)
    except ValueError:
        msg = r.text
    return f"Proxmox: HTTP {r.status_code} {msg.strip()}"


_NODE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]{0,62}$")


def _node(node):
    if not _NODE_RE.match(str(node)):
        raise ValueError("Ungültiger Proxmox-Node-Name.")
    return node


async def pve_lan_ip(pve, node):
    node = _node(node)
    """Heimnetz-IP des Nodes: Interface mit Gateway (meist vmbr0)."""
    async with await _pve_client(pve) as c:
        r = await c.get(f"/nodes/{node}/network")
        if r.status_code >= 400:
            raise RuntimeError(_pve_error(r))
        ifaces = r.json()["data"]
    cands = [i for i in ifaces if i.get("address") and i.get("active", 1)]
    cands.sort(key=lambda i: (not i.get("gateway"), i.get("type") != "bridge", i.get("iface", "")))
    return cands[0]["address"] if cands else None


async def pve_permissions(pve):
    """Welche Energie-Rechte hat der Token? {"node": bool, "vm": bool}"""
    async with await _pve_client(pve) as c:
        r = await c.get("/access/permissions", params={"path": "/"})
        if r.status_code >= 400:
            raise RuntimeError(_pve_error(r))
        perms = (r.json()["data"] or {}).get("/", {})
    return {"node": bool(perms.get("Sys.PowerMgmt")), "vm": bool(perms.get("VM.PowerMgmt"))}


async def pve_node_power(pve, node, action):
    node = _node(node)
    cmd = {"reboot": "reboot", "shutdown": "shutdown"}.get(action)
    if not cmd:
        raise ValueError("unbekannte Aktion")
    async with await _pve_client(pve) as c:
        r = await c.post(f"/nodes/{node}/status", data={"command": cmd})
    if r.status_code >= 400:
        raise RuntimeError(_pve_error(r))
    return {"ok": True}


async def pve_guest_power(pve, node, kind, vmid, action):
    node = _node(node)
    if action not in ("start", "shutdown", "reboot", "stop"):
        raise ValueError("unbekannte Aktion")
    path = "qemu" if kind == "vm" else "lxc"
    async with await _pve_client(pve) as c:
        r = await c.post(f"/nodes/{node}/{path}/{int(vmid)}/status/{action}")
    if r.status_code >= 400:
        raise RuntimeError(_pve_error(r))
    return {"ok": True, "task": r.json().get("data")}


async def pve_setup_power_role(pve, username, password, otp=""):
    """Legt mit einem Admin-Login (wird nicht gespeichert) die Rolle DashboardPower an und gibt sie dem Token-Benutzer."""
    user = pve["token_id"].split("!")[0]
    if "@" not in username:
        username += "@pam"
    async with await _pve_client(pve, auth_headers={}) as c:   # Admin-Passwort nur an das gemerkte Zertifikat
        form = {"username": username, "password": password}
        if otp:
            form["otp"] = otp
        r = await c.post("/access/ticket", data=form)
        if r.status_code >= 400:
            raise PermissionError("Proxmox-Anmeldung fehlgeschlagen (Benutzer, Passwort oder Code falsch).")
        d = r.json()["data"]
        if d.get("NeedTFA"):
            raise PermissionError("Dieses Proxmox-Konto nutzt Zwei-Faktor: bitte auch den Code eingeben.")
        hdr = {"CSRFPreventionToken": d["CSRFPreventionToken"], "Cookie": f"PVEAuthCookie={d['ticket']}"}
        r = await c.get("/access/roles", headers=hdr)
        exists = r.status_code < 400 and any(x.get("roleid") == POWER_ROLE for x in r.json().get("data", []))
        if exists:
            r = await c.put(f"/access/roles/{POWER_ROLE}", data={"privs": POWER_PRIVS}, headers=hdr)
        else:
            r = await c.post("/access/roles", data={"roleid": POWER_ROLE, "privs": POWER_PRIVS}, headers=hdr)
        if r.status_code >= 400:
            raise RuntimeError(_pve_error(r))
        acl = {"path": "/", "roles": POWER_ROLE, "users": user, "propagate": 1}
        r = await c.put("/access/acl", data=acl, headers=hdr)
        if r.status_code >= 400:
            raise RuntimeError(_pve_error(r))
        # Token mit Privilege Separation braucht die Rolle zusätzlich selbst
        r = await c.put("/access/acl", data={"path": "/", "roles": POWER_ROLE, "tokens": pve["token_id"], "propagate": 1}, headers=hdr)
    return {"ok": True, "role": POWER_ROLE, "user": user}
