"""Anmeldung für das Dashboard.

- ein Konto (Admin), angelegt beim ersten Aufruf
- Passwort (scrypt), optional zweiter Faktor per TOTP (Google Authenticator, Authy, 1Password …)
- Passkeys (Face ID / Touch ID / Sicherheitsschlüssel), nur über HTTPS mit Hostnamen
- Sitzung als signiertes Cookie, Sperre nach Fehlversuchen
- eigenes Token für Widgets (nur Lesezugriff auf /api/widget)

Gespeichert wird alles in AUTH_FILE (Standard /data/auth.json, Rechte 600), nur Hashes und öffentliche Schlüssel.
"""
import base64
import hashlib
import hmac
import ipaddress
import json
import logging
import os
import secrets
import struct
import threading
import time
from urllib.parse import quote, urlparse

from fastapi import APIRouter, HTTPException, Request, Response
from pydantic import BaseModel

log = logging.getLogger("dashboard.auth")

AUTH_FILE = os.environ.get("AUTH_FILE", "/data/auth.json")
COOKIE = "hd_session"
ELEV_COOKIE = "hd_elev"   # frische Anmeldung für heikle Aktionen (Neustart, Terminal …)
ELEV_SECONDS = 600
SESSION_SECONDS = 30 * 86400
LOCK_COOKIE = "hd_unlock"   # App-Sperre: läuft ab, wenn die App eine Weile nicht offen war
EVERY_SECONDS = 60          # "jedes Mal": die Bestätigung gilt nur für die unmittelbar folgende Aktion
# Wofür wird was verlangt? strong = Passkey oder Passwort+Code, passkey = nur Passkey (Face ID), totp = nur Code,
# password = Passwort (+Code, falls aktiv), off = nichts, auto = Passkey, sobald Zwei-Faktor und Passkey da sind
POLICY_CHOICES = {
    "app": ("auto", "off", "passkey", "totp", "password", "strong"),
    "terminal": ("strong", "passkey", "totp", "password"),
    "power": ("strong", "passkey", "totp", "password"),
    "containers": ("off", "strong", "passkey", "totp", "password"),
}
POLICY_DEFAULT = {"app": "auto", "terminal": "strong", "power": "strong", "containers": "off"}
LOCK_MINUTES = (1, 5, 15, 60)
MAX_FAILS, LOCK_SECONDS = 5, 300
GLOBAL_MAX_FAILS = 20  # zusätzlich über alle Absender zusammen (Absender-Adresse kann hinter Proxys gleich oder gefälscht sein)
ISSUER = "Hangar"


def _b64(b):
    return base64.urlsafe_b64encode(b).rstrip(b"=").decode()


def _unb64(s):
    return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def _token_hash(token):
    return hashlib.sha256(token.encode()).hexdigest()


# ---------------------------------------------------------------- Passwort
PBKDF2_ROUNDS = 600_000


def hash_password(pw):
    salt = os.urandom(16)
    if hasattr(hashlib, "scrypt"):
        h = hashlib.scrypt(pw.encode(), salt=salt, n=2 ** 14, r=8, p=1, dklen=32)
        return f"scrypt$16384$8$1${_b64(salt)}${_b64(h)}"
    # Rückfall, falls Python ohne scrypt gebaut ist (z. B. macOS-System-Python)
    h = hashlib.pbkdf2_hmac("sha256", pw.encode(), salt, PBKDF2_ROUNDS)
    return f"pbkdf2$sha256${PBKDF2_ROUNDS}${_b64(salt)}${_b64(h)}"


def check_password(pw, stored):
    try:
        parts = stored.split("$")
        if parts[0] == "scrypt":
            _, n, r, p, salt, h = parts
            calc = hashlib.scrypt(pw.encode(), salt=_unb64(salt), n=int(n), r=int(r), p=int(p), dklen=32)
        elif parts[0] == "pbkdf2":
            _, algo, rounds, salt, h = parts
            calc = hashlib.pbkdf2_hmac(algo, pw.encode(), _unb64(salt), int(rounds))
        else:
            return False
        return hmac.compare_digest(calc, _unb64(h))
    except (ValueError, TypeError, AttributeError):
        return False


# ---------------------------------------------------------------- TOTP (RFC 6238)
def totp_new_secret():
    return base64.b32encode(os.urandom(20)).decode().rstrip("=")


def _hotp(secret, counter):
    key = base64.b32decode(secret + "=" * (-len(secret) % 8), casefold=True)
    digest = hmac.new(key, struct.pack(">Q", counter), hashlib.sha1).digest()
    o = digest[-1] & 0x0F
    return f"{(struct.unpack('>I', digest[o:o + 4])[0] & 0x7FFFFFFF) % 1_000_000:06d}"


def totp_check(secret, code, last_counter=-1):
    """Gibt den benutzten Zähler zurück (gegen doppelte Verwendung) oder None. Erlaubt ±30 s."""
    code = "".join(ch for ch in str(code) if ch.isdigit())
    if len(code) != 6:
        return None
    now = int(time.time() // 30)
    for c in (now - 1, now, now + 1):
        if c > last_counter and hmac.compare_digest(_hotp(secret, c), code):
            return c
    return None


def totp_uri(secret, user):
    return (f"otpauth://totp/{quote(ISSUER)}:{quote(user)}?secret={secret}"
            f"&issuer={quote(ISSUER)}&algorithm=SHA1&digits=6&period=30")


# ---------------------------------------------------------------- Speicher
class AuthStore:
    def __init__(self, path=AUTH_FILE):
        self.path = path
        self.lock = threading.Lock()
        self.revoked = {}     # abgemeldete Sitzungs-Cookies (SHA-256 -> Ablauf), auch in auth.json: gilt nach Neustart weiter
        self.data = {}
        self.load()
        self.revoked = {h: u for h, u in (self.data.get("revoked") or {}).items() if u > time.time()}

    def load(self):
        try:
            with open(self.path) as f:
                self.data = json.load(f)
        except FileNotFoundError:
            self.data = {}
        changed = False
        for key, gen in (("secret", lambda: secrets.token_hex(32)), ("widget_token", lambda: secrets.token_urlsafe(24))):
            if not self.data.get(key):
                self.data[key] = gen()
                changed = True
        self.data.setdefault("user", None)
        if not self.data["user"] and not self.data.get("setup_token"):
            self.data["setup_token"] = secrets.token_urlsafe(9)     # Besitznachweis fürs erste Konto
            changed = True
        if self.data["user"] and self.data.pop("setup_token", None):
            changed = True
        if changed:
            self.save()
        if not self.data["user"] and SETUP_TOKEN_REQUIRED:
            log.warning("Erster Start: Setup-Code für das Admin-Konto: %s", self.data["setup_token"])

    def save(self):
        os.makedirs(os.path.dirname(self.path) or ".", exist_ok=True)
        tmp = self.path + ".tmp"
        with open(os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w") as f:
            json.dump(self.data, f, indent=1)
        os.replace(tmp, self.path)

    @property
    def user(self):
        return self.data.get("user")

    # Sitzungs-Cookie: <payload>.<hmac>; "v" wird bei Passwortwechsel/„überall abmelden" erhöht
    def make_session(self):
        payload = _b64(json.dumps({"u": self.user["name"], "v": self.user.get("sv", 0),
                                   "exp": int(time.time()) + SESSION_SECONDS}).encode())
        sig = _b64(hmac.new(self.data["secret"].encode(), payload.encode(), hashlib.sha256).digest())
        return f"{payload}.{sig}"

    def _sign(self, payload):
        return _b64(hmac.new(self.data["secret"].encode(), payload.encode(), hashlib.sha256).digest())

    def _make(self, kind, seconds, **extra):
        payload = _b64(json.dumps({"e": self.user["name"], "v": self.user.get("sv", 0),
                                   "exp": int(time.time()) + seconds, **extra}).encode())
        return f"{payload}.{self._sign(kind + ':' + payload)}"

    def _read(self, kind, token):
        if not token or not self.user or "." not in token:
            return None
        payload, sig = token.rsplit(".", 1)
        if not hmac.compare_digest(sig, self._sign(kind + ":" + payload)):
            return None
        try:
            p = json.loads(_unb64(payload))
        except ValueError:
            return None
        ok = p.get("e") == self.user["name"] and p.get("v") == self.user.get("sv", 0) and p.get("exp", 0) > time.time()
        return p if ok else None

    def make_elev(self, methods):
        """Frische Bestätigung; merkt sich, womit (password, totp, passkey)."""
        return self._make("elev", ELEV_SECONDS, t=int(time.time()), m=sorted(methods))

    def elev_until(self, token):
        """Bis wann die frische Bestätigung gilt (Unix-Zeit) oder 0."""
        p = self._read("elev", token)
        return p["exp"] if p else 0

    # ---- Regeln
    def policy(self):
        raw = self.data.get("policy") or {}
        out = {a: raw.get(a) if raw.get(a) in choices else POLICY_DEFAULT[a] for a, choices in POLICY_CHOICES.items()}
        out["every"] = [a for a in ("terminal", "power", "containers") if a in (raw.get("every") or [])]
        out["lock_after"] = raw.get("lock_after") if raw.get("lock_after") in LOCK_MINUTES else 1
        return out

    def mode(self, area):
        u = self.user or {}
        mode = "strong" if area == "admin" else self.policy()[area]
        if mode == "auto":
            mode = "passkey" if u.get("totp") and u.get("passkeys") else "off"
        if mode == "totp" and not u.get("totp"):
            mode = "password"
        if mode == "passkey" and not u.get("passkeys"):
            mode = "strong"
        return mode

    def satisfies(self, area, methods):
        mode, m = self.mode(area), set(methods)
        full = "password" in m and ("totp" in m or not (self.user or {}).get("totp"))   # komplette Anmeldung
        if mode == "off":
            return True
        if mode == "totp":
            return "totp" in m
        if mode == "password":
            return full
        if mode == "passkey":
            # App-Sperre: Passwort+Code bleibt als Notweg (sonst wäre man ohne das Handy ausgesperrt)
            return "passkey" in m or (area == "app" and full)
        return "passkey" in m or full

    def confirmed(self, area, token):
        if self.mode(area) == "off":
            return True
        p = self._read("elev", token)
        if not p:
            return False
        window = EVERY_SECONDS if area in self.policy()["every"] else ELEV_SECONDS
        return time.time() - p.get("t", 0) <= window and self.satisfies(area, p.get("m") or [])

    def make_unlock(self):
        return self._make("lock", self.policy()["lock_after"] * 60)

    def locked(self, token):
        return bool(self.user) and self.mode("app") != "off" and not self._read("lock", token)

    def revoke(self, token):
        if token and self.check_session(token):   # nur echte Sitzungen merken (sonst füllt jeder die Datei)
            now = time.time()
            with self.lock:
                self.revoked = {t: u for t, u in self.revoked.items() if u > now}
                self.revoked[_token_hash(token)] = now + 31 * 86400
                self.data["revoked"] = self.revoked
                self.save()

    def check_session(self, token):
        if not token or not self.user or "." not in token or _token_hash(token) in self.revoked:
            return False
        payload, sig = token.rsplit(".", 1)
        good = _b64(hmac.new(self.data["secret"].encode(), payload.encode(), hashlib.sha256).digest())
        if not hmac.compare_digest(sig, good):
            return False
        try:
            p = json.loads(_unb64(payload))
        except ValueError:
            return False
        return p.get("u") == self.user["name"] and p.get("v") == self.user.get("sv", 0) and p.get("exp", 0) > time.time()


# ---------------------------------------------------------------- Hilfen für Anfragen
SETUP_TOKEN_REQUIRED = os.environ.get("SETUP_TOKEN_REQUIRED", "1") != "0"
TRUSTED_PROXIES = {p.strip() for p in os.environ.get("TRUSTED_PROXIES", "").split(",") if p.strip()}
_fails_lock = threading.Lock()
_fails = {}  # Absender -> (Anzahl, gesperrt bis); "*" = alle zusammen


def _client(request):
    ip = request.client.host if request.client else "?"
    try:  # hinter tailscale serve / Docker: echten Absender aus X-Forwarded-For nehmen
        if ipaddress.ip_address(ip).is_loopback or ip in TRUSTED_PROXIES:   # nicht jeder LAN-Client darf den Absender setzen
            # Den letzten Eintrag nehmen, nicht den ersten: der vertraute Proxy (Loopback/TRUSTED_PROXIES) hängt die
            # von ihm gesehene Absenderadresse rechts an, alles links davon kann der Client selbst gesetzt haben. Mit
            # dem ersten Eintrag ließe sich über einen gefälschten X-Forwarded-For die Sperre pro Absender umgehen
            # (jedes Mal eine andere Fake-Adresse), gefunden im Pentest 0.3.0.
            parts = [p.strip() for p in request.headers.get("x-forwarded-for", "").split(",") if p.strip()]
            return parts[-1] if parts else ip
    except ValueError:
        pass
    return ip


def _check_lock(request):
    now = time.time()
    for key in (_client(request), "*"):
        with _fails_lock:
            n, until = _fails.get(key, (0, 0))
        if until > now:
            raise HTTPException(429, f"Zu viele Fehlversuche. Bitte in {int(until - now) + 1} s erneut versuchen.")


LOCKOUTS = []  # Absender, die gerade gesperrt wurden (holt sich die Benachrichtigung ab)


def _fail(request):
    ip = _client(request)
    with _fails_lock:
        _fail_locked(ip)
    log.warning("Fehlgeschlagene Anmeldung von %s (%d)", ip, _fails[ip][0])


def _fail_locked(ip):
    if len(_fails) > 2000:   # gefälschte Absender dürfen den Speicher nicht füllen
        now = time.time()
        for k in [k for k, (_, u) in _fails.items() if k != "*" and u < now]:
            del _fails[k]
    for key, limit in ((ip, MAX_FAILS), ("*", GLOBAL_MAX_FAILS)):
        n, until = _fails.get(key, (0, 0))
        if until and until < time.time():
            n = 0  # Sperre abgelaufen: neu zählen
        n += 1
        if n == limit:
            LOCKOUTS.append(ip)
            del LOCKOUTS[:-5]
        _fails[key] = (n, time.time() + LOCK_SECONDS if n >= limit else 0)


def _ok(request):
    with _fails_lock:
        _fails.pop(_client(request), None)


def _https_origin(request):
    """Für Passkeys und Secure-Cookies: https-Origin mit Hostnamen (keine IP-Adresse)."""
    origin = request.headers.get("origin") or ""
    u = urlparse(origin)
    host = (request.headers.get("host") or "").split(":")[0]
    if u.scheme != "https" or not u.hostname or u.hostname != host:
        return None
    try:
        ipaddress.ip_address(u.hostname)
        return None
    except ValueError:
        return origin


def _is_https(request):
    return (request.headers.get("x-forwarded-proto") == "https" or request.url.scheme == "https"
            or (request.headers.get("origin") or "").startswith("https://"))


# ---------------------------------------------------------------- API
class Creds(BaseModel):
    username: str = ""
    setup_token: str = ""
    password: str = ""
    code: str = ""


class PwChange(BaseModel):
    old: str
    new: str


class Code(BaseModel):
    code: str = ""
    password: str = ""


class Flow(BaseModel):
    flow: str
    credential: dict
    name: str = ""
    purpose: str = "login"      # login | confirm | unlock


class Confirm(BaseModel):
    password: str = ""
    code: str = ""
    purpose: str = "confirm"    # confirm | unlock


class Area(BaseModel):
    area: str


class Policy(BaseModel):
    app: str
    terminal: str
    power: str
    containers: str
    every: list = []
    lock_after: int = 1


def set_cookie(request, response, name, value, seconds):
    response.set_cookie(name, value, max_age=seconds, httponly=True, samesite="strict", secure=_is_https(request), path="/")


def require_elevated(store, request, enabled, area="admin"):
    """Heikle Aktionen: Bestätigung laut Regel (403 + elevate=True sagt der Oberfläche, dass sie nachfragen soll).
    area "admin" (Einstellungen ändern) verlangt immer Passkey oder Passwort+Code."""
    if not enabled():
        return
    if not store.confirmed(area, request.cookies.get(ELEV_COOKIE)):
        raise HTTPException(403, detail={"elevate": True, "area": area, "mode": store.mode(area),
                                         "message": "Bitte zur Bestätigung erneut anmelden."})


def make_router(store: AuthStore, enabled):
    """enabled(): ob die Anmeldung laut config.yml aktiv ist."""
    r = APIRouter(prefix="/api/auth")
    challenges = {}  # flow-id -> (challenge, ablauf, rp_id, origin)

    def session_ok(request):
        return store.check_session(request.cookies.get(COOKIE))

    def need_login(request):
        if not session_ok(request):
            raise HTTPException(401, "nicht angemeldet")

    def need_unlocked(request):
        need_login(request)
        if enabled() and store.locked(request.cookies.get(LOCK_COOKIE)):
            raise HTTPException(423, detail={"locked": True, "message": "Die App ist gesperrt."})

    def need_admin(request):
        need_unlocked(request)
        require_elevated(store, request, enabled)

    def unlock(request, response):
        set_cookie(request, response, LOCK_COOKIE, store.make_unlock(), store.policy()["lock_after"] * 60)

    def elevate(request, response, methods):
        set_cookie(request, response, ELEV_COOKIE, store.make_elev(methods), ELEV_SECONDS)

    def login_response(request, response, methods):
        _ok(request)
        set_cookie(request, response, COOKIE, store.make_session(), SESSION_SECONDS)
        elevate(request, response, methods)     # frische Anmeldung gilt 10 min als "bestätigt"
        unlock(request, response)
        return {"ok": True, "elevated_until": int(time.time()) + ELEV_SECONDS}

    def confirm_response(request, response, purpose, methods):
        """Bereits angemeldet: nur entsperren oder nur eine Aktion bestätigen (Entsperren bestätigt keine Aktionen)."""
        _ok(request)
        if purpose == "unlock":
            if not store.satisfies("app", methods):
                raise HTTPException(403, "Damit lässt sich die App laut deinen Regeln nicht entsperren.")
            unlock(request, response)
        else:
            need_unlocked(request)
            elevate(request, response, methods)
        return {"ok": True}

    @r.get("/state")
    def state(request: Request):
        u = store.user
        logged = bool(u) and session_ok(request)
        locked = logged and enabled() and store.locked(request.cookies.get(LOCK_COOKIE))
        return {
            "enabled": enabled(),
            "setup_needed": enabled() and not u,
            "setup_token_required": enabled() and not u and SETUP_TOKEN_REQUIRED,
            "logged_in": logged or not enabled(),
            "user": u["name"] if u and logged else None,
            "totp": bool(u and u.get("totp")) if logged else None,
            "passkeys": [{"id": k["id"], "name": k.get("name", ""), "created": k.get("created")}
                         for k in (u or {}).get("passkeys", [])] if logged else None,
            "passkey_possible": _https_origin(request) is not None or (
                (request.headers.get("host") or "").split(":")[0].endswith(".ts.net") and _is_https(request)),
            "has_passkeys": bool(u and u.get("passkeys")),
            "widget_token": store.data["widget_token"] if logged and not locked else None,
            "locked": locked,
            "policy": store.policy() if logged else None,
            "app_lock": store.mode("app") if logged else None,
            "elevated_until": store.elev_until(request.cookies.get(ELEV_COOKIE)) if logged else 0,
        }

    @r.post("/setup")
    def setup(body: Creds, request: Request, response: Response):
        with store.lock:
            if store.user:
                raise HTTPException(409, "Es gibt schon ein Konto.")
            if SETUP_TOKEN_REQUIRED:
                _check_lock(request)
                if not hmac.compare_digest(body.setup_token.strip(), store.data.get("setup_token") or "-"):
                    _fail(request)
                    raise HTTPException(403, "Setup-Code falsch. Du findest ihn im Log: docker logs hangar | grep Setup-Code")
            if len(body.username.strip()) < 2 or len(body.password) < 10:
                raise HTTPException(400, "Benutzername mind. 2 Zeichen, Passwort mind. 10 Zeichen.")
            store.data["user"] = {"name": body.username.strip(), "pw": hash_password(body.password),
                                  "totp": None, "totp_last": -1, "passkeys": [], "sv": 0}
            store.save()
        store.data.pop("setup_token", None)
        store.save()
        log.info("Konto %s angelegt", body.username.strip())
        return login_response(request, response, ["password"])

    @r.post("/login")
    def login(body: Creds, request: Request, response: Response):
        _check_lock(request)
        u = store.user
        if not u or body.username.strip().lower() != u["name"].lower() or not check_password(body.password, u["pw"]):
            _fail(request)
            raise HTTPException(401, "Benutzername oder Passwort falsch.")
        if u.get("totp"):
            if not body.code:
                return {"ok": False, "need_totp": True}
            with store.lock:
                used = totp_check(u["totp"], body.code, u.get("totp_last", -1))
                if used is None:
                    _fail(request)
                    raise HTTPException(401, "Code falsch oder abgelaufen.")
                u["totp_last"] = used
                store.save()
        return login_response(request, response, ["password", "totp"] if u.get("totp") else ["password"])

    @r.post("/confirm")
    def confirm(body: Confirm, request: Request, response: Response):
        """Erneut bestätigen ohne neue Anmeldung: Passwort (+Code) oder nur der Code."""
        need_login(request)
        _check_lock(request)
        u, methods = store.user, []
        if body.password:
            if not check_password(body.password, u["pw"]):
                _fail(request)
                raise HTTPException(401, "Passwort falsch.")
            methods.append("password")
            if u.get("totp") and not body.code:
                return {"ok": False, "need_totp": True}
        if body.code and u.get("totp"):
            with store.lock:
                used = totp_check(u["totp"], body.code, u.get("totp_last", -1))
                if used is None:
                    _fail(request)
                    raise HTTPException(401, "Code falsch oder abgelaufen.")
                u["totp_last"] = used
                store.save()
            methods.append("totp")
        if not methods:
            raise HTTPException(400, "Bitte Passwort oder Code eingeben.")
        return confirm_response(request, response, body.purpose, methods)

    @r.post("/check")
    def check(body: Area, request: Request):
        """Die Oberfläche fragt vorab, ob für einen Bereich noch bestätigt werden muss."""
        need_unlocked(request)
        if body.area not in (*POLICY_CHOICES, "admin") or body.area == "app":
            raise HTTPException(404, "Bereich unbekannt.")
        require_elevated(store, request, enabled, body.area)
        return {"ok": True}

    @r.post("/policy")
    def set_policy(body: Policy, request: Request, response: Response):
        need_admin(request)
        wanted = body.model_dump()
        for area, choices in POLICY_CHOICES.items():
            if wanted[area] not in choices:
                raise HTTPException(400, "Unbekannte Einstellung.")
            if wanted[area] == "passkey" and not store.user.get("passkeys"):
                raise HTTPException(400, "Dafür zuerst einen Passkey anlegen.")
            if wanted[area] == "totp" and not store.user.get("totp"):
                raise HTTPException(400, "Dafür zuerst Zwei-Faktor einrichten.")
        with store.lock:
            store.data["policy"] = wanted
            store.save()
        unlock(request, response)       # wer die Regel gerade ändert, bleibt auf diesem Gerät drin
        return {"policy": store.policy(), "app_lock": store.mode("app")}

    @r.post("/logout")
    def logout(request: Request, response: Response):
        store.revoke(request.cookies.get(COOKIE))
        response.delete_cookie(COOKIE, path="/")
        response.delete_cookie(ELEV_COOKIE, path="/")
        response.delete_cookie(LOCK_COOKIE, path="/")
        return {"ok": True}

    @r.post("/logout-all")
    def logout_all(request: Request, response: Response):
        need_login(request)
        with store.lock:
            store.user["sv"] = store.user.get("sv", 0) + 1
            store.save()
        response.delete_cookie(COOKIE, path="/")
        return {"ok": True}

    @r.post("/password")
    def change_password(body: PwChange, request: Request, response: Response):
        need_unlocked(request)
        _check_lock(request)
        if not check_password(body.old, store.user["pw"]):
            _fail(request)
            raise HTTPException(401, "Bisheriges Passwort falsch.")
        if len(body.new) < 10:
            raise HTTPException(400, "Neues Passwort: mind. 10 Zeichen.")
        with store.lock:
            store.user["pw"] = hash_password(body.new)
            store.user["sv"] = store.user.get("sv", 0) + 1  # andere Geräte abmelden
            store.save()
        return login_response(request, response, ["password"])

    # --- TOTP
    @r.post("/totp/begin")
    def totp_begin(request: Request):
        need_admin(request)
        secret = totp_new_secret()
        uri = totp_uri(secret, store.user["name"])
        flow = secrets.token_urlsafe(16)
        challenges[flow] = (secret, time.time() + 600, None, None)
        try:
            import segno
            qr = segno.make(uri, error="m").svg_inline(scale=5, dark="#000", light="#fff", border=2)
        except ImportError:
            qr = None
        return {"flow": flow, "secret": secret, "uri": uri, "qr_svg": qr}

    @r.post("/totp/enable")
    def totp_enable(body: Code, request: Request, response: Response, flow: str = ""):
        need_admin(request)
        item = challenges.pop(flow, None)
        if not item or item[1] < time.time():
            raise HTTPException(400, "Einrichtung abgelaufen, bitte neu starten.")
        used = totp_check(item[0], body.code)
        if used is None:
            challenges[flow] = item  # nochmal versuchen lassen
            raise HTTPException(400, "Code stimmt nicht. Uhrzeit am Handy prüfen und neuen Code eingeben.")
        with store.lock:
            store.user["totp"], store.user["totp_last"] = item[0], used
            store.save()
        elevate(request, response, ["password", "totp"])    # Code gerade bewiesen
        unlock(request, response)
        return {"ok": True}

    @r.post("/totp/disable")
    def totp_disable(body: Code, request: Request):
        need_admin(request)
        _check_lock(request)
        if not check_password(body.password, store.user["pw"]):
            _fail(request)
            raise HTTPException(401, "Passwort falsch.")
        with store.lock:
            store.user["totp"] = None
            store.save()
        return {"ok": True}

    # --- Widget-Token
    @r.post("/widget-token")
    def new_widget_token(request: Request):
        need_unlocked(request)
        require_elevated(store, request, enabled)
        with store.lock:
            store.data["widget_token"] = secrets.token_urlsafe(24)
            store.save()
        return {"widget_token": store.data["widget_token"]}

    # --- Passkeys (WebAuthn)
    def rp(request):
        origin = _https_origin(request)
        if not origin:
            raise HTTPException(400, "Passkeys gehen nur über HTTPS mit Hostnamen (z. B. https://<name>.ts.net).")
        return urlparse(origin).hostname, origin

    def remember(challenge, rp_id, origin):
        now = time.time()
        for k in [k for k, v in challenges.items() if v[1] < now]:
            del challenges[k]
        flow = secrets.token_urlsafe(16)
        challenges[flow] = (challenge, now + 300, rp_id, origin)
        return flow

    @r.post("/passkey/register/begin")
    def pk_reg_begin(request: Request):
        need_admin(request)
        from webauthn import generate_registration_options, options_to_json
        from webauthn.helpers.structs import (AuthenticatorSelectionCriteria, PublicKeyCredentialDescriptor,
                                              ResidentKeyRequirement, UserVerificationRequirement)
        rp_id, origin = rp(request)
        u = store.user
        u.setdefault("handle", _b64(os.urandom(16)))
        opts = generate_registration_options(
            rp_id=rp_id, rp_name=ISSUER, user_name=u["name"], user_id=_unb64(u["handle"]),
            authenticator_selection=AuthenticatorSelectionCriteria(
                resident_key=ResidentKeyRequirement.REQUIRED, user_verification=UserVerificationRequirement.REQUIRED),
            exclude_credentials=[PublicKeyCredentialDescriptor(id=_unb64(k["id"])) for k in u.get("passkeys", [])])
        return {"flow": remember(opts.challenge, rp_id, origin), "options": json.loads(options_to_json(opts))}

    @r.post("/passkey/register/finish")
    def pk_reg_finish(body: Flow, request: Request, response: Response):
        need_admin(request)
        from webauthn import verify_registration_response
        item = challenges.pop(body.flow, None)
        if not item or item[1] < time.time():
            raise HTTPException(400, "Abgelaufen, bitte nochmal.")
        try:
            v = verify_registration_response(credential=body.credential, expected_challenge=item[0],
                                             expected_rp_id=item[2], expected_origin=item[3],
                                             require_user_verification=True)
        except Exception as e:
            raise HTTPException(400, f"Passkey nicht akzeptiert: {e}")
        with store.lock:
            store.user.setdefault("passkeys", []).append({
                "id": _b64(v.credential_id), "key": _b64(v.credential_public_key), "count": v.sign_count,
                "name": (body.name or "Passkey")[:60], "created": int(time.time()), "rp": item[2]})
            store.save()
        unlock(request, response)       # der neue Passkey kann die App-Sperre gerade erst aktiviert haben
        return {"ok": True}

    @r.post("/passkey/login/begin")
    def pk_login_begin(request: Request):
        _check_lock(request)
        from webauthn import generate_authentication_options, options_to_json
        from webauthn.helpers.structs import UserVerificationRequirement
        rp_id, origin = rp(request)
        if not store.user:
            raise HTTPException(400, "Noch kein Konto.")
        opts = generate_authentication_options(rp_id=rp_id, user_verification=UserVerificationRequirement.REQUIRED)
        return {"flow": remember(opts.challenge, rp_id, origin), "options": json.loads(options_to_json(opts))}

    @r.post("/passkey/login/finish")
    def pk_login_finish(body: Flow, request: Request, response: Response):
        _check_lock(request)
        from webauthn import verify_authentication_response
        item = challenges.pop(body.flow, None)
        if not item or item[1] < time.time():
            raise HTTPException(400, "Abgelaufen, bitte nochmal.")
        key = next((k for k in (store.user or {}).get("passkeys", []) if k["id"] == body.credential.get("id")), None)
        if not key:
            _fail(request)
            raise HTTPException(401, "Unbekannter Passkey.")
        try:
            v = verify_authentication_response(credential=body.credential, expected_challenge=item[0],
                                               expected_rp_id=item[2], expected_origin=item[3],
                                               credential_public_key=_unb64(key["key"]),
                                               credential_current_sign_count=key.get("count", 0),
                                               require_user_verification=True)
        except Exception as e:
            _fail(request)
            raise HTTPException(401, f"Passkey abgelehnt: {e}")
        with store.lock:
            key["count"] = v.new_sign_count
            key["used"] = int(time.time())
            store.save()
        if body.purpose in ("confirm", "unlock"):
            need_login(request)
            return confirm_response(request, response, body.purpose, ["passkey"])
        return login_response(request, response, ["passkey"])

    @r.delete("/passkey/{pk_id}")
    def pk_delete(pk_id: str, request: Request):
        need_admin(request)
        with store.lock:
            store.user["passkeys"] = [k for k in store.user.get("passkeys", []) if k["id"] != pk_id]
            store.save()
        return {"ok": True}

    return r
