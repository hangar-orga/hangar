"""Ändernde Anfragen nur von der eigenen Seite: SameSite=Strict lässt Dienste auf derselben IP/Domain durch."""
import time

import pytest
from fastapi.testclient import TestClient

from app import main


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


def _url():
    host = main.state.snapshot["hosts"][0]["name"]
    return f"/api/hosts/{host}/containers/jellyfin/restart"


@pytest.mark.parametrize("headers", [
    {"Sec-Fetch-Site": "same-site", "Origin": "http://testserver:9000"},   # anderer Dienst, gleiche IP
    {"Sec-Fetch-Site": "cross-site", "Origin": "https://evil.example"},
    {"Origin": "http://testserver:9000"},                                    # alter Browser ohne Sec-Fetch-Site
])
def test_foreign_origin_is_refused(c, headers):
    r = c.post(_url(), headers={**headers, "X-Lang": "en"})
    assert r.status_code == 403 and r.json()["detail"] == "Request from another site refused."


@pytest.mark.parametrize("headers", [
    {"Sec-Fetch-Site": "same-origin", "Origin": "http://testserver"},
    {"Origin": "http://testserver"},
    {},                                                                      # kein Browser
])
def test_own_origin_is_accepted(c, headers):
    assert c.post(_url(), headers=headers).status_code == 200


def test_reads_are_not_affected(c):
    assert c.get("/api/overview", headers={"Sec-Fetch-Site": "same-site"}).status_code == 200
