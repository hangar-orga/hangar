import asyncio

import pytest

from app import alerts


def snap(online=True, ct_state="running", disk=(10, 100), svc_up=True, status="Up 3 hours"):
    return {"hosts": [{"name": "pi", "online": online, "stats": {
        "temp": 50, "disks": [{"mount": "/data", "used": disk[0], "total": disk[1]}],
        "containers": [{"name": "web", "state": ct_state, "status": status, "health": None}]}}],
        "proxmox": None, "services": [{"name": "Jellyfin", "up": svc_up}]}


def test_problem_detection():
    assert alerts.problems(snap(), {}) == {}
    p = alerts.problems(snap(online=False, svc_up=False), {"lang": "en"})
    assert p == {"host:pi": "pi is offline", "svc:Jellyfin": "Jellyfin is unreachable"}
    p = alerts.problems(snap(ct_state="exited", status="Exited (137) 1 min ago", disk=(95, 100)), {"lang": "de"})
    assert set(p) == {"ct:pi:web", "disk:pi:/data"}


def test_clean_exit_and_ignore():
    assert alerts.problems(snap(ct_state="exited", status="Exited (0) 2 hours ago"), {}) == {}
    assert alerts.problems(snap(online=False), {"ignore": ["pi"]}) == {}


@pytest.fixture
def rig(monkeypatch, tmp_path):
    monkeypatch.setattr(alerts, "STATE_FILE", str(tmp_path / "alerts.json"))
    sent, clock = [], [1000.0]

    async def fake_send(cfg, title, msg, tag, high=False):
        sent.append((title, msg))
        return True
    monkeypatch.setattr(alerts, "send", fake_send)
    monkeypatch.setattr(alerts.time, "time", lambda: clock[0])
    a, cfg = alerts.Alerter(), {"ntfy": "http://x/topic", "lang": "en"}

    def poll(s, after=10, events=()):
        clock[0] += after
        asyncio.run(a.check(s, cfg, events))
    return a, sent, poll


def test_alert_once_after_delay_then_resolve(rig):
    _, sent, poll = rig
    down, up = snap(online=False), snap()
    poll(down)
    assert sent == []                      # could be a blip
    poll(down)
    poll(down)
    assert sent == [("Problem", "pi is offline")]   # exactly once
    poll(up)
    assert len(sent) == 1                  # has to stay fine for the delay too
    poll(up)
    assert sent[-1] == ("Resolved", "Back to normal (was: pi is offline)")


def test_ram_must_stay_high_and_is_not_resolved_while_offline(rig):
    _, sent, poll = rig
    high = snap()
    high["hosts"][0]["stats"].update(mem_used=85, mem_total=100)
    poll(high)
    poll(high, after=200)
    assert sent == []
    poll(high, after=100)
    assert sent[-1][1] == "pi: RAM at 85 % (limit 80 %, for 5 min)"
    poll(snap(online=False))
    poll(snap(online=False))
    assert [m for t, m in sent if t == "Resolved"] == []   # unknown is not "fine"


def test_restart_stopped_vm_and_lockout(rig):
    _, sent, poll = rig

    def s(up, vm):
        d = snap()
        d["hosts"][0]["stats"]["uptime"] = up
        d["proxmox"] = [{"name": "pve", "online": True, "uptime": 500, "storage": [],
                         "guests": [{"vmid": 100, "name": "arr", "type": "qemu", "status": vm},
                                    {"vmid": 101, "name": "off-anyway", "type": "qemu", "status": "stopped"}]}]
        return d
    poll(s(5000, "running"))
    poll(s(30, "stopped"), events=["10.0.0.9"])
    poll(s(40, "stopped"))
    msgs = [m for _, m in sent]
    assert "pi was restarted" in msgs and "VM arr is no longer running (stopped)" in msgs
    assert "Sign-in locked: too many failed attempts from 10.0.0.9" in msgs
    assert not any("off-anyway" in m for m in msgs)


def test_smart_problems_stay_open_without_data_and_test_end_is_reported(rig):
    _, sent, poll = rig

    def s(sensors=True, pending=0, running=None):
        d = snap()
        node = {"name": "pve", "online": True, "storage": [], "guests": []}
        if sensors:
            node["sensors"] = {"cpu_temp": 40, "disks": [{"disk": "sda", "model": "HDD", "kind": "hdd", "temp": 30,
                               "passed": True, "pending": pending, "running": running,
                               "tests": [{"result": "Completed without error", "passed": True}]}]}
        d["proxmox"] = [node]
        return d
    poll(s(pending=8, running={"percent": 10}))
    poll(s(pending=8, running={"percent": 50}))
    assert sent[-1][1] == "HDD (sda): 8 bad or reallocated sectors"
    poll(s(sensors=False))
    poll(s(sensors=False))
    assert not [m for t, m in sent if t == "Resolved"]
    poll(s(pending=8))
    assert sent[-1] == ("Notice", "SMART self-test HDD (sda) finished: Completed without error")


def test_disabled_without_channel():
    a = alerts.Alerter()
    asyncio.run(a.check(snap(online=False), {}))
    assert a.sent == {}
