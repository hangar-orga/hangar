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
    assert len(urls) == 4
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
