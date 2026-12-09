"""Dashboard side of "Hangar sensors" (sensors/hangar_sensors.py on the Proxmox host).

config.yml:  proxmox.sensors: http://<host>:8766      .env:  SENSORS_TOKEN=...
The token is separate from AGENT_TOKEN on purpose: that agent runs as root on the hypervisor.
"""
import os
import time

import httpx

from . import tlspin

ERRORS = {
    "token": "Sensor-Dienst lehnt das Token ab (SENSORS_TOKEN prüfen).",
    "smart_off": "SMART-Tests sind auf dem Host aus (ALLOW_SMART_TESTS=1 setzen).",
    "fans_off": "Lüftersteuerung ist auf dem Host aus (ALLOW_FANS=1 setzen).",
    "unknown_disk": "Datenträger nicht gefunden.",
    "unknown_fan": "Lüfter nicht gefunden.",
    "not_controllable": "Dieser Lüfter lässt sich nicht steuern.",
    "curve_format": "Die Kurve ist unvollständig.",
    "curve_temp": "Temperaturen müssen zwischen 20 und 90 °C liegen.",
    "curve_min": "Kein Punkt darf unter 20 % liegen.",
    "curve_order": "Temperatur und Drehzahl dürfen von links nach rechts nicht sinken.",
    "curve_full": "Der letzte Punkt muss 100 % sein und bei höchstens 80 °C liegen.",
    "smart_failed": "Der Datenträger hat den Test nicht angenommen.",
}


def _headers():
    return {"X-Agent-Token": os.environ.get("SENSORS_TOKEN", "")}


async def fetch(client, url):
    r = await client.get(url.rstrip("/") + "/sensors", headers=_headers(), timeout=25)
    r.raise_for_status()
    return r.json()


async def post(url, path, body):
    """Forward an action. Returns None on success, otherwise a readable (German) message."""
    try:
        async with await tlspin.client(url, timeout=45) as c:
            r = await c.post(url.rstrip("/") + path, json=body, headers=_headers())
    except httpx.HTTPError:
        return "Sensor-Dienst nicht erreichbar."
    if r.status_code == 200:
        return None
    try:
        code = r.json().get("error")
    except ValueError:
        code = None
    return ERRORS.get(code, f"Sensor-Dienst: Fehler {r.status_code}.")


# ---------------------------------------------------------------- demo
_demo = {"curves": {}, "tests": {}}
_BIOS = {"fan1": [[30, 60], [70, 100], [70, 100], [70, 100]], "fan2": [[20, 20], [65, 70], [70, 100], [70, 100]]}


def demo(walk):
    cpu = round(walk("pvetemp", 41, 1.5), 1)
    fans = []
    for fid, role, rpm in (("fan1", "chassis", 790), ("fan2", "cpu", 930)):
        curve = _demo["curves"].get(fid) or _BIOS[fid]
        fans.append({"id": fid, "role": role, "rpm": round(walk(fid, rpm, 20, 300, 2000)), "percent": 60 if fid == "fan1" else 28,
                     "controllable": True, "curve": curve, "custom": fid in _demo["curves"], "identifying": False,
                     "source_c": cpu})
    disks = []
    for disk, kind, model, size, hours, temp, extra in (
            ("sda", "hdd", "Seagate IronWolf 8TB", 8_001_563_222_016, 21433, 34, {}),
            ("sdb", "ssd", "Samsung SSD 870 EVO 1TB", 1_000_204_886_016, 6868, 27, {"life_left": 97})):
        started = _demo["tests"].get(disk)
        running = {"percent": min(90, int((time.time() - started) * 5))} if started and time.time() - started < 20 else None
        disks.append({"disk": disk, "kind": kind, "model": model, "size": size, "passed": True, "temp": temp, "hours": hours,
                      "cycles": 412, "reallocated": 0, "pending": 0, "uncorrectable": 0, "crc": 0, "life_left": None,
                      "standby": False, "running": running, "minutes": {"short": 2, "long": 740 if kind == "hdd" else 85},
                      "tests": [{"type": "Short offline", "result": "Completed without error", "passed": True, "hours": hours - 30}],
                      "attributes": [{"id": 5, "name": "Reallocated Sector Ct", "value": 100, "worst": 100, "thresh": 10, "raw": "0"},
                                     {"id": 9, "name": "Power On Hours", "value": 76, "worst": 76, "thresh": 0, "raw": str(hours)},
                                     {"id": 194, "name": "Temperature Celsius", "value": 66, "worst": 50, "thresh": 0, "raw": str(temp)}],
                      **extra})
    temps = [{"id": "coretemp-1", "group": "CPU", "label": "Package id 0", "c": cpu, "crit": 100}] + [
        {"id": f"coretemp-{i + 2}", "group": "CPU", "label": f"Core {i}", "c": round(cpu - 3 + i % 2, 1), "crit": 100} for i in range(4)
    ] + [{"id": "acpitz-1", "group": "Mainboard", "label": "acpitz", "c": 28.0, "crit": None}]
    hba = round(walk("hbatemp", 62, 0.8, 50, 80), 1)
    temps.append({"id": "pci-0000:01:00.0", "group": "PCIe", "label": "SAS HBA", "c": hba, "crit": None})
    pcie = [{"id": "0000:01:00.0", "slot": "01:00.0", "class": "Serial Attached SCSI controller", "kind": "0107",
             "name": "Broadcom / LSI SAS2308 PCI-Express Fusion-MPT SAS-2", "driver": "mpt3sas", "speed": "8.0 GT/s", "width": 8,
             "max_speed": "8.0 GT/s", "max_width": 8, "temp": hba},
            {"id": "0000:04:00.0", "slot": "04:00.0", "class": "Ethernet controller", "kind": "0200",
             "name": "Realtek RTL8111/8168 Gigabit Ethernet", "driver": "r8169", "speed": "2.5 GT/s", "width": 1,
             "max_speed": "2.5 GT/s", "max_width": 1, "temp": None},
            {"id": "0000:00:17.0", "slot": "00:17.0", "class": "SATA controller", "kind": "0106", "name": "Intel Chipset SATA Controller",
             "driver": "ahci", "speed": None, "width": None, "max_speed": None, "max_width": None, "temp": None}]
    return {"version": 1, "cpu_temp": cpu, "temps": temps, "fans": fans, "disks": disks, "pcie": pcie,
            "allow": {"smart_tests": True, "fans": True}, "limits": {"min_percent": 20, "full_by": 80}}


def demo_action(path, body):
    if path == "/smart/test":
        if body.get("type") == "abort":
            _demo["tests"].pop(body.get("disk"), None)
        else:
            _demo["tests"][body.get("disk")] = time.time()
    elif body.get("action") == "curve":
        _demo["curves"][body.get("id")] = body.get("points")
    elif body.get("action") == "reset":
        _demo["curves"].pop(body.get("id"), None)
