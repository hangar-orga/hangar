"""Einrichtungsassistent: Selbsttest des Hosts, Tailscale-Geräte, Netzwerk-Scan, Geräte hinzufügen und prüfen.

Gespeichert wird in SETUP_FILE (Standard /data/setup.json, Rechte 600). config.yml bleibt optional und hat bei
Überschneidungen immer Vorrang (Profis können alles weiter von Hand einstellen).

Sicherheit: Keine Eingabe aus dem Browser landet je in einer Shell. Über SSH laufen nur feste Skripte (per stdin),
externe Programme bekommen Argumentlisten mit Werten, die vom System selbst stammen (Netzwerke, Geräte).
Alle Prüfungen fangen ihre Fehler selbst ab und liefern einen Status statt einer Ausnahme.

Ergebnis einer Prüfung: {"state": "ok" | "partial" | "off" | "unknown", "code": "<Textbaustein>", "vars": {...}}.
Die Oberfläche übersetzt "code" (Deutsch/Englisch).
"""
import asyncio
from urllib.parse import urlsplit
import concurrent.futures
import ctypes
import errno
import fcntl
import glob
import hmac
import ipaddress
import json
import logging
import os
import platform
import re
import shlex
import shutil
import socket
import struct
import subprocess
import threading
import time
from urllib.parse import urlparse

import asyncssh
import httpx
from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel

from . import alerts, hoststats, notify, onboard, power, terminal, tlspin
from .auth import require_elevated

log = logging.getLogger("hangar.setup")

DATA_DIR = os.path.dirname(os.environ.get("AUTH_FILE", "/data/auth.json")) or "."
SETUP_FILE = os.environ.get("SETUP_FILE", os.path.join(DATA_DIR, "setup.json"))
TAILSCALE_SOCKET = os.environ.get("TAILSCALE_SOCKET", "/var/run/tailscale/tailscaled.sock")
MAX_DEVICES = 64
WIZARD_FEATURES = ("container_actions", "wol", "power_actions", "terminal", "updates")
LOCAL_ACTIONS = ("containers", "power", "updates")
# Unter Einstellungen > Funktionen abschaltbar (data/setup.json "modules"). Aus = nirgends zu sehen; Aktionen sind
# dann auch serverseitig gesperrt, auch wenn config.yml sie erlaubt. Einschalten geht nie über config.yml hinaus.
MODULES = ("container_actions", "wol", "power_actions", "terminal", "updates", "sensors", "smart", "energy", "network", "services")

_lock = threading.Lock()
_ALERTS_BASE = {}      # alerts aus config.yml bzw. dem Assistenten, vor den Dashboard-Einstellungen


# ---------------------------------------------------------------- Speicher
def load():
    try:
        with open(SETUP_FILE) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (FileNotFoundError, ValueError, OSError):
        return {}


def save(data):
    os.makedirs(os.path.dirname(SETUP_FILE) or ".", exist_ok=True)
    tmp = SETUP_FILE + ".tmp"
    with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, SETUP_FILE)


def update(fn):
    """Liest, ändert (fn bekommt das dict) und speichert in einem Rutsch."""
    with _lock:
        data = load()
        fn(data)
        save(data)
        return data


# ---------------------------------------------------------------- Prüfen der Eingaben
NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._-]{0,39}$")
LABEL_RE = re.compile(r"^(?!-)[A-Za-z0-9-]{1,63}(?<!-)$")
USER_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_.-]{0,31}$")
TOPIC_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
MAC_ANY_RE = re.compile(r"^[0-9a-f]{2}([:-]?)[0-9a-f]{2}(\1[0-9a-f]{2}){4}$")


def check_name(s):
    s = (s or "").strip()
    if not NAME_RE.match(s):
        raise ValueError("Name: 1–40 Zeichen, nur Buchstaben, Ziffern, Leerzeichen, Punkt, Minus und Unterstrich.")
    return s


def check_address(s):
    """IP-Adresse oder Hostname (RFC 1123). Gibt die normalisierte Form zurück."""
    s = (s or "").strip().rstrip(".")
    if not s:
        raise ValueError("Adresse fehlt.")
    try:
        ip = ipaddress.ip_address(s.strip("[]"))
    except ValueError:
        ip = None
    if ip is not None:
        if ip.is_unspecified or ip.is_multicast or (ip.version == 4 and str(ip) == "255.255.255.255"):
            raise ValueError("Diese IP-Adresse kann kein Gerät sein.")
        return str(ip)
    if len(s) > 253 or not all(LABEL_RE.match(p) for p in s.split(".")):
        raise ValueError("Ungültige Adresse: IP-Adresse oder Hostname (Buchstaben, Ziffern, Punkt, Minus).")
    return s.lower()


def check_mac(s):
    s = (s or "").strip().lower()
    if not s:
        return None
    if not MAC_ANY_RE.match(s):
        raise ValueError("Ungültige MAC-Adresse (Beispiel: a8:a1:59:12:34:56).")
    hexd = re.sub(r"[^0-9a-f]", "", s)
    mac = ":".join(hexd[i:i + 2] for i in range(0, 12, 2))
    if mac in ("00:00:00:00:00:00", "ff:ff:ff:ff:ff:ff") or int(hexd[:2], 16) & 1:
        raise ValueError("Ungültige MAC-Adresse (Beispiel: a8:a1:59:12:34:56).")
    return mac


def check_user(s):
    s = (s or "").strip()
    if not s:
        return None
    if not USER_RE.match(s):
        raise ValueError("Ungültiger SSH-Benutzer (Buchstaben, Ziffern, Punkt, Minus, Unterstrich).")
    return s


def check_port(p, default=22):
    try:
        p = int(p or default)
    except (TypeError, ValueError):
        raise ValueError("Ungültiger Port (1–65535).") from None
    if not 1 <= p <= 65535:
        raise ValueError("Ungültiger Port (1–65535).")
    return p


def check_url(s, what="Adresse"):
    s = (s or "").strip()
    if not s:
        return None
    u = urlparse(s)
    if u.scheme not in ("http", "https") or not u.hostname or u.username or u.password:
        raise ValueError(f"{what}: bitte eine Adresse mit http:// oder https:// angeben.")
    check_address(u.hostname)
    try:
        port = u.port
    except ValueError:
        raise ValueError(f"{what}: ungültiger Port.") from None
    return f"{u.scheme}://{u.hostname if ':' not in u.hostname else '[' + u.hostname + ']'}{f':{port}' if port else ''}{u.path.rstrip('/')}"


def ntfy_url(server, topic):
    server = check_url(server or "https://ntfy.sh", "ntfy-Server")
    notify.reject_internal_target(urlparse(server).hostname, "ntfy-Server")
    topic = (topic or "").strip()
    if not TOPIC_RE.match(topic):
        raise ValueError("Thema: 1–64 Zeichen, nur Buchstaben, Ziffern, Minus und Unterstrich.")
    return f"{server}/{topic}"


# ---------------------------------------------------------------- kleine Helfer
def res(state, code, **vars_):
    return {"state": state, "code": code, "vars": vars_}


def _safe(fn, *args):
    """Prüfung ausführen, Fehler nie nach außen werfen."""
    try:
        return fn(*args)
    except Exception as e:  # noqa: BLE001
        log.warning("Selbsttest %s: %r", fn.__name__, e)
        return res("unknown", "error", err=str(e)[:160])


def _run(args, timeout=10):
    """Externes Programm mit fester Argumentliste (nie über eine Shell)."""
    try:
        r = subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)
        return r.returncode, r.stdout, r.stderr
    except (OSError, subprocess.SubprocessError) as e:
        return None, "", str(e)


def _read(path):
    try:
        with open(path) as f:
            return f.read().strip("\x00\n ") or None
    except OSError:
        return None


def in_container():
    return os.path.exists("/.dockerenv") or os.path.isdir("/host/proc")


def _os_name():
    for p in (f"{hoststats.HOST_FS}/etc/os-release", "/etc/os-release"):
        txt = _read(p)
        if txt:
            m = re.search(r'^PRETTY_NAME="?([^"\n]*)"?', txt, re.M)
            if m:
                return m.group(1)
    return platform.system()


def default_iface():
    """Netzwerkkarte mit der Standardroute (aus Sicht des Hosts) und die physische Karte dahinter (bei Bridges)."""
    iface = None
    txt = _read(f"{hoststats.HOST_PROC}/1/net/route") or ""
    for line in txt.splitlines()[1:]:
        f = line.split()
        if len(f) > 7 and f[1] == "00000000" and f[7] == "00000000":
            iface = f[0]
            break
    if not iface:
        return None, None
    nic = iface
    brif = f"{hoststats.HOST_SYS}/class/net/{iface}/brif"
    if os.path.isdir(brif):
        for m in sorted(os.listdir(brif)):
            if os.path.exists(f"{hoststats.HOST_SYS}/class/net/{m}/device"):
                nic = m
                break
    return iface, nic


# ---------------------------------------------------------------- Selbsttest des eigenen Hosts
def check_smart():
    exe = shutil.which("smartctl")
    if not exe:
        return res("off", "smart_container" if in_container() else "smart_missing")
    rc, out, _ = _run([exe, "--scan"])
    devs = [ln.split()[0] for ln in out.splitlines() if re.match(r"^/dev/[A-Za-z0-9/_-]+\s", ln + " ")]
    if not devs:
        return res("off", "smart_nodisks")
    rc, _, _ = _run([exe, "-i", "-n", "standby", devs[0]])
    if rc is None or rc & 2:
        return res("off", "smart_noperm")
    return res("ok", "smart_ok", n=len(devs))


def check_fans():
    fans = pwms = writable = 0
    chips = []
    for d in sorted(glob.glob(f"{hoststats.HOST_SYS}/class/hwmon/hwmon*")):
        f = len(glob.glob(f"{d}/fan[0-9]*_input"))
        p = [x for x in glob.glob(f"{d}/pwm[0-9]*") if re.search(r"/pwm\d+$", x)]
        if f or p:
            chips.append(_read(f"{d}/name") or os.path.basename(d))
        fans += f
        pwms += len(p)
        writable += sum(1 for x in p if os.access(x, os.W_OK))
    tool = bool(shutil.which("pwmconfig") or shutil.which("fancontrol"))
    if pwms and writable:
        return res("ok", "fans_ctrl", n=writable, chips=", ".join(chips))
    if pwms:
        return res("partial", "fans_readonly", n=pwms, chips=", ".join(chips))
    if fans:
        return res("partial", "fans_speed", n=fans, chips=", ".join(chips))
    for t in glob.glob(f"{hoststats.HOST_SYS}/class/thermal/cooling_device*/type"):
        if "fan" in (_read(t) or "").lower():
            return res("partial", "fans_firmware")
    return res("off", "fans_none", tool=tool)


def _lan_nets():
    """(Netz, Interface) der LAN-Netze des Hosts, ohne Docker, Tailscale, VPN usw."""
    skip = ("lo", "docker", "br-", "veth", "tailscale", "virbr", "fwbr", "fwpr", "fwln", "tap", "zt", "wg", "tun", "cni", "flannel", "kube")
    out = []
    for net, iface in power._routes():
        if net.version != 4 or iface.startswith(skip) or not net.is_private or net.prefixlen > 30:
            continue
        if net.subnet_of(ipaddress.ip_network("100.64.0.0/10")) or net.subnet_of(ipaddress.ip_network("169.254.0.0/16")):
            continue
        out.append((net, iface))
    return out


def _host_network():
    """Teilt der Container das Netz des Hosts (network_mode: host)? Ohne Container immer ja."""
    if hoststats.HOST_PROC == "/proc":
        return True
    own, host = _read("/proc/net/route"), _read(f"{hoststats.HOST_PROC}/1/net/route")
    return bool(own) and own == host


def check_wol_send():
    nets = _lan_nets()
    if not _host_network():
        return res("off", "wol_bridge")
    if not nets:
        return res("off", "wol_nolan")
    bcast = str(nets[0][0].broadcast_address)
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
            s.connect((bcast, 9))  # UDP: sendet nichts, prüft Route und Broadcast-Recht
    except OSError as e:
        return res("off", "wol_error", err=str(e)[:120])
    tools = [t for t in ("wakeonlan", "etherwake", "ether-wake") if shutil.which(t)]
    return res("ok", "wol_ok", bcast=bcast, tools=", ".join(tools))


SIOCETHTOOL, ETHTOOL_GWOL, WAKE_MAGIC = 0x8946, 0x5, 1 << 5


def nic_wol(nic):
    """Wake-on-LAN-Einstellung der Netzwerkkarte per ioctl (wie ethtool). Braucht CAP_NET_ADMIN."""
    buf = ctypes.create_string_buffer(struct.pack("III6s2x", ETHTOOL_GWOL, 0, 0, b"\0" * 6))
    ifr = struct.pack("16sP", nic.encode()[:15], ctypes.addressof(buf)).ljust(40, b"\0")
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        fcntl.ioctl(s.fileno(), SIOCETHTOOL, ifr)
    _cmd, supported, opts = struct.unpack_from("III", buf.raw)
    return bool(supported & WAKE_MAGIC), bool(opts & WAKE_MAGIC)


def check_nic_wol():
    iface, nic = default_iface()
    if not nic:
        return res("unknown", "nicwol_noiface")
    if not _host_network():
        return res("unknown", "nicwol_bridge", nic=nic)
    try:
        supported, enabled = nic_wol(nic)
    except OSError as e:
        if e.errno in (errno.EPERM, errno.EACCES):
            return res("unknown", "nicwol_perm", nic=nic)
        if e.errno in (errno.EOPNOTSUPP, errno.ENOTSUP, errno.EINVAL, errno.ENODEV):
            return res("off", "nicwol_nosupport", nic=nic)
        return res("unknown", "error", err=str(e)[:120])
    if enabled:
        return res("ok", "nicwol_on", nic=nic)
    return res("off", "nicwol_off" if supported else "nicwol_nosupport", nic=nic)


def check_docker():
    try:
        if hoststats.use_helper():
            ver = hoststats.helper_call("GET", "/docker/version", timeout=5).get("Version", "?")
        elif os.path.exists(hoststats.DOCKER_SOCK):
            ver = hoststats.docker_version_direct()
        else:
            return res("off", "docker_nosocket")
        return res("ok", "docker_ok", version=ver)
    except PermissionError:
        return res("off", "docker_perm")
    except (LookupError, RuntimeError) as e:
        return res("off", "docker_error", err=str(e)[:120])
    except (httpx.HTTPError, OSError, ValueError) as e:
        return res("off", "docker_error", err=str(e)[:120])


def check_power():
    if (_read("/proc/1/comm") or "") == "systemd":
        return res("ok", "power_ok")
    if hoststats.HOST_PROC != "/proc" and _read(f"{hoststats.HOST_PROC}/1/comm") == "systemd":
        return res("off", "power_pidhost")
    return res("off", "power_nosystemd")


def check_tailscale():
    st = tailscale_status()
    if st["running"]:
        return res("ok", "ts_ok", n=len(st["peers"]), name=(st.get("self") or {}).get("dns") or "")
    if st["installed"]:
        return res("off", "ts_stopped", state=st.get("state") or "?")
    return res("off", "ts_missing")


def check_scan():
    arp = os.path.exists(f"{hoststats.HOST_PROC}/1/net/arp")
    tools = [t for t in ("nmap", "arp-scan") if shutil.which(t)]
    nets = _lan_nets()
    if not nets:
        return res("off", "scan_nolan")
    if not _host_network():
        return res("partial", "scan_bridge")
    return res("ok", "scan_ok", nets=", ".join(str(n) for n, _ in nets[:3]), tools=", ".join(tools), arp=arp)


def host_info():
    iface, nic = default_iface()
    model, virtual = hoststats._model()
    mac = _read(f"{hoststats.HOST_SYS}/class/net/{nic}/address") if nic else None
    ips = [i["ip"] for i in hoststats.host_ips() if i["kind"] == "lan"]
    return {"hostname": hoststats._hostname(), "model": model, "virtual": virtual, "arch": platform.machine(),
            "os": _os_name(), "container": in_container(), "iface": iface, "nic": nic,
            "mac": mac if mac and power.MAC_RE.match(mac) else None, "ip": ips[0] if ips else None}


def selftest():
    """Was geht auf dem Host, auf dem Hangar (oder ein Agent) läuft. Wirft nie."""
    checks = {name: _safe(fn) for name, fn in (
        ("smart", check_smart), ("fans", check_fans), ("wol", check_wol_send), ("nic_wol", check_nic_wol),
        ("docker", check_docker), ("power", check_power), ("tailscale", check_tailscale), ("scan", check_scan))}
    try:
        info = host_info()
    except Exception as e:  # noqa: BLE001
        log.warning("host_info: %r", e)
        info = {"hostname": socket.gethostname()}
    return {"ts": int(time.time()), "host": info, "checks": checks}


# ---------------------------------------------------------------- Tailscale
def is_tailscale(address):
    """Adresse aus dem Tailnet (100.64.0.0/10, fd7a:…, *.ts.net)? Dafür gibt es kein Wake-on-LAN."""
    a = str(address or "").strip().lower()
    if a.endswith(".ts.net"):
        return True
    try:
        ip = ipaddress.ip_address(a)
    except ValueError:
        return False
    return ip in ipaddress.ip_network("100.64.0.0/10") or ip in ipaddress.ip_network("fd7a:115c:a1e0::/48")


def _lan_from_endpoint(endpoint):
    """"192.168.1.5:41641" -> "192.168.1.5", nur bei privaten Heimnetz-Adressen (aus Tailscales direkter Verbindung)."""
    host = str(endpoint or "").rpartition(":")[0].strip("[]")
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return None
    ok = ip.version == 4 and ip.is_private and not ip.is_loopback and not ip.is_link_local and not is_tailscale(host)
    return host if ok else None


def _ts_device(p, me=False):
    ips = p.get("TailscaleIPs") or []
    v4 = next((i for i in ips if ":" not in i), ips[0] if ips else None)
    dns = (p.get("DNSName") or "").rstrip(".")
    return {"name": p.get("HostName") or dns.split(".")[0] or v4, "dns": dns, "ip": v4, "os": p.get("OS") or "",
            "online": bool(p.get("Online")) or me, "self": me, "last_seen": p.get("LastSeen"),
            "lan": _lan_from_endpoint(p.get("CurAddr"))}


def tailscale_status():
    """Geräte im Tailnet: erst die CLI, sonst der lokale Socket von tailscaled. Wirft nie."""
    data, err, via = None, None, None
    exe = shutil.which("tailscale")
    if exe:
        rc, out, se = _run([exe, "status", "--json"], timeout=8)
        if rc == 0:
            try:
                data, via = json.loads(out), "cli"
            except ValueError as e:
                err = str(e)
        else:
            err = (se or out or "").strip()[:200] or "tailscale status fehlgeschlagen"
    sock = os.path.exists(TAILSCALE_SOCKET)
    if data is None and sock:
        try:
            with httpx.Client(transport=httpx.HTTPTransport(uds=TAILSCALE_SOCKET), timeout=5) as c:
                r = c.get("http://local-tailscaled.sock/localapi/v0/status",
                          headers={"Host": "local-tailscaled.sock", "Sec-Tailscale": "localapi"})
                r.raise_for_status()
                data, via = r.json(), "socket"
        except (httpx.HTTPError, OSError, ValueError) as e:
            err = str(e)[:200]
    if data is None:
        return {"installed": bool(exe or sock), "running": False, "state": None, "error": err, "peers": [], "self": None}
    state = data.get("BackendState")
    peers = [_ts_device(p) for p in (data.get("Peer") or {}).values() if isinstance(p, dict)]
    peers.sort(key=lambda d: (not d["online"], (d["name"] or "").lower()))
    return {"installed": True, "running": state == "Running", "state": state, "via": via, "error": None,
            "self": _ts_device(data["Self"], True) if isinstance(data.get("Self"), dict) else None,
            "tailnet": (data.get("CurrentTailnet") or {}).get("Name"), "peers": peers}


# ---------------------------------------------------------------- Netzwerk-Scan
RPI_OUI = ("b8:27:eb", "dc:a6:32", "e4:5f:01", "d8:3a:dd", "2c:cf:67", "28:cd:c1")
# Netzwerkkarten, die es nur virtuell gibt (Proxmox, QEMU, VMware, VirtualBox, Xen, Hyper-V)
VIRTUAL_OUI = ("bc:24:11", "52:54:00", "00:50:56", "00:0c:29", "08:00:27", "00:16:3e", "00:15:5d")
VIRT_TYPES = ("kvm", "qemu", "vmware", "oracle", "microsoft", "xen", "bochs", "parallels", "bhyve", "amazon", "google",
              "apple", "lxc", "lxc-libvirt", "docker", "podman", "openvz", "systemd-nspawn")
SCAN_PORTS = {22: "ssh", 80: "http", 443: "https", 8006: "proxmox", 8765: "hangar-agent"}


def no_wol_reason(mac, virtual=False):
    """Warum Wake-on-LAN bei diesem Gerät keinen Sinn hat (None = könnte gehen)."""
    mac = str(mac or "").lower()
    if virtual or mac.startswith(VIRTUAL_OUI):
        return "virtual"
    if mac.startswith(RPI_OUI):
        return "rpi"
    return None
_scan_busy = False
_dns_pool = concurrent.futures.ThreadPoolExecutor(max_workers=16, thread_name_prefix="rdns")


def _arp_table():
    out = {}
    txt = _read(f"{hoststats.HOST_PROC}/1/net/arp") or ""
    for line in txt.splitlines()[1:]:
        f = line.split()
        if len(f) >= 6 and int(f[2], 16) & 0x2 and power.MAC_RE.match(f[3].lower()) and f[3] != "00:00:00:00:00:00":
            out[f[0]] = f[3].lower()
    return out


async def _probe(ip, port, timeout):
    try:
        _r, w = await asyncio.wait_for(asyncio.open_connection(ip, port), timeout)
        w.close()
        return True
    except ConnectionRefusedError:
        return False   # Host antwortet, Port zu
    except (asyncio.TimeoutError, OSError):
        return None    # keine Antwort


def _poke_udp(ips):
    """Ein UDP-Paket an jede Adresse: der Kernel fragt dabei per ARP nach (geht ohne Root)."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.setblocking(False)
            for ip in ips:
                try:
                    s.sendto(b"\0", (ip, 9))
                except OSError:
                    pass
    except OSError:
        pass


def _tool_scan(net, iface):
    """nmap oder arp-scan, falls vorhanden. Argumente stammen nur vom System (Netz, Interface)."""
    found = {}
    if shutil.which("arp-scan") and os.geteuid() == 0:
        rc, out, _ = _run(["arp-scan", "-q", "-I", iface, str(net)], timeout=30)
        for m in re.finditer(r"^(\d+\.\d+\.\d+\.\d+)\s+([0-9a-f:]{17})", out or "", re.M):
            found[m.group(1)] = m.group(2)
        if rc == 0:
            return found, "arp-scan"
    if shutil.which("nmap"):
        rc, out, _ = _run(["nmap", "-sn", "-n", "-oG", "-", str(net)], timeout=60)
        for m in re.finditer(r"^Host: (\d+\.\d+\.\d+\.\d+) .*Status: Up", out or "", re.M):
            found.setdefault(m.group(1), None)
        if rc == 0:
            return found, "nmap"
    return found, None


def _rdns(ip):
    try:
        name = socket.gethostbyaddr(ip)[0].strip().strip(".")     # manche Router antworten nur mit "."
        return name or None
    except (OSError, UnicodeError):
        return None


async def lan_scan(timeout=0.7):
    """Sucht im eigenen LAN nach Geräten: TCP-Ping auf typische Ports, ARP-Tabelle, optional nmap/arp-scan.
    Kein Root nötig. Nur Netze, an denen der Host direkt hängt, höchstens 1024 Adressen."""
    global _scan_busy
    if _scan_busy:
        raise RuntimeError("Es läuft schon ein Scan.")
    _scan_busy = True
    try:
        return await _lan_scan(timeout)
    finally:
        _scan_busy = False


async def _lan_scan(timeout):
    t0 = time.time()
    own = {i["ip"] for i in hoststats.host_ips()}
    targets, nets, methods = [], [], {"tcp", "arp"}
    for net, iface in _lan_nets():
        if net.num_addresses > 1024:  # großes Netz: nur das /24 um die eigene Adresse
            mine = next((ipaddress.ip_address(i) for i in own if ipaddress.ip_address(i) in net), None)
            if not mine:
                continue
            net = ipaddress.ip_network(f"{mine}/24", strict=False)
        if any(net == n for n, _ in nets):
            continue
        nets.append((net, iface))
        targets += [str(h) for h in net.hosts()]
    if not nets:
        return {"networks": [], "devices": [], "methods": [], "seconds": 0, "host_network": _host_network()}
    await asyncio.to_thread(_poke_udp, targets)
    sem = asyncio.Semaphore(200)
    open_ports, alive = {}, set()

    async def one(ip, port):
        async with sem:
            r = await _probe(ip, port, timeout)
        if r is not None:
            alive.add(ip)
        if r:
            open_ports.setdefault(ip, []).append(port)

    tool_tasks = [asyncio.to_thread(_tool_scan, n, i) for n, i in nets]
    results = await asyncio.gather(*(one(ip, p) for ip in targets for p in SCAN_PORTS), *tool_tasks)
    tool_found = {}
    for item in results[len(targets) * len(SCAN_PORTS):]:
        found, method = item
        if method:
            methods.add(method)
        tool_found.update(found)
    await asyncio.sleep(0.6)
    arp = _arp_table()
    in_nets = lambda ip: any(ipaddress.ip_address(ip) in n for n, _ in nets)  # noqa: E731
    ips = {ip for ip in alive | set(arp) | set(tool_found) if in_nets(ip)}
    loop = asyncio.get_running_loop()
    names = await asyncio.gather(*(asyncio.wait_for(loop.run_in_executor(_dns_pool, _rdns, ip), 2.5) for ip in ips),
                                 return_exceptions=True)
    names = {ip: (n if isinstance(n, str) else None) for ip, n in zip(ips, names)}
    info = host_info() if own else {}
    devices = []
    for ip in sorted(ips, key=lambda x: ipaddress.ip_address(x)):
        mac = arp.get(ip) or tool_found.get(ip) or (info.get("mac") if ip in own else None)
        ports = sorted(open_ports.get(ip, []))
        hint = ("proxmox" if 8006 in ports else "hangar-agent" if 8765 in ports
                else "raspberry-pi" if mac and mac.startswith(RPI_OUI) else "")
        devices.append({"ip": ip, "mac": mac, "name": names.get(ip), "ports": [SCAN_PORTS[p] for p in ports],
                        "hint": hint, "self": ip in own})
    return {"networks": [str(n) for n, _ in nets], "devices": devices, "methods": sorted(methods),
            "seconds": round(time.time() - t0, 1), "host_network": _host_network()}


# ---------------------------------------------------------------- Prüfung eines anderen Hosts (SSH und/oder Agent)
# Fester Text, wird per stdin an "sh -s" gegeben. Enthält keine Eingaben aus dem Browser.
REMOTE_CHECK = r"""
export LC_ALL=C PATH="$PATH:/usr/sbin:/sbin:/usr/local/sbin"
kv() { printf '%s=%s\n' "$1" "$(printf '%s' "$2" | tr -d '\r\n' | cut -c1-200)"; }
has() { command -v "$1" >/dev/null 2>&1; }
S=""
if [ "$(id -u)" = 0 ]; then kv root 1; kv sudo 0; else kv root 0
  if has sudo && sudo -n true >/dev/null 2>&1; then S="sudo -n"; kv sudo 1; else kv sudo 0; fi; fi
kv user "$(id -un 2>/dev/null)"
kv hostname "$(hostname 2>/dev/null || cat /etc/hostname 2>/dev/null)"
kv os "$( (. /etc/os-release 2>/dev/null && echo "$PRETTY_NAME") || uname -s)"
kv arch "$(uname -m)"
IF=""
has ip && IF=$(ip -4 route show default 2>/dev/null | awk '{for(i=1;i<NF;i++) if($i=="dev"){print $(i+1); exit}}')
[ -z "$IF" ] && IF=$(awk '$2=="00000000" && $8=="00000000" {print $1; exit}' /proc/net/route 2>/dev/null)
NIC="$IF"
if [ -n "$IF" ] && [ -d "/sys/class/net/$IF/brif" ]; then
  for m in /sys/class/net/"$IF"/brif/*; do b=$(basename "$m"); if [ -e "/sys/class/net/$b/device" ]; then NIC="$b"; break; fi; done
fi
kv iface "$IF"; kv nic "$NIC"
[ -n "$NIC" ] && kv mac "$(cat "/sys/class/net/$NIC/address" 2>/dev/null)"
has ip && [ -n "$IF" ] && kv ip "$(ip -4 -o addr show dev "$IF" 2>/dev/null | awk '{print $4; exit}')"
if has ethtool && [ -n "$NIC" ]; then
  kv ethtool 1
  O=$(ethtool "$NIC" 2>/dev/null)
  if ! printf '%s' "$O" | grep -q 'Wake-on:' && has sudo; then O=$(sudo -n ethtool "$NIC" 2>/dev/null); fi
  kv wol_supports "$(printf '%s\n' "$O" | awk -F': *' '/Supports Wake-on/ {print $2; exit}')"
  kv wol "$(printf '%s\n' "$O" | awk -F': *' '/^[ \t]*Wake-on:/ {print $2; exit}')"
else kv ethtool 0; fi
if has smartctl; then
  kv smartctl 1
  D=$(smartctl --scan 2>/dev/null | awk '/^\/dev\// {print $1; exit}')
  [ -z "$D" ] && has sudo && D=$(sudo -n smartctl --scan 2>/dev/null | awk '/^\/dev\// {print $1; exit}')
  kv smart_dev "$D"
  if [ -n "$D" ]; then
    smartctl -i -n standby "$D" >/dev/null 2>&1; rc=$?
    if [ $((rc & 2)) -ne 0 ] && has sudo; then sudo -n smartctl -i -n standby "$D" >/dev/null 2>&1 && rc=0 && kv smart_sudo 1; fi
    kv smart_rc "$rc"
  fi
else kv smartctl 0; fi
F=0; P=0; PW=0
for h in /sys/class/hwmon/hwmon*; do
  [ -d "$h" ] || continue
  for f in "$h"/fan[0-9]*_input; do [ -e "$f" ] && F=$((F+1)); done
  for p in "$h"/pwm[0-9] "$h"/pwm[0-9][0-9]; do
    [ -e "$p" ] || continue; P=$((P+1))
    if [ -w "$p" ] || { [ -n "$S" ] && $S test -w "$p"; }; then PW=$((PW+1)); fi
  done
done
kv fans "$F"; kv pwm "$P"; kv pwm_writable "$PW"
kv pwmconfig "$(has pwmconfig && echo 1 || echo 0)"
kv systemctl "$(has systemctl && echo 1 || echo 0)"
PO=0
if [ "$(id -u)" = 0 ]; then PO=1
elif [ -n "$S" ]; then PO=1
elif has sudo && sudo -n -l systemctl reboot >/dev/null 2>&1 && sudo -n -l systemctl poweroff >/dev/null 2>&1; then PO=1; fi
kv power "$PO"
if has docker; then if docker info >/dev/null 2>&1; then kv docker 1; elif [ -n "$S" ] && $S docker info >/dev/null 2>&1; then kv docker 2; else kv docker 3; fi; else kv docker 0; fi
kv tailscale "$(has tailscale && echo 1 || echo 0)"
V=""; has systemd-detect-virt && V=$(systemd-detect-virt 2>/dev/null)
kv virt "$V"
for p in apt-get dnf pacman zypper apk; do if has "$p"; then kv pm "$p"; break; fi; done
kv has_sudo "$(has sudo && echo 1 || echo 0)"
kv doas "$(has doas && doas -n true >/dev/null 2>&1 && echo 1 || echo 0)"   # Alpine: doas statt sudo
kv sudo_group "$(id -nG 2>/dev/null | tr ' ' '\n' | grep -qxE 'sudo|wheel' && echo 1 || echo 0)"
kv home "$HOME"
kv compose "$(has docker && docker compose version >/dev/null 2>&1 && echo 1 || echo 0)"
kv pveum "$(has pveum && echo 1 || echo 0)"
kv done 1
"""


def parse_remote(out):
    kv = {}
    for line in (out or "").splitlines():
        k, sep, v = line.partition("=")
        if sep and re.match(r"^[a-z_]{1,20}$", k):
            kv[k] = v.strip()[:200]
    return kv


def caps_from_ssh(kv):
    """Ergebnis des Prüfskripts -> Fähigkeiten."""
    caps = {}
    nic = kv.get("nic") or kv.get("iface") or ""
    wol = kv.get("wol", "")
    if kv.get("ethtool") != "1":
        caps["wol"] = res("unknown", "rwol_noethtool", nic=nic)
    elif not wol:
        caps["wol"] = res("unknown", "rwol_perm", nic=nic)
    elif "g" in wol:
        caps["wol"] = res("ok", "rwol_on", nic=nic)
    elif "g" in kv.get("wol_supports", ""):
        caps["wol"] = res("off", "rwol_off", nic=nic)
    else:
        caps["wol"] = res("off", "rwol_nosupport", nic=nic)
    if kv.get("smartctl") != "1":
        caps["smart"] = res("off", "rsmart_missing")
    elif not kv.get("smart_dev"):
        caps["smart"] = res("off", "rsmart_nodisks")
    else:
        try:
            rc = int(kv.get("smart_rc", "2"))
        except ValueError:
            rc = 2
        caps["smart"] = res("ok", "rsmart_sudo" if kv.get("smart_sudo") == "1" else "rsmart_ok") if not rc & 2 \
            else res("off", "rsmart_noperm")
    fans, pwm, pww = (int(kv.get(k, "0") or 0) if (kv.get(k) or "0").isdigit() else 0 for k in ("fans", "pwm", "pwm_writable"))
    if pww:
        caps["fans"] = res("ok", "rfans_ctrl", n=pww)
    elif pwm or fans:
        caps["fans"] = res("partial", "rfans_read", n=max(fans, pwm))
    else:
        caps["fans"] = res("off", "rfans_none")
    if kv.get("systemctl") != "1":
        caps["power"] = res("off", "rpower_nosystemd")
    elif kv.get("power") == "1":
        caps["power"] = res("ok", "rpower_root" if kv.get("root") == "1" else "rpower_sudo")
    else:
        caps["power"] = res("off", "rpower_noperm", user=kv.get("user", ""))
    caps["docker"] = {"0": res("off", "rdocker_missing"), "1": res("ok", "rdocker_ok"),
                      "2": res("ok", "rdocker_sudo"), "3": res("off", "rdocker_perm")}.get(kv.get("docker"), res("unknown", "rdocker_missing"))
    return caps


def system_from(kv):
    """Eckdaten des Geräts aus dem Prüfskript (für Befehle und Agent-Installation)."""
    return {"root": kv.get("root") == "1", "sudo_nopw": kv.get("sudo") == "1", "has_sudo": kv.get("has_sudo") == "1",
            "doas_nopw": kv.get("doas") == "1", "sudo_group": kv.get("sudo_group") == "1", "pm": kv.get("pm") or "", "home": kv.get("home") or "",
            "docker": kv.get("docker") in ("1", "2", "3"), "compose": kv.get("compose") == "1" or kv.get("docker") in ("2", "3"),
            "pveum": kv.get("pveum") == "1"}


def remote_command(target, system, script):
    """Eine vollständige Zeile für den eigenen Rechner: per SSH anmelden und `script` als root ausführen.
    `script` ist fest vorgegeben bzw. geprüft und enthält keine Anführungszeichen."""
    port = "" if int(target.get("port", 22)) == 22 else f"-p {int(target['port'])} "
    dest = f"{target['user']}@{target['host']}"
    return f'ssh -t {port}{dest} "{root_command(system, script)}"'


def root_command(system, script):
    """Dasselbe für jemanden, der schon auf dem Gerät angemeldet ist."""
    if system.get("root"):
        return script
    if system.get("has_sudo") and (system.get("sudo_nopw") or system.get("sudo_group")):
        return f"sudo {script}"
    if system.get("doas_nopw"):
        return f"doas sh -c '{script}'"
    return f"su - -c '{script}'"     # "-": mit roots Suchpfad, sonst fehlt auf Debian /usr/sbin


INSTALL_CMD = {"apt-get": "apt-get install -y {p}", "dnf": "dnf install -y {p}", "pacman": "pacman -S --noconfirm {p}",
               "zypper": "zypper -n install {p}", "apk": "apk add {p}"}


def fix_commands(target, system, caps, nic):
    """Zu behebbaren Lücken der passende Befehl."""
    out = {}
    pm = INSTALL_CMD.get(system.get("pm"))
    code = lambda k: (caps.get(k) or {}).get("code")  # noqa: E731
    if pm and code("wol") == "rwol_noethtool":
        out["wol"] = remote_command(target, system, pm.format(p="ethtool"))
    if code("wol") == "rwol_off" and re.match(r"^[A-Za-z0-9_.:-]{1,32}$", nic or ""):
        out["wol"] = remote_command(target, system, f"ethtool -s {nic} wol g")
    if pm and code("smart") == "rsmart_missing":
        out["smart"] = remote_command(target, system, pm.format(p="smartmontools"))
    return out


def login_error(e, user, address, port):
    """Warum die Anmeldung beim Hinzufügen nicht geklappt hat, in Worten, mit denen man weiterkommt."""
    if isinstance(e, (RuntimeError, terminal.HostKeyChanged)):
        return str(e)
    if isinstance(e, asyncssh.PermissionDenied):
        if user == "root":
            return ("Anmeldung als root abgelehnt. Debian und Ubuntu erlauben root meist keine Anmeldung per Passwort. "
                    "Nimm deinen normalen Benutzer oder trag Hangars Schlüssel selbst ein.")
        return (f"Anmeldung als {user} abgelehnt. Bitte Benutzername und Passwort prüfen. Es sind dieselben "
                f"wie bei: ssh {user}@{address}")
    if _refused(e):
        return (f"Auf {address} antwortet kein SSH-Dienst (Port {port}). Bei Home Assistant OS ist das normal: "
                "Wähle dann „Nur beobachten“.")
    if isinstance(e, (OSError, asyncio.TimeoutError)):
        return f"Keine Verbindung zu {address}. Ist das Gerät an und die Adresse richtig?"
    return f"{type(e).__name__}: {e}"[:200]


def _refused(e):
    return isinstance(e, ConnectionRefusedError) or getattr(e, "errno", None) == errno.ECONNREFUSED


def ssh_target(entry):
    s = entry.get("ssh") or {}
    if not s.get("user"):
        return None
    host = s.get("host") or entry.get("address")
    if not host and entry.get("agent"):
        host = urlparse(entry["agent"]).hostname
    if not host and entry.get("local"):
        host = "127.0.0.1"
    return {"host": host, "port": int(s.get("port") or 22), "user": s["user"]} if host else None


async def ssh_check(target):
    conn, fp = await terminal.connect(target)
    async with conn:
        r = await conn.run("sh -s", input=REMOTE_CHECK, check=False, timeout=40)
    kv = parse_remote(r.stdout if isinstance(r.stdout, str) else "")
    return kv, fp


async def install_key(target, password):
    """Trägt Hangars öffentlichen Schlüssel einmalig per Passwort-Anmeldung ein. Das Passwort wird nicht gespeichert."""
    key = terminal.public_key()
    if not re.match(r"^ssh-ed25519 [A-Za-z0-9+/=]+( [A-Za-z0-9@._-]+)?$", key):
        raise RuntimeError("Unerwartetes Format des eigenen Schlüssels.")
    script = ("umask 077; mkdir -p \"$HOME/.ssh\" && touch \"$HOME/.ssh/authorized_keys\" && "
              f"(grep -qxF {shlex.quote(key)} \"$HOME/.ssh/authorized_keys\" || printf '%s\\n' {shlex.quote(key)} >> \"$HOME/.ssh/authorized_keys\") "
              "&& chmod 600 \"$HOME/.ssh/authorized_keys\" && echo hangar-key-ok\n")
    conn, _fp = await terminal.connect(target, password=password)
    async with conn:
        r = await conn.run("sh -s", input=script, check=False, timeout=20)
    if "hangar-key-ok" not in (r.stdout or ""):
        raise RuntimeError("Schlüssel konnte nicht eingetragen werden.")
    return True


async def ssh_power(target, action, caps):
    cmd = {"reboot": "systemctl reboot", "shutdown": "systemctl poweroff"}.get(action)
    if not cmd:
        raise ValueError("unbekannte Aktion")
    if (caps.get("power") or {}).get("code") == "rpower_sudo":
        cmd = "sudo -n " + cmd
    import asyncssh
    conn, _fp = await terminal.connect(target)
    try:
        r = await conn.run(cmd, check=False, timeout=15)
        if r.exit_status not in (0, None, -1):
            msg = r.stderr if isinstance(r.stderr, str) else ""
            raise RuntimeError(msg.strip()[:200] or f"Befehl fehlgeschlagen ({r.exit_status}).")
    except (OSError, asyncio.TimeoutError, asyncssh.Error):
        pass  # Verbindung bricht beim Herunterfahren oft ab: das ist Erfolg
    finally:
        conn.close()
    return {"ok": True, "action": action}


def ssh_error(e):
    if _refused(e):
        return res("off", "ssh_refused")
    if isinstance(e, terminal.HostKeyChanged):
        return res("off", "ssh_hostkey")
    if isinstance(e, asyncssh.PermissionDenied):
        return res("off", "ssh_denied")
    if isinstance(e, (OSError, asyncio.TimeoutError)):
        return res("off", "ssh_unreachable", err=str(e)[:120] or "timeout")
    return res("off", "error", err=f"{type(e).__name__}: {e}"[:160])


async def reach(address, ports=(22, 80, 443)):
    """Antwortet die Adresse? Auch ein abgelehnter Port zählt als "an"."""
    t0 = time.perf_counter()
    rs = await asyncio.gather(*(_probe(address, p, 2.0) for p in ports))
    on = any(r is not None for r in rs)
    return on, round((time.perf_counter() - t0) * 1000) if on else None


AGENT_PICK = ("wol", "smart", "fans", "power", "docker")


async def check_remote(entry, agent_token=""):
    """Fähigkeiten eines anderen Hosts: über SSH (Prüfskript) und/oder den Agent (/agent/capabilities)."""
    out = {"checked": int(time.time()), "via": [], "ssh": None}
    target = ssh_target(entry)
    ssh_caps, agent, system, nic = {}, None, None, ""
    if target:
        try:
            kv, fp = await ssh_check(target)
            out["via"].append("ssh")
            out["ssh"] = res("ok", "ssh_ok", user=target["user"], host=target["host"], fp=fp or "")
            ssh_caps = caps_from_ssh(kv)
            system = system_from(kv)
            out["system"] = system
            nic = kv.get("nic") or ""
            if (kv.get("virt") or "").lower() in VIRT_TYPES:
                out["virtual"] = True
            lan = (kv.get("ip") or "").split("/")[0]
            try:
                if lan and not is_tailscale(lan) and ipaddress.ip_address(lan).is_private:
                    out["lan_ip"] = lan
            except ValueError:
                pass
            out["info"] = {k: kv.get(k) for k in ("hostname", "os", "arch", "user", "iface", "nic", "ip")}
            mac = (kv.get("mac") or "").lower()
            if power.MAC_RE.match(mac) and mac != "00:00:00:00:00:00":
                out["mac"] = mac
        except Exception as e:  # noqa: BLE001
            out["ssh"] = ssh_error(e)
    else:
        out["ssh"] = res("off", "ssh_none")
    if entry.get("agent"):
        try:
            r = await tlspin.agent_request(entry["agent"], "GET", "/agent/capabilities", agent_token, timeout=8)
            if r.status_code == 404:
                out["agent"] = res("partial", "agent_old")
            elif r.status_code in (401, 403):
                out["agent"] = res("off", "agent_auth")
            else:
                r.raise_for_status()
                agent = r.json()
                out["via"].append("agent")
                # Antwortet, aber unverschlüsselt im Heimnetz: das Token könnte mitgelesen werden
                out["agent"] = res("ok", "agent_ok") if tlspin.is_private_transport(str(r.request.url)) else res("partial", "agent_plain")
                out.setdefault("info", {k: (agent.get("host") or {}).get(k) for k in ("hostname", "os", "arch", "nic", "ip")})
                amac = ((agent.get("host") or {}).get("mac") or "").lower()
                if "mac" not in out and power.MAC_RE.match(amac):
                    out["mac"] = amac
        except (httpx.HTTPError, ValueError) as e:
            out["agent"] = res("off", "agent_unreachable", err=str(e)[:120])
    caps = {}
    achecks = (agent or {}).get("checks") or {}
    amap = {"wol": "nic_wol", "smart": "smart", "fans": "fans", "power": "power", "docker": "docker"}
    for k in AGENT_PICK:
        a, s_ = achecks.get(amap[k]), ssh_caps.get(k)
        if s_ and s_["state"] == "ok":
            caps[k] = s_
        elif a and a.get("state") == "ok":
            caps[k] = {**a, "via": "agent"}
        else:
            caps[k] = s_ or a or res("unknown", "not_checked")
    if (entry.get("agent") and (agent or {}).get("actions") is not None):
        caps["agent_actions"] = agent.get("actions")
    mac = str(out.get("mac") or entry.get("mac") or "").lower()
    if mac.startswith(VIRTUAL_OUI):
        out["virtual"] = True
    if out.get("virtual"):      # VM oder Container: gibt es dort nicht, also nicht als Mangel anzeigen
        for k in ("wol", "smart", "fans"):
            caps[k] = res("off", "virtual")
    elif mac.startswith(RPI_OUI):
        caps["wol"] = res("off", "wol_rpi")
    out["caps"] = caps
    out["fixes"] = fix_commands(target, system, caps, nic) if target and system else {}
    address = entry.get("address") or (target or {}).get("host") or (urlparse(entry["agent"]).hostname if entry.get("agent") else None)
    if address:
        on, ms = await reach(address, ((target or {}).get("port", 22), 80, 443, 8765))
        out["reach"] = res("ok" if on else "off", "reach_ok" if on else "reach_off", ms=ms)
    return out


# ---------------------------------------------------------------- config.yml + setup.json zusammenführen
def merge_config(cfg):
    """config.yml (cfg, darf leer sein) + Einstellungen aus dem Assistenten. config.yml gewinnt."""
    s = load()
    cfg = dict(cfg or {})
    managed = "hosts" not in cfg
    cfg["_setup"] = {"completed": bool(s.get("completed")), "managed_hosts": managed,
                     "features_locked": sorted((cfg.get("features") or {}).keys()),
                     "config_features": dict(cfg.get("features") or {}),
                     "alerts_locked": bool(cfg.get("alerts")), "proxmox_locked": bool((cfg.get("proxmox") or {}).get("url"))}
    feats = {k: v for k, v in (s.get("features") or {}).items() if k in WIZARD_FEATURES}
    cfg["features"] = {**feats, **(cfg.get("features") or {})}
    mods = {k: bool(v) for k, v in (s.get("modules") or {}).items() if k in MODULES}
    cfg["modules"] = mods
    for k in WIZARD_FEATURES:
        if mods.get(k) is False:
            cfg["features"][k] = False
    if mods.get("sensors") is False:
        cfg["features"]["fan_control"] = False
    if mods.get("smart") is False:
        cfg["features"]["smart_tests"] = False
    hosts = list(cfg.get("hosts") or [])
    if managed:
        loc = s.get("local") or {}
        local = {"name": loc.get("name") or _local_name(), "local": True,
                 "actions": [a for a in loc.get("actions") or [] if a in LOCAL_ACTIONS]}
        if (loc.get("ssh") or {}).get("user"):
            local["ssh"] = {"user": loc["ssh"]["user"], "port": loc["ssh"].get("port", 22)}
        hosts.insert(0, local)
    names = {str(h.get("name", "")).lower() for h in hosts}
    devices = list(cfg.get("devices") or [])
    # Im Assistenten verbundenes Proxmox (config.yml hat Vorrang)
    # Steht in config.yml ein proxmox-Block ohne url (z. B. nur `sensors:`), ergänzt er die Verbindung aus dem Assistenten
    pv = s.get("proxmox") or {}
    pve_device = None
    if pv.get("token_secret") and not (cfg.get("proxmox") or {}).get("url"):
        cfg["proxmox"] = {"url": pv.get("url"), "token_id": pv.get("token_id"), "token_secret": pv["token_secret"],
                          "verify_ssl": False, "label": pv.get("device") or "Proxmox", **(cfg.get("proxmox") or {})}
        pve_device = next((d for d in s.get("hosts") or [] if d["name"] == pv.get("device")), None)
        if pve_device and (pve_device.get("ssh") or {}).get("user"):
            cfg["proxmox"]["ssh"] = {"user": pve_device["ssh"]["user"], "port": pve_device["ssh"].get("port", 22),
                                     "host": pve_device.get("address")}
    # Adressen, die schon als Host oder als Proxmox-Node erscheinen: dasselbe Gerät nicht noch einmal als "Gerät"
    def _host(v):
        v = str(v or "")
        return (urlsplit(v if "//" in v else f"//{v}").hostname or "").lower()
    pve_cfg = cfg.get("proxmox") or {}
    taken = {_host(pve_cfg.get("url")), _host((pve_cfg.get("ssh") or {}).get("host"))} if pve_cfg.get("url") else set()
    taken |= {_host(h.get("agent")) for h in hosts} | {_host((h.get("ssh") or {}).get("host")) for h in hosts}
    taken.discard("")
    for d in s.get("hosts") or []:
        if str(d.get("name", "")).lower() in names:
            continue
        if pve_device is d and not d.get("agent"):
            continue        # erscheint als Proxmox-Node, nicht zusätzlich als Gerät
        if not d.get("agent") and taken & {_host(d.get("address")), _host(d.get("lan_ip"))} - {""}:
            continue        # steht schon in config.yml (z. B. der Proxmox-Host oder ein Agent-Host)
        names.add(d["name"].lower())
        check = d.get("check") or {}
        item = {"name": d["name"], "address": d.get("address"), "mac": d.get("mac"), "managed": True,
                "caps": check.get("caps") or {}, "os": d.get("os"), "source": d.get("source"),
                "virtual": bool(check.get("virtual")), "lan_ip": d.get("lan_ip")}
        if (d.get("ssh") or {}).get("user"):
            item["ssh"] = {"user": d["ssh"]["user"], "port": d["ssh"].get("port", 22), "host": d.get("address")}
        if d.get("agent"):
            item["agent"] = d["agent"]
            hosts.append(item)
        else:
            devices.append(item)
    cfg["hosts"] = hosts
    cfg["devices"] = devices
    base = cfg.get("alerts") or ({"lang": "de", **s["alerts"]} if (s.get("alerts") or {}).get("ntfy") else {})
    global _ALERTS_BASE
    _ALERTS_BASE = base                                   # config.yml / Assistent; die Einstellungen im Dashboard kommen obendrauf
    cfg["alerts"] = notify.effective(base, s.get("notify"))
    cfg.setdefault("title", "Hangar")
    return cfg


def _local_name():
    try:
        return (hoststats._hostname() or "Hangar")[:40]
    except Exception:  # noqa: BLE001
        return "Hangar"


def local_caps():
    """Letzter Selbsttest (für die Freigabe von Knöpfen im Dashboard)."""
    return ((load().get("selftest") or {}).get("checks")) or {}


def cap_off(caps, key):
    """True nur, wenn sicher feststeht, dass etwas NICHT geht (unbekannt blockiert nichts)."""
    return ((caps or {}).get(key) or {}).get("state") == "off"


# ---------------------------------------------------------------- API
class LocalReq(BaseModel):
    name: str = ""
    features: dict = {}
    ssh_user: str = ""
    ssh_port: int = 22
    password: str = ""


class HostReq(BaseModel):
    name: str
    address: str
    mac: str = ""
    ssh_user: str = ""
    ssh_port: int = 22
    agent: str = ""
    source: str = "manual"
    os: str = ""
    password: str = ""
    kind: str = ""       # "linux" | "proxmox" | "watch"
    previous: str = ""   # beim Bearbeiten: bisheriger Name
    agent_fp: str = ""   # vom Nutzer bestätigter SHA-256-Fingerabdruck des Agent-Zertifikats


class MachineReq(BaseModel):
    machine: str


class AlertsReq(BaseModel):
    server: str = "https://ntfy.sh"
    topic: str = ""
    lang: str = "de"


class NotifyTestReq(BaseModel):
    channel: str


class DoneReq(BaseModel):
    completed: bool = True


def make_router(state, auth_store, auth_enabled, agent_token_fn):
    """state: der Abfrage-Zustand aus main (cfg, snapshot, wake)."""
    r = APIRouter(prefix="/api/setup")

    def bad(e):
        return HTTPException(400, str(e))

    def poke():
        if getattr(state, "wake", None):
            state.wake.set()

    def public_entry(d):
        return {k: d.get(k) for k in ("name", "address", "mac", "agent", "source", "os", "added", "kind", "lan_ip")} | {
            "ssh": {"user": (d.get("ssh") or {}).get("user"), "port": (d.get("ssh") or {}).get("port", 22)} if d.get("ssh") else None,
            "check": d.get("check")}

    @r.get("/state")
    def get_state():
        s = load()
        cfg = state.cfg or {}
        meta = cfg.get("_setup") or {}
        al = cfg.get("alerts") or {}
        sa = s.get("alerts") or {}
        url = sa.get("ntfy") or ""
        server, _, topic = url.rpartition("/") if url else ("https://ntfy.sh", "", "")
        local = s.get("local") or {}
        return {
            "completed": bool(s.get("completed")),
            "managed_hosts": meta.get("managed_hosts", True),
            "selftest": s.get("selftest"),
            "features": cfg.get("features") or {},
            "features_locked": meta.get("features_locked", []),
            "local": {"name": local.get("name") or next((h["name"] for h in cfg.get("hosts", []) if h.get("local")), _local_name()),
                      "ssh_user": (local.get("ssh") or {}).get("user") or "", "ssh_check": local.get("check")},
            "hosts": [public_entry(d) for d in s.get("hosts") or []],
            "config_hosts": [{"name": h["name"], "machine": f"host:{h['name']}", "agent": bool(h.get("agent")),
                              "ssh": bool((h.get("ssh") or {}).get("user")), "check": (s.get("checks") or {}).get(f"host:{h['name']}")}
                             for h in cfg.get("hosts", []) if not h.get("managed") and not h.get("local")],
            "alerts": {"locked": meta.get("alerts_locked", False), "configured": notify.configured(al),
                       "server": server or "https://ntfy.sh", "topic": topic, "lang": sa.get("lang", "de")},
            "pubkey": terminal.public_key(),
            "tls_pins": tlspin.listing(),
            "proxmox": {"connected": bool((cfg.get("proxmox") or {}).get("url")), "locked": bool(meta.get("proxmox_locked")),
                        "device": (s.get("proxmox") or {}).get("device")},
            "jobs": onboard.public_jobs(),
            "agent_possible": bool(agent_token_fn()),
        }

    def module_list():
        """Nur was es hier überhaupt gibt: Was das System nicht kann oder config.yml verbietet, taucht nicht auf."""
        cfg, snap = state.cfg or {}, state.snapshot or {}
        mods, feats = cfg.get("modules") or {}, cfg.get("features") or {}
        locked = set((cfg.get("_setup") or {}).get("features_locked", []))
        raw_feats = (cfg.get("_setup") or {}).get("config_features") or {}
        nodes = snap.get("proxmox") or []
        local = local_caps()
        has = {
            "container_actions": not cap_off(local, "docker") or any(h.get("agent") for h in cfg.get("hosts", [])),
            "wol": not cap_off(local, "wol"),
            "power_actions": True, "terminal": True, "network": True, "updates": not cap_off(local, "docker") or any(h.get("agent") for h in cfg.get("hosts", [])),
            "sensors": any((n.get("sensors") or {}).get("temps") or (n.get("sensors") or {}).get("fans") for n in nodes),
            "smart": any((n.get("sensors") or {}).get("disks") for n in nodes),
            "energy": any((h.get("stats") or {}).get("power") is not None for h in snap.get("hosts") or []),
            "services": bool(snap.get("services") or cfg.get("services")),
        }
        out = []
        for k in MODULES:
            if not has[k] and mods.get(k) is not False:
                continue
            if k in WIZARD_FEATURES:
                if k in locked and not raw_feats.get(k):
                    continue   # in config.yml ausdrücklich aus
                # Demo zeigt alle Knöpfe, solange nichts ausdrücklich aus ist
                on = feats.get(k) is not False if os.environ.get("DEMO") == "1" else bool(feats.get(k))
            else:
                on = mods.get(k) is not False
            out.append({"key": k, "on": on})
        return out

    @r.get("/modules")
    def get_modules():
        return {"modules": module_list()}

    class ModuleReq(BaseModel):
        key: str
        on: bool

    @r.post("/modules")
    def set_module(body: ModuleReq, request: Request):
        if body.key not in MODULES:
            raise HTTPException(404, "Funktion unbekannt.")
        if body.on and body.key in WIZARD_FEATURES:
            require_elevated(auth_store, request, auth_enabled)   # Steuerung freischalten: frische Anmeldung

        def apply(d):
            d.setdefault("modules", {})[body.key] = body.on
            if body.key in WIZARD_FEATURES:
                d.setdefault("features", {})[body.key] = body.on
                acts = {"container_actions": "containers", "power_actions": "power", "updates": "updates"}
                if body.key in acts:
                    loc = d.setdefault("local", {})
                    have = set(loc.get("actions") or [])
                    have = have | {acts[body.key]} if body.on else have - {acts[body.key]}
                    loc["actions"] = sorted(have)
        update(apply)
        reload = getattr(state, "reload", None)
        if reload:
            reload()          # sofort wirksam, nicht erst beim nächsten Abfrage-Takt
        poke()
        return {"ok": True, "modules": module_list()}

    class TlsForget(BaseModel):
        key: str

    @r.post("/tls-forget")
    def tls_forget(body: TlsForget, request: Request):
        """Gemerktes HTTPS-Zertifikat vergessen: beim nächsten Kontakt wird das aktuelle gemerkt."""
        require_elevated(auth_store, request, auth_enabled)
        if not tlspin.forget(body.key):
            raise HTTPException(404, "Zertifikat nicht gefunden.")
        tlspin.agent_probe_reset("http://" + body.key)
        log.warning("HTTPS-Zertifikat von %s vergessen (wird beim nächsten Kontakt neu gemerkt)", body.key)
        poke()
        return {"ok": True}

    @r.post("/selftest")
    async def run_selftest():
        st = await asyncio.to_thread(selftest)
        update(lambda d: d.__setitem__("selftest", st))
        poke()
        return st

    @r.post("/local")
    async def save_local(body: LocalReq, request: Request):
        feats = {k: bool(v) for k, v in (body.features or {}).items() if k in WIZARD_FEATURES}
        try:
            name = check_name(body.name) if body.name.strip() else None
            user = check_user(body.ssh_user)
            port = check_port(body.ssh_port)
        except ValueError as e:
            raise bad(e)
        # Steuerfunktionen einschalten oder den SSH-Benutzer ändern ist dasselbe wie unter Einstellungen → Funktionen:
        # das braucht eine frische Anmeldung, eine Sitzung allein reicht nicht.
        cur = load()
        cur_feats = cur.get("features") or {}
        cur_user = ((cur.get("local") or {}).get("ssh") or {}).get("user")
        if any(v and not cur_feats.get(k) for k, v in feats.items()) or (user and user != cur_user):
            require_elevated(auth_store, request, auth_enabled)
        check = None
        if user:
            target = {"host": "127.0.0.1", "port": port, "user": user}
            if body.password:
                require_elevated(auth_store, request, auth_enabled)
                try:
                    await install_key(target, body.password)
                except Exception as e:  # noqa: BLE001
                    raise HTTPException(502, terminal.explain(e) if not isinstance(e, RuntimeError) else str(e))
            try:
                await ssh_check(target)
                check = res("ok", "ssh_ok", user=user, host="127.0.0.1", fp="")
            except Exception as e:  # noqa: BLE001
                check = ssh_error(e)

        def apply(d):
            d.setdefault("features", {}).update(feats)
            for k, v in feats.items():
                if v:
                    (d.get("modules") or {}).pop(k, None)   # hier eingeschaltet -> nicht mehr "abgeschaltet"
            loc = d.setdefault("local", {})
            if name:
                loc["name"] = name
            loc["actions"] = [a for a, f in (("containers", "container_actions"), ("power", "power_actions"), ("updates", "updates")) if feats.get(f)]
            if user:
                loc["ssh"] = {"user": user, "port": port}
                loc["check"] = check
            else:
                loc.pop("ssh", None)
                loc.pop("check", None)
        update(apply)
        poke()
        return {"ok": True, "ssh": check}

    @r.get("/tailscale")
    async def ts():
        return await asyncio.to_thread(tailscale_status)

    @r.post("/scan")
    async def scan():
        try:
            return await lan_scan()
        except RuntimeError as e:
            raise HTTPException(409, str(e))

    def _all_names():
        cfg = state.cfg or {}
        return {str(h.get("name", "")).lower() for h in (cfg.get("hosts") or []) + (cfg.get("devices") or [])}

    async def _confirm_agent_cert(agent, confirmed):
        """Das Agent-Token geht erst an einen Agent, dessen Zertifikat der Nutzer gesehen und bestätigt hat
        (kein "trust on first use" mit Token). Schon gemerkte Zertifikate brauchen keine Bestätigung."""
        base = await tlspin.agent_base(agent)
        if not base.startswith("https://") or tlspin.key_of(base) in tlspin.load():
            return
        p = urlparse(base)
        try:
            fp = tlspin.fingerprint(await asyncio.to_thread(tlspin._peer_cert, p.hostname, p.port or 443))
        except OSError:
            return          # nicht erreichbar: es wird auch nichts gesendet
        if (confirmed or "").strip().upper() != fp:
            raise HTTPException(409, detail={"confirm_cert": fp, "message":
                f"Bitte das Zertifikat des Agents bestätigen (SHA-256 {fp}). Auf dem Agent steht derselbe Wert im Log: "
                "docker logs hangar-agent | grep SHA-256"})

    @r.post("/hosts")
    async def add_host(body: HostReq, request: Request):
        """Gerät anlegen oder ändern. Klappt die Anmeldung mit Passwort nicht, wird nichts gespeichert."""
        kind = body.kind if body.kind in ("linux", "proxmox", "watch") else ""
        try:
            name = check_name(body.name)
            address = check_address(body.address)
            mac = check_mac(body.mac)
            user = None if kind == "watch" else check_user(body.ssh_user)
            port = check_port(body.ssh_port)
            agent = check_url(body.agent, "Agent-Adresse")
        except ValueError as e:
            raise bad(e)
        password = "" if kind == "watch" else body.password
        if not user and (password or kind in ("linux", "proxmox")):
            raise HTTPException(400, "Es fehlt der Benutzername, mit dem du dich auf dem Gerät anmeldest. "
                                     "Ohne Anmeldung geht nur „Nur beobachten“.")
        source = body.source if body.source in ("manual", "tailscale", "scan") else "manual"
        os_name = re.sub(r"[^\w .()/+-]", "", body.os or "")[:40]
        saved = load().get("hosts") or []
        previous = body.previous.strip()
        old = next((d for d in saved if d["name"].lower() == (previous or name).lower()), None)
        renamed = bool(old) and old["name"].lower() != name.lower()
        if (not old or renamed) and name.lower() in _all_names() | {d["name"].lower() for d in saved}:
            raise HTTPException(409, "Diesen Namen gibt es schon.")
        if not old and len(saved) >= MAX_DEVICES:
            raise HTTPException(400, "Zu viele Geräte.")
        entry = {"name": name, "address": address, "mac": mac, "agent": agent, "source": source, "os": os_name,
                 "kind": kind or (old or {}).get("kind", ""), "added": (old or {}).get("added") or int(time.time())}
        if old and old.get("address") == address:
            entry["mac"] = mac or old.get("mac")
            if old.get("lan_ip"):
                entry["lan_ip"] = old["lan_ip"]
        if user:
            entry["ssh"] = {"user": user, "port": port}
        key_installed = None
        # Das Agent-Token geht an die hier eingetragene Adresse (check_remote), SSH-Ziel und Adresse entscheiden,
        # wohin Schlüssel und Zugriffe gehen: Änderungen daran brauchen frische Anmeldung, nicht nur eine Sitzung.
        if (user and password) or (old is None and (agent or user)) or (old is not None and (
                agent != (old.get("agent") or "") or address != old.get("address")
                or (user and user != (old.get("ssh") or {}).get("user")))):
            require_elevated(auth_store, request, auth_enabled)
        if user and password:
            try:
                await install_key({"host": address, "port": port, "user": user}, password)
            except Exception as e:  # noqa: BLE001
                raise HTTPException(400, login_error(e, user, address, port))
            key_installed = True
            log.warning("Hangar-Schlüssel auf %s@%s eingetragen (von %s)", user, address,
                        request.client.host if request.client else "?")
        if agent:
            await _confirm_agent_cert(agent, body.agent_fp)
        entry["check"] = await check_remote(entry, agent_token_fn())
        apply_check(entry, entry["check"])
        names = {name.lower(), (previous or name).lower()}

        def apply(d):
            lst = [x for x in d.get("hosts") or [] if x["name"].lower() not in names]
            lst.append(entry)
            d["hosts"] = lst
            if old and (d.get("proxmox") or {}).get("device") == old["name"]:
                d["proxmox"]["device"] = name
        update(apply)
        if old and (renamed or old.get("address") != address):
            forget_wol(old["name"])
        _store_wol(entry)
        poke()
        return {**public_entry(entry), "key_installed": key_installed}

    @r.delete("/hosts/{name}")
    def delete_host(name: str, request: Request):
        require_elevated(auth_store, request, auth_enabled)
        found = []

        def apply(d):
            keep = [x for x in d.get("hosts") or [] if x["name"] != name]
            found.extend(x for x in d.get("hosts") or [] if x["name"] == name)
            d["hosts"] = keep
            if found and (d.get("proxmox") or {}).get("device") == name:
                d.pop("proxmox", None)      # mit dem Gerät geht auch die Proxmox-Verbindung
        update(apply)
        if not found:
            raise HTTPException(404, "Dieses Gerät ist nicht in der Einrichtung gespeichert. Steht es in config.yml, nur dort entfernen.")
        forget_wol(name)
        onboard.forget(name)
        poke()
        return {"ok": True}

    @r.post("/check")
    async def check(body: MachineReq):
        kind, _, name = body.machine.partition(":")
        s = load()
        entry = next((d for d in s.get("hosts") or [] if d["name"] == name), None) if kind in ("dev", "host") else None
        cfg_host = None
        if not entry and kind == "host":
            cfg_host = next((h for h in (state.cfg or {}).get("hosts", []) if h["name"] == name and not h.get("local")), None)
        if not entry and not cfg_host:
            raise HTTPException(404, "Gerät nicht gefunden.")
        src = entry or {"name": cfg_host["name"], "agent": cfg_host.get("agent"),
                        "ssh": cfg_host.get("ssh"), "address": (cfg_host.get("ssh") or {}).get("host")}
        result = await check_remote(src, agent_token_fn())

        def apply(d):
            if entry:
                for x in d.get("hosts") or []:
                    if x["name"] == name:
                        x["check"] = result
                        apply_check(x, result)
                        _store_wol(x)
            else:
                d.setdefault("checks", {})[body.machine] = result
        update(apply)
        poke()
        return result

    @r.post("/alerts")
    def save_alerts(body: AlertsReq, request: Request):
        require_elevated(auth_store, request, auth_enabled)   # das ntfy-Ziel bekäme sonst jede Meldung
        if (state.cfg or {}).get("_setup", {}).get("alerts_locked"):
            raise HTTPException(409, "Benachrichtigungen sind in config.yml eingerichtet und werden dort geändert.")
        if not body.topic.strip():
            update(lambda d: d.pop("alerts", None))
            poke()
            return {"ok": True, "ntfy": None}
        try:
            url = ntfy_url(body.server, body.topic)
        except ValueError as e:
            raise bad(e)
        lang = body.lang if body.lang in ("de", "en") else "de"
        update(lambda d: d.__setitem__("alerts", {"ntfy": url, "lang": lang}))
        poke()
        return {"ok": True, "ntfy": url}

    @r.get("/notify")
    def get_notify():
        out = notify.public(load().get("notify"), _ALERTS_BASE)
        out["live"] = {p["name"]: p for p in (state.snapshot or {}).get("pings") or []}
        return out

    @r.post("/notify")
    async def save_notify(request: Request):
        require_elevated(auth_store, request, auth_enabled)   # sonst könnte jeder mit Lesezugriff Meldungen umleiten
        try:
            new = notify.validate(await request.json(), load().get("notify"))
        except ValueError as e:
            raise bad(e)
        update(lambda d: d.__setitem__("notify", new))
        poke()
        return notify.public(new, _ALERTS_BASE)

    @r.post("/notify/test")
    async def test_notify(body: NotifyTestReq):
        cfg = (state.cfg or {}).get("alerts") or {}
        if body.channel not in notify.CHANNELS or not notify.channel_ready(cfg, body.channel):
            raise HTTPException(400, "Dieser Kanal ist nicht eingerichtet oder nicht eingeschaltet. Erst speichern, dann testen.")
        lang = alerts.TXT.get(cfg.get("lang"), alerts.TXT["de"])
        res = await notify.deliver(cfg, "Test", lang["test"], "tada", only=body.channel)
        err = res.get(body.channel)
        if err:
            raise HTTPException(502, f"Senden fehlgeschlagen: {err}")
        return {"ok": True}

    @r.post("/alerts/test")
    async def test_alerts(body: AlertsReq, request: Request):
        require_elevated(auth_store, request, auth_enabled)   # sonst ließe sich der Server zu beliebigen Zielen schicken (SSRF)
        if body.topic.strip():
            try:
                cfg = {"ntfy": ntfy_url(body.server, body.topic), "lang": body.lang if body.lang in ("de", "en") else "de"}
            except ValueError as e:
                raise bad(e)
        else:
            cfg = (state.cfg or {}).get("alerts") or {}
            if not notify.configured(cfg):
                raise HTTPException(400, "Bitte zuerst ein Thema eingeben.")
        if not await alerts.test(cfg):
            raise HTTPException(502, "Senden fehlgeschlagen: kein Kanal hat die Nachricht angenommen.")
        return {"ok": True}

    @r.post("/complete")
    def complete(body: DoneReq):
        update(lambda d: d.__setitem__("completed", bool(body.completed)))
        poke()
        return {"ok": True}

    onboard.register(r, state, auth_store, auth_enabled, agent_token_fn)
    return r


def apply_check(entry, check):
    """Was die Prüfung über das Gerät gelernt hat, am Eintrag merken."""
    if not entry.get("mac") and check.get("mac"):
        entry["mac"] = check["mac"]
    if check.get("lan_ip") and is_tailscale(entry.get("address")):
        entry["lan_ip"] = check["lan_ip"]


def forget_wol(name):
    for mid in (f"dev:{name}", f"host:{name}"):
        if power.wol_entry(mid):
            power.set_wol_entry(mid, None)


def _store_wol(entry):
    """MAC eines Geräts als Wake-on-LAN-Ziel merken (dev:<name> bzw. host:<name> mit Agent).
    Bei VMs und Raspberry Pis gibt es das nicht: dort auch keinen Knopf anbieten."""
    if no_wol_reason(entry.get("mac"), (entry.get("check") or {}).get("virtual")):
        forget_wol(entry["name"])
        return
    if not entry.get("mac"):
        return
    mid = f"{'host' if entry.get('agent') else 'dev'}:{entry['name']}"
    ip = entry.get("lan_ip") or entry.get("address")
    if is_tailscale(ip):
        ip = None
    try:
        ipaddress.ip_address(ip)
    except (TypeError, ValueError):
        ip = None
    old = power.wol_entry(mid) or {}
    if old.get("mac") == entry["mac"] and old.get("ip") == ip:
        return
    power.set_wol_entry(mid, {"mac": entry["mac"], "ip": ip, "broadcast": power.broadcast_for(ip) if ip else None,
                              "detected": int(time.time())})


def agent_token_ok(given, expected):
    return bool(expected) and hmac.compare_digest(given or "", expected)
