import io
import tarfile
import time

import pytest

from app import dockerupdate, selfupdate, updates, version


def _tar(files):
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for name, data in files.items():
            ti = tarfile.TarInfo(name)
            ti.size = len(data)
            tf.addfile(ti, io.BytesIO(data))
    return buf.getvalue()


@pytest.fixture()
def overlay(tmp_path, monkeypatch):
    monkeypatch.setattr(selfupdate, "DATA_DIR", str(tmp_path))
    return tmp_path


def test_agent_code_update_accepts_newer_only(overlay):
    newer = _tar({"app/version.py": b'VERSION = "99.0.0"\n', "app/x.py": b"1"})
    assert selfupdate.apply(newer) == "99.0.0"
    assert (overlay / "app-update" / "app" / "x.py").exists()
    same = _tar({"app/version.py": f'VERSION = "{version.VERSION}"\n'.encode()})
    with pytest.raises(ValueError):
        selfupdate.apply(same)


def test_agent_code_update_rejects_bad_packages(overlay):
    for files in ({"../evil.py": b"x", "app/version.py": b'VERSION = "99.0.0"'},
                  {"/etc/x": b"x"}, {"other/version.py": b'VERSION = "99.0.0"'}, {"app/y.py": b"x"}):
        with pytest.raises(ValueError):
            selfupdate.apply(_tar(files))
    with pytest.raises(ValueError):
        selfupdate.apply(b"not a tar")
    assert not (overlay / "app-update").exists()


def test_overlay_dropped_when_image_is_as_new(overlay):
    (overlay / "app-update" / "app").mkdir(parents=True)
    (overlay / "app-update" / "app" / "version.py").write_text(f'VERSION = "{version.VERSION}"\n')
    assert selfupdate.pick_overlay(version.VERSION) is None
    assert not (overlay / "app-update").exists()


def test_build_tar_contains_version():
    with tarfile.open(fileobj=io.BytesIO(selfupdate.build_tar()), mode="r:gz") as tf:
        names = tf.getnames()
    assert "app/version.py" in names and not any("__pycache__" in n for n in names)


def test_split_ref():
    assert dockerupdate.split_ref("nginx") == ("nginx", "latest")
    assert dockerupdate.split_ref("lscr.io/linuxserver/radarr:5.1") == ("lscr.io/linuxserver/radarr", "5.1")
    assert dockerupdate.split_ref("localhost:5000/app") == ("localhost:5000/app", "latest")
    assert dockerupdate.split_ref("nginx@sha256:" + "a" * 64) is None
    assert dockerupdate.split_ref("sha256:" + "b" * 64) is None


def test_hangar_is_protected():
    assert dockerupdate.is_protected({"Config": {"Image": "hangar:latest", "Labels": {}}})
    assert dockerupdate.is_protected({"Config": {"Image": "x", "Labels": {"hangar.protect": "true"}}})
    assert not dockerupdate.is_protected({"Config": {"Image": "nginx", "Labels": {}}})


def _info(mode, nets=None):
    return {"Id": "a" * 64, "Name": "/web", "State": {"Running": True},
            "Config": {"Image": "nginx", "Hostname": "aaaaaaaaaaaa", "Domainname": "", "MacAddress": "x", "ExposedPorts": {"80/tcp": {}}},
            "HostConfig": {"NetworkMode": mode, "Binds": ["/srv/a:/a"], "PortBindings": {"80/tcp": [{"HostPort": "8080"}]}},
            "Mounts": [{"Type": "volume", "Name": "f" * 64, "Destination": "/data", "RW": True},
                       {"Type": "bind", "Source": "/srv/a", "Destination": "/a", "RW": True}],
            "NetworkSettings": {"Networks": nets or {}}}


def test_create_body_keeps_anonymous_volumes_and_networks():
    nets = {"app_default": {"Aliases": ["web", "aaaaaaaaaaaa"], "IPAMConfig": None}, "other": {"Aliases": ["web"]}}
    body, extra = dockerupdate._create_body(_info("app_default", nets), "nginx")
    assert f"{'f' * 64}:/data" in body["HostConfig"]["Binds"] and "/srv/a:/a" in body["HostConfig"]["Binds"]
    assert list(body["NetworkingConfig"]["EndpointsConfig"]) == ["app_default"]
    assert body["NetworkingConfig"]["EndpointsConfig"]["app_default"]["Aliases"] == ["web"]
    assert list(extra) == ["other"]


def test_create_body_for_shared_network_drops_conflicting_options():
    body, extra = dockerupdate._create_body(_info("container:" + "b" * 64), "nginx", netmode="container:" + "c" * 64)
    assert body["HostConfig"]["NetworkMode"] == "container:" + "c" * 64
    assert body["Hostname"] == "" and body["ExposedPorts"] is None and body["HostConfig"]["PortBindings"] is None
    assert "NetworkingConfig" not in body and not extra


def test_schedule_due_window(tmp_path, monkeypatch):
    monkeypatch.setattr(updates, "FILE", str(tmp_path / "u.json"))
    s = {"enabled": True, "time": "04:00", "containers": {}, "agents": False}
    day = time.mktime((2026, 12, 9, 4, 30, 0, 0, 0, -1))
    assert updates.due(s, day)
    assert not updates.due(s, day - 3600)                 # vor der Uhrzeit
    assert not updates.due(s, day + 4 * 3600)             # mehr als 3 Stunden danach
    assert not updates.due({**s, "enabled": False}, day)
    updates._record([], None, time.strftime("%Y-%m-%d", time.localtime(day)))
    assert not updates.due(s, day)                        # heute schon gelaufen


def test_auto_items_only_selected_and_allowed():
    hosts = [{"name": "a", "online": True, "local": True, "actions": ["updates"],
              "stats": {"containers": [{"name": "x"}, {"name": "y"}, {"name": "hangar", "protected": True}]}},
             {"name": "b", "online": True, "actions": [], "stats": {"containers": [{"name": "x"}]}},
             {"name": "c", "online": True, "actions": ["updates"], "stats": {"version": "0.0.1", "containers": []}}]
    s = {"enabled": True, "time": "04:00", "containers": {"a|x": True, "b|x": True, "a|hangar": True}, "agents": True}
    assert updates.auto_items(hosts, s) == [("a", "x"), ("c", updates.AGENT)]


def test_settings_validation():
    with pytest.raises(ValueError):
        updates.save_settings(True, "25:99", {}, False)


def test_autoservices_discover(tmp_path, monkeypatch):
    from app import autoservices
    hosts = [{"name": "pi", "online": True, "stats": {
        "ips": [{"ip": "100.1.1.1", "kind": "tailscale"}, {"ip": "192.168.1.5", "kind": "lan"}],
        "web": [{"port": 8123, "scheme": "http", "title": "Home Assistant"}, {"port": 9000, "scheme": "https", "title": "Portainer"},
                {"port": 8080, "scheme": "http", "title": ""}, {"port": 7000, "scheme": "http", "title": "mine"}],
        "containers": [{"name": "jellyfin", "ports": [{"public": 8123}], "web": []},
                       {"name": "hangar", "protected": True, "ports": [{"public": 8080}], "web": []}]}},
        {"name": "off", "online": False, "stats": None}]
    found = autoservices.discover(hosts, [{"name": "P", "url": "https://192.168.1.5:9000"}], hidden=["http://192.168.1.5:7000"])
    assert [(s["name"], s["url"]) for s in found] == [("jellyfin", "http://192.168.1.5:8123")]   # config.yml wins, hidden, protected skipped
    assert "services:" in autoservices.yaml_of(found) and "jellyfin" in autoservices.yaml_of(found)


def test_update_signature_pinned_after_first_use(tmp_path, monkeypatch):
    monkeypatch.setattr(selfupdate, "DATA_DIR", str(tmp_path / "dash"))
    pub, sig = selfupdate.sign(b"package")
    agent = tmp_path / "agent"
    monkeypatch.setattr(selfupdate, "DATA_DIR", str(agent))
    monkeypatch.delenv("UPDATE_PUBKEY", raising=False)
    with pytest.raises(ValueError):
        selfupdate.verify(b"package", "", "")                 # unsigned
    with pytest.raises(ValueError):
        selfupdate.verify(b"tampered", pub, sig)              # wrong content
    selfupdate.verify(b"package", pub, sig)                   # first valid package pins the key
    assert (agent / "update-pubkey").read_text() == pub
    monkeypatch.setattr(selfupdate, "DATA_DIR", str(tmp_path / "other"))
    other_pub, other_sig = selfupdate.sign(b"package")
    monkeypatch.setattr(selfupdate, "DATA_DIR", str(agent))
    with pytest.raises(ValueError):
        selfupdate.verify(b"package", other_pub, other_sig)   # valid signature, but from a different dashboard


def test_recreate_rolls_back_when_rename_fails():
    calls = []

    class R:
        def __init__(self, code=204, body=None):
            self.status_code, self._b, self.text = code, body or {}, ""
        def json(self):
            return self._b

    class C:
        def post(self, url, **kw):
            calls.append(url.rsplit("/", 1)[-1])
            return R(500) if url.endswith("/rename") and "_hangar_old_" in str(kw.get("params")) else R(204)
        def delete(self, *a, **k):
            return R()

    info = {"Name": "/web", "Id": "abc", "State": {"Running": True}, "Config": {"Image": "x"}, "HostConfig": {}}
    import pytest
    with pytest.raises(Exception):
        dockerupdate.recreate(C(), info, "x")
    assert calls[-1] == "start"       # the old container is started again
