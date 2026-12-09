"""Dauerhafter Verlauf in SQLite.

Zwei Tabellen:
- samples: jede Messung (alle paar Sekunden), wird nach FINE_KEEP gelöscht
- minutes: Minuten-Mittelwerte, wird nach COARSE_KEEP gelöscht

Abfragen über längere Zeiträume werden in SQL auf höchstens ~720 Punkte zusammengefasst.
"""
import logging
import os
import sqlite3
import threading
import time

log = logging.getLogger("dashboard.history")

METRICS = ("cpu", "mem", "temp", "power", "rx", "tx")
FINE_KEEP = 48 * 3600
COARSE_KEEP = 90 * 86400
MAX_POINTS = 720
_STEPS = (60, 120, 300, 600, 900, 1800, 3600, 7200, 10800, 21600)

_COLS = ", ".join(METRICS)
_MARKS = ", ".join("?" * (2 + len(METRICS)))


class HistoryDB:
    def __init__(self, path):
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        self.path = path
        self.lock = threading.Lock()
        self.db = sqlite3.connect(path, check_same_thread=False, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("PRAGMA synchronous=NORMAL")  # schont die SD-Karte, Verlust höchstens der letzten Sekunden
        cols = ", ".join(f"{m} REAL" for m in METRICS)
        for table in ("samples", "minutes"):
            self.db.execute(f"CREATE TABLE IF NOT EXISTS {table} (key TEXT NOT NULL, t INTEGER NOT NULL, {cols},"
                            f" PRIMARY KEY (key, t)) WITHOUT ROWID")
        self._last_cleanup = 0
        log.info("Verlauf: %s", path)

    def _insert(self, table, rows):
        with self.lock:
            self.db.execute("BEGIN")
            self.db.executemany(f"INSERT OR REPLACE INTO {table} (key, t, {_COLS}) VALUES ({_MARKS})",
                                [(k, int(t), *(p.get(m) for m in METRICS)) for k, t, p in rows])
            self.db.execute("COMMIT")

    def add_samples(self, rows):
        """rows: [(key, t, point), ...] – eine Abfragerunde, ein Commit."""
        if rows:
            self._insert("samples", rows)
        self._cleanup()

    def add_minute(self, key, t, point):
        self._insert("minutes", [(key, t, point)])

    def _cleanup(self):
        now = time.time()
        if now - self._last_cleanup < 3600:
            return
        self._last_cleanup = now
        with self.lock:
            self.db.execute("DELETE FROM samples WHERE t < ?", (int(now - FINE_KEEP),))
            self.db.execute("DELETE FROM minutes WHERE t < ?", (int(now - COARSE_KEEP),))

    def recent(self, since):
        """Letzte Messungen aller Keys, um nach einem Neustart die Mini-Verläufe zu füllen."""
        with self.lock:
            cur = self.db.execute(f"SELECT key, t, {_COLS} FROM samples WHERE t >= ? ORDER BY t", (int(since),))  # nosec B608
            return [(r[0], r[1], dict(zip(METRICS, r[2:]))) for r in cur]

    def query(self, key, seconds):
        """Verlauf für ein Diagramm. Bis 1 h jede Messung, darüber Mittelwerte."""
        since = int(time.time() - seconds)
        with self.lock:
            if seconds <= 3600:
                cur = self.db.execute(f"SELECT t, {_COLS} FROM samples WHERE key = ? AND t >= ? ORDER BY t",  # nosec B608
                                      (key, since))
                step = 0
            else:
                step = next((s for s in _STEPS if seconds / s <= MAX_POINTS), _STEPS[-1])
                avg = ", ".join(f"ROUND(AVG({m}), 1)" for m in METRICS)
                # Minutenwerte + die laufende Minute aus den Einzelmessungen
                cur = self.db.execute(
                    f"SELECT (t / ?) * ? AS b, {avg} FROM ("  # nosec B608
                    f"  SELECT t, {_COLS} FROM minutes WHERE key = ? AND t >= ?"
                    f"  UNION ALL SELECT t, {_COLS} FROM samples WHERE key = ? AND t >= ?"
                    f"    AND t > COALESCE((SELECT MAX(t) FROM minutes WHERE key = ?) + 59, 0)"
                    f") GROUP BY b ORDER BY b", (step, step, key, since, key, since, key))
            rows = cur.fetchall()
        return {"step": step, "t": [r[0] for r in rows], **{m: [r[i + 1] for r in rows] for i, m in enumerate(METRICS)}}

    def has(self, key):
        with self.lock:
            return self.db.execute("SELECT 1 FROM samples WHERE key = ? LIMIT 1", (key,)).fetchone() is not None \
                or self.db.execute("SELECT 1 FROM minutes WHERE key = ? LIMIT 1", (key,)).fetchone() is not None
