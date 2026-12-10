"""Code-Update der Hangar-Agents: das Dashboard schickt seinen eigenen app-Ordner, der Agent legt ihn in
/data/app-update ab und startet neu. Beim Start (run.py) nimmt er diesen Ordner, wenn er neuer ist als das Image
und sich importieren lässt; sonst bleibt es beim Image. Neue Python-Pakete oder Helfer-Änderungen gehen damit
nicht: dafür braucht der Host ein neu gebautes Image (./deploy.sh / docker compose up -d --build).
"""
import base64
import io
import os
import re
import shutil
import tarfile

from . import version

APP_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_DIR = os.environ.get("DATA_DIR", "/data")
MAX_BYTES = 12 * 1024 * 1024
SKIP = ("__pycache__", ".pyc", "scriptable-widget.js")


def overlay_dir():
    return os.path.join(DATA_DIR, "app-update")


def build_tar():
    """app-Ordner dieses Dashboards als .tar.gz (Bytes)."""
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for root, dirs, files in os.walk(APP_DIR):
            dirs[:] = [d for d in dirs if d != "__pycache__"]
            for f in files:
                if f.endswith(SKIP) or f in SKIP:
                    continue
                full = os.path.join(root, f)
                tf.add(full, arcname=os.path.join("app", os.path.relpath(full, APP_DIR)), filter=_clean)
    return buf.getvalue()


# ---------------------------------------------------------------- Signatur (Ed25519)
# Das Dashboard signiert jedes Paket mit einem eigenen Schlüssel (/data/update-signing.key). Ein Agent merkt sich den
# öffentlichen Schlüssel beim ersten angenommenen Update (oder bekommt ihn vorab per UPDATE_PUBKEY) und nimmt danach nur
# noch Pakete mit passender Signatur an: das Agent-Token allein reicht nicht mehr, um Code einzuschleusen.
def _b64(b):
    return base64.b64encode(b).decode()


def _signing_key():
    from cryptography.hazmat.primitives import serialization
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
    path = os.path.join(DATA_DIR, "update-signing.key")
    try:
        with open(path, "rb") as f:
            return serialization.load_pem_private_key(f.read(), None)
    except FileNotFoundError:
        key = Ed25519PrivateKey.generate()
        os.makedirs(DATA_DIR, exist_ok=True)
        pem = key.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
        with open(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
            f.write(pem)
        return key


def public_key():
    """Öffentlicher Schlüssel dieses Dashboards (Base64), für UPDATE_PUBKEY in der .env neuer Agents."""
    from cryptography.hazmat.primitives import serialization
    return _b64(_signing_key().public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw))


def sign(data):
    """(öffentlicher Schlüssel, Signatur) als Base64."""
    from cryptography.hazmat.primitives import serialization
    key = _signing_key()
    pub = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    return _b64(pub), _b64(key.sign(data))


def verify(data, pub_b64, sig_b64):
    """Prüft die Signatur gegen den gemerkten Schlüssel (beim ersten Mal wird er gemerkt). ValueError bei Abweichung."""
    from cryptography.exceptions import InvalidSignature
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
    if not pub_b64 or not sig_b64:
        raise ValueError("Das Paket ist nicht signiert (das Dashboard muss mind. 0.2.18 sein).")
    pin_file = os.path.join(DATA_DIR, "update-pubkey")
    pinned = os.environ.get("UPDATE_PUBKEY", "").strip()
    if not pinned:
        try:
            pinned = open(pin_file).read().strip()
        except OSError:
            pinned = ""
    if pinned and pinned != pub_b64:
        raise ValueError("Das Paket stammt nicht von dem Dashboard, dem dieser Agent vertraut.")
    try:
        Ed25519PublicKey.from_public_bytes(base64.b64decode(pub_b64)).verify(base64.b64decode(sig_b64), data)
    except (InvalidSignature, ValueError):
        raise ValueError("Signatur des Pakets ungültig.")
    if not pinned:
        os.makedirs(DATA_DIR, exist_ok=True)
        with open(pin_file, "w") as f:
            f.write(pub_b64)


def _clean(ti):
    ti.uid = ti.gid = 0
    ti.uname = ti.gname = ""
    return ti


def _version_of(path):
    try:
        m = re.search(r'VERSION\s*=\s*"([^"]+)"', open(path, encoding="utf-8").read())
        return m.group(1) if m else None
    except OSError:
        return None


def apply(data):
    """Prüft und entpackt ein Update. Gibt die neue Version zurück; ValueError, wenn es nicht passt."""
    if len(data) > MAX_BYTES:
        raise ValueError("Update-Paket zu groß.")
    base = overlay_dir()
    tmp = base + ".new"
    shutil.rmtree(tmp, ignore_errors=True)
    os.makedirs(tmp)
    try:
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tf:
            for m in tf.getmembers():
                parts = m.name.split("/")
                if not (m.isfile() or m.isdir()) or m.name.startswith("/") or ".." in parts or parts[0] != "app":
                    raise ValueError(f"Ungültiger Eintrag im Paket: {m.name}")
            tf.extractall(tmp, filter="data") if hasattr(tarfile, "data_filter") else tf.extractall(tmp)  # nosec B202
        new = _version_of(os.path.join(tmp, "app", "version.py"))
        if not new or not version.parse(new):
            raise ValueError("Paket ohne gültige Version.")
        if version.parse(new) <= version.parse(version.VERSION):
            raise ValueError(f"Dieser Agent ist schon auf {version.VERSION}.")
        shutil.rmtree(base, ignore_errors=True)
        os.rename(tmp, base)
        return new
    except (tarfile.TarError, OSError, EOFError) as e:
        raise ValueError(f"Paket unlesbar: {e}")
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def pick_overlay(running_version, env=None):
    """Für run.py: Ordner mit neuerem Code oder None. Räumt Veraltetes und Kaputtes selbst weg."""
    import subprocess
    import sys
    base = overlay_dir()
    v = _version_of(os.path.join(base, "app", "version.py"))
    if not v:
        shutil.rmtree(base, ignore_errors=True) if os.path.isdir(base) else None
        return None
    if version.parse(v) <= version.parse(running_version):
        shutil.rmtree(base, ignore_errors=True)       # das Image ist inzwischen genauso neu
        return None
    e = {**(env or os.environ), "PYTHONPATH": base}
    e["PYTHONDONTWRITEBYTECODE"] = "1"
    kw = {}
    if hasattr(os, "getuid") and os.getuid() == 0 and os.environ.get("RUN_AS_ROOT") != "1":
        # Fremden Code nie als root importieren: Prüfung gleich als der Benutzer, der später auch den Agent betreibt
        uid = int(os.environ.get("HANGAR_UID", "10001"))
        kw = {"user": uid, "group": uid, "extra_groups": []}
    r = subprocess.run([sys.executable, "-c", "import app.main"], cwd=base, env=e, capture_output=True, timeout=90, **kw)
    if r.returncode != 0:
        print("Hangar: Code-Update unbrauchbar, bleibe beim Image:", r.stderr.decode(errors="replace")[-400:], flush=True)
        shutil.rmtree(base, ignore_errors=True)
        return None
    return base
