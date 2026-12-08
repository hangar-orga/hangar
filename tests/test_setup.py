import asyncio
import json
import os
import time

import pytest
from fastapi.testclient import TestClient

from app import main, setup


# ---------------------------------------------------------------- Eingaben prüfen (keine Injection)
@pytest.mark.parametrize("bad", ["", "a;b", "$(reboot)", "x" * 41, "-rf", "a\nb", "ä"])
def test_names_are_strict(bad):
    with pytest.raises(ValueError):
        setup.check_name(bad)


@pytest.mark.parametrize("bad", ["", "1.2.3.4; reboot", "$(id)", "host name", "-oProxyCommand=x", "a..b", "0.0.0.0",
                                 "224.0.0.1", "x" * 254, "`id`", "a/b", "host:22"])
def test_addresses_reject_injection(bad):
    with pytest.raises(ValueError):
        setup.check_address(bad)


def test_addresses_are_normalised():
    assert setup.check_address(" 192.168.1.10 ") == "192.168.1.10"
    assert setup.check_address("Mein-Pi.tail1234.ts.net.") == "mein-pi.tail1234.ts.net"
    assert setup.check_address("fd7a:115c:a1e0::1") == "fd7a:115c:a1e0::1"


def test_mac_user_port_url_topic():
    assert setup.check_mac("A8-A1-59-12-34-56") == "a8:a1:59:12:34:56"
    assert setup.check_mac("a8a159123456") == "a8:a1:59:12:34:56"
    assert setup.check_mac("") is None
    for bad in ("ff:ff:ff:ff:ff:ff", "01:00:5e:00:00:01", "a8:a1:59:12:34", "a8:a1-59:12:34:56"):
        with pytest.raises(ValueError):
            setup.check_mac(bad)
    assert setup.check_user("admin") == "admin"
    for bad in ("root;id", "-l", "a b", "$USER"):
        with pytest.raises(ValueError):
            setup.check_user(bad)
    with pytest.raises(ValueError):
        setup.check_port(70000)
    assert setup.check_url("http://192.168.1.5:8765/", "Agent-Adresse") == "http://192.168.1.5:8765"
    for bad in ("ftp://x", "http://user:pw@host", "javascript:alert(1)", "http://a b"):
        with pytest.raises(ValueError):
            setup.check_url(bad)
    assert setup.ntfy_url("https://ntfy.sh/", "my_topic-1") == "https://ntfy.sh/my_topic-1"
    for bad in ("", "a/b", "a b", "../x", "x" * 65):
        with pytest.raises(ValueError):
            setup.ntfy_url("https://ntfy.sh", bad)


# ---------------------------------------------------------------- Prüfskript auswerten
def test_remote_caps_from_script_output():
    out = "\n".join(["root=0", "sudo=1", "user=admin", "ethtool=1", "nic=enp3s0", "wol_supports=pumbg", "wol=g",
                     "smartctl=1", "smart_dev=/dev/sda", "smart_rc=0", "smart_sudo=1", "fans=2", "pwm=2", "pwm_writable=0",
                     "systemctl=1", "power=1", "docker=3", "mac=02:00:5e:10:20:30", "garbage line", "BAD=1"])
    kv = setup.parse_remote(out)
    assert "BAD" not in kv
    caps = setup.caps_from_ssh(kv)
    assert caps["wol"]["state"] == "ok" and caps["wol"]["code"] == "rwol_on"
    assert caps["smart"]["code"] == "rsmart_sudo"
    assert caps["fans"]["state"] == "partial"
    assert caps["power"]["code"] == "rpower_sudo"
    assert caps["docker"]["code"] == "rdocker_perm"


def test_remote_caps_when_tools_are_missing():
    caps = setup.caps_from_ssh(setup.parse_remote("ethtool=0\nsmartctl=0\nfans=x\nsystemctl=0\ndocker=0\n"))
    assert caps["wol"]["state"] == "unknown"
    assert caps["smart"]["state"] == "off" and caps["power"]["state"] == "off" and caps["fans"]["state"] == "off"
    caps = setup.caps_from_ssh(setup.parse_remote("ethtool=1\nwol_supports=pumbg\nwol=d\nsystemctl=1\npower=0\n"))
    assert caps["wol"]["code"] == "rwol_off" and caps["power"]["code"] == "rpower_noperm"


def test_selftest_never_raises():
    st = setup.selftest()
    assert set(st["checks"]) == {"smart", "fans", "wol", "nic_wol", "docker", "power", "tailscale", "scan"}
    for c in st["checks"].values():
        assert c["state"] in ("ok", "partial", "off", "unknown") and c["code"]
    json.dumps(st)


def test_tailscale_missing_is_a_status_not_an_error(monkeypatch):
    monkeypatch.setattr(setup, "TAILSCALE_SOCKET", "/nonexistent/tailscaled.sock")
    monkeypatch.setattr(setup.shutil, "which", lambda name: None)
    st = setup.tailscale_status()
    assert st == {"installed": False, "running": False, "state": None, "error": None, "peers": [], "self": None}


def test_tailscale_parses_cli_json(monkeypatch):
    data = {"BackendState": "Running", "Self": {"HostName": "mein-pi", "DNSName": "mein-pi.tail.ts.net.",
                                                 "TailscaleIPs": ["100.64.0.10", "fd7a::1"], "OS": "linux", "Online": True},
            "Peer": {"k1": {"HostName": "proxmox", "TailscaleIPs": ["100.64.0.11"], "OS": "linux", "Online": False},
                     "k2": {"HostName": "iphone", "TailscaleIPs": ["fd7a::2", "100.1.2.3"], "OS": "iOS", "Online": True}}}
    monkeypatch.setattr(setup.shutil, "which", lambda name: "/usr/bin/tailscale" if name == "tailscale" else None)
    monkeypatch.setattr(setup, "_run", lambda args, timeout=10: (0, json.dumps(data), ""))
    st = setup.tailscale_status()
    assert st["running"] and st["self"]["ip"] == "100.64.0.10"
    assert [p["name"] for p in st["peers"]] == ["iphone", "proxmox"]   # online first
    assert st["peers"][0]["ip"] == "100.1.2.3"


# ---------------------------------------------------------------- config.yml + Assistent
def test_merge_without_config_adds_local_host_and_devices(tmp_path, monkeypatch):
    monkeypatch.setattr(setup, "SETUP_FILE", str(tmp_path / "setup.json"))
    setup.save({"features": {"wol": True, "power_actions": True, "evil": True},
                "local": {"name": "Neuer-Pi", "actions": ["containers", "power", "rm -rf"]},
                "hosts": [{"name": "NAS", "address": "192.168.1.20", "mac": "a8:a1:59:12:34:56", "ssh": {"user": "admin", "port": 22}},
                          {"name": "VM", "address": "192.168.1.21", "agent": "http://192.168.1.21:8765"}],
                "alerts": {"ntfy": "https://ntfy.sh/abc"}})
    cfg = setup.merge_config({})
    assert cfg["hosts"][0] == {"name": "Neuer-Pi", "local": True, "actions": ["containers", "power"]}
    assert cfg["hosts"][1]["agent"] == "http://192.168.1.21:8765"
    assert cfg["devices"][0]["name"] == "NAS" and cfg["devices"][0]["ssh"]["host"] == "192.168.1.20"
    assert cfg["features"] == {"wol": True, "power_actions": True}
    assert cfg["alerts"]["ntfy"] == "https://ntfy.sh/abc"
    assert cfg["_setup"]["managed_hosts"] is True


def test_config_yml_wins(tmp_path, monkeypatch):
    monkeypatch.setattr(setup, "SETUP_FILE", str(tmp_path / "setup.json"))
    setup.save({"features": {"wol": True, "terminal": True}, "hosts": [{"name": "pi", "address": "10.0.0.2"}],
                "alerts": {"ntfy": "https://ntfy.sh/from-wizard"}})
    cfg = setup.merge_config({"hosts": [{"name": "Pi", "local": True}], "features": {"wol": False},
                              "alerts": {"ntfy": "https://ntfy.sh/from-yaml"}})
    assert [h["name"] for h in cfg["hosts"]] == ["Pi"]          # kein automatischer lokaler Host, Name schon vergeben
    assert cfg["devices"] == []
    assert cfg["features"] == {"wol": False, "terminal": True}
    assert cfg["alerts"]["ntfy"] == "https://ntfy.sh/from-yaml"
    assert cfg["_setup"]["features_locked"] == ["wol"] and cfg["_setup"]["alerts_locked"]


def test_missing_or_directory_config_does_not_crash(tmp_path, monkeypatch):
    monkeypatch.setattr(setup, "SETUP_FILE", str(tmp_path / "setup.json"))
    os.mkdir(tmp_path / "config.yml")   # so legt Docker eine fehlende Datei an
    monkeypatch.setenv("CONFIG", str(tmp_path / "config.yml"))
    cfg = main.load_config()
    assert cfg["hosts"][0]["local"] is True


def test_capability_gating():
    assert setup.cap_off({"power": {"state": "off"}}, "power")
    assert not setup.cap_off({"power": {"state": "unknown"}}, "power")
    assert not setup.cap_off({}, "power")


def test_reach_counts_refused_port_as_online():
    import socket
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()   # Port ist jetzt zu: Verbindung wird abgelehnt, Host antwortet aber
    on, ms = asyncio.run(setup.reach("127.0.0.1", (port,)))
    assert on and ms is not None


# ---------------------------------------------------------------- API (Demo-Modus)
@pytest.fixture(scope="module")
def c():
    with TestClient(main.app) as client:
        for _ in range(50):
            if main.state.snapshot.get("updated"):
                break
            time.sleep(0.1)
        client.post("/api/auth/setup", json={"username": "admin", "password": "a-long-password"})
        client.post("/api/auth/login", json={"username": "admin", "password": "a-long-password"})
        yield client


def test_setup_api_needs_login():
    with TestClient(main.app) as anon:
        assert anon.get("/api/setup/state").status_code == 401
        assert anon.post("/api/setup/scan").status_code == 401


def test_setup_state_and_selftest(c):
    st = c.get("/api/setup/state").json()
    assert "selftest" in st and st["pubkey"].startswith("ssh-ed25519 ")
    r = c.post("/api/setup/selftest")
    assert r.status_code == 200 and "checks" in r.json()
    assert c.get("/api/setup/tailscale").status_code == 200


def test_add_host_validates_and_stores(c, monkeypatch):
    async def fake_check(entry, token=""):
        return {"checked": 1, "via": [], "caps": {"power": setup.res("ok", "rpower_root")}, "mac": "a8:a1:59:00:00:09"}
    monkeypatch.setattr(setup, "check_remote", fake_check)
    r = c.post("/api/setup/hosts", json={"name": "NAS", "address": "1.2.3.4; reboot"}, headers={"X-Lang": "en"})
    assert r.status_code == 400 and "Invalid address" in r.json()["detail"]
    r = c.post("/api/setup/hosts", json={"name": "Test-NAS", "address": "192.168.178.40", "ssh_user": "admin"})
    assert r.status_code == 200, r.text
    assert r.json()["mac"] == "a8:a1:59:00:00:09"            # aus der Prüfung übernommen
    assert any(h["name"] == "Test-NAS" for h in c.get("/api/setup/state").json()["hosts"])
    assert setup.power.wol_entry("dev:Test-NAS")["mac"] == "a8:a1:59:00:00:09"
    assert c.delete("/api/setup/hosts/Test-NAS").status_code == 200
    assert setup.power.wol_entry("dev:Test-NAS") is None


def test_alerts_validation_and_test_without_network(c, monkeypatch):
    r = c.post("/api/setup/alerts", json={"server": "https://ntfy.sh", "topic": "bad topic"})
    assert r.status_code == 400
    sent = []

    async def fake_test(cfg):
        sent.append(cfg)
        return True
    monkeypatch.setattr(setup.alerts, "test", fake_test)
    r = c.post("/api/setup/alerts/test", json={"server": "https://ntfy.example.org", "topic": "hangar-xyz", "lang": "en"})
    assert r.status_code == 200 and sent[0]["ntfy"] == "https://ntfy.example.org/hangar-xyz"
    assert c.post("/api/setup/alerts", json={"topic": "hangar-xyz"}).json()["ntfy"] == "https://ntfy.sh/hangar-xyz"
    assert c.post("/api/setup/alerts", json={"topic": ""}).json()["ntfy"] is None


def test_overview_has_devices_and_setup_info(c):
    snap = c.get("/api/overview").json()
    assert "devices" in snap and "setup" in snap
    assert {d["name"] for d in snap["devices"]} >= {"NAS", "Gaming-PC"}


def test_complete(c):
    assert c.post("/api/setup/complete", json={"completed": True}).status_code == 200
    assert c.get("/api/setup/state").json()["completed"] is True
    c.post("/api/setup/complete", json={"completed": False})
