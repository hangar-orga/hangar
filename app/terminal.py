"""Web-Terminal: SSH vom Dashboard-Host zu den Maschinen, im Browser über WebSocket + xterm.js.

- eigener Schlüssel (ed25519) in /data/ssh, der öffentliche Teil wird in der Oberfläche angezeigt
- Host-Schlüssel: beim ersten Verbinden gemerkt (TOFU), danach geprüft; Änderung = Abbruch mit Warnung
- Protokoll Browser -> Server: Text-JSON {"t":"in","d":"..."} | {"t":"resize","c":80,"r":24}
                Server -> Browser: Binärdaten (Terminal-Ausgabe), Text-JSON für Status/Fehler
"""
import asyncio
import json
import logging
import os
import time

import asyncssh

from .i18n import tr

log = logging.getLogger("dashboard.terminal")
DATA_DIR = os.path.dirname(os.environ.get("AUTH_FILE", "/data/auth.json")) or "."
SSH_DIR = os.path.join(DATA_DIR, "ssh")
KEY_FILE = os.path.join(SSH_DIR, "id_ed25519")
KNOWN_FILE = os.path.join(SSH_DIR, "known_hosts.json")
IDLE_SECONDS = 30 * 60
MAX_SESSIONS = 6
_sessions = 0


def ensure_key():
    if not os.path.exists(KEY_FILE):
        os.makedirs(SSH_DIR, mode=0o700, exist_ok=True)
        key = asyncssh.generate_private_key("ssh-ed25519", comment="hangar")
        key.write_private_key(KEY_FILE)
        os.chmod(KEY_FILE, 0o600)
        key.write_public_key(KEY_FILE + ".pub")
        log.warning("Neuer SSH-Schlüssel für das Terminal erzeugt: %s", KEY_FILE)
    return KEY_FILE


def public_key():
    ensure_key()
    return open(KEY_FILE + ".pub").read().strip()


def _known():
    try:
        return json.load(open(KNOWN_FILE))
    except (FileNotFoundError, ValueError):
        return {}


def _save_known(data):
    os.makedirs(SSH_DIR, mode=0o700, exist_ok=True)
    tmp = KNOWN_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f, indent=1)
    os.replace(tmp, KNOWN_FILE)


def forget_host(host, port=22):
    k = _known()
    k.pop(f"{host}:{port}", None)
    _save_known(k)


class HostKeyChanged(Exception):
    pass


async def connect(target, password=None):
    """target: {"host", "port", "user"}. Gibt (Verbindung, neu_gemerkter_Fingerabdruck|None) zurück.
    password: nur für das einmalige Eintragen des Schlüssels (Einrichtungsassistent), wird nirgends gespeichert."""
    host, port, user = target["host"], int(target.get("port", 22)), target["user"]
    ident = f"{host}:{port}"
    known = _known().get(ident)
    if known:
        line = f"[{host}]:{port} {known}" if port != 22 else f"{host} {known}"
        kh = asyncssh.import_known_hosts(line)
    else:
        kh = None  # erstes Mal: annehmen und merken
    try:
        auth = ({"client_keys": [], "password": password, "preferred_auth": "keyboard-interactive,password"} if password
                else {"client_keys": [ensure_key()], "password": None, "kbdint_auth": False})
        conn = await asyncssh.connect(host, port=port, username=user, known_hosts=kh, connect_timeout=8,
                                      keepalive_interval=30, agent_path=None, **auth)
    except asyncssh.HostKeyNotVerifiable as e:
        raise HostKeyChanged(f"Der Host-Schlüssel von {host} hat sich geändert! Möglicher Angriff oder neu "
                             f"installiertes System. Nur wenn du sicher bist: in der Oberfläche „Schlüssel vergessen“.") from e
    new_fp = None
    if not known:
        hk = conn.get_server_host_key()
        k = _known()
        k[ident] = hk.export_public_key().decode().strip()
        _save_known(k)
        new_fp = hk.get_fingerprint()
    return conn, new_fp


def explain(e):
    """Verständliche Fehlermeldung."""
    if isinstance(e, HostKeyChanged):
        return str(e)
    if isinstance(e, asyncssh.PermissionDenied):
        return "Anmeldung abgelehnt: Der Dashboard-Schlüssel ist auf dem Ziel noch nicht hinterlegt (authorized_keys)."
    if isinstance(e, (OSError, asyncio.TimeoutError)):
        return f"Keine Verbindung: {e or 'Zeitüberschreitung'}"
    return f"{type(e).__name__}: {e}"


async def test(target):
    conn, fp = await connect(target)
    async with conn:
        r = await conn.run("echo ok; hostname", check=False, timeout=8)
    return {"ok": True, "hostname": (r.stdout or "").split()[-1] if r.stdout else None, "new_fingerprint": fp}


async def session(ws, target, cols=80, rows=24, label="?", who="?", en=False, alive=None):
    """Verbindet WebSocket und SSH-Shell, bis eine Seite schließt."""
    global _sessions
    if _sessions >= MAX_SESSIONS:
        await ws.send_text(json.dumps({"t": "error", "d": tr("Zu viele offene Terminals.", en)}))
        return
    _sessions += 1
    started = time.time()
    log.warning("Terminal geöffnet: %s@%s (%s) von %s", target["user"], target["host"], label, who)
    try:
        try:
            conn, fp = await connect(target)
        except Exception as e:  # noqa: BLE001
            await ws.send_text(json.dumps({"t": "error", "d": tr(explain(e), en)}))
            return
        if fp:
            await ws.send_text(json.dumps({"t": "info", "d": tr(f"Neuer Host-Schlüssel gemerkt: {fp}", en)}))
        async with conn:
            proc = await conn.create_process(term_type="xterm-256color", term_size=(cols, rows), encoding=None,
                                             stderr=asyncssh.STDOUT)
            await ws.send_text(json.dumps({"t": "ready"}))
            last_input = time.time()

            async def pump_out():
                while True:
                    data = await proc.stdout.read(16384)
                    if not data:
                        break
                    await ws.send_bytes(data)

            async def pump_in():
                nonlocal last_input
                while True:
                    msg = await ws.receive()
                    if msg["type"] == "websocket.disconnect":
                        break
                    raw = msg.get("text")
                    if raw is None:
                        continue
                    try:
                        m = json.loads(raw)
                    except ValueError:
                        continue
                    if m.get("t") == "in":
                        last_input = time.time()
                        proc.stdin.write(str(m.get("d", "")).encode())
                    elif m.get("t") == "resize":
                        try:
                            proc.change_terminal_size(max(10, int(m["c"])), max(3, int(m["r"])))
                        except (KeyError, ValueError, TypeError):
                            pass

            async def idle_guard():
                while time.time() - last_input < IDLE_SECONDS:
                    await asyncio.sleep(30)
                await ws.send_text(json.dumps({"t": "info", "d": tr("30 Minuten ohne Eingabe: Verbindung getrennt.", en)}))

            async def auth_guard():
                while alive is None or alive():
                    await asyncio.sleep(10)
                await ws.send_text(json.dumps({"t": "info", "d": tr("Abgemeldet: Terminal getrennt.", en)}))

            tasks = [asyncio.create_task(c()) for c in (pump_out, pump_in, idle_guard, auth_guard)]
            await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for tk in tasks:
                tk.cancel()
            proc.close()
            try:
                await ws.send_text(json.dumps({"t": "closed"}))
            except Exception:  # noqa: BLE001
                pass
    finally:
        _sessions -= 1
        log.warning("Terminal geschlossen: %s@%s nach %d s", target["user"], target["host"], time.time() - started)
