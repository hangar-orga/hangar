"""Korrekturen aus dem Red-Team-Test vom 12.12.2026 (siehe CHANGELOG 0.2.22 und SECURITY.md)."""
import json
import os
import ssl
import stat
import subprocess
import sys

import pytest
from fastapi.testclient import TestClient

from app import helper, main, run


# ---------------------------------------------------------------- Agent zeigt seine Schnittstelle nicht
def test_agent_mode_serves_no_api_documentation():
    env = dict(os.environ, MODE="agent")
    code = ("from app import main; "
            "assert main.app.docs_url is None and main.app.openapi_url is None and main.app.redoc_url is None; "
            "print('ok')")
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True,
                         cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), timeout=60)
    assert out.returncode == 0, out.stderr[-800:]


def test_dashboard_keeps_its_documentation_setting():
    assert main.app.openapi_url == "/openapi.json"


# ---------------------------------------------------------------- Upload am Agent ist begrenzt
def _run_agent_snippet(snippet):
    """Agent-Modus in eigenem Prozess (wie auf dem echten Agent: keine Anmelde-Middleware)."""
    env = dict(os.environ, MODE="agent", AGENT_TOKEN="tok-0222")
    code = "import json\nfrom fastapi.testclient import TestClient\nfrom app import main\n" + snippet
    out = subprocess.run([sys.executable, "-c", code], env=env, capture_output=True, text=True,
                         cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), timeout=120)
    assert out.returncode == 0, out.stderr[-800:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def test_speed_upload_limits_and_token_on_real_agent_mode():
    res = _run_agent_snippet(
        "main.SPEED_UP_MAX_BYTES = 1000\n"
        "c = TestClient(main.app)\n"
        "ok = c.post('/agent/speed/up', content=b'x'*500, headers={'x-agent-token': 'tok-0222'})\n"
        "big = c.post('/agent/speed/up', content=b'x'*2000, headers={'x-agent-token': 'tok-0222'})\n"
        "bad = c.post('/agent/speed/up', content=b'x'*5, headers={'x-agent-token': 'wrong'})\n"
        "print(json.dumps([ok.status_code, ok.json(), big.status_code, bad.status_code]))\n"
    )
    ok_status, ok_body, big_status, bad_status = res
    assert ok_status == 200 and ok_body == {"bytes": 500}
    assert big_status == 413
    assert bad_status == 401


# ---------------------------------------------------------------- Helfer: optionale Erlaubnisliste für Container
@pytest.fixture
def helper_client(monkeypatch):
    monkeypatch.setattr(helper, "ACTIONS", {"containers", "updates"})
    return TestClient(helper.app)


def test_helper_refuses_container_outside_allowlist(helper_client, monkeypatch):
    monkeypatch.setattr(helper, "ALLOWED_CONTAINERS", {"plex"})
    r = helper_client.post("/docker/containers/other-app/stop")
    assert r.status_code == 403
    assert "Erlaubnisliste" in r.json()["detail"]


def test_helper_refuses_update_outside_allowlist(helper_client, monkeypatch):
    monkeypatch.setattr(helper, "ALLOWED_CONTAINERS", {"plex"})
    r = helper_client.post("/docker/containers/other-app/update")
    assert r.status_code == 403


def test_helper_without_allowlist_keeps_previous_behaviour(helper_client, monkeypatch):
    monkeypatch.setattr(helper, "ALLOWED_CONTAINERS", set())
    r = helper_client.post("/docker/containers/other-app/stop")
    assert r.status_code != 403       # geht durch die Prüfung (Docker selbst ist in Tests nicht da)


# ---------------------------------------------------------------- HTTPS-Zertifikate und Verschlüsselung
def test_dashboard_certificate_is_created_with_private_key_0600(tmp_path, monkeypatch):
    monkeypatch.setattr(run, "TLS_DIR", str(tmp_path))
    crt, key = run.ensure_cert("dashboard", "hangar-dashboard")
    assert os.path.exists(crt) and os.path.exists(key)
    assert stat.S_IMODE(os.stat(key).st_mode) == 0o600
    # zweiter Aufruf erzeugt kein neues Zertifikat
    assert run.ensure_cert("dashboard", "hangar-dashboard") == (crt, key)


def test_tls_cipher_policy_has_no_cbc_and_is_accepted_by_openssl():
    assert "CBC" not in run.TLS_CIPHERS
    assert "!RC4" in run.TLS_CIPHERS
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.set_ciphers(run.TLS_CIPHERS)      # wirft, wenn die Zeichenkette ungültig ist
    names = {c["name"] for c in ctx.get_ciphers()}
    assert names, "keine Verschlüsselung übrig"
    assert not any("CBC" in n for n in names)


# ---------------------------------------------------------------- Helfer-Socket nur für die Gruppe des Dashboards
def test_helper_socket_is_0770_not_world_writable():
    import shutil
    import tempfile
    short = tempfile.mkdtemp(prefix="hs")       # macOS: Unix-Socket-Pfade sind höchstens ~104 Zeichen lang
    old = os.umask(0o022)                       # Ausgangslage: sonst wäre der Socket für alle offen
    try:
        path = os.path.join(short, "h.sock")
        sock = run.open_helper_socket(path)
        try:
            assert stat.S_IMODE(os.stat(path).st_mode) == 0o770
        finally:
            sock.close()
    finally:
        os.umask(old)
        shutil.rmtree(short, ignore_errors=True)
