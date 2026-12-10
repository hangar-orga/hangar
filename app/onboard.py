"""Die geführten Schritte nach dem Hinzufügen eines Geräts: Hangar-Agent installieren und Proxmox verbinden.

Agent: Hangar packt seinen eigenen Programmcode, das Token und ein Installationsskript zusammen und kopiert alles
per SSH (verschlüsselt) in einen Ordner im Heimatverzeichnis des Geräts. Darf der SSH-Benutzer ohne Passwort root
werden, startet Hangar das Skript selbst. Sonst bekommt der Benutzer genau eine Zeile zum Ausführen; Hangar sieht
sein Administrator-Passwort nie. Fertig ist die Installation erst, wenn der neue Agent mit der Kennung dieser
Installation antwortet.

Proxmox: Mit SSH-Zugang als root legt Hangar einen Benutzer mit reinen Leserechten (PVEAuditor) und ein Token an.

Sicherheit wie in setup.py: Über SSH laufen nur feste Skripte. Eingebaut werden ausschließlich Werte, die Hangar
selbst erzeugt oder geprüft hat. Beide Schritte verlangen eine frische Bestätigung.
"""
import asyncio
import io
import json
import logging
import os
import re
import secrets
import tarfile
import time

import httpx
from fastapi import HTTPException, Request
from pydantic import BaseModel

from . import power, run, setup, terminal, tlspin
from .auth import require_elevated

log = logging.getLogger("hangar.onboard")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))     # Ordner mit app/, Dockerfile …
BUNDLE_FILES = ("Dockerfile", "requirements.txt", "docker-compose.agent.yml")
INSTALLER = os.path.join(BASE_DIR, "app", "agent-install.sh")
AGENT_PORT = 8765
WAIT_SECONDS = 20 * 60      # so lange wartet Hangar, bis der neue Agent antwortet
POLL_SECONDS = 5
SAFE_PATH = re.compile(r"^/[A-Za-z0-9_.-]+(/[A-Za-z0-9_.-]+)*$")
TOKEN_ID = re.compile(r"^[A-Za-z0-9_.-]+@[A-Za-z0-9_.-]+![A-Za-z0-9_.-]+$")
TOKEN_SECRET = re.compile(r"^[A-Za-z0-9-]{8,64}$")

# Legt den Ordner nur für den eigenen Benutzer lesbar an (enthält das Agent-Token) und gibt seinen Pfad aus.
UPLOAD_COMMAND = ("""sh -c 'd="$HOME/.hangar-agent-setup"; rm -rf "$d" && (umask 077; mkdir -p "$d") && """
                  """tar -xzf - -C "$d" && printf %s "$d"'""")

jobs = {}       # Gerätename -> Stand der Agent-Installation (nur im Speicher)


# ---------------------------------------------------------------- Paket für das Zielgerät
def bundle(token, actions, install_id, lang, tls):
    if not token or any(c in token for c in "\r\n"):
        raise RuntimeError("In der .env dieses Hangar fehlt AGENT_TOKEN.")
    from . import selfupdate
    # UPDATE_PUBKEY: Der Agent nimmt Code-Updates von Anfang an nur von diesem Dashboard an (sonst würde er sich den
    # Schlüssel des ersten Pakets merken, und wer das Agent-Token hat, könnte als Erster einen eigenen unterschieben).
    env = (f"# Written by your Hangar dashboard\nAGENT_TOKEN={token}\nAGENT_ACTIONS={','.join(actions)}\n"
           f"AGENT_INSTALL_ID={install_id}\nHANGAR_LANG={'de' if lang == 'de' else 'en'}\n"
           f"UPDATE_PUBKEY={selfupdate.public_key()}\n").encode()

    def clean(info):
        info.uid = info.gid = 0
        info.uname = info.gname = "root"
        name = os.path.basename(info.name)
        return None if name in ("__pycache__", ".DS_Store") or name.endswith(".pyc") else info

    def add(tar, name, data, mode):
        info = tarfile.TarInfo(name)
        info.size, info.mode, info.mtime = len(data), mode, int(time.time())
        tar.addfile(info, io.BytesIO(data))

    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tar:
        tar.add(os.path.join(BASE_DIR, "app"), arcname="app", filter=clean)
        for name in BUNDLE_FILES:
            path = os.path.join(BASE_DIR, name)
            if not os.path.isfile(path):
                raise RuntimeError(f"{name} fehlt in diesem Hangar-Image. Bitte Hangar neu bauen (docker compose up -d --build).")
            tar.add(path, arcname=name, filter=clean)
        with open(INSTALLER, "rb") as f:
            add(tar, "install-agent.sh", f.read(), 0o755)
        add(tar, "agent.env", env, 0o600)
        add(tar, "agent.crt", tls[0], 0o644)
        add(tar, "agent.key", tls[1], 0o600)
    return buf.getvalue()


def agent_url(address):
    return f"https://[{address}]:{AGENT_PORT}" if ":" in address else f"https://{address}:{AGENT_PORT}"


def public_jobs():
    return {n: {k: v for k, v in j.items() if not k.startswith("_")} for n, j in jobs.items()}


def forget(name):
    job = jobs.pop(name, None)
    if job and job.get("_task"):
        job["_task"].cancel()


def _entry(name):
    return next((d for d in setup.load().get("hosts") or [] if d["name"] == name), None)


async def _upload(target, data):
    """Paket auf das Gerät kopieren. Gibt den Ordner dort zurück."""
    conn, _fp = await terminal.connect(target)
    async with conn:
        r = await conn.run(UPLOAD_COMMAND, input=data, encoding=None, check=False, timeout=60)
    out = (r.stdout or b"").decode(errors="replace").strip()
    if r.exit_status != 0 or not SAFE_PATH.match(out):
        err = (r.stderr or b"").decode(errors="replace").strip()[-200:]
        raise RuntimeError(f"Kopieren auf das Gerät fehlgeschlagen. {err}".strip())
    return out


async def remove_upload(name):
    """Abgebrochen: den hochgeladenen Ordner (mit Token) wieder vom Gerät löschen, soweit erreichbar."""
    entry = _entry(name)
    target = entry and setup.ssh_target(entry)
    if not target:
        return
    try:
        conn, _fp = await terminal.connect(target)
        async with conn:
            await conn.run("""sh -c 'rm -rf "$HOME/.hangar-agent-setup"'""", check=False, timeout=10)
    except Exception as e:  # noqa: BLE001
        log.warning("Aufräumen auf %s nicht möglich: %r", name, e)


async def _run_installer(target, command):
    conn, _fp = await terminal.connect(target)
    async with conn:
        r = await conn.run(f"{command} 2>&1", check=False, timeout=900)
    return r.exit_status, str(r.stdout or "")[-1500:]


async def agent_answers(url, token, install_id, pem):
    """True, wenn unter url der frisch installierte Agent antwortet. Sein Zertifikat hat Hangar selbst erzeugt und
    mitgeschickt: Nur damit kommt die Verbindung zustande, an alles andere geht kein Token."""
    try:
        async with httpx.AsyncClient(verify=tlspin.context_for(pem), follow_redirects=False, timeout=5) as c:
            r = await c.get(url + "/agent/stats", headers={"X-Agent-Token": token})
        return r.status_code == 200 and r.json().get("install_id") == install_id
    except (httpx.HTTPError, OSError, ValueError):
        return False


async def _finish(name, url, token, pem, poke):
    """Agent läuft: am Gerät eintragen und neu prüfen."""
    entry = _entry(name)
    if not entry:
        return
    entry["agent"] = url
    tlspin.replace(url, pem)
    check = await setup.check_remote(entry, token)

    def apply(d):
        for x in d.get("hosts") or []:
            if x["name"] == name:
                x["agent"], x["check"] = url, check
                setup.apply_check(x, check)
                setup.forget_wol(name)       # die Maschine heißt jetzt host:<name> statt dev:<name>
                setup._store_wol(x)
    setup.update(apply)
    poke()


async def _job(name, target, url, token, pem, command, poke):
    job = jobs[name]
    try:
        if command:     # Hangar darf selbst: Skript ausführen
            code, out = await _run_installer(target, command)
            if code != 0:
                job.update(state="failed", error="install", log=out)
                return
        deadline = time.time() + WAIT_SECONDS
        while time.time() < deadline:
            if await agent_answers(url, tlspin.derive_token(token, url), job["id"], pem):
                await _finish(name, url, token, pem, poke)
                job.update(state="done", error=None)
                return
            await asyncio.sleep(POLL_SECONDS)
        job.update(state="failed", error="timeout")
    except asyncio.CancelledError:
        raise
    except Exception as e:  # noqa: BLE001
        log.warning("Agent-Installation auf %s: %r", name, e)
        job.update(state="failed", error="error", log=str(e)[:300])


async def start_install(name, actions, lang, token, poke):
    entry = _entry(name)
    if not entry:
        raise LookupError("Gerät nicht gefunden.")
    target = setup.ssh_target(entry)
    if not target:
        raise ValueError("Zuerst die Anmeldung auf dem Gerät einrichten (Gerät bearbeiten).")
    if name in jobs and jobs[name]["state"] == "running":
        return public_jobs()[name]
    forget(name)
    kv, _fp = await setup.ssh_check(target)
    system = setup.system_from(kv)
    install_id = secrets.token_hex(8)
    tls = run.make_cert()
    agent_url_ = agent_url(entry["address"])
    stage = await _upload(target, bundle(tlspin.derive_token(token, agent_url_), actions, install_id, lang, tls))
    script = f"sh {stage}/install-agent.sh"
    # Selbst ausführen nur, wenn dafür niemand etwas eintippen muss (Docker-Installation fragt nach)
    auto = (system["root"] or system["sudo_nopw"]) and system["docker"] and system["compose"]
    command = None
    if auto:
        command = script if system["root"] else f"sudo -n {script}"
    job = jobs[name] = {
        "id": install_id, "state": "running" if auto else "manual", "error": None, "log": "", "started": int(time.time()),
        "command": None if auto else setup.remote_command(target, system, script),
        "device_command": None if auto else setup.root_command(system, script),
        "user": target["user"], "docker": system["docker"],
        "asks_root": not (system["root"] or system["sudo_nopw"] or system.get("doas_nopw") or (system["has_sudo"] and system["sudo_group"])),
    }
    job["_task"] = asyncio.create_task(_job(name, target, agent_url(entry["address"]), token, tls[0].decode(), command, poke))
    return public_jobs()[name]


# ---------------------------------------------------------------- Proxmox
def pve_script(token_name):
    """token_name erzeugt Hangar selbst (hangar-<hex>)."""
    return ("export PATH=\"$PATH:/usr/sbin:/sbin\"\n"
            "command -v pveum >/dev/null 2>&1 || exit 20\n"
            "pveum user add hangar@pve --comment 'Hangar (read only)' >/dev/null 2>&1 || true\n"
            "pveum acl modify / --users hangar@pve --roles PVEAuditor >/dev/null || exit 21\n"
            f"pveum user token add hangar@pve {token_name} --privsep 0 --output-format json\n")


def parse_token(out, token_name):
    for line in reversed((out or "").strip().splitlines()):
        if line.startswith("{"):
            data = json.loads(line)
            secret = str(data.get("value") or "")
            tid = str(data.get("full-tokenid") or f"hangar@pve!{token_name}")
            if TOKEN_ID.match(tid) and TOKEN_SECRET.match(secret):
                return tid, secret
    raise RuntimeError("Proxmox hat kein Token zurückgegeben.")


async def create_token_over_ssh(target):
    name = "hangar-" + secrets.token_hex(3)
    conn, _fp = await terminal.connect(target)
    async with conn:
        shell = "sh -s" if target["user"] == "root" else "sudo -n sh -s"
        r = await conn.run(shell, input=pve_script(name), check=False, timeout=60)
    if r.exit_status == 20:
        raise RuntimeError("Auf diesem Gerät gibt es kein pveum. Ist das wirklich der Proxmox-Host?")
    if r.exit_status != 0:
        raise RuntimeError("Proxmox hat das Anlegen abgelehnt (root nötig). " + str(r.stderr or "").strip()[-160:])
    return parse_token(str(r.stdout or ""), name)


async def pve_nodes(pve):
    """Prüft das Token und liefert die Node-Namen."""
    try:
        async with await power._pve_client(pve) as c:
            r = await c.get("/nodes")
    except tlspin.CertChanged as e:
        raise RuntimeError(str(e))
    except (httpx.HTTPError, OSError) as e:
        raise RuntimeError(f"Proxmox ist unter {pve['url']} nicht erreichbar: {e}"[:200])
    if r.status_code in (401, 403):
        raise RuntimeError("Proxmox lehnt das Token ab. Bitte Token-ID und Secret prüfen.")
    if r.status_code >= 400:
        raise RuntimeError(power._pve_error(r))
    nodes = [n["node"] for n in r.json().get("data") or [] if n.get("node")]
    if not nodes:
        raise RuntimeError("Das Token darf nichts lesen. Ihm fehlt die Rolle PVEAuditor.")
    return nodes


async def connect_proxmox(name, token_id="", token_secret=""):
    entry = _entry(name)
    if not entry:
        raise LookupError("Gerät nicht gefunden.")
    address = entry["address"]
    url = f"https://[{address}]:8006" if ":" in address else f"https://{address}:8006"
    if token_id or token_secret:
        token_id, token_secret = token_id.strip(), token_secret.strip()
        if not TOKEN_ID.match(token_id) or not TOKEN_SECRET.match(token_secret):
            raise ValueError("Token-ID sieht aus wie benutzer@pve!name, das Secret wie eine lange Kennung mit Bindestrichen.")
    else:
        target = setup.ssh_target(entry)
        if not target:
            raise ValueError("Zuerst die Anmeldung auf dem Gerät einrichten (Gerät bearbeiten).")
        token_id, token_secret = await create_token_over_ssh(target)
    pve = {"url": url, "token_id": token_id, "token_secret": token_secret, "verify_ssl": False}
    nodes = await pve_nodes(pve)
    setup.update(lambda d: d.__setitem__("proxmox", {"url": url, "token_id": token_id, "token_secret": token_secret,
                                                      "device": name}))
    # Gemerkte Wake-on-LAN-Adresse vom Gerät auf den Node übertragen
    old = power.wol_entry(f"dev:{name}")
    if old and len(nodes) == 1:
        power.set_wol_entry(f"node:{nodes[0]}", old)
        power.set_wol_entry(f"dev:{name}", None)
    return {"ok": True, "nodes": nodes}


# ---------------------------------------------------------------- API (hängt am Router /api/setup)
class AgentReq(BaseModel):
    name: str
    containers: bool = False
    power: bool = False
    updates: bool = False
    lang: str = "de"


class ProxmoxReq(BaseModel):
    name: str
    token_id: str = ""
    token_secret: str = ""


def register(r, state, auth_store, auth_enabled, agent_token_fn):
    def poke():
        if getattr(state, "wake", None):
            state.wake.set()

    def who(request):
        return request.client.host if request.client else "?"

    @r.post("/agent")
    async def install_agent(body: AgentReq, request: Request):
        require_elevated(auth_store, request, auth_enabled)
        actions = [a for a, on in (("containers", body.containers), ("power", body.power), ("updates", body.updates)) if on]
        log.warning("Agent-Installation auf %s gestartet (Rechte: %s, von %s)", body.name, actions or "keine", who(request))
        try:
            return await start_install(body.name, actions, body.lang, agent_token_fn(), poke)
        except LookupError as e:
            raise HTTPException(404, str(e))
        except (ValueError, RuntimeError) as e:
            raise HTTPException(400, str(e))
        except Exception as e:  # noqa: BLE001  SSH-Fehler verständlich melden
            raise HTTPException(502, terminal.explain(e))

    @r.get("/jobs")
    def get_jobs():
        return {"jobs": public_jobs()}

    @r.delete("/agent/{name}")
    async def cancel_agent(name: str):
        job = jobs.get(name)
        forget(name)
        if job and job["state"] != "done":
            await remove_upload(name)
        return {"ok": True}

    @r.post("/proxmox")
    async def proxmox_connect(body: ProxmoxReq, request: Request):
        require_elevated(auth_store, request, auth_enabled)
        if ((state.cfg or {}).get("_setup") or {}).get("proxmox_locked"):
            raise HTTPException(409, "Proxmox ist schon in config.yml eingerichtet.")
        try:
            res = await connect_proxmox(body.name, body.token_id, body.token_secret)
        except LookupError as e:
            raise HTTPException(404, str(e))
        except (ValueError, RuntimeError) as e:
            raise HTTPException(400, str(e))
        except Exception as e:  # noqa: BLE001
            raise HTTPException(502, terminal.explain(e))
        log.warning("Proxmox über den Assistenten verbunden (%s, von %s)", body.name, who(request))
        if getattr(state, "reload", None):
            state.reload()
        poke()
        return res

    @r.delete("/proxmox")
    def proxmox_disconnect(request: Request):
        require_elevated(auth_store, request, auth_enabled)
        setup.update(lambda d: d.pop("proxmox", None))
        if getattr(state, "reload", None):
            state.reload()
        poke()
        return {"ok": True}
