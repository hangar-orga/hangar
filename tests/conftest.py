import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
_tmp = tempfile.mkdtemp(prefix="hangar-test-")
os.environ.setdefault("DEMO", "1")
os.environ.setdefault("CONFIG", "/nonexistent")
os.environ.setdefault("DATA_DIR", _tmp)  # Signier-Schlüssel (selfupdate) nicht unter /data
os.environ.setdefault("AUTH_FILE", os.path.join(_tmp, "auth.json"))
os.environ.setdefault("HISTORY_DB", os.path.join(_tmp, "history.db"))
os.environ.setdefault("ALERTS_FILE", os.path.join(_tmp, "alerts.json"))
os.environ.setdefault("SETTINGS_FILE", os.path.join(_tmp, "settings.json"))
os.environ.setdefault("SETUP_FILE", os.path.join(_tmp, "setup.json"))
os.environ.setdefault("WIDGET_FILE", os.path.join(_tmp, "widget.json"))
os.environ.setdefault("SETUP_TOKEN_REQUIRED", "0")
