"""Erfundene Daten für DEMO=1, damit man die Oberfläche ohne echte Hosts ansehen kann."""
import random
import time

GB = 1024 ** 3
_walk = {}
_start = time.time()


def _w(key, base, spread, lo=0, hi=100):
    v = _walk.get(key, base) + random.uniform(-spread, spread)
    v = min(max(v, lo), hi) * 0.85 + base * 0.15
    _walk[key] = v
    return round(v, 1)


_PORTS = {"homeassistant": None, "pihole": [(53, 53, "udp"), (53, 53, "tcp"), (8081, 80, "tcp")], "beszel": [(8090, 8090, "tcp")],
          "sonarr": [(8989, 8989, "tcp")], "radarr": [(7878, 7878, "tcp")], "prowlarr": [(9696, 9696, "tcp")],
          "qbittorrent": [(8080, 8080, "tcp"), (6881, 6881, "tcp"), (6881, 6881, "udp")], "jellyfin": [(8096, 8096, "tcp")],
          "bazarr": [(6767, 6767, "tcp")], "tv-sign": [(8085, 80, "tcp")]}


def _ct(name, image, project, state="running", health=None):
    status = "Up 3 days" if state == "running" else "Exited (1) 2 hours ago"
    if health:
        status += f" ({health})"
    running = state == "running"
    seed = sum(map(ord, name))
    ports = _PORTS.get(name)
    return {"name": name, "image": image, "state": state, "status": status, "health": health, "project": project,
            "id": f"{seed:012x}", "protected": False,
            "net_mode": "host" if ports is None and name in _PORTS else f"{project}_default",
            "networks": [] if ports is None and name in _PORTS else [{"name": f"{project}_default", "ip": f"172.18.0.{seed % 200 + 2}"}],
            "ports": [{"public": a, "private": b, "proto": c} for a, b, c in (ports or [])],
            "web": [8123] if name == "homeassistant" else [],
            "cpu": _w("ct" + name, seed % 9 + 0.5, 1.5, 0, 100) if running else None,
            "mem": (seed % 7 + 1) * 90 * 1024 ** 2 if running else None}


def _host(name, hostname, cores, mem_total, disk_total, disk_used, cpu_base, mem_base, temp_base, containers):
    up = int(time.time() - _start) + 86400 * 4
    cpu = _w(name + "cpu", cpu_base, 8)
    pi = name.startswith("pi")
    power = round((2.7 + 3.7 * cpu / 100) if pi else (14 + 0.5 * cpu), 1)
    lan = {"pi-ha": "192.168.178.20", "pi-sign": "192.168.178.21", "arr-vm": "192.168.178.40"}.get(name, "192.168.178.99")
    ts = {"pi-ha": "100.82.10.1", "pi-sign": "100.82.10.2", "arr-vm": "100.102.10.3"}.get(name, "100.64.0.9")
    return {"name": name, "online": True, "vmid": 100 if name == "arr-vm" else None, "actions": ["containers", "updates"],
            "parent": "Proxmox-Host" if name == "arr-vm" else None, "stats": {
        "hostname": hostname, "cpu": cpu, "cores": cores, "version": "0.2.15" if name == "arr-vm" else "0.2.18",
        "ips": [{"ip": lan, "kind": "lan"}, {"ip": ts, "kind": "tailscale"}, {"ip": "172.17.0.1", "kind": "docker"}],
        "model": "Raspberry Pi 4 Model B Rev 1.5" if pi else "QEMU/KVM", "virtual": not pi,
        "power": power if pi else None, "power_source": "estimated" if pi else None,
        "swap_used": 0.1 * GB, "swap_total": 1 * GB, "mem_cache": 0.8 * GB,
        "load": [round(cpu_base / 25, 2)] * 3,
        "mem_used": mem_total * _w(name + "mem", mem_base, 2) / 100, "mem_total": mem_total,
        "disk_used": min(disk_used, 30 * GB), "disk_total": min(disk_total, 60 * GB),
        "disks": [{"mount": "/", "device": "sda", "fstype": "ext4", "used": min(disk_used, 30 * GB), "total": min(disk_total, 60 * GB)}]
        + ([{"mount": "/data", "device": "sdb", "fstype": "ext4", "used": disk_used, "total": disk_total}] if disk_total > 60 * GB else []),
        "temp": _w(name + "t", temp_base, 1.5, 30, 90) if temp_base else None,
        "uptime": up, "net_rx": _w(name + "rx", 400_000, 300_000, 0, 5e7), "net_tx": _w(name + "tx", 90_000, 60_000, 0, 5e7),
        "containers": containers,
        "web": [{"port": 8123, "scheme": "http", "title": "Home Assistant"}, {"port": 19999, "scheme": "http", "title": "Netdata"}] if name == "pi-ha" else [],
    }}


def snapshot():
    hosts = [
        _host("pi-ha", "pi-ha", 4, 4 * GB, 64 * GB, 21 * GB, 14, 48, 52, [
            _ct("homeassistant", "ghcr.io/home-assistant/home-assistant:stable", "ha", health="healthy"),
            _ct("tv-sign", "tv-sign:latest", "sign"),
            _ct("beszel", "henrygd/beszel", "beszel"),
            _ct("beszel-agent", "henrygd/beszel-agent", "beszel"),
            _ct("old-service", "nginx:1.21", "legacy", state="exited"),
        ]),
        _host("pi-sign", "pi-sign", 4, 2 * GB, 32 * GB, 7 * GB, 6, 31, 46, [
            _ct("pihole", "pihole/pihole", "pihole", health="healthy"),
            _ct("tv-sign", "tv-sign:latest", "sign"),
        ]),
        _host("arr-vm", "arr", 4, 8 * GB, 14_500 * GB, 9_800 * GB, 22, 63, None, [
            _ct("sonarr", "lscr.io/linuxserver/sonarr", "arr"),
            _ct("radarr", "lscr.io/linuxserver/radarr", "arr"),
            _ct("prowlarr", "lscr.io/linuxserver/prowlarr", "arr"),
            _ct("qbittorrent", "lscr.io/linuxserver/qbittorrent", "arr", health="unhealthy"),
            _ct("jellyfin", "jellyfin/jellyfin", "arr"),
            _ct("bazarr", "lscr.io/linuxserver/bazarr", "arr", state="exited"),
        ]),
    ]
    proxmox = [{
        "name": "pve", "online": True, "cpu": _w("pvecpu", 18, 6), "cores": 8,
        "ips": [{"ip": "192.168.178.10", "kind": "lan"}, {"ip": "100.64.0.10", "kind": "tailscale"}],
        "web": [{"port": 8006, "scheme": "https", "title": "Proxmox VE"}],
        "mem_used": 32 * GB * _w("pvemem", 55, 2) / 100, "mem_total": 32 * GB, "uptime": 86400 * 12,
        "guests": [
            {"vmid": 100, "name": "arr", "type": "vm", "status": "running", "cpu": _w("vm100", 20, 6), "cpus": 4,
             "mem_used": 5.1 * GB, "mem_total": 8 * GB, "uptime": 86400 * 4},
            {"vmid": 101, "name": "nas", "type": "vm", "status": "stopped", "cpu": 0, "cpus": 2,
             "mem_used": 0, "mem_total": 4 * GB, "uptime": 0, "ips": []},
            {"vmid": 200, "name": "tailscale-exit", "type": "lxc", "status": "running", "cpu": _w("ct200", 1, 1),
             "cpus": 1, "mem_used": 0.2 * GB, "mem_total": 0.5 * GB, "uptime": 86400 * 12,
             "ips": [{"ip": "192.168.178.50", "kind": "lan"}]},
        ],
        "storage": [
            {"name": "local-lvm", "type": "lvmthin", "used": 610 * GB, "total": 1800 * GB},
            {"name": "media", "type": "dir", "used": 9_800 * GB, "total": 14_500 * GB},
        ],
    }]
    services = [
        {"name": "Proxmox", "url": "https://proxmox:8006", "group": "Infrastruktur", "host": "pve", "up": True, "code": 200, "ms": 18},
        {"name": "Pi-hole", "url": "http://pi-sign/admin", "group": "Infrastruktur", "host": "pi-sign", "up": True, "code": 200, "ms": 9},
        {"name": "Home Assistant", "url": "http://pi-ha:8123", "group": "Smart Home", "host": "pi-ha", "up": True, "code": 200, "ms": 41},
        {"name": "Sonarr", "url": "http://arr-vm:8989", "group": "Medien", "host": "arr-vm", "up": True, "code": 401, "ms": 23},
        {"name": "Radarr", "url": "http://arr-vm:7878", "group": "Medien", "host": "arr-vm", "up": True, "code": 401, "ms": 25},
        {"name": "Prowlarr", "url": "http://arr-vm:9696", "group": "Medien", "host": "arr-vm", "up": True, "code": 401, "ms": 22},
        {"name": "qBittorrent", "url": "http://arr-vm:8080", "group": "Medien", "host": "arr-vm", "up": False, "code": None, "ms": 4000},
        {"name": "Jellyfin", "url": "http://arr-vm:8096", "group": "Medien", "host": "arr-vm", "up": True, "code": 200, "ms": 31},
    ]
    return {"hosts": hosts, "proxmox": proxmox, "services": services, "errors": []}


def backfill(db, now=None):
    """Demo: 30 Tage erfundenen Verlauf mit Tagesrhythmus, damit die Diagramme etwas zeigen."""
    import math
    now = now or time.time()
    snap = snapshot()
    keys = {}
    for h in snap["hosts"]:
        s = h["stats"]
        keys[h["name"]] = {"cpu": s["cpu"], "mem": 100 * s["mem_used"] / s["mem_total"], "temp": s.get("temp"),
                           "power": s.get("power"), "rx": s.get("net_rx") or 2e5, "tx": s.get("net_tx") or 5e4}
    for n in snap["proxmox"] or []:
        keys[f"pve:{n['name']}"] = {"cpu": n["cpu"], "mem": 100 * n["mem_used"] / n["mem_total"]}
        for g in n["guests"]:
            if g["status"] == "running":
                keys[f"vm:{n['name']}:{g['vmid']}"] = {"cpu": g["cpu"], "mem": 100 * g["mem_used"] / g["mem_total"]}
    rnd = random.Random(7)

    def point(base, t, k):
        day = math.sin((t % 86400) / 86400 * 2 * math.pi - 1.9)       # abends mehr los
        spike = 2.2 if rnd.random() < 0.01 else 1.0
        p = {}
        for m in ("cpu", "mem", "temp", "power", "rx", "tx"):
            b = base.get(m)
            if b is None:
                p[m] = None
                continue
            amp = {"cpu": 0.45, "mem": 0.08, "temp": 0.08, "power": 0.15, "rx": 0.8, "tx": 0.8}[m]
            v = b * (1 + amp * day + rnd.uniform(-amp, amp) * 0.5) * (spike if m in ("cpu", "rx", "power") else 1)
            p[m] = round(max(0.0, min(v, 100.0) if m in ("cpu", "mem") else v), 1)
        return p
    minutes, samples = [], []
    for k, base in keys.items():
        for t in range(int(now - 30 * 86400) // 60 * 60, int(now) - 3600, 60):
            minutes.append((k, t, point(base, t, k)))
        for t in range(int(now) - 3600, int(now) - 5, 10):
            samples.append((k, t, point(base, t, k)))
    db._insert("minutes", minutes)
    db._insert("samples", samples)
