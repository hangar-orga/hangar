#!/usr/bin/env python3
"""Hangar sensors - temperatures, fans and SMART for a bare Linux host (e.g. Proxmox), no Docker needed.

Standard library only; needs smartmontools for disks. Runs as root (SMART and fan registers require it).

Environment (see install.sh):
  SENSORS_TOKEN       shared secret with the dashboard, at least 24 characters (required)
  LISTEN / PORT       address to bind (default 127.0.0.1) and port (default 8766)
  ALLOW_IPS           comma separated client addresses; empty = any (token still required)
  ALLOW_SMART_TESTS   1 = self-tests may be started
  ALLOW_FANS          1 = fan curves may be changed
  TLS_CERT / TLS_KEY  serve HTTPS with this certificate (install.sh creates a self-signed one; the dashboard
                      remembers it on first contact, so the token never travels in clear text)

Fan control writes the curve into the chip's own automatic mode (Nuvoton "Smart Fan IV"), so the hardware
keeps regulating even if this program hangs or dies. The chip's last (critical) point is never touched.
`--restore` puts the firmware curve back; systemd runs it whenever the service stops.
"""
import ctypes
import fcntl
import glob
import hmac
import json
import os
import re
import signal
import ssl
import struct
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

SYS = os.environ.get("HANGAR_SYS", "/sys")
STATE_DIR = os.environ.get("STATE_DIRECTORY", "/var/lib/hangar-sensors")
TOKEN = os.environ.get("SENSORS_TOKEN", "")
ALLOW_IPS = {x.strip() for x in os.environ.get("ALLOW_IPS", "").split(",") if x.strip()}
ALLOW_SMART_TESTS = os.environ.get("ALLOW_SMART_TESTS") == "1"
ALLOW_FANS = os.environ.get("ALLOW_FANS") == "1"

TEMP_CHIPS = {"coretemp": "CPU", "k10temp": "CPU", "zenpower": "CPU", "acpitz": "Mainboard", "cpu_thermal": "CPU"}
DISK_RE = re.compile(r"^(sd[a-z]{1,3}|nvme\d{1,3}n\d{1,3})$")
MIN_PERCENT = 20          # a curve may never let a fan drop below this
FULL_BY = 80              # ... and has to reach 100 % at this temperature at the latest
IDENTIFY_SECONDS = 8
SMART_TTL, SMART_TTL_TESTING = 120, 10

fan_lock = threading.RLock()
smart_lock = threading.Lock()
smart_cache = {}          # disk -> (time, data)
identifying = set()


class Refused(Exception):
    def __init__(self, code, status=400):
        super().__init__(code)
        self.code, self.status = code, status


# ------------------------------------------------------------------ sysfs
def read(path, default=None):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return default


def read_int(path, default=None):
    try:
        return int(read(path))
    except (TypeError, ValueError):
        return default


def write(path, value):
    with open(path, "w") as f:
        f.write(str(value))


def hwmons():
    for d in sorted(glob.glob(f"{SYS}/class/hwmon/hwmon*")):
        yield d, read(f"{d}/name", "")


def temperatures():
    out = []
    for d, name in hwmons():
        if name not in TEMP_CHIPS:
            continue
        for path in sorted(glob.glob(f"{d}/temp*_input"), key=lambda p: int(re.search(r"temp(\d+)_", p).group(1))):
            i = re.search(r"temp(\d+)_", path).group(1)
            v = read_int(path)
            if v is None or not 0 < v < 125000:
                continue
            crit = read_int(f"{d}/temp{i}_crit")
            out.append({"id": f"{name}-{i}", "group": TEMP_CHIPS[name], "label": read(f"{d}/temp{i}_label") or name,
                        "c": round(v / 1000, 1), "crit": round(crit / 1000) if crit and crit > 0 else None})
    return out


def cpu_temperature(temps):
    cpu = [t for t in temps if t["group"] == "CPU"]
    package = [t["c"] for t in cpu if t["label"].lower().startswith(("package", "tctl", "tdie"))]
    return max(package or [t["c"] for t in cpu] or [None], key=lambda x: x or 0)


# ------------------------------------------------------------------ PCIe devices
# Every non-bridge PCI device with driver and link, plus a temperature where the hardware has one: through the
# kernel's hwmon (NVMe, GPUs, ...) or, for Broadcom/LSI SAS HBAs, from the controller itself (MPI "IO Unit Page 7").
_pci_names = {}
_hba_cache = {}


def _lspci_names():
    if _pci_names:
        return _pci_names
    try:
        r = run(["lspci", "-D", "-mm"], timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        return _pci_names
    import shlex
    for line in r.stdout.splitlines():
        try:
            f = shlex.split(line)
        except ValueError:
            continue
        if len(f) >= 4:
            _pci_names[f[0]] = {"class": f[1], "vendor": f[2], "device": f[3]}
    return _pci_names


def _ioc_page(dev, ioc, page_type, page_number):
    """Read one MPI2 configuration page from a mpt2sas/mpt3sas controller (needs root)."""
    class Cmd(ctypes.Structure):
        _fields_ = [("ioc", ctypes.c_uint32), ("port", ctypes.c_uint32), ("max_data", ctypes.c_uint32),
                    ("timeout", ctypes.c_uint32), ("reply", ctypes.c_void_p), ("data_in", ctypes.c_void_p),
                    ("data_out", ctypes.c_void_p), ("sense", ctypes.c_void_p), ("max_reply", ctypes.c_uint32),
                    ("data_in_size", ctypes.c_uint32), ("data_out_size", ctypes.c_uint32),
                    ("max_sense", ctypes.c_uint32), ("sge_offset", ctypes.c_uint32), ("mf", ctypes.c_uint8 * 1)]
    frame = 0x1C                                   # request bytes before the scatter list, which the driver adds
    ioctl = (3 << 30) | (ctypes.sizeof(Cmd) << 16) | (ord("L") << 8) | 20   # MPT2COMMAND / MPT3COMMAND

    def call(fd, action, header, size):
        req = bytearray(frame)
        req[0], req[3] = action, 0x04              # MPI2_FUNCTION_CONFIG
        req[0x14:0x18] = bytes(header)
        reply, data = ctypes.create_string_buffer(256), ctypes.create_string_buffer(max(size, 4))
        sense = ctypes.create_string_buffer(64)
        buf = ctypes.create_string_buffer(Cmd.mf.offset + frame)
        c = Cmd.from_buffer(buf)
        c.ioc, c.timeout = ioc, 10
        c.reply, c.data_in, c.sense = (ctypes.addressof(x) for x in (reply, data, sense))
        if not size:
            c.data_in = None
        c.max_reply, c.data_in_size, c.max_sense, c.sge_offset = 256, size, 64, frame // 4
        buf[Cmd.mf.offset:Cmd.mf.offset + frame] = bytes(req)
        fcntl.ioctl(fd, ioctl, buf, True)
        return bytes(reply.raw), bytes(data.raw[:size])

    fd = os.open(dev, os.O_RDWR)
    try:
        rep, _ = call(fd, 0x00, (0, 0, page_number, page_type), 0)       # PAGE_HEADER
        header = rep[0x14:0x18]
        if struct.unpack_from("<H", rep, 0x0E)[0] & 0x7FFF or not header[1]:
            return None
        return call(fd, 0x01, header, header[1] * 4)[1]                  # PAGE_READ_CURRENT
    finally:
        os.close(fd)


def hba_temperature(addr):
    """°C of a SAS HBA's controller chip, or None."""
    hit = _hba_cache.get(addr)
    if hit and time.time() - hit[0] < 5:
        return hit[1]
    value = None
    try:
        driver = os.path.basename(os.path.realpath(f"{SYS}/bus/pci/devices/{addr}/driver"))
        host = next(iter(glob.glob(f"{SYS}/bus/pci/devices/{addr}/host*/scsi_host/host*")), None)
        if driver in ("mpt3sas", "mpt2sas") and host:
            ioc = read_int(f"{host}/unique_id", 0)
            dev = "/dev/mpt2ctl" if read(f"{host}/proc_name") == "mpt2sas" else "/dev/mpt3ctl"
            page = _ioc_page(dev, ioc, 0x00, 7)                           # IO Unit Page 7
            if page and len(page) >= 0x14:
                raw, unit = struct.unpack_from("<HB", page, 0x10)
                if unit in (1, 2):                                        # 0 = no sensor, 1 = °F, 2 = °C
                    value = round((raw - 32) * 5 / 9, 1) if unit == 1 else float(raw)
    except (OSError, ValueError, struct.error, StopIteration):
        value = None
    _hba_cache[addr] = (time.time(), value)
    return value


def pci_devices():
    names = _lspci_names()
    out = []
    for d in sorted(glob.glob(f"{SYS}/bus/pci/devices/*")):
        addr = os.path.basename(d)
        cls = (read(f"{d}/class") or "0x000000")[2:8]
        if cls.startswith(("0604", "0600", "0601", "0680")):             # bridges: nothing to show
            continue
        n = names.get(addr, {})
        vendor, device = (read(f"{d}/vendor") or "")[2:], (read(f"{d}/device") or "")[2:]
        driver = os.path.basename(os.path.realpath(f"{d}/driver")) if os.path.exists(f"{d}/driver") else None
        speed, width = read(f"{d}/current_link_speed"), read_int(f"{d}/current_link_width")
        max_speed, max_width = read(f"{d}/max_link_speed"), read_int(f"{d}/max_link_width")
        if not speed or speed.startswith("Unknown") or not width or width > 64:     # no PCIe link (iGPU, chipset)
            speed = width = max_speed = max_width = None
        temp = None
        for t in sorted(glob.glob(f"{d}/hwmon/hwmon*/temp1_input")):
            v = read_int(t)
            if v and 0 < v < 150000:
                temp = round(v / 1000, 1)
                break
        if temp is None:
            temp = hba_temperature(addr)
        out.append({"id": addr, "slot": addr.split(":", 1)[-1], "class": n.get("class") or cls, "kind": cls[:4],
                    "name": f"{n.get('vendor', vendor)} {n.get('device', device)}".strip(), "driver": driver,
                    "speed": speed.replace(" PCIe", "") if speed else None, "width": width,
                    "max_speed": max_speed.replace(" PCIe", "") if max_speed else None,
                    "max_width": max_width, "temp": temp})
    return out


# ------------------------------------------------------------------ fans
def curve_points(d, i):
    """Number of auto points the chip offers for pwm i (the last one is the chip's critical point)."""
    n = 0
    while os.path.exists(f"{d}/pwm{i}_auto_point{n + 1}_temp"):
        n += 1
    return n


def fan_chips():
    for d, name in hwmons():
        if re.match(r"^(nct\d|it8|f71|w836)", name):
            yield d, name


def find_fan(fan_id):
    m = re.match(r"^fan(\d)$", str(fan_id))
    if m:
        for d, name in fan_chips():
            if os.path.exists(f"{d}/fan{m.group(1)}_input"):
                return d, name, int(m.group(1))
    raise Refused("unknown_fan", 404)


def controllable(d, name, i):
    return name.startswith("nct") and os.path.exists(f"{d}/pwm{i}") and curve_points(d, i) >= 3


def read_curve(d, i):
    """Editable points as [[°C, percent], ...] - without the chip's critical point."""
    out = []
    for k in range(1, curve_points(d, i)):
        t, p = read_int(f"{d}/pwm{i}_auto_point{k}_temp"), read_int(f"{d}/pwm{i}_auto_point{k}_pwm")
        if t is None or p is None:
            return []
        out.append([round(t / 1000), round(p * 100 / 255)])
    return out


def fans():
    state = load_state()
    out = []
    for d, name in fan_chips():
        for path in sorted(glob.glob(f"{d}/fan*_input")):
            i = int(re.search(r"fan(\d+)_input", path).group(1))
            rpm = read_int(path, 0)
            fid = f"fan{i}"
            if not rpm and fid not in state.get("custom", {}):
                continue  # empty header
            pwm = read_int(f"{d}/pwm{i}")
            sel = read_int(f"{d}/pwm{i}_temp_sel")
            source = read_int(f"{d}/temp{sel}_input") if sel else None
            ctl = controllable(d, name, i)
            out.append({"id": fid, "rpm": rpm, "percent": None if pwm is None else round(pwm * 100 / 255),
                        # Nuvoton wiring convention: first header = case fan, second = CPU fan
                        "role": {1: "chassis", 2: "cpu"}.get(i) if name.startswith("nct") else None,
                        "controllable": ctl, "curve": read_curve(d, i) if ctl else [],
                        "custom": fid in state.get("custom", {}), "identifying": fid in identifying,
                        "source_c": round(source / 1000, 1) if source and 0 < source < 125000 else None})
    return out


def validate_curve(points, n):
    try:
        pts = [[int(round(float(t))), int(round(float(p)))] for t, p in points]
    except (TypeError, ValueError):
        raise Refused("curve_format")
    if len(pts) != n:
        raise Refused("curve_format")
    for (t, p) in pts:
        if not 20 <= t <= 90:
            raise Refused("curve_temp")
        if not MIN_PERCENT <= p <= 100:
            raise Refused("curve_min")
    for a, b in zip(pts, pts[1:]):
        if b[0] < a[0] or b[1] < a[1]:
            raise Refused("curve_order")
    if pts[-1][1] != 100 or pts[-1][0] > FULL_BY:
        raise Refused("curve_full")
    return pts


def raw_curve(d, i):
    n = curve_points(d, i)
    return {"enable": read_int(f"{d}/pwm{i}_enable"),
            "points": [[read_int(f"{d}/pwm{i}_auto_point{k}_temp"), read_int(f"{d}/pwm{i}_auto_point{k}_pwm")]
                       for k in range(1, n)]}


def write_raw(d, i, raw):
    # speeds first, rising: at no moment is a fan slower than both the old and the new curve ask for
    for k, (_, p) in reversed(list(enumerate(raw["points"], 1))):
        write(f"{d}/pwm{i}_auto_point{k}_pwm", p)
    for k, (t, _) in enumerate(raw["points"], 1):
        write(f"{d}/pwm{i}_auto_point{k}_temp", t)
    if raw.get("enable") is not None and read_int(f"{d}/pwm{i}_enable") != raw["enable"]:
        write(f"{d}/pwm{i}_enable", raw["enable"])


def load_state():
    try:
        with open(os.path.join(STATE_DIR, "fans.json")) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_state(state):
    os.makedirs(STATE_DIR, exist_ok=True)
    tmp = os.path.join(STATE_DIR, "fans.json.tmp")
    with open(tmp, "w") as f:
        json.dump(state, f)
    os.replace(tmp, os.path.join(STATE_DIR, "fans.json"))


def boot_id():
    return read(os.environ.get("HANGAR_BOOT_ID", "/proc/sys/kernel/random/boot_id"), "")


def remember_original(state, d, i, fid):
    """Keep the firmware curve of this boot, before the first change."""
    if state.get("boot") != boot_id():
        state["boot"], state["original"] = boot_id(), {}
    state.setdefault("original", {}).setdefault(fid, raw_curve(d, i))


def set_curve(fid, points):
    with fan_lock:
        d, name, i = find_fan(fid)
        if not controllable(d, name, i):
            raise Refused("not_controllable")
        pts = validate_curve(points, curve_points(d, i) - 1)
        state = load_state()
        remember_original(state, d, i, fid)
        raw = {"enable": 5, "points": [[t * 1000, round(p * 255 / 100)] for t, p in pts]}
        save_state(state)
        write_raw(d, i, raw)
        state.setdefault("custom", {})[fid] = raw
        save_state(state)


def reset_curve(fid):
    with fan_lock:
        d, _, i = find_fan(fid)
        state = load_state()
        original = state.get("original", {}).get(fid)
        if original and state.get("boot") == boot_id():
            write_raw(d, i, original)
        state.get("custom", {}).pop(fid, None)
        save_state(state)


def identify(fid):
    """Run one fan at full speed for a few seconds so you can hear which one it is."""
    with fan_lock:
        d, name, i = find_fan(fid)
        if not controllable(d, name, i):
            raise Refused("not_controllable")
        if fid in identifying:
            return
        state = load_state()
        remember_original(state, d, i, fid)
        save_state(state)
        before = raw_curve(d, i)
        write_raw(d, i, {"enable": 5, "points": [[t, 255] for t, _ in before["points"]]})
        identifying.add(fid)

    def done():
        with fan_lock:
            try:
                write_raw(d, i, before)
            finally:
                identifying.discard(fid)
    timer = threading.Timer(IDENTIFY_SECONDS, done)
    timer.daemon = True
    timer.start()


def restore_all():
    """Back to the firmware curve (service stop / crash). Saved custom curves are kept for the next start."""
    state = load_state()
    if state.get("boot") != boot_id():
        return
    for fid, original in state.get("original", {}).items():
        try:
            d, _, i = find_fan(fid)
            write_raw(d, i, original)
        except (OSError, Refused) as e:
            print(f"could not restore {fid}: {e}", file=sys.stderr)


def apply_saved():
    if not ALLOW_FANS:
        return
    for fid, raw in load_state().get("custom", {}).items():
        try:
            with fan_lock:
                d, name, i = find_fan(fid)
                if controllable(d, name, i):
                    state = load_state()
                    remember_original(state, d, i, fid)
                    save_state(state)
                    write_raw(d, i, raw)
        except (OSError, Refused) as e:
            print(f"could not apply saved curve for {fid}: {e}", file=sys.stderr)


# ------------------------------------------------------------------ disks / SMART
def run(cmd, timeout=40):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def list_disks():
    r = run(["lsblk", "-J", "-b", "-d", "-o", "NAME,TYPE,SIZE,ROTA,MODEL"])
    out = []
    for d in json.loads(r.stdout or "{}").get("blockdevices", []):
        if d.get("type") == "disk" and DISK_RE.match(d.get("name", "")) and int(d.get("size") or 0) > 0:
            out.append(d)
    return out


def parse_scsi(j):
    """SAS / SCSI disks (also SATA disks behind a SAS HBA, which answer as SCSI): there are no ATA attributes,
    but an error counter log and a self-test log."""
    log = j.get("scsi_error_counter_log") or {}
    uncorrected = sum((log.get(k) or {}).get("total_uncorrected_errors") or 0 for k in ("read", "write", "verify"))
    out = {
        "passed": (j.get("smart_status") or {}).get("passed"),
        "temp": (j.get("temperature") or {}).get("current"),
        "hours": (j.get("power_on_time") or {}).get("hours"),
        "cycles": (j.get("scsi_start_stop_cycle_counter") or {}).get("accumulated_start_stop_cycles"),
        "reallocated": j.get("scsi_grown_defect_list"),
        "pending": None, "uncorrectable": uncorrected if log else None, "crc": None, "life_left": None,
        "attributes": [], "running": None, "tests": [],
        "minutes": {"short": 2, "long": -(-(j.get("scsi_extended_self_test_seconds") or 0) // 60) or None},
    }
    for kind in ("read", "write", "verify"):
        e = log.get(kind)
        if e:
            out["attributes"] += [
                {"id": None, "name": f"{kind} errors corrected", "raw": str(e.get("total_errors_corrected"))},
                {"id": None, "name": f"{kind} errors uncorrected", "raw": str(e.get("total_uncorrected_errors"))},
                {"id": None, "name": f"{kind} data processed (GB)", "raw": str(e.get("gigabytes_processed"))}]
    for i in range(5):
        e = j.get(f"scsi_self_test_{i}")
        if not e:
            continue
        res = e.get("result") or {}
        code = (e.get("code") or {}).get("string") or ""
        if res.get("value") == 15 or "progress" in (res.get("string") or "").lower():
            out["running"] = {"percent": None}
            continue
        out["tests"].append({"type": code, "result": res.get("string"),
                             "passed": True if res.get("value") == 0 else False if res.get("value") else None,
                             "hours": (e.get("power_on_time") or {}).get("hours")})
    return out


def parse_smart(j):
    """The parts of `smartctl -j -a` the dashboard shows. ATA, NVMe and SCSI/SAS."""
    if "ata_smart_attributes" not in j and any(k.startswith("scsi_") for k in j):
        return parse_scsi(j)
    attrs = {a["id"]: a for a in (j.get("ata_smart_attributes") or {}).get("table", [])}
    nvme = j.get("nvme_smart_health_information_log") or {}

    def raw(*ids):
        for i in ids:
            if i in attrs:
                return attrs[i]["raw"]["value"]
        return None
    wear = (j.get("endurance_used") or {}).get("current_percent", nvme.get("percentage_used"))
    out = {
        "passed": (j.get("smart_status") or {}).get("passed"),
        "temp": (j.get("temperature") or {}).get("current"),
        "hours": (j.get("power_on_time") or {}).get("hours"),
        "cycles": j.get("power_cycle_count"),
        "reallocated": raw(5),
        "pending": raw(197),
        "uncorrectable": raw(198, 187) if attrs else nvme.get("media_errors"),
        "crc": raw(199),
        "life_left": None if wear is None else max(0, 100 - wear),
        "attributes": [{"id": a["id"], "name": a["name"].replace("_", " "), "value": a.get("value"),
                        "worst": a.get("worst"), "thresh": a.get("thresh"), "raw": a["raw"].get("string")}
                       for a in attrs.values()] or
                      [{"id": None, "name": k.replace("_", " "), "raw": str(v)} for k, v in nvme.items()
                       if isinstance(v, (int, float))],
        "running": None, "tests": [], "minutes": {},
    }
    st = (j.get("ata_smart_data") or {}).get("self_test") or {}
    status = st.get("status") or {}
    if status.get("value", 0) >> 4 == 15:
        out["running"] = {"percent": 100 - status.get("remaining_percent", (status["value"] & 15) * 10)}
    polling = st.get("polling_minutes") or {}
    out["minutes"] = {"short": polling.get("short"), "long": polling.get("extended")}
    log = (j.get("ata_smart_self_test_log") or {})
    log = log.get("standard") or log.get("extended") or {}
    for e in log.get("table", [])[:5]:
        s = e.get("status") or {}
        out["tests"].append({"type": (e.get("type") or {}).get("string"), "result": s.get("string"),
                             "passed": s.get("passed"), "hours": e.get("lifetime_hours")})
    nlog = j.get("nvme_self_test_log") or {}
    if (nlog.get("current_self_test_operation") or {}).get("value"):
        out["running"] = {"percent": nlog.get("current_self_test_completion_percent", 0)}
    for e in nlog.get("table", [])[:5]:
        res = e.get("self_test_result") or {}
        out["tests"].append({"type": (e.get("self_test_code") or {}).get("string"), "result": res.get("string"),
                             "passed": True if res.get("value") == 0 else False if res.get("value") in (5, 6, 7) else None,
                             "hours": e.get("power_on_hours")})
    return out


def disk_info(entry):
    name = entry["name"]
    base = {"disk": name, "model": (entry.get("model") or name).strip(), "size": int(entry.get("size") or 0),
            "kind": "nvme" if name.startswith("nvme") else "hdd" if entry.get("rota") in (True, 1, "1") else "ssd"}
    with smart_lock:
        t, data = smart_cache.get(name, (0, None))
        ttl = SMART_TTL_TESTING if data and data.get("running") else SMART_TTL
        if time.time() - t < ttl:
            return {**base, **data}
        try:
            # -n standby: never spin up a sleeping disk just to look at it
            r = run(["smartctl", "-j", "-a", "-n", "standby", f"/dev/{name}"])
            j = json.loads(r.stdout or "{}")
        except (OSError, subprocess.TimeoutExpired, ValueError):
            return {**base, **(data or {}), "error": True}
        if "smart_status" in j or "temperature" in j:
            data = {**parse_smart(j), "standby": False}
        elif r.returncode & 2:
            data = {**(data or {}), "standby": True}
        else:
            data = {"passed": None, "unsupported": True}
        smart_cache[name] = (time.time(), data)
        return {**base, **data}


def smart_test(disk, kind):
    if disk not in {d["name"] for d in list_disks()}:
        raise Refused("unknown_disk", 404)
    args = {"short": ["-t", "short"], "long": ["-t", "long"], "abort": ["-X"]}.get(kind)
    if not args:
        raise Refused("unknown_action")
    r = run(["smartctl", *args, f"/dev/{disk}"])
    with smart_lock:
        smart_cache.pop(disk, None)
    if r.returncode & 7:
        raise Refused("smart_failed", 502)


def snapshot():
    temps = temperatures()
    disks = []
    try:
        disks = [disk_info(d) for d in list_disks()]
    except (OSError, subprocess.TimeoutExpired, ValueError) as e:
        print(f"disks not readable: {e}", file=sys.stderr)
    with fan_lock:
        fan_list = fans()
    try:
        pcie = pci_devices()
    except (OSError, ValueError) as e:
        print(f"PCIe not readable: {e}", file=sys.stderr)
        pcie = []
    # controllers with a temperature (SAS HBA, NVMe, GPU ...) also show up next to the other temperatures
    temps += [{"id": f"pci-{p['id']}", "group": "PCIe", "label": p["name"], "c": p["temp"], "crit": None}
              for p in pcie if p["temp"] is not None and p["kind"] != "0108"]
    return {"version": 1, "cpu_temp": cpu_temperature(temps), "temps": temps, "fans": fan_list, "disks": disks,
            "pcie": pcie,
            "allow": {"smart_tests": ALLOW_SMART_TESTS, "fans": ALLOW_FANS},
            "limits": {"min_percent": MIN_PERCENT, "full_by": FULL_BY}}


# ------------------------------------------------------------------ HTTP
class Handler(BaseHTTPRequestHandler):
    server_version = "hangar-sensors"
    timeout = 20

    def reply(self, status, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def authorized(self):
        if ALLOW_IPS and self.client_address[0] not in ALLOW_IPS:
            return False
        return hmac.compare_digest(self.headers.get("X-Agent-Token", "").encode(), TOKEN.encode())

    def do_GET(self):
        if not self.authorized():
            return self.reply(401, {"error": "token"})
        if self.path != "/sensors":
            return self.reply(404, {"error": "not_found"})
        self.reply(200, snapshot())

    def do_POST(self):
        if not self.authorized():
            return self.reply(401, {"error": "token"})
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if not 0 < length <= 4096:
                raise Refused("bad_request")
            body = json.loads(self.rfile.read(length))
            if self.path == "/smart/test":
                if not ALLOW_SMART_TESTS:
                    raise Refused("smart_off", 403)
                smart_test(body.get("disk"), body.get("type"))
            elif self.path == "/fans":
                if not ALLOW_FANS:
                    raise Refused("fans_off", 403)
                action, fid = body.get("action"), body.get("id")
                if action == "curve":
                    set_curve(fid, body.get("points"))
                elif action == "reset":
                    reset_curve(fid)
                elif action == "identify":
                    identify(fid)
                else:
                    raise Refused("unknown_action")
                print(f"fan {fid}: {action} {body.get('points') or ''} from {self.client_address[0]}")
            else:
                raise Refused("not_found", 404)
        except Refused as e:
            return self.reply(e.status, {"error": e.code})
        except (ValueError, AttributeError):
            return self.reply(400, {"error": "bad_request"})
        except (OSError, subprocess.TimeoutExpired) as e:
            print(f"{self.path} failed: {e}", file=sys.stderr)
            return self.reply(502, {"error": "failed"})
        self.reply(200, {"ok": True})

    def log_message(self, *args):
        pass  # polled every few seconds; only changes and errors are logged


def main():
    if "--restore" in sys.argv:
        restore_all()
        return
    if len(TOKEN) < 24:
        sys.exit("SENSORS_TOKEN is missing or too short (at least 24 characters)")
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    apply_saved()
    server = ThreadingHTTPServer((os.environ.get("LISTEN", "127.0.0.1"), int(os.environ.get("PORT", "8766"))), Handler)
    scheme = "http"
    if os.environ.get("TLS_CERT") and os.environ.get("TLS_KEY"):
        ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        ctx.minimum_version = ssl.TLSVersion.TLSv1_2
        ctx.load_cert_chain(os.environ["TLS_CERT"], os.environ["TLS_KEY"])
        # handshake in the request thread, so a slow client cannot block the listener
        server.socket = ctx.wrap_socket(server.socket, server_side=True, do_handshake_on_connect=False)
        scheme = "https"
    print(f"listening on {scheme}://{server.server_address[0]}:{server.server_address[1]}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
