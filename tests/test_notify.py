"""Benachrichtigungen im Dashboard: Prüfung der Eingaben, Regeln, Kanäle, Ping-Überwachung, eingehende Pings."""
import asyncio
import json
import time

import httpx
import pytest
from fastapi.testclient import TestClient

from app import alerts, main, notify


def body(**over):
    b = {"channels": {
        "ntfy": {"on": True, "url": "https://ntfy.sh/geheim-thema-12345", "token": "", "level": "all"},
        "pushover": {"on": True, "token": "apptoken-ABCDEFGHIJ", "user": "userkey-KLMNOPQRST", "level": "high"},
        "email": {"on": True, "host": "smtp.example.org", "port": 587, "security": "starttls", "user": "me",
                  "password": "pw-secret-9876", "from": "hangar@example.org", "to": "me@example.org, you@example.org"},
        "webhook": {"on": False, "url": ""}},
        "rules": {"disk": {"on": True, "limit": 90}, "ram": {"on": False, "limit": 85, "minutes": 3},
                  "incoming_ping": {"on": True, "count": 8, "cooldown": 5}},
        "delay_seconds": 20, "lang": "en", "ignore": ["web"],
        "ping": {"targets": [{"name": "Router", "address": "192.168.2.1", "fails": 2, "interval": 15, "latency_ms": 50}]}}
    b.update(over)
    return b


# ---------------------------------------------------------------- Eingaben
def test_validate_accepts_and_keeps_old_secrets():
    new = notify.validate(body(), {})
    assert new["channels"]["email"]["to"] == "me@example.org, you@example.org"
    assert new["rules"]["disk"] == {"on": True, "limit": 90}
    again = body()
    again["channels"]["pushover"]["token"] = ""          # leer = alten Wert behalten
    again["channels"]["email"]["password"] = ""
    again["channels"]["ntfy"]["url"] = ""
    kept = notify.validate(again, new)
    assert kept["channels"]["pushover"]["token"] == "apptoken-ABCDEFGHIJ"
    assert kept["channels"]["email"]["password"] == "pw-secret-9876"
    assert kept["channels"]["ntfy"]["url"] == "https://ntfy.sh/geheim-thema-12345"


@pytest.mark.parametrize("mutate", [
    lambda b: b["channels"]["ntfy"].update(url="ftp://x"),
    lambda b: b["channels"]["email"].update(to="not-an-address"),
    lambda b: b["channels"]["email"].update(to="a@b.de\nBcc: x@y.de"),
    lambda b: b["channels"]["email"].update(port=70000),
    lambda b: b["channels"]["email"].update(**{"from": ""}),
    lambda b: b["channels"]["pushover"].update(user=""),
    lambda b: b["rules"]["disk"].update(limit=500),
    lambda b: b["ping"]["targets"][0].update(address="-c 100 8.8.8.8"),
    lambda b: b["ping"]["targets"][0].update(address="a b"),
    lambda b: b["ping"]["targets"][0].update(name="../x"),
    lambda b: b["ping"]["targets"].append(dict(b["ping"]["targets"][0])),    # doppelter Name
    lambda b: b.update(ignore=["x"] * 51),
    lambda b: b.update(delay_seconds=-1),
])
def test_validate_rejects_bad_input(mutate):
    b = body()
    mutate(b)
    with pytest.raises(ValueError):
        notify.validate(b, {})


def test_public_view_never_contains_secrets():
    new = notify.validate(body(), {})
    view = json.dumps(notify.public(new, {}))
    for secret in ("geheim-thema-12345", "apptoken-ABCDEFGHIJ", "userkey-KLMNOPQRST", "pw-secret-9876"):
        assert secret not in view
    pub = notify.public(new, {})
    assert pub["channels"]["pushover"]["token_set"] is True and pub["channels"]["pushover"]["token_hint"] == "…GHIJ"
    assert pub["channels"]["email"]["password_set"] is True and pub["channels"]["email"]["to"].startswith("me@")


def test_config_yml_values_show_up_and_dashboard_overrides_them():
    base = {"ntfy": "https://ntfy.sh/aus-config", "lang": "de", "disk_percent": 70}
    pub = notify.public({}, base)
    assert pub["channels"]["ntfy"]["on"] and pub["channels"]["ntfy"]["from_config"]
    assert pub["rules"]["disk"]["limit"] == 70 and pub["rules"]["incoming_ping"]["on"] is False
    # im Dashboard ausgeschaltet -> die Engine sieht den Kanal nicht mehr
    nf = notify.validate({"channels": {"ntfy": {"on": False}}}, {})
    eff = notify.effective(base, nf)
    assert "ntfy" not in eff and not notify.configured(eff)


def test_effective_maps_rules_and_thresholds():
    eff = notify.effective({}, notify.validate(body(), {}))
    assert eff["disk_percent"] == 90 and eff["ram_percent"] == 85 and eff["ram_minutes"] == 3
    assert "ram" in eff["rules_off"] and "disk" not in eff["rules_off"] and "incoming_ping" not in eff["rules_off"]
    assert eff["incoming_ping_count"] == 8 and eff["delay_seconds"] == 20 and eff["lang"] == "en"
    assert eff["levels"] == {"ntfy": "all", "pushover": "high", "email": "all"}
    assert eff["email"]["host"] == "smtp.example.org" and eff["ping_targets"][0]["name"] == "Router"
    assert notify.effective({}, None)["rules_off"] == ["incoming_ping"]      # Standard: Erkennung eingehender Pings aus


# ---------------------------------------------------------------- Versand
REAL_CLIENT = httpx.AsyncClient


def fake_http(monkeypatch, calls, status=200):
    def handler(req):
        calls.append((str(req.url), req.content.decode()))
        return httpx.Response(status)
    monkeypatch.setattr(notify.httpx, "AsyncClient", lambda **kw: REAL_CLIENT(transport=httpx.MockTransport(handler), **kw))


def test_deliver_goes_to_every_channel_and_respects_level(monkeypatch):
    calls, mails = [], []
    fake_http(monkeypatch, calls)
    monkeypatch.setattr(notify, "_send_mail", lambda e, subj, text: mails.append((e["to"], subj, text)))
    cfg = notify.effective({}, notify.validate(body(), {}))
    res = asyncio.run(notify.deliver(cfg, "Problem", "pi is offline", "warning", high=False))
    assert res == {"ntfy": None, "email": None}                       # Pushover steht auf "nur wichtige"
    assert mails == [("me@example.org, you@example.org", "Hangar: Problem", "pi is offline")]
    res = asyncio.run(notify.deliver(cfg, "Problem", "pi is offline", "warning", high=True))
    assert set(res) == {"ntfy", "pushover", "email"} and all(v is None for v in res.values())
    assert any("pushover.net" in u and "priority=1" in b for u, b in calls)
    asyncio.run(notify.deliver(cfg, "Test", "x", "tada", only="pushover"))      # ein Test ignoriert die Stufe


def test_deliver_reports_errors_per_channel(monkeypatch):
    fake_http(monkeypatch, [], status=500)

    def boom(*a):
        raise OSError("Connection refused")
    monkeypatch.setattr(notify, "_send_mail", boom)
    cfg = notify.effective({}, notify.validate(body(), {}))
    res = asyncio.run(notify.deliver(cfg, "T", "m", "x", high=True))
    assert res["ntfy"] == "HTTP 500" and res["email"] == "Connection refused"
    assert asyncio.run(alerts.send(cfg, "T", "m", "x", high=True)) is False


# ---------------------------------------------------------------- Regeln in der Engine
def snap(**over):
    s = {"hosts": [{"name": "pi", "online": True, "stats": {
        "temp": 80, "mem_used": 95, "mem_total": 100, "cpu": 99,
        "disks": [{"mount": "/", "used": 95, "total": 100}],
        "containers": [{"name": "web", "state": "exited", "status": "Exited (1)", "health": None}]}}],
        "proxmox": None, "services": [{"name": "Jellyfin", "up": False}]}
    s.update(over)
    return s


def test_rules_switch_categories_off_and_use_thresholds():
    all_on = alerts.problems(snap(), {"lang": "en"})
    assert {"ct:pi:web", "disk:pi:/", "temp:pi", "svc:Jellyfin", "ram:pi", "cpu:pi"} <= set(all_on)
    off = ["container", "disk", "temp", "service", "ram", "cpu"]
    assert alerts.problems(snap(), {"lang": "en", "rules_off": off}) == {}
    assert "disk:pi:/" not in alerts.problems(snap(), {"lang": "en", "disk_percent": 99})


def test_ping_targets_become_problems():
    pings = [{"name": "Router", "address": "192.168.2.1", "up": False, "need": 3, "slow": False, "ms": None, "limit": 0},
             {"name": "NAS", "address": "nas", "up": True, "need": 3, "slow": True, "ms": 120.4, "limit": 50},
             {"name": "OK", "address": "x", "up": True, "need": 3, "slow": False, "ms": 1, "limit": 0}]
    p = alerts.problems({"hosts": [], "pings": pings}, {"lang": "en"})
    assert p == {"ping:Router": "Router (192.168.2.1) does not answer ping (3 attempts)",
                 "pinglat:NAS": "NAS (nas): ping takes 120 ms (limit 50 ms)"}
    assert alerts.problems({"hosts": [], "pings": pings}, {"rules_off": ["ping"]}) == {}


@pytest.fixture
def rig(monkeypatch, tmp_path):
    monkeypatch.setattr(alerts, "STATE_FILE", str(tmp_path / "alerts.json"))
    sent, clock = [], [1000.0]

    async def fake_send(cfg, title, msg, tag, high=False):
        sent.append((title, msg))
        return True
    monkeypatch.setattr(alerts, "send", fake_send)
    monkeypatch.setattr(alerts.time, "time", lambda: clock[0])
    a = alerts.Alerter()

    def poll(s, cfg, after=10, events=()):
        clock[0] += after
        asyncio.run(a.check(s, cfg, events))
    return sent, poll


def host(n):
    return {"hosts": [{"name": "pi", "online": True, "stats": {"icmp_in": n, "uptime": 1000}}], "proxmox": None, "services": []}


def test_incoming_pings_alert_once_per_cooldown(rig):
    sent, poll = rig
    cfg = {"ntfy": "http://x", "lang": "en", "rules_off": [], "incoming_ping_count": 5, "incoming_ping_cooldown_min": 10}
    poll(host(100), cfg)
    poll(host(102), cfg)                           # Hangars eigener Takt: 2 Pings -> nichts
    assert sent == []
    poll(host(110), cfg)                           # 8 Pings in der letzten Minute
    assert len(sent) == 1 and sent[0][1].startswith("pi was pinged 10×")
    poll(host(140), cfg)
    assert len(sent) == 1                          # Sperrzeit
    poll(host(200), cfg, after=700)
    assert len(sent) == 2
    off = dict(cfg, rules_off=["incoming_ping"])
    poll(host(900), off)
    assert len(sent) == 2                          # ausgeschaltet


def test_resolved_messages_can_be_turned_off(rig):
    sent, poll = rig
    cfg = {"ntfy": "http://x", "lang": "en", "rules_off": ["resolved"]}
    down, up = snap(), {"hosts": [{"name": "pi", "online": True, "stats": {}}], "proxmox": None, "services": []}
    for _ in range(3):
        poll(down, cfg)
    n = len(sent)
    assert n >= 1
    for _ in range(3):
        poll(up, cfg)
    assert len(sent) == n and "Resolved" not in [t for t, _ in sent]


# ---------------------------------------------------------------- Ping-Überwachung
def test_ping_monitor_counts_failures_and_recovers(monkeypatch):
    results = iter([(None, "icmp"), (None, "icmp"), (None, "icmp"), (3.2, "icmp")])

    async def fake_probe(addr):
        return next(results)
    monkeypatch.setattr(notify, "probe", fake_probe)
    targets = [{"name": "R", "address": "1.2.3.4", "fails": 3, "interval": 0, "latency_ms": 0}]
    m = notify.PingMonitor()
    states = []
    for _ in range(4):
        asyncio.run(m.update(targets))
        states.append(m.snapshot(targets)[0]["up"])
    assert states == [None, None, False, True]      # erst nach 3 Fehlversuchen "weg"
    assert m.snapshot([])[0:1] == [] and asyncio.run(m.update([])) is None and m.state == {}


def test_icmp_counter_is_read_from_proc(tmp_path):
    (tmp_path / "net").mkdir()
    (tmp_path / "net/snmp").write_text("Icmp: InMsgs InErrors InEchos InEchoReps\nIcmp: 10 0 7 3\nTcp: x\nTcp: 1\n")
    assert notify.icmp_echos(str(tmp_path)) == 7
    assert notify.icmp_echos(str(tmp_path / "nope")) is None


# ---------------------------------------------------------------- Schnittstelle
@pytest.fixture(scope="module")
def c():
    with TestClient(main.app) as client:
        for _ in range(50):
            if main.state.snapshot.get("updated"):
                break
            time.sleep(0.1)
        client.post("/api/auth/setup", json={"username": "admin", "password": "a-long-password"})
        assert client.post("/api/auth/login", json={"username": "admin", "password": "a-long-password"}).status_code == 200
        yield client


def test_api_roundtrip_hides_secrets_and_needs_fresh_login(c):
    r = c.post("/api/setup/notify", json=body())
    assert r.status_code == 200, r.text
    assert "apptoken-ABCDEFGHIJ" not in r.text and "pw-secret-9876" not in r.text
    got = c.get("/api/setup/notify").json()
    assert got["channels"]["pushover"]["token_set"] and got["rules"]["ram"]["on"] is False
    assert got["ping"]["targets"][0]["name"] == "Router" and "Router" in got["live"]
    eff = main.setup.merge_config({})["alerts"]
    assert eff["pushover_token"] == "apptoken-ABCDEFGHIJ" and eff["disk_percent"] == 90
    assert c.get("/api/alerts").json()["pushover"] is True
    bad = body()
    bad["channels"]["email"]["to"] = "kaputt"
    assert c.post("/api/setup/notify", json=bad).status_code == 400
    c.cookies.delete("hd_elev")
    assert c.post("/api/setup/notify", json=body()).status_code == 403          # frische Anmeldung nötig


def test_api_test_endpoint(c, monkeypatch):
    calls = []
    fake_http(monkeypatch, calls)
    c.post("/api/auth/login", json={"username": "admin", "password": "a-long-password"})
    assert c.post("/api/setup/notify/test", json={"channel": "webhook"}).status_code == 400    # nicht eingerichtet
    assert c.post("/api/setup/notify/test", json={"channel": "bogus"}).status_code == 400
    assert c.post("/api/setup/notify/test", json={"channel": "pushover"}).status_code == 200
    assert any("pushover.net" in u for u, _ in calls)
    fake_http(monkeypatch, [], status=500)
    r = c.post("/api/setup/notify/test", json={"channel": "ntfy"})
    assert r.status_code == 502 and "HTTP 500" in r.json()["detail"]


# ---------------------------------------------------------------- Nachbesserungen aus der eigenen Durchsicht
@pytest.mark.parametrize("bad", [[], "x", {"channels": []}, {"channels": {"ntfy": []}}, {"channels": {"ntfy": "x"}},
                                 {"rules": [1]}, {"rules": {"disk": 5}}, {"ping": []}, {"ping": {"targets": [1]}}, {"ping": {"targets": "x"}}])
def test_malformed_input_is_a_value_error_never_a_crash(bad):
    try:
        notify.validate(bad, {})
    except ValueError:
        pass


def test_hints_never_reveal_topic_or_url_parts():
    new = notify.validate(body(), {})
    pub = notify.public(new, {})
    assert pub["channels"]["ntfy"]["url_hint"] == "ntfy.sh"
    assert "geheim-thema" not in json.dumps(pub)


# ---------------------------------------------------------------- SSRF: Security-Test 0.2.24 (Red/Blue-Lab)
@pytest.mark.parametrize("host", ["127.0.0.1", "127.0.0.53", "localhost", "169.254.169.254", "::1", "[::1]"])
def test_reject_internal_target_blocks_loopback_and_link_local(host):
    with pytest.raises(ValueError):
        notify.reject_internal_target(host)


@pytest.mark.parametrize("host", ["ntfy.sh", "10.0.0.5", "192.168.1.50", "my-ntfy.example.org"])
def test_reject_internal_target_allows_external_and_lan_hosts(host):
    notify.reject_internal_target(host)   # darf nicht werfen


@pytest.mark.parametrize("channel,url_field", [("ntfy", "url"), ("webhook", "url")])
def test_validate_rejects_loopback_notification_targets(channel, url_field):
    b = body()
    b["channels"][channel] = {"on": True, url_field: "http://127.0.0.1:8091/hook", "token": "", "level": "all"}
    with pytest.raises(ValueError):
        notify.validate(b, {})


def test_validate_rejects_loopback_email_server():
    b = body()
    b["channels"]["email"]["host"] = "127.0.0.1"
    with pytest.raises(ValueError):
        notify.validate(b, {})
