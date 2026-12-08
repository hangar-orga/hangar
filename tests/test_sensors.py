"""Sensor agent against a fake sysfs tree that looks like a Nuvoton NCT6793D."""
import importlib.util
import os

import pytest

spec = importlib.util.spec_from_file_location("hs", os.path.join(os.path.dirname(__file__), "..", "sensors", "hangar_sensors.py"))
hs = importlib.util.module_from_spec(spec)
spec.loader.exec_module(hs)

BIOS = [(20000, 51), (65000, 178), (70000, 255), (70000, 255), (100000, 255)]


@pytest.fixture
def box(tmp_path, monkeypatch):
    nct = tmp_path / "sys/class/hwmon/hwmon0"
    core = tmp_path / "sys/class/hwmon/hwmon1"
    nct.mkdir(parents=True)
    core.mkdir(parents=True)
    files = {"name": "nct6793", "fan2_input": 928, "fan3_input": 0, "pwm2": 60, "pwm2_enable": 5,
             "pwm2_temp_sel": 8, "temp8_input": 23500}
    for k, (t, p) in enumerate(BIOS, 1):
        files[f"pwm2_auto_point{k}_temp"], files[f"pwm2_auto_point{k}_pwm"] = t, p
    for name, value in files.items():
        (nct / name).write_text(str(value))
    for name, value in {"name": "coretemp", "temp1_input": 31000, "temp1_label": "Package id 0",
                        "temp2_input": 29000, "temp2_label": "Core 0"}.items():
        (core / name).write_text(str(value))
    (tmp_path / "boot").write_text("boot-1")
    monkeypatch.setattr(hs, "SYS", str(tmp_path / "sys"))
    monkeypatch.setattr(hs, "STATE_DIR", str(tmp_path / "state"))
    monkeypatch.setenv("HANGAR_BOOT_ID", str(tmp_path / "boot"))

    def chip():
        return [(int((nct / f"pwm2_auto_point{k}_temp").read_text()), int((nct / f"pwm2_auto_point{k}_pwm").read_text()))
                for k in range(1, 6)]
    return chip


def test_reads_temperatures_and_fans(box):
    assert hs.cpu_temperature(hs.temperatures()) == 31.0
    [fan] = hs.fans()                       # empty header fan3 is hidden
    assert fan["id"] == "fan2" and fan["rpm"] == 928 and fan["role"] == "cpu" and fan["source_c"] == 23.5
    assert fan["curve"] == [[20, 20], [65, 70], [70, 100], [70, 100]]   # critical point not editable


def test_curve_write_keeps_critical_point_and_reset_restores(box):
    hs.set_curve("fan2", [[30, 25], [50, 45], [65, 75], [75, 100]])
    assert box()[:4] == [(30000, 64), (50000, 115), (65000, 191), (75000, 255)]
    assert box()[4] == (100000, 255)
    assert hs.fans()[0]["custom"]
    hs.set_curve("fan2", [[30, 30], [50, 50], [65, 80], [70, 100]])     # original stays the firmware one
    hs.reset_curve("fan2")
    assert box() == BIOS
    assert not hs.fans()[0]["custom"]


@pytest.mark.parametrize("points,code", [
    ([[30, 0], [50, 45], [65, 75], [75, 100]], "curve_min"),
    ([[30, 30], [50, 45], [65, 75], [75, 90]], "curve_full"),
    ([[30, 30], [50, 45], [65, 75], [85, 100]], "curve_full"),
    ([[50, 30], [40, 45], [65, 75], [75, 100]], "curve_order"),
    ([[30, 60], [50, 45], [65, 75], [75, 100]], "curve_order"),
    ([[30, 30], [75, 100]], "curve_format"),
    ("nonsense", "curve_format"),
])
def test_dangerous_curves_are_refused(box, points, code):
    with pytest.raises(hs.Refused) as e:
        hs.set_curve("fan2", points)
    assert e.value.code == code
    assert box() == BIOS


def test_service_stop_restores_and_start_reapplies(box, monkeypatch):
    hs.set_curve("fan2", [[30, 25], [50, 45], [65, 75], [75, 100]])
    custom = box()
    hs.restore_all()
    assert box() == BIOS
    monkeypatch.setattr(hs, "ALLOW_FANS", True)
    hs.apply_saved()
    assert box() == custom


def test_unknown_fan_and_disk(box, monkeypatch):
    with pytest.raises(hs.Refused):
        hs.set_curve("../x", [])
    monkeypatch.setattr(hs, "list_disks", lambda: [{"name": "sda"}])
    with pytest.raises(hs.Refused) as e:
        hs.smart_test("sda; rm -rf /", "short")
    assert e.value.code == "unknown_disk"


def test_parse_smart_ata():
    d = hs.parse_smart({
        "smart_status": {"passed": True}, "temperature": {"current": 29}, "power_on_time": {"hours": 58906},
        "endurance_used": {"current_percent": 3},
        "ata_smart_attributes": {"table": [{"id": 5, "name": "Reallocated_Sector_Ct", "value": 100, "worst": 100,
                                            "thresh": 5, "raw": {"value": 0, "string": "0"}},
                                           {"id": 197, "name": "Current_Pending_Sector", "value": 100, "worst": 100,
                                            "thresh": 0, "raw": {"value": 8, "string": "8"}}]},
        "ata_smart_data": {"self_test": {"status": {"value": 249, "remaining_percent": 90},
                                         "polling_minutes": {"short": 1, "extended": 118}}},
        "ata_smart_self_test_log": {"standard": {"table": [{"type": {"string": "Short offline"}, "lifetime_hours": 10,
                                                            "status": {"string": "Completed without error", "passed": True}}]}}})
    assert (d["passed"], d["temp"], d["pending"], d["reallocated"], d["life_left"]) == (True, 29, 8, 0, 97)
    assert d["running"] == {"percent": 10} and d["minutes"] == {"short": 1, "long": 118}
    assert d["tests"][0]["passed"] is True
