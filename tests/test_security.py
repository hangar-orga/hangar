"""Sicherheits-Bausteine: Zertifikat merken (tlspin), Helfer mit fester Erlaubnisliste, Agent-Zertifikat."""
import asyncio
import os
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import httpx
import pytest
from fastapi.testclient import TestClient

from app import helper, hoststats, run, tlspin


def make_cert(tmp_path, name):
    old = run.TLS_DIR
    run.TLS_DIR = str(tmp_path / name)
    try:
        return run.ensure_agent_cert()
    finally:
        run.TLS_DIR = old


class _Handler(BaseHTTPRequestHandler):
    seen_tokens = []

    def do_GET(self):
        _Handler.seen_tokens.append(self.headers.get("X-Agent-Token"))
        body = b'{"ok": true}'
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


def serve_tls(crt, key):
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(crt, key)
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


@pytest.fixture
def pins(tmp_path, monkeypatch):
    monkeypatch.setattr(tlspin, "PIN_FILE", str(tmp_path / "pins.json"))
    tlspin._ctx_cache.clear()
    tlspin._tls_probe.clear()
    _Handler.seen_tokens.clear()


def test_agent_cert_created_once(tmp_path):
    crt, key = make_cert(tmp_path, "a")
    assert os.stat(key).st_mode & 0o777 == 0o600
    assert make_cert(tmp_path, "a") == (crt, key)       # zweiter Start: dasselbe Zertifikat


def test_pin_first_contact_then_reject_other_cert(tmp_path, pins):
    crt, key = make_cert(tmp_path, "a")
    srv = serve_tls(crt, key)
    port = srv.server_address[1]
    url = f"https://127.0.0.1:{port}"

    r = asyncio.run(tlspin.agent_request(url, "GET", "/agent/stats", "geheim"))
    assert r.status_code == 200
    assert f"127.0.0.1:{port}" in tlspin.load()
    srv.shutdown()
    srv.server_close()

    # Gleiche Adresse, anderes Zertifikat (Angreifer oder Neuinstallation): kein Token darf ankommen
    crt2, key2 = make_cert(tmp_path, "b")
    srv2 = ThreadingHTTPServer(("127.0.0.1", port), _Handler)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(crt2, key2)
    srv2.socket = ctx.wrap_socket(srv2.socket, server_side=True)
    threading.Thread(target=srv2.serve_forever, daemon=True).start()
    _Handler.seen_tokens.clear()
    with pytest.raises(tlspin.CertChanged):
        asyncio.run(tlspin.agent_request(url, "GET", "/agent/stats", "geheim"))
    assert _Handler.seen_tokens == []

    # Bewusst neu bestätigen -> geht wieder
    assert tlspin.forget(f"127.0.0.1:{port}")
    assert asyncio.run(tlspin.agent_request(url, "GET", "/agent/stats", "geheim")).status_code == 200
    srv2.shutdown()
    srv2.server_close()


def test_http_agent_upgraded_to_https_without_sending_token(tmp_path, pins):
    crt, key = make_cert(tmp_path, "a")
    srv = serve_tls(crt, key)
    url = f"http://127.0.0.1:{srv.server_address[1]}"
    assert asyncio.run(tlspin.agent_base(url)).startswith("https://")
    r = asyncio.run(tlspin.agent_request(url, "GET", "/agent/stats", "geheim"))
    assert r.status_code == 200 and _Handler.seen_tokens == [tlspin.derive_token("geheim", url)]
    srv.shutdown()
    srv.server_close()


def test_pinned_client_does_not_follow_redirects(pins):
    c = asyncio.run(tlspin.client("http://127.0.0.1:1"))
    assert c.follow_redirects is False


def test_proxmox_verify_modes(pins):
    assert asyncio.run(tlspin.proxmox_verify({"url": "https://pve:8006"})) is True
    assert asyncio.run(tlspin.proxmox_verify({"url": "https://pve:8006", "verify_ssl": True})) is True


@pytest.mark.parametrize("url,private", [
    ("https://192.168.1.5:8765", True), ("http://100.101.1.2:8765", True), ("http://127.0.0.1:8765", True),
    ("http://box.tail1234.ts.net:8765", True), ("http://192.168.1.5:8765", False), ("http://nas.local:8765", False),
])
def test_private_transport(url, private):
    assert tlspin.is_private_transport(url) is private


# ---------------------------------------------------------------- Helfer
@pytest.fixture
def helper_client(monkeypatch):
    calls = []
    monkeypatch.setattr(hoststats, "docker_list_direct", lambda: [{
        "Id": "abc", "Names": ["/web"], "Image": "nginx", "State": "running", "Status": "Up",
        "Labels": {"com.docker.compose.project": "x", "PASSWORD": "geheim"},
        "Config": {"Env": ["DB_PASSWORD=geheim"]}, "Mounts": [{"Source": "/"}],
        "Ports": [{"PublicPort": 80, "PrivatePort": 80, "Type": "tcp", "IP": "0.0.0.0"}],
        "NetworkSettings": {"Networks": {"bridge": {"IPAddress": "172.17.0.2", "Gateway": "x"}}},
        "HostConfig": {"NetworkMode": "bridge", "Privileged": True}}])
    monkeypatch.setattr(hoststats, "docker_action_direct", lambda n, a: calls.append((n, a)) or {"ok": True})
    return TestClient(helper.app), calls


def test_helper_list_hides_secrets(helper_client):
    c, _ = helper_client
    ct = c.get("/docker/containers").json()[0]
    assert "geheim" not in str(ct) and "Mounts" not in ct and "Config" not in ct
    assert ct["Labels"] == {"com.docker.compose.project": "x"}


def test_helper_actions_need_permission(helper_client, monkeypatch):
    c, calls = helper_client
    monkeypatch.setattr(helper, "ACTIONS", set())
    assert c.post("/docker/containers/web/stop").status_code == 403
    assert c.post("/power/reboot").status_code == 403
    monkeypatch.setattr(helper, "ACTIONS", {"containers"})
    assert c.post("/docker/containers/web/stop").status_code == 200
    assert calls == [("web", "stop")]
    assert c.post("/power/reboot").status_code == 403


def test_helper_has_no_other_routes(helper_client):
    c, _ = helper_client
    for method, path in [("POST", "/docker/containers/create"), ("GET", "/docker/containers/web/json"),
                         ("GET", "/docker/images/json"), ("POST", "/docker/containers/web/exec"), ("GET", "/docs")]:
        assert c.request(method, path).status_code in (403, 404, 405), path


def test_direct_action_validates_before_docker(monkeypatch):
    monkeypatch.setattr(hoststats, "DOCKER_SOCK", "/nonexistent")
    with pytest.raises(ValueError):
        hoststats.docker_action_direct("../../x", "stop")
    with pytest.raises(ValueError):
        hoststats.docker_action_direct("web", "create")


# ---------------------------------------------------------------- Funktionen abschalten
def test_module_off_beats_config(monkeypatch, tmp_path):
    from app import setup
    monkeypatch.setattr(setup, "load", lambda: {"modules": {"wol": False, "terminal": False, "sensors": False, "smart": False}})
    cfg = setup.merge_config({"features": {"wol": True, "terminal": True, "fan_control": True, "smart_tests": True,
                                           "power_actions": True}})
    f = cfg["features"]
    assert not f["wol"] and not f["terminal"] and not f["fan_control"] and not f["smart_tests"]
    assert f["power_actions"]


def test_module_on_never_exceeds_config(monkeypatch):
    from app import setup
    monkeypatch.setattr(setup, "load", lambda: {"modules": {"terminal": True}, "features": {"terminal": True}})
    assert setup.merge_config({"features": {"terminal": False}})["features"]["terminal"] is False


# ---------------------------------------------------------------- Widget-Editor
def test_widget_config_rejects_junk():
    from app import widgetcfg
    c = widgetcfg.clean({"theme": "../x", "accent": "red;}", "blocks": ["hosts", "evil", "hosts"], "metrics": "cpu",
                         "title": "x" * 99, "hosts": ["a"] * 50})
    assert c["theme"] == "auto" and c["accent"] == "" and c["blocks"] == ["hosts"]
    assert c["metrics"] == list(widgetcfg.METRICS) and len(c["title"]) == 24 and len(c["hosts"]) == 20


def test_widget_config_roundtrip():
    from app import widgetcfg
    widgetcfg.save({"theme": "nord", "accent": "#D63C80", "blocks": []})
    st = widgetcfg.style()
    assert st["theme"] == "nord" and st["accent"] == "#d63c80" and st["blocks"] == [] and len(st["colors"]) == 2
    widgetcfg.save({})


# ---------------------------------------------------------------- Weboberflächen im Netzwerk-Tab
def test_listening_ports_skip_internal_only():
    from app import webports
    text = ("  sl  local_address rem_address st\n"
            "   0: 00000000:1F98 00000000:0000 0A x\n"     # 0.0.0.0:8088
            "   1: 0100007F:6987 00000000:0000 0A x\n"     # 127.0.0.1:27015 -> nicht erreichbar
            "   2: 0F02000A:0050 00000000:0000 0A x\n"     # 10.0.2.15:80
            "   4: 0F02000A:CBE7 00000000:0000 0A x\n"     # 10.0.2.15:52199 -> interner Port
            "   3: 00000000:0016 00000000:0000 01 x\n")    # Verbindung, lauscht nicht
    assert webports.parse_listening(text) == {8088: "127.0.0.1", 80: "10.0.2.15"}


def test_web_ports_assigned_without_guessing():
    from app import webports
    web = [{"port": p, "scheme": "http", "title": ""} for p in (8080, 8088, 9000)]
    def ct(**kw):
        return {"net_mode": "host", "state": "running", **kw}
    cts = [ct(_exposed=[8080], _own_port=8088), ct(_exposed=[8080]), ct(_exposed=[9000]), ct(_exposed=[9000])]
    webports.assign(cts, web)
    assert [c["web"] for c in cts] == [[8088], [8080], [], []]
    assert not any(k.startswith("_") for c in cts for k in c)


# ---------------------------------------------------------------- Regeln: wann wird was verlangt
def _store(tmp_path, totp=False, passkeys=0, **policy):
    from app.auth import AuthStore
    st = AuthStore(str(tmp_path / "auth.json"))
    st.data["user"] = {"name": "a", "pw": "x", "sv": 0, "totp": "JBSWY3DPEHPK3PXP" if totp else None,
                       "passkeys": [{"id": str(i)} for i in range(passkeys)]}
    st.data["policy"] = policy
    return st


def test_policy_methods(tmp_path):
    st = _store(tmp_path, totp=True, passkeys=1, terminal="totp", power="passkey")
    assert st.mode("app") == "passkey"                                   # automatisch, sobald beides da ist
    assert st.confirmed("terminal", st.make_elev(["totp"]))
    assert not st.confirmed("terminal", st.make_elev(["passkey"]))
    assert not st.confirmed("power", st.make_elev(["password", "totp"])) and st.confirmed("power", st.make_elev(["passkey"]))
    # Regeln ändern: ein Code allein oder nur das Passwort reichen nie
    assert not st.confirmed("admin", st.make_elev(["totp"])) and not st.confirmed("admin", st.make_elev(["password"]))
    assert st.confirmed("admin", st.make_elev(["password", "totp"]))
    assert st.confirmed("containers", None)                              # Standard: aus


def test_policy_never_requires_something_that_does_not_exist(tmp_path):
    st = _store(tmp_path, terminal="totp", power="passkey")
    assert st.mode("app") == "off" and st.mode("terminal") == "password" and st.mode("power") == "strong"


def test_every_time_and_lock(tmp_path, monkeypatch):
    import time
    st = _store(tmp_path, totp=True, passkeys=1, every=["terminal"])
    elev, unlock = st.make_elev(["passkey"]), st.make_unlock()
    assert st.confirmed("terminal", elev) and not st.locked(unlock) and st.locked(None) and st.locked(elev)
    now = time.time()
    monkeypatch.setattr(time, "time", lambda: now + 90)
    assert not st.confirmed("terminal", elev) and st.confirmed("power", elev)
    assert st.locked(unlock)                                             # 1 Minute weg -> gesperrt


def test_token_only_after_cert_confirmed(tmp_path, pins):
    """Neuer Agent per https: ohne bestätigten Fingerabdruck geht kein Token raus (kein TOFU mit Token)."""
    from app import main
    crt, key = make_cert(tmp_path, "a")
    srv = serve_tls(crt, key)
    url = f"https://127.0.0.1:{srv.server_address[1]}"
    fp = tlspin.fingerprint(open(crt).read())
    with TestClient(main.app) as c:
        c.post("/api/auth/setup", json={"username": "admin", "password": "a-long-password"})
        c.post("/api/auth/login", json={"username": "admin", "password": "a-long-password"})
        body = {"name": "pinhost", "address": "127.0.0.1", "agent": url, "kind": "watch"}
        r = c.post("/api/setup/hosts", json=body)
        assert r.status_code == 409 and r.json()["detail"]["confirm_cert"] == fp
        assert _Handler.seen_tokens == [] and tlspin.load() == {}
        r = c.post("/api/setup/hosts", json={**body, "agent_fp": fp})
        assert r.status_code == 200 and _Handler.seen_tokens
        c.delete("/api/setup/hosts/pinhost")
    srv.shutdown()
    srv.server_close()
