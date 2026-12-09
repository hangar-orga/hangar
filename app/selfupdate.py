"""Code-Update der Hangar-Agents: das Dashboard schickt seinen eigenen app-Ordner, der Agent legt ihn in
/data/app-update ab und startet neu. Beim Start (run.py) nimmt er diesen Ordner, wenn er neuer ist als das Image
und sich importieren lässt; sonst bleibt es beim Image. Neue Python-Pakete oder Helfer-Änderungen gehen damit
nicht: dafür braucht der Host ein neu gebautes Image (./deploy.sh / docker compose up -d --build).
"""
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
            tf.extractall(tmp, filter="data") if hasattr(tarfile, "data_filter") else tf.extractall(tmp)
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
    r = subprocess.run([sys.executable, "-c", "import app.main"], cwd=base, env=e, capture_output=True, timeout=90)
    if r.returncode != 0:
        print("Hangar: Code-Update unbrauchbar, bleibe beim Image:", r.stderr.decode(errors="replace")[-400:], flush=True)
        shutil.rmtree(base, ignore_errors=True)
        return None
    return base
