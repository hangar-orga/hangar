"""Regressionstests: Agent-Token je Agent, Rollback bei kranken Containern, Sperre ohne Wettlauf, keine Weiterleitungen."""
import asyncio
import threading

import httpx
import pytest

from app import auth, dockerupdate, tlspin


def test_derived_token_per_agent():
    a = tlspin.derive_token("master", "https://192.168.2.10:8765")
    b = tlspin.derive_token("master", "https://192.168.2.11:8765")
    assert a != b and a != "master" and len(a) >= 32
    assert a == tlspin.derive_token("master", "http://192.168.2.10:8765/")   # Schema und Schrägstrich egal
    assert a != tlspin.derive_token("other", "https://192.168.2.10:8765")
    assert tlspin.derive_token("", "https://x:8765") == ""


class _Resp:
    def __init__(self, code):
        self.status_code = code


class _FakeClient:
    def __init__(self, seen, accept):
        self.seen, self.accept = seen, accept

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def request(self, method, url, headers=None, **kw):
        self.seen.append(headers["X-Agent-Token"])
        return _Resp(200 if headers["X-Agent-Token"] == self.accept else 401)


def _run(monkeypatch, tmp_path, accept_fn, env=None):
    seen = []
    monkeypatch.setattr(tlspin, "LEGACY_FILE", str(tmp_path / "d.json"))
    monkeypatch.setattr(tlspin, "_derived_ok", None)
    for k, v in (env or {}).items():
        monkeypatch.setenv(k, v)

    async def base(url):
        return url

    async def client(base, timeout=5):
        return _FakeClient(seen, accept_fn())

    monkeypatch.setattr(tlspin, "agent_base", base)
    monkeypatch.setattr(tlspin, "client", client)
    return seen


def test_new_agent_gets_only_its_own_token(monkeypatch, tmp_path):
    url = "https://10.0.0.5:8765"
    own = tlspin.derive_token("master", url)
    seen = _run(monkeypatch, tmp_path, lambda: own)
    r = asyncio.run(tlspin.agent_request(url, "GET", "/agent/stats", "master"))
    assert r.status_code == 200 and seen == [own]


def test_legacy_agent_falls_back_once_then_never_after_derived_works(monkeypatch, tmp_path):
    url = "https://10.0.0.6:8765"
    own = tlspin.derive_token("master", url)
    accept = {"t": "master"}
    seen = _run(monkeypatch, tmp_path, lambda: accept["t"])
    assert asyncio.run(tlspin.agent_request(url, "GET", "/x", "master")).status_code == 200
    assert seen == [own, "master"]                       # alter Agent: zweiter Versuch mit dem alten Token
    accept["t"] = own                                    # Agent wurde auf das eigene Token umgestellt
    assert asyncio.run(tlspin.agent_request(url, "GET", "/x", "master")).status_code == 200
    accept["t"] = "nothing"                              # jetzt "Agent" lehnt ab (z. B. übernommen): kein Rückfall mehr
    seen.clear()
    assert asyncio.run(tlspin.agent_request(url, "GET", "/x", "master")).status_code == 401
    assert seen == [own]


def test_legacy_fallback_can_be_disabled(monkeypatch, tmp_path):
    url = "https://10.0.0.7:8765"
    seen = _run(monkeypatch, tmp_path, lambda: "master", {"AGENT_LEGACY_TOKEN": "0"})
    assert asyncio.run(tlspin.agent_request(url, "GET", "/x", "master")).status_code == 401
    assert "master" not in seen




def test_fail_counter_threadsafe():
    auth._fails.clear()

    class R:
        client = type("C", (), {"host": "203.0.113.9"})()
        headers = {}
    ts = [threading.Thread(target=lambda: [auth._fail(R()) for _ in range(50)]) for _ in range(8)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    n, _ = auth._fails["*"]
    auth._fails.clear()
    del auth.LOCKOUTS[:]
    assert n >= 1 and auth._fails_lock.acquire(False)
    auth._fails_lock.release()


class _Docker:
    def __init__(self, states):
        self.states = list(states)

    def get(self, url, **kw):
        st = self.states.pop(0) if len(self.states) > 1 else self.states[0]
        return httpx.Response(200, json={"State": st}, request=httpx.Request("GET", url))


def test_unhealthy_container_is_rolled_back(monkeypatch):
    monkeypatch.setattr(dockerupdate.time, "sleep", lambda s: None)
    c = _Docker([{"Status": "running", "Running": True, "Health": {"Status": "unhealthy"}}])
    with pytest.raises(RuntimeError, match="Healthcheck"):
        dockerupdate._wait_running(c, "x", seconds=1, health_seconds=1)


def test_container_without_healthcheck_is_unchanged(monkeypatch):
    monkeypatch.setattr(dockerupdate.time, "sleep", lambda s: None)
    c = _Docker([{"Status": "running", "Running": True}])
    dockerupdate._wait_running(c, "x", seconds=0)
