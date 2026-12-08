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
    assert r.status_code == 200 and _Handler.seen_tokens == ["geheim"]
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
