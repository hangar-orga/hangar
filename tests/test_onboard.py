"""Geführtes Einrichten gegen ein nachgebautes Gerät: eigener SSH-Server, der Befehle mit "sh" in einem
Wegwerf-Ordner ausführt. docker, sudo und pveum sind Attrappen; der Agent am Ende ist der echte."""
import asyncio
import http.server
import io
import json
import os
import shutil
import socket
import ssl
import stat
import subprocess
import sys
import tarfile
import threading
import time

import asyncssh
import pytest
from fastapi.testclient import TestClient

from app import main, onboard, run, setup, tlspin

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PASSWORD = "geraete-passwort"


def free_port():
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def script(path, body):
    with open(path, "w") as f:
        f.write("#!/bin/sh\n" + body)
    os.chmod(path, 0o755)


class FakeDevice:
    def __init__(self, base):
        self.home, self.bin = str(base / "home"), str(base / "bin")
        os.makedirs(self.home)
        os.makedirs(self.bin)
        self.docker_log = str(base / "docker.log")
        script(f"{self.bin}/sudo", "exit 1\n")
        script(f"{self.bin}/docker", f'echo "$@" >> {self.docker_log}\nexit 0\n')
        script(f"{self.bin}/pveum",
               'case "$1 $2" in "user token") echo \'{"full-tokenid":"hangar@pve!\'"$5"\'","value":"0f0f0f0f-1111-2222-3333-444455556666"}\' ;; esac\n')
        self.port = free_port()
        self.loop = asyncio.new_event_loop()
        threading.Thread(target=self.loop.run_forever, daemon=True).start()
        asyncio.run_coroutine_threadsafe(self.start(), self.loop).result(10)

    async def start(self):
        device = self

        class Server(asyncssh.SSHServer):
            def password_auth_supported(self):
                return True

            def validate_password(self, user, password):
                return user == "alex" and password == PASSWORD

            def public_key_auth_supported(self):
                return True

            def validate_public_key(self, user, key):
                try:
                    lines = open(f"{device.home}/.ssh/authorized_keys").read().split("\n")
                except OSError:
                    return False
                want = key.export_public_key().split()[1].decode()
                return user in ("alex", "root") and any(want in line for line in lines)

        async def handle(proc):
            cmd = proc.command
            data = await proc.stdin.read() if cmd.endswith("sh -s") or "tar -xzf -" in cmd else b""
            env = {"HOME": device.home, "PATH": f"{device.bin}:/usr/bin:/bin"}
            p = await asyncio.create_subprocess_exec("sh", "-c", cmd, stdin=asyncio.subprocess.PIPE, env=env,
                                                     stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE)
            out, err = await p.communicate(data)
            proc.stdout.write(out)
            proc.stderr.write(err)
            proc.exit(p.returncode)

        await asyncssh.create_server(Server, "127.0.0.1", self.port, server_host_keys=[asyncssh.generate_private_key("ssh-ed25519")],
                                     process_factory=handle, encoding=None)


@pytest.fixture
def env(tmp_path, monkeypatch):
    monkeypatch.setattr(setup, "SETUP_FILE", str(tmp_path / "setup.json"))
    monkeypatch.setattr(tlspin, "PIN_FILE", str(tmp_path / "pins.json"))
    monkeypatch.setattr(main, "AGENT_TOKEN", "test-token-123")
    monkeypatch.setattr(onboard, "POLL_SECONDS", 0.2)
    onboard.jobs.clear()
    device = FakeDevice(tmp_path)
    with TestClient(main.app) as c:
        c.post("/api/auth/setup", json={"username": "admin", "password": "a-long-password"})
        c.post("/api/auth/login", json={"username": "admin", "password": "a-long-password"})
        yield c, device, tmp_path


def add(c, device, name="vm", user="alex", password=PASSWORD, **kw):
    body = {"name": name, "address": "127.0.0.1", "ssh_user": user, "ssh_port": device.port, "password": password,
            "kind": "linux", **kw}
    return c.post("/api/setup/hosts", json=body)


def saved(name):
    return next((d for d in setup.load().get("hosts") or [] if d["name"] == name), None)


def test_sign_in_problems_are_explained_and_nothing_is_half_saved(env):
    c, device, _ = env
    r = add(c, device, user="", password="x")
    assert r.status_code == 400 and "Benutzername" in r.json()["detail"]
    r = add(c, device, password="falsch")
    assert r.status_code == 400 and "Anmeldung als alex abgelehnt" in r.json()["detail"]
    r = add(c, device, user="root", password="falsch")
    assert r.status_code == 400 and "root" in r.json()["detail"] and "normalen Benutzer" in r.json()["detail"]
    r = c.post("/api/setup/hosts", json={"name": "vm", "address": "127.0.0.1", "ssh_user": "alex", "ssh_port": free_port(),
                                         "password": "x", "kind": "linux"}, headers={"X-Lang": "en"})
    assert r.status_code == 400 and "No SSH service" in r.json()["detail"]
    assert saved("vm") is None


def test_sign_in_installs_key_and_watch_only_needs_none(env):
    c, device, _ = env
    r = add(c, device)
    assert r.status_code == 200, r.text
    assert r.json()["key_installed"] is True and saved("vm")["check"]["ssh"]["state"] == "ok"
    assert "ssh-ed25519" in open(f"{device.home}/.ssh/authorized_keys").read()
    # bearbeiten ohne Passwort behält die Anmeldung, umbenennen legt keinen zweiten Eintrag an
    r = add(c, device, name="vm2", password="", previous="vm")
    assert r.status_code == 200, r.text
    assert saved("vm") is None and saved("vm2")["check"]["ssh"]["state"] == "ok"
    r = c.post("/api/setup/hosts", json={"name": "tv", "address": "127.0.0.1", "kind": "watch", "ssh_user": "x", "password": "y"})
    assert r.status_code == 200 and "ssh" not in saved("tv")


def test_guided_agent_install_end_to_end(env, monkeypatch):
    c, device, tmp = env
    assert add(c, device).status_code == 200
    port = free_port()
    monkeypatch.setattr(onboard, "AGENT_PORT", port)
    r = c.post("/api/setup/agent", json={"name": "vm", "containers": True, "lang": "de"})
    assert r.status_code == 200, r.text
    job = r.json()
    # alex darf nicht ohne Passwort root werden: genau eine Zeile zum Ausführen
    assert job["state"] == "manual"
    assert job["command"].startswith(f"ssh -t -p {device.port} alex@127.0.0.1 ")
    stage = f"{device.home}/.hangar-agent-setup"
    assert f"sh {stage}/install-agent.sh" in job["command"] and "test-token" not in job["command"]
    assert stat.S_IMODE(os.stat(stage).st_mode) == 0o700
    assert stat.S_IMODE(os.stat(f"{stage}/agent.env").st_mode) == 0o600
    for f in ("app/main.py", "Dockerfile", "docker-compose.agent.yml", "requirements.txt", "install-agent.sh"):
        assert os.path.isfile(f"{stage}/{f}"), f
    agent_env = dict(line.split("=", 1) for line in open(f"{stage}/agent.env").read().split("\n") if "=" in line)
    assert agent_env["AGENT_TOKEN"] != "test-token-123" and len(agent_env["AGENT_TOKEN"]) >= 32   # eigenes Token, nicht der Hauptschlüssel
    assert agent_env["AGENT_ACTIONS"] == "containers"

    # Das Installationsskript so ausführen, wie root es täte (docker ist eine Attrappe)
    script(f"{device.bin}/id", 'echo 0\n')
    dest = str(tmp / "opt")
    out = subprocess.run(["sh", f"{stage}/install-agent.sh"], capture_output=True, text=True,
                         env={"PATH": f"{device.bin}:/usr/bin:/bin", "HANGAR_AGENT_DIR": dest, "HOME": device.home})
    os.remove(f"{device.bin}/id")
    assert out.returncode == 0, out.stdout + out.stderr
    assert "Fertig" in out.stdout and not os.path.exists(stage)
    assert stat.S_IMODE(os.stat(f"{dest}/.env").st_mode) == 0o600
    calls = open(device.docker_log).read()
    assert calls.index("compose -f docker-compose.agent.yml build") < calls.index("rm -f hangar-agent") < calls.index("up -d")
    assert stat.S_IMODE(os.stat(f"{dest}/data/tls/agent.key").st_mode) == 0o600
    cert = open(f"{dest}/data/tls/agent.crt").read()

    # Jetzt den echten Agent aus dem installierten Ordner starten
    agent = subprocess.Popen([sys.executable, "-m", "app.run"], cwd=dest, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env={**os.environ, **agent_env, "MODE": "agent", "DEMO": "0", "PORT": str(port), "BIND": "127.0.0.1",
                                  "DATA_DIR": f"{dest}/data", "PATH": os.path.dirname(sys.executable) + ":/usr/bin:/bin"})
    try:
        for _ in range(150):
            if c.get("/api/setup/jobs").json()["jobs"]["vm"]["state"] == "done":
                break
            time.sleep(0.2)
        assert c.get("/api/setup/jobs").json()["jobs"]["vm"]["state"] == "done"
        entry = saved("vm")
        assert entry["agent"] == f"https://127.0.0.1:{port}"
        assert tlspin.load()[f"127.0.0.1:{port}"]["sha256"] == tlspin.fingerprint(cert)
        assert entry["check"]["agent"]["state"] == "ok"
        assert any(h["name"] == "vm" and h.get("agent") for h in setup.merge_config({})["hosts"])
    finally:
        agent.terminate()
        agent.wait(10)


def https_server(folder, cert, key, install_id):
    """Kleiner HTTPS-Server, der sich merkt, welche Token bei ihm ankommen."""
    seen = []

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append(self.headers.get("X-Agent-Token"))
            body = json.dumps({"install_id": install_id}).encode()
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    os.makedirs(folder, exist_ok=True)
    (folder / "c.pem").write_bytes(cert)
    (folder / "k.pem").write_bytes(key)
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(folder / "c.pem", folder / "k.pem")
    srv.socket = ctx.wrap_socket(srv.socket, server_side=True)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"https://127.0.0.1:{srv.server_address[1]}", seen


def test_token_only_goes_to_the_agent_with_the_certificate_hangar_made(tmp_path):
    cert, key = run.make_cert()
    other = run.make_cert()
    impostor, url, seen = https_server(tmp_path / "a", *other, "id1")
    assert asyncio.run(onboard.agent_answers(url, "geheim", "id1", cert.decode())) is False
    assert seen == []                                   # fremdes Zertifikat: nichts gesendet
    impostor.shutdown()
    old, url, seen = https_server(tmp_path / "b", cert, key, "alte-installation")
    assert asyncio.run(onboard.agent_answers(url, "geheim", "id1", cert.decode())) is False
    old.shutdown()
    new, url, seen = https_server(tmp_path / "c", cert, key, "id1")
    assert asyncio.run(onboard.agent_answers(url, "geheim", "id1", cert.decode())) is True
    new.shutdown()


def test_proxmox_connect_over_ssh(env, monkeypatch):
    c, device, _ = env
    assert add(c, device).status_code == 200          # Schlüssel liegt jetzt im Wegwerf-Home, gilt auch für root
    assert add(c, device, name="Proxmox", user="root", password="", kind="proxmox", previous="vm").status_code == 200
    seen = {}

    async def fake_nodes(pve):
        seen.update(pve)
        return ["pve"]
    monkeypatch.setattr(onboard, "pve_nodes", fake_nodes)
    r = c.post("/api/setup/proxmox", json={"name": "Proxmox"})
    assert r.status_code == 200, r.text
    assert r.json()["nodes"] == ["pve"] and seen["url"] == "https://127.0.0.1:8006"
    assert seen["token_id"].startswith("hangar@pve!hangar-")
    cfg = setup.merge_config({})
    assert cfg["proxmox"]["token_secret"].startswith("0f0f") and cfg["proxmox"]["ssh"]["user"] == "root"
    assert not any(d["name"] == "Proxmox" for d in cfg["devices"])      # nicht doppelt
    state = c.get("/api/setup/state").text
    assert "0f0f0f0f" not in state                                       # Secret verlässt den Server nie
    assert setup.merge_config({"proxmox": {"url": "x"}})["proxmox"] == {"url": "x"}   # config.yml gewinnt
    assert c.delete("/api/setup/hosts/Proxmox").status_code == 200
    assert "proxmox" not in setup.load()


def test_manual_proxmox_token_is_validated(env):
    c, device, _ = env
    assert add(c, device, name="Proxmox").status_code == 200
    r = c.post("/api/setup/proxmox", json={"name": "Proxmox", "token_id": "root;reboot", "token_secret": "abc"})
    assert r.status_code == 400


# ---------------------------------------------------------------- Einordnen von Geräten
def test_no_wake_on_lan_for_vms_and_raspberry_pis():
    assert setup.no_wol_reason("BC:24:11:86:C4:D0") == "virtual"
    assert setup.no_wol_reason("e4:5f:01:95:0b:9a") == "rpi"
    assert setup.no_wol_reason("a8:a1:59:12:34:56", virtual=True) == "virtual"
    assert setup.no_wol_reason("70:4d:7b:85:79:99") is None


def test_tailscale_addresses_and_commands():
    assert setup.is_tailscale("100.64.0.20") and setup.is_tailscale("pve.tail1.ts.net")
    assert not setup.is_tailscale("192.168.178.20") and not setup.is_tailscale("100.20.0.1")
    assert setup._lan_from_endpoint("192.168.178.20:41641") == "192.168.178.20"
    assert setup._lan_from_endpoint("84.1.2.3:41641") is None
    target = {"user": "alex", "host": "192.168.178.80", "port": 22}
    plain = setup.system_from({"pm": "apt-get"})
    assert setup.remote_command(target, plain, "apt-get install -y ethtool") == \
        'ssh -t alex@192.168.178.80 "su - -c \'apt-get install -y ethtool\'"'
    sudoer = setup.system_from({"has_sudo": "1", "sudo_group": "1"})
    assert setup.remote_command(target, sudoer, "sh /x") == 'ssh -t alex@192.168.178.80 "sudo sh /x"'
    assert setup.remote_command({**target, "user": "root"}, setup.system_from({"root": "1"}), "sh /x") == \
        'ssh -t root@192.168.178.80 "sh /x"'
    fixes = setup.fix_commands(target, plain, {"wol": setup.res("unknown", "rwol_noethtool"),
                                               "smart": setup.res("off", "rsmart_missing")}, "ens18")
    assert "ethtool" in fixes["wol"] and "smartmontools" in fixes["smart"]
    bad = setup.fix_commands(target, plain, {"wol": setup.res("off", "rwol_off")}, "eth0; reboot")
    assert bad == {}


def test_bundle_has_no_caches_and_keeps_token_private():
    data = onboard.bundle("tok", ["power"], "id1", "en", run.make_cert())
    with tarfile.open(fileobj=io.BytesIO(data)) as tar:
        names = tar.getnames()
        assert not any("__pycache__" in n or n.endswith(".pyc") for n in names)
        assert "config.yml" not in names and ".env" not in names
        assert tar.getmember("agent.env").mode == 0o600 and tar.getmember("agent.key").mode == 0o600
    with pytest.raises(RuntimeError):
        onboard.bundle("", [], "id", "de", run.make_cert())


def test_cancel_removes_the_uploaded_files(env):
    c, device, _ = env
    assert add(c, device).status_code == 200
    assert c.post("/api/setup/agent", json={"name": "vm"}).json()["state"] == "manual"
    stage = f"{device.home}/.hangar-agent-setup"
    assert os.path.isdir(stage)
    assert c.delete("/api/setup/agent/vm").status_code == 200
    assert not os.path.exists(stage) and "vm" not in onboard.jobs


def test_config_yml_can_add_sensors_to_the_assistants_proxmox(tmp_path, monkeypatch):
    monkeypatch.setattr(setup, "SETUP_FILE", str(tmp_path / "setup.json"))
    setup.save({"proxmox": {"url": "https://192.168.178.20:8006", "token_id": "hangar@pve!hangar-ab12cd", "token_secret": "geheim-geheim-1",
                            "device": "Proxmox"}, "hosts": [{"name": "Proxmox", "address": "192.168.178.20"}]})
    cfg = setup.merge_config({"proxmox": {"sensors": "https://100.64.0.20:8766"}, "features": {"smart_tests": True}})
    assert cfg["proxmox"]["url"] == "https://192.168.178.20:8006" and cfg["proxmox"]["sensors"] == "https://100.64.0.20:8766"
    assert cfg["proxmox"]["token_id"] == "hangar@pve!hangar-ab12cd" and cfg["_setup"]["proxmox_locked"] is False
    assert cfg["features"]["smart_tests"] is True
    full = setup.merge_config({"proxmox": {"url": "https://x:8006", "token_id": "a@pve!b", "token_secret": "c"}})
    assert full["proxmox"]["url"] == "https://x:8006" and full["_setup"]["proxmox_locked"] is True


def test_scan_name_is_none_when_the_router_only_answers_with_a_dot(monkeypatch):
    monkeypatch.setattr(setup.socket, "gethostbyaddr", lambda ip: (".", [], [ip]))
    assert setup._rdns("192.168.178.5") is None
    monkeypatch.setattr(setup.socket, "gethostbyaddr", lambda ip: ("nas.fritz.box.", [], [ip]))
    assert setup._rdns("192.168.178.6") == "nas.fritz.box"


def test_switched_off_messages_point_to_the_assistant():
    from app import i18n
    de = "Wake-on-LAN ist ausgeschaltet. Einschalten unter Einstellungen → Einrichtung → Selbsttest."
    assert "config.yml" not in de and i18n.to_en(de) == "Wake-on-LAN is switched off. Turn it on under Settings → Setup → Self-test."


def test_doas_is_used_when_there_is_no_sudo():
    target = {"user": "alex", "host": "192.168.178.80", "port": 22}
    alpine = setup.system_from({"pm": "apk", "doas": "1"})
    assert alpine["doas_nopw"]
    assert setup.remote_command(target, alpine, "sh /x") == 'ssh -t alex@192.168.178.80 "doas sh -c \'sh /x\'"'
    assert setup.root_command(setup.system_from({"pm": "apk"}), "sh /x") == "su - -c 'sh /x'"
