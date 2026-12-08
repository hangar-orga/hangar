"""Widget-Editor: Was das iPhone-Widget zeigt und wie es aussieht (data/widget.json).

Die Farben werden hier aufgelöst und mit /api/widget ausgeliefert, damit das Scriptable-Skript nach einer Änderung
nicht neu kopiert werden muss. Jedes Theme: [hell, dunkel]; gleiche Werte = das Theme ist immer so."""
import json
import os
import threading

FILE = os.environ.get("WIDGET_FILE", os.path.join(os.path.dirname(os.environ.get("AUTH_FILE", "/data/auth.json")), "widget.json"))
BLOCKS = ("hosts", "services", "problems", "counts")
METRICS = ("cpu", "mem", "disk", "temp")
_lock = threading.Lock()


def _p(bg, text, muted, track, bg2=None):
    return {"bg": bg, "bg2": bg2 or bg, "text": text, "muted": muted, "track": track}


_LIGHT = _p("#ffffff", "#191919", "#666666", "#e3e3e6")
_DARK = _p("#111214", "#efefef", "#9c9c9c", "#2c2d31")


def _one(p):
    return [p, p]


THEMES = {
    "auto": [_LIGHT, _DARK],
    "light": _one(_LIGHT),
    "dark": _one(_DARK),
    "ios": [_p("#ffffff", "#000000", "#6c6c70", "#e5e5ea"), _p("#1c1c1e", "#ffffff", "#98989f", "#38383a")],
    "oled": _one(_p("#000000", "#eeeff1", "#9b9ea6", "#232327")),
    "midnight": _one(_p("#131b2e", "#eeeff1", "#94a3c4", "#233052", "#0a1020")),
    "nord": _one(_p("#3b4252", "#eceff4", "#b6bfcf", "#4c566a", "#2e3440")),
    "forest": _one(_p("#18261e", "#e8f1ec", "#93a89c", "#2b4034", "#0c1410")),
    "ember": _one(_p("#2a1b13", "#f4ece6", "#ab9a8e", "#43332a", "#140f0c")),
    "aurora": _one(_p("#0f3a41", "#e9eef8", "#a8b6d1", "#2a3c5c", "#1b1f4a")),
    "synth": _one(_p("#3a1350", "#f2ecff", "#bcaede", "#4a3678", "#0f0a1c")),
    "sand": _one(_p("#fffcf5", "#2a251d", "#6f6556", "#ece3d3", "#f4efe6")),
    "mint": _one(_p("#fbfefc", "#13231b", "#5a6e63", "#dbe9e0", "#e3f1e9")),
    "paper": _one(_p("#ffffff", "#111111", "#5f5f5a", "#ebebe6")),
    "glass-day": _one(_p("#b9d2ff", "#10131c", "#3f4657", "#ffffff", "#ffd3e6")),
    "glass-night": _one(_p("#27459c", "#f5f6fa", "#cdd1e2", "#5b6aa8", "#3b1f55")),
}
DEFAULT = {"theme": "auto", "accent": "", "title": "", "blocks": list(BLOCKS), "metrics": ["cpu", "mem", "disk", "temp"], "hosts": []}


def clean(raw):
    """Nur bekannte Werte übernehmen (die Datei und die Anfrage könnten Unsinn enthalten)."""
    raw = raw if isinstance(raw, dict) else {}

    def pick(key, allowed):
        vals = raw.get(key)
        if not isinstance(vals, list):
            return list(DEFAULT[key])
        return list(dict.fromkeys(v for v in vals if v in allowed))

    accent = raw.get("accent") or ""
    ok_accent = isinstance(accent, str) and len(accent) == 7 and accent[0] == "#" and all(c in "0123456789abcdefABCDEF" for c in accent[1:])
    hosts = raw.get("hosts")
    return {
        "theme": raw.get("theme") if raw.get("theme") in THEMES else "auto",
        "accent": accent.lower() if ok_accent else "",
        "title": str(raw.get("title") or "").strip()[:24],
        "blocks": pick("blocks", BLOCKS),
        "metrics": pick("metrics", METRICS),
        "hosts": [str(h)[:60] for h in hosts][:20] if isinstance(hosts, list) else [],
    }


def load():
    try:
        with open(FILE) as f:
            return clean(json.load(f))
    except (OSError, ValueError):
        return clean({})


def save(raw):
    cfg = clean(raw)
    with _lock:
        os.makedirs(os.path.dirname(FILE) or ".", exist_ok=True)
        tmp = FILE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(cfg, f)
        os.replace(tmp, FILE)
    return cfg


def style():
    cfg = load()
    return {**cfg, "colors": THEMES[cfg["theme"]]}
