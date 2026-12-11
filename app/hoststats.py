import re
import ipaddress
"""Systemwerte eines Hosts lesen. Läuft im Container, liest den Host über /host/proc, /host/sys, /hostfs."""
import glob
import os
import time

import httpx
import psutil

from . import notify, webports

HOST_PROC = "/host/proc" if os.path.isdir("/host/proc") else "/proc"
HOST_SYS = "/host/sys" if os.path.isdir("/host/sys") else "/sys"
HOST_FS = "/hostfs" if os.path.isdir("/hostfs") else "/"
DOCKER_SOCK = "/var/run/docker.sock"
# Der Helfer (helper.py) hat den Docker-Socket; Dashboard und Agent sprechen nur mit ihm. Ohne Helfer (alte
# Compose-Datei, Entwicklung) wird der Docker-Socket direkt benutzt, falls vorhanden.
HELPER_SOCK = os.environ.get("HELPER_SOCK", "/run/hangar/helper.sock")


def use_helper():
    return os.path.exists(HELPER_SOCK) and not os.path.exists(DOCKER_SOCK)


def helper_call(method, path, timeout=10):
    """Anfrage an den Helfer. Fehler werden zu den gleichen Ausnahmen wie bei direktem Docker-Zugriff."""
    with httpx.Client(transport=httpx.HTTPTransport(uds=HELPER_SOCK), timeout=timeout) as c:
        r = c.request(method, f"http://helper{path}")
    if r.status_code < 400:
        return r.json()
    try:
        msg = r.json().get("detail") or r.text
    except ValueError:
        msg = r.text
    raise {400: ValueError, 404: LookupError, 403: PermissionError}.get(r.status_code, RuntimeError)(msg)
psutil.PROCFS_PATH = HOST_PROC
psutil.cpu_percent(interval=None)  # erster Aufruf liefert 0, danach Werte seit dem letzten Aufruf

_IGNORED_IFACES = ("lo", "veth", "docker", "br-", "tailscale", "virbr", "vmbr", "fwbr", "fwpr", "fwln", "tap")
_last_net = None


def _net_bytes():
    rx = tx = 0
    with open(f"{HOST_PROC}/1/net/dev") as f:  # PID 1 = Netz-Namespace des Hosts
        for line in f.readlines()[2:]:
            iface, data = line.split(":", 1)
            if iface.strip().startswith(_IGNORED_IFACES):
                continue
            cols = data.split()
            rx += int(cols[0])
            tx += int(cols[8])
    return rx, tx


def _net_rates():
    global _last_net
    try:
        rx, tx = _net_bytes()
    except OSError:
        return None, None
    now = time.time()
    prev, _last_net = _last_net, (now, rx, tx)
    if not prev:
        return 0.0, 0.0
    dt = max(now - prev[0], 0.001)
    return (rx - prev[1]) / dt, (tx - prev[2]) / dt


def _undervoltage():
    """Raspberry Pi: meldet der Spannungswächter gerade Unterspannung? None, wenn es keinen gibt."""
    for d in glob.glob(f"{HOST_SYS}/class/hwmon/hwmon*"):
        if (_read(f"{d}/name") or "").strip() == "rpi_volt":
            v = _read(f"{d}/in0_lcrit_alarm")
            return None if v is None else v.strip() == "1"
    return None


def _temperature():
    temps = []
    for path in glob.glob(f"{HOST_SYS}/class/thermal/thermal_zone*/temp"):
        try:
            temps.append(int(open(path).read().strip()) / 1000)
        except (OSError, ValueError):
            pass
    return round(max(temps), 1) if temps else None


# ---------------------------------------------------------------- Stromverbrauch
# Intel/AMD: RAPL misst die Leistung des CPU-Pakets (nicht die ganze Maschine).
# Raspberry Pi 4 hat keinen Strom-Sensor: Schätzung aus der CPU-Last (Leerlauf/Volllast laut
# Messungen ohne USB-Geräte). Echte Werte für die ganze Maschine: Steckdose in config.yml eintragen.
_PI_POWER = {"Raspberry Pi 4": (2.7, 6.4), "Raspberry Pi 5": (3.0, 8.5), "Raspberry Pi 3": (1.9, 4.0)}
_last_rapl = None


def _read(path):
    try:
        return open(path).read().strip("\x00\n ") or None
    except OSError:
        return None


def _model():
    """Gerätename (Pi: Devicetree, PC/VM: DMI) und ob es eine virtuelle Maschine ist."""
    model = _read(f"{HOST_SYS}/firmware/devicetree/base/model") or _read(f"{HOST_PROC}/device-tree/model")
    if model:
        return model, False
    vendor = _read(f"{HOST_SYS}/class/dmi/id/sys_vendor") or ""
    product = _read(f"{HOST_SYS}/class/dmi/id/product_name") or ""
    virtual = any(k in f"{vendor} {product}".lower() for k in ("qemu", "kvm", "vmware", "virtualbox", "xen", "hyper-v", "virtual machine"))
    name = "QEMU/KVM" if "qemu" in vendor.lower() else " ".join(x for x in (vendor, product) if x)
    return name or None, virtual


def rapl_total_direct():
    """Summe der CPU-Energiezähler (µJ) oder None. Seit 2020 meist nur für root lesbar."""
    total = 0
    found = False
    for path in glob.glob(f"{HOST_SYS}/class/powercap/intel-rapl:*/energy_uj"):
        if path.count(":") != 1:  # nur Pakete, keine Unterzonen
            continue
        try:
            total += int(open(path).read())
            found = True
        except (OSError, ValueError):
            pass
    return total if found else None


def _rapl_watts():
    global _last_rapl
    total = rapl_total_direct()
    if total is None and os.path.exists(HELPER_SOCK) and glob.glob(f"{HOST_SYS}/class/powercap/intel-rapl:*/energy_uj"):
        try:
            total = helper_call("GET", "/rapl", timeout=3).get("energy_uj")
        except (httpx.HTTPError, OSError, RuntimeError, ValueError, LookupError):
            total = None
    if total is None:
        return None
    now = time.time()
    prev, _last_rapl = _last_rapl, (now, total)
    if not prev or total < prev[1]:
        return None
    return round((total - prev[1]) / 1e6 / max(now - prev[0], 0.001), 1)


def _power(cpu, model):
    w = _rapl_watts()
    if w is not None:
        return w, "rapl"
    for prefix, (idle, full) in _PI_POWER.items():
        if model and model.startswith(prefix):
            return round(idle + (full - idle) * cpu / 100, 1), "estimated"
    return None, None


# ---------------------------------------------------------------- Datenträger
_DISK_FS = {"ext4", "ext3", "ext2", "xfs", "btrfs", "zfs", "f2fs", "ntfs", "ntfs3", "exfat", "fuseblk",
            "fuse.mergerfs", "nfs", "nfs4", "cifs", "smb3"}
_SKIP_MOUNTS = ("/boot", "/snap", "/var/lib/docker", "/var/lib/containers", "/run", "/proc", "/sys", "/dev")


def disks():
    """Alle echten Dateisysteme des Hosts (aus Sicht von PID 1), ohne /boot, Docker-Interna usw."""
    out, seen = [], set()
    try:
        lines = open(f"{HOST_PROC}/1/mounts").read().splitlines()
    except OSError:
        lines = []
    for line in lines:
        dev, mnt, fstype = line.split()[:3]
        mnt = mnt.replace("\\040", " ")
        if fstype not in _DISK_FS or any(mnt == p or mnt.startswith(p + "/") for p in _SKIP_MOUNTS):
            continue
        if dev in seen and fstype != "zfs":  # gleiche Platte mehrfach eingehängt (Bind-Mounts)
            continue
        try:
            st = os.statvfs(HOST_FS + mnt if mnt != "/" else HOST_FS)
        except OSError:
            continue
        total = st.f_blocks * st.f_frsize
        if total < 2 * 1024 ** 3:  # Kleinkram (< 2 GB) weglassen
            continue
        seen.add(dev)
        out.append({"mount": mnt, "device": dev.rsplit("/", 1)[-1], "fstype": fstype, "total": total,
                    "used": total - st.f_bfree * st.f_frsize})
    if not out:  # Rückfall: nur das Root-Dateisystem
        u = psutil.disk_usage(HOST_FS)
        out.append({"mount": "/", "device": None, "fstype": None, "total": u.total, "used": u.used})
    return sorted(out, key=lambda d: (d["mount"] != "/", d["mount"]))


def _hostname():
    try:
        return open(f"{HOST_FS}/etc/hostname").read().strip()
    except OSError:
        return os.uname().nodename


# ---------------------------------------------------------------- Ressourcen pro Container (cgroup v2)
_last_cpu = {}  # Container-ID -> (Zeit, usage_usec)


def _cgroup_dir(cid):
    for d in (f"{HOST_SYS}/fs/cgroup/system.slice/docker-{cid}.scope", f"{HOST_SYS}/fs/cgroup/docker/{cid}"):
        if os.path.isdir(d):
            return d
    return None


def _read_kv(path):
    out = {}
    with open(path) as f:
        for line in f:
            k, _, v = line.partition(" ")
            out[k] = int(v)
    return out


def _container_usage(cid, cores):
    """CPU in % des ganzen Hosts (wie die Host-CPU-Anzeige) und RAM in Bytes."""
    d = _cgroup_dir(cid)
    if not d:
        return None, None
    cpu = mem = None
    try:
        usage = _read_kv(f"{d}/cpu.stat")["usage_usec"]
        now = time.time()
        prev = _last_cpu.get(cid)
        _last_cpu[cid] = (now, usage)
        if prev and usage >= prev[1]:
            cpu = round((usage - prev[1]) / 1e6 / max(now - prev[0], 0.001) / max(cores, 1) * 100, 1)
    except (OSError, KeyError, ValueError):
        pass
    try:
        # wie "docker stats": Gesamt minus wieder freigebbarer Datei-Cache
        current = int(open(f"{d}/memory.current").read())
        mem = current - _read_kv(f"{d}/memory.stat").get("inactive_file", 0)
    except (OSError, ValueError):
        # Raspberry Pi OS schaltet die Speicher-Statistik ab: Prozess-RSS aufsummieren (etwas zu hoch,
        # weil geteilte Bibliotheken mehrfach zählen)
        try:
            total = 0
            for pid in open(f"{d}/cgroup.procs").read().split():
                try:
                    for line in open(f"{HOST_PROC}/{pid}/status"):
                        if line.startswith("VmRSS:"):
                            total += int(line.split()[1]) * 1024
                            break
                except OSError:
                    pass
            mem = total
        except OSError:
            pass
    return cpu, mem


def _ports(ct):
    seen, out = set(), []
    for p in ct.get("Ports") or []:
        key = (p.get("PublicPort"), p.get("PrivatePort"), p.get("Type", "tcp"))
        if key in seen:  # Docker meldet IPv4 und IPv6 getrennt
            continue
        seen.add(key)
        out.append({"public": p.get("PublicPort"), "private": p.get("PrivatePort"), "proto": p.get("Type", "tcp")})
    return sorted(out, key=lambda p: (p["public"] is None, p["public"] or p["private"] or 0))


def _networks(ct):
    nets = (ct.get("NetworkSettings") or {}).get("Networks") or {}
    return [{"name": n, "ip": v.get("IPAddress") or None} for n, v in nets.items()]


def host_ips():
    """IPv4-Adressen des Hosts (aus dem Netz-Namespace von PID 1), eingeteilt in LAN / Tailscale."""
    out, last = [], None
    try:
        lines = open(f"{HOST_PROC}/1/net/fib_trie").read().splitlines()
    except OSError:
        return []
    for line in lines:
        st = line.strip()
        if st.startswith("|--"):
            last = st[3:].strip()
        elif "/32 host LOCAL" in st and last and last not in out:
            out.append(last)
    res = []
    for ip in out:
        a = ipaddress.ip_address(ip)
        if a.is_loopback:
            continue
        if a in ipaddress.ip_network("100.64.0.0/10"):
            kind = "tailscale"
        elif a in ipaddress.ip_network("172.16.0.0/12"):
            kind = "docker"
        else:
            kind = "lan"
        res.append({"ip": ip, "kind": kind})
    order = {"lan": 0, "tailscale": 1, "docker": 2}
    return sorted(res, key=lambda r: (order[r["kind"]], r["ip"]))


CONTAINER_ACTIONS = ("start", "stop", "restart")
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")


def container_action(name, action):
    """Startet/stoppt/startet einen Container neu (über den Helfer). Dashboard, Agent und Helfer sind geschützt."""
    if action not in CONTAINER_ACTIONS:
        raise ValueError(f"unbekannte Aktion {action}")
    if not _NAME_RE.match(name):
        raise ValueError("ungültiger Containername")
    if use_helper():
        return helper_call("POST", f"/docker/containers/{name}/{action}", timeout=70)
    return docker_action_direct(name, action)


def container_update(name, check_only=False):
    """Image ziehen und (ohne check_only) den Container neu anlegen. Über den Helfer, der "updates" erlauben muss."""
    if not _NAME_RE.match(name):
        raise ValueError("ungültiger Containername")
    if use_helper():
        return helper_call("POST", f"/docker/containers/{name}/update?check={'true' if check_only else 'false'}", timeout=1800)
    from . import dockerupdate
    return (dockerupdate.check if check_only else dockerupdate.update)(name)


def docker_action_direct(name, action):
    if action not in CONTAINER_ACTIONS:
        raise ValueError(f"unbekannte Aktion {action}")
    if not _NAME_RE.match(name):
        raise ValueError("ungültiger Containername")
    if not os.path.exists(DOCKER_SOCK):
        raise RuntimeError("kein Docker-Socket")
    with httpx.Client(transport=httpx.HTTPTransport(uds=DOCKER_SOCK), timeout=60) as c:
        r = c.get(f"http://docker/containers/{name}/json")
        if r.status_code == 404:
            raise LookupError(f"Container {name} nicht gefunden")
        r.raise_for_status()
        info = r.json()
        labels = (info.get("Config") or {}).get("Labels") or {}
        image = (info.get("Config") or {}).get("Image", "")
        if labels.get("hangar.protect") == "true" or labels.get("homelab.protect") == "true" or image.startswith(("hangar", "homelab-dashboard")):
            raise PermissionError("Dieser Container ist geschützt (Dashboard/Agent selbst).")
        r = c.post(f"http://docker/containers/{name}/{action}", params=None if action == "start" else {"t": 15})
        if r.status_code not in (204, 304):
            raise RuntimeError(r.json().get("message", r.text) if r.content else f"Docker: HTTP {r.status_code}")
    return {"ok": True, "name": name, "action": action}


def docker_list_direct():
    if not os.path.exists(DOCKER_SOCK):
        raise RuntimeError("kein Docker-Socket")
    with httpx.Client(transport=httpx.HTTPTransport(uds=DOCKER_SOCK), timeout=3) as c:
        r = c.get("http://docker/containers/json", params={"all": "true"})
        r.raise_for_status()
        out = r.json()
        # Host-Netz: Docker listet keine Ports. Nur die im Image angegebenen Portnummern nachschlagen (sonst nichts).
        for ct in out:
            if ct.get("State") == "running" and (ct.get("HostConfig") or {}).get("NetworkMode") == "host":
                info = c.get(f"http://docker/containers/{ct['Id']}/json")
                if info.status_code == 200:
                    exposed = (info.json().get("Config") or {}).get("ExposedPorts") or {}
                    ct["Exposed"] = sorted(int(k.split("/")[0]) for k in exposed if k.endswith("/tcp"))
        return out


def docker_version_direct():
    with httpx.Client(transport=httpx.HTTPTransport(uds=DOCKER_SOCK), timeout=3) as c:
        r = c.get("http://docker/version")
        r.raise_for_status()
        return r.json().get("Version", "?")


def _port_number(value):
    return int(value) if str(value or "").isdigit() and 0 < int(value) < 65536 else None


def containers():
    try:
        if use_helper():
            raw = helper_call("GET", "/docker/containers", timeout=5)
        elif os.path.exists(DOCKER_SOCK):
            raw = docker_list_direct()
        else:
            return None
    except (httpx.HTTPError, OSError, RuntimeError, ValueError, LookupError):
        return None
    out = []
    cores = psutil.cpu_count() or 1
    alive = set()
    for ct in raw:
        cpu = mem = None
        if ct.get("State") == "running":
            alive.add(ct["Id"])
            cpu, mem = _container_usage(ct["Id"], cores)
        status = ct.get("Status", "")
        health = "unhealthy" if "(unhealthy)" in status else "healthy" if "(healthy)" in status else None
        out.append({
            "name": ct["Names"][0].lstrip("/"),
            "image": ct.get("Image", ""),
            "state": ct.get("State", ""),
            "status": status,
            "health": health,
            "project": ct.get("Labels", {}).get("com.docker.compose.project"),
            "id": ct["Id"][:12],
            "ports": _ports(ct),
            "networks": _networks(ct),
            "net_mode": (ct.get("HostConfig") or {}).get("NetworkMode"),
            "_exposed": ct.get("Exposed") or [],
            "_label_port": _port_number(ct.get("Labels", {}).get("hangar.port")),
            # die Weboberfläche von Hangar selbst: ihren Port kennt sie (das Image nennt nur den Standardport)
            "_own_port": _port_number(os.environ.get("PORT", "8080")) if os.environ.get("MODE", "dashboard") == "dashboard"
                         and ct["Names"][0] == "/hangar" else None,
            "protected": ct.get("Labels", {}).get("hangar.protect") == "true" or ct.get("Labels", {}).get("homelab.protect") == "true" or ct.get("Image", "").startswith(("hangar", "homelab-dashboard")),
            "cpu": cpu,
            "mem": mem,
        })
    for cid in set(_last_cpu) - alive:
        del _last_cpu[cid]
    return sorted(out, key=lambda c: (c["state"] != "running", c["name"]))


def collect():
    web = webports.web_ports(HOST_PROC)
    cts = containers()
    if cts is not None:
        webports.assign(cts, web)
    mem = psutil.virtual_memory()
    swap = psutil.swap_memory()
    dl = disks()
    rx, tx = _net_rates()
    cpu = psutil.cpu_percent(interval=None)
    model, virtual = _model()
    power, power_src = (None, None) if virtual else _power(cpu, model)
    return {
        "hostname": _hostname(),
        "ips": host_ips(),
        "model": model,
        "virtual": virtual,
        "cpu": cpu,
        "power": power,
        "power_source": power_src,
        "swap_used": swap.used,
        "swap_total": swap.total,
        "mem_cache": getattr(mem, "cached", 0) + getattr(mem, "buffers", 0),
        "cores": psutil.cpu_count(),
        "load": list(os.getloadavg()),
        "mem_used": mem.total - mem.available,
        "mem_total": mem.total,
        "disk_used": dl[0]["used"],    # Systemplatte (/), für Übersicht und Widget
        "disk_total": dl[0]["total"],
        "disks": dl,
        "temp": _temperature(),
        "undervoltage": _undervoltage(),
        "icmp_in": notify.icmp_echos(HOST_PROC),   # wie oft der Host seit dem Start angepingt wurde
        "uptime": int(time.time() - psutil.boot_time()),
        "net_rx": rx,
        "net_tx": tx,
        "containers": cts,
        "web": web,
    }
