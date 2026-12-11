import re
import time

import pytest
from fastapi.testclient import TestClient

from app import main


@pytest.fixture(scope="module")
def c():
    with TestClient(main.app) as client:   # runs the poll loop (demo data)
        for _ in range(50):
            if main.state.snapshot.get("updated"):
                break
            time.sleep(0.1)
        yield client


def test_index_and_static_are_public(c):
    assert c.get("/").status_code == 200
    assert c.get("/static/app.js").status_code == 200
    assert c.get("/static/manifest.webmanifest").status_code == 200


def test_api_needs_login_and_speaks_english(c):
    r = c.get("/api/overview", headers={"X-Lang": "en"})
    assert r.status_code == 401 and r.json()["detail"] == "not signed in"


def test_setup_login_and_overview(c):
    r = c.post("/api/auth/setup", json={"username": "admin", "password": "a-long-password"})
    assert r.status_code in (200, 409)
    r = c.post("/api/auth/login", json={"username": "admin", "password": "a-long-password"})
    assert r.status_code == 200
    r = c.get("/api/overview")
    assert r.status_code == 200, (r.status_code, r.text, dict(c.cookies))
    snap = r.json()
    assert snap["title"].startswith("Hangar") and snap["hosts"]
    assert c.get("/api/history/pi-ha?range=1h").status_code == 200
    assert c.get("/api/history/does-not-exist?range=1h").json()["t"] == []
    assert c.get("/api/alerts").json()["ntfy"] is False


def test_sensor_actions(c):
    c.post("/api/auth/login", json={"username": "admin", "password": "a-long-password"})
    assert c.get("/api/overview").json()["proxmox"][0]["sensors"]["fans"]
    assert c.post("/api/sensors/smart", json={"disk": "sda", "type": "short"}).status_code == 200
    r = c.post("/api/sensors/fans", json={"id": "fan1", "action": "reset"})
    assert r.status_code == 200                      # fresh sign-in counts
    c.cookies.delete("hd_elev")
    r = c.post("/api/sensors/fans", json={"id": "fan1", "action": "reset"})
    assert r.status_code == 403 and r.json()["detail"]["elevate"]


def test_app_files_are_always_revalidated(c):
    # sonst lädt der Browser nach einem Update evtl. eine alte Startseite ohne neue Skripte
    page = c.get("/")
    assert page.headers["cache-control"] == "no-cache"
    urls = re.findall(r'(?:src|href)="(/static/[^"]+\.(?:js|css)[^"]*)"', page.text)
    assert len(urls) == 5
    for url in urls:
        r = c.get(url)
        assert r.status_code == 200 and r.headers["cache-control"] == "no-cache"


def test_app_lock_and_confirm(c):
    login = {"username": "admin", "password": "a-long-password"}
    c.post("/api/auth/login", json=login)
    policy = {"app": "password", "terminal": "strong", "power": "strong", "containers": "password", "every": [], "lock_after": 1}
    assert c.post("/api/auth/policy", json=policy).status_code == 200
    try:
        c.cookies.delete("hd_unlock")
        assert c.get("/api/overview").status_code == 423
        assert c.get("/api/auth/state").json()["widget_token"] is None
        assert c.post("/api/auth/passkey/register/begin", json={}).status_code == 423
        assert c.post("/api/auth/confirm", json={"password": "wrong-password", "purpose": "unlock"}).status_code == 401
        assert c.post("/api/auth/confirm", json={"password": login["password"], "purpose": "unlock"}).status_code == 200
        assert c.get("/api/overview").status_code == 200
        # entsperren allein bestätigt keine Aktion
        c.cookies.delete("hd_elev")
        r = c.post("/api/hosts/pi-ha/containers/beszel/restart")
        assert r.status_code == 403 and r.json()["detail"]["area"] == "containers"
        # und ohne Bestätigung lassen sich weder Regeln noch Passkeys ändern
        assert c.post("/api/auth/policy", json={**policy, "app": "off"}).status_code == 403
        assert c.post("/api/auth/totp/begin", json={}).status_code == 403
        assert c.delete("/api/auth/passkey/x").status_code == 403
        c.post("/api/auth/confirm", json={"password": login["password"]})
        assert c.post("/api/hosts/pi-ha/containers/beszel/restart").status_code == 200
    finally:
        c.post("/api/auth/login", json=login)
        assert c.post("/api/auth/policy", json={**policy, "app": "auto", "containers": "off"}).status_code == 200


def test_speedtest_on_demand_and_settings(c):
    c.post("/api/auth/login", json={"username": "admin", "password": "a-long-password"})
    info = c.get("/api/speedtest").json()
    assert info["settings"]["interval_h"] == 0 and not info["running"]
    r = c.post("/api/speedtest/run", json={"scope": "all"})
    assert r.status_code == 200 and r.json()["new"][0]["kind"] == "internet"
    assert c.get("/api/speedtest").json()["results"]
    assert c.post("/api/speedtest/run", json={"scope": "nope"}).status_code == 400
    assert c.post("/api/speedtest/settings", json={"interval_h": 7}).status_code == 400
    assert c.post("/api/speedtest/settings", json={"interval_h": 6}).json()["settings"]["interval_h"] == 6
    c.post("/api/speedtest/settings", json={"interval_h": 0})


def test_speedtest_agent_endpoints_only_in_agent_mode(c):
    assert c.get("/agent/speed/down?mb=1").status_code == 404      # dashboard mode: no endpoint


def test_speedtest_due_and_agent_stream(monkeypatch, tmp_path):
    from app import speedtest
    monkeypatch.setattr(speedtest, "RESULTS_FILE", str(tmp_path / "s.json"))
    monkeypatch.setattr(speedtest, "settings", lambda: {"interval_h": 1, "internet": True, "devices": True})
    assert speedtest.due()
    speedtest._store([{"t": int(time.time()), "kind": "internet", "down": 1, "up": 1, "ping": 1}])
    assert not speedtest.due()
    assert speedtest.stream_down(999)[0] == speedtest.MAX_AGENT_MB
    assert speedtest.mbit(125_000_000, 1) == 1000.0


def test_updates_api_demo(c):
    c.post("/api/auth/login", json={"username": "admin", "password": "a-long-password"})
    info = c.get("/api/updates").json()
    assert info["enabled"] and info["hosts"] and info["settings"]["enabled"] is False
    assert c.post("/api/updates/settings", json={"enabled": True, "time": "03:15", "containers": {"pi-ha|beszel": True}, "agents": True}).json()["settings"]["time"] == "03:15"
    assert c.post("/api/updates/settings", json={"enabled": True, "time": "nope"}).status_code == 400
    assert c.post("/api/updates/run", json={"items": [], "check": True}).json()["started"]
    c.post("/api/updates/settings", json={"enabled": False, "time": "04:00"})


def test_services_auto_toggle(c):
    c.post("/api/auth/login", json={"username": "admin", "password": "a-long-password"})
    assert c.post("/api/services/auto", json={"enabled": True}).json()["enabled"] is True
    assert c.post("/api/services/auto", json={"hide": "http://x:1"}).json()["hidden"] == ["http://x:1"]
    assert c.post("/api/services/auto", json={"reset": True}).json()["hidden"] == []
    assert "services:" in c.get("/api/services/auto/yaml").json()["yaml"]
    c.post("/api/services/auto", json={"enabled": False})


@pytest.mark.parametrize("host", ["x/static/?", "x/api/auth/?", "x/?", "x/static/x#"])
def test_login_cannot_be_bypassed_with_forged_host_header(host):
    """Regression: a manipulated Host header must not turn a private path into a public one."""
    with TestClient(main.app) as anon:
        assert anon.get("/api/overview").status_code in (401, 423)
        r = anon.get("/api/overview", headers={"Host": host})
        assert r.status_code in (401, 423, 400), (host, r.status_code)


def test_security_headers_on_every_response(c):
    for path in ("/", "/api/overview"):
        h = c.get(path).headers
        assert h["x-content-type-options"] == "nosniff" and h["x-frame-options"] == "DENY"


def test_forwarded_for_only_trusted_from_loopback():
    from types import SimpleNamespace as NS
    from app import auth
    mk = lambda ip: NS(client=NS(host=ip), headers={"x-forwarded-for": "9.9.9.9"})
    assert auth._client(mk("192.168.1.50")) == "192.168.1.50"   # LAN client cannot pick its own address
    assert auth._client(mk("127.0.0.1")) == "9.9.9.9"           # local proxy (tailscale serve) can


def test_first_account_needs_setup_code(tmp_path, monkeypatch):
    from app import auth
    monkeypatch.setattr(auth, "SETUP_TOKEN_REQUIRED", True)
    store = auth.AuthStore(str(tmp_path / "a.json"))
    assert store.data["setup_token"]
    from fastapi import FastAPI
    app = FastAPI()
    app.include_router(auth.make_router(store, lambda: True))
    with TestClient(app) as cl:
        body = {"username": "admin", "password": "a-long-password"}
        assert cl.post("/api/auth/setup", json=body).status_code == 403
        assert cl.post("/api/auth/setup", json={**body, "setup_token": "nope"}).status_code == 403
        assert cl.post("/api/auth/setup", json={**body, "setup_token": store.data["setup_token"]}).status_code == 200
        assert "setup_token" not in store.data


def test_logout_revokes_session(tmp_path):
    from app import auth
    store = auth.AuthStore(str(tmp_path / "b.json"))
    store.data["user"] = {"name": "a", "pw": "x", "totp": None, "totp_last": -1, "passkeys": [], "sv": 0}
    tok = store.make_session()
    assert store.check_session(tok)
    store.revoke(tok)
    assert not store.check_session(tok)


def test_csp_allows_only_own_scripts_and_the_inline_hash(c):
    csp = c.get("/").headers["content-security-policy"]
    assert "script-src 'self' 'sha256-" in csp and "unsafe-inline" not in csp and "frame-ancestors 'none'" in csp


def test_config_env_expansion_keeps_dollar_in_passwords(monkeypatch):
    monkeypatch.setenv("HANGAR_T", "geheim")
    assert main._expand_env("a: ${HANGAR_T}\nb: pa$$word$1\nc: ${NOPE}") == "a: geheim\nb: pa$$word$1\nc: ${NOPE}"
