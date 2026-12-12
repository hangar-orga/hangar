"""Start des Containers (python -m app.run).

MODE=dashboard / agent: Bereitet /data vor (gehört danach dem Benutzer "hangar"), erzeugt beim Agent ein eigenes
HTTPS-Zertifikat und gibt dann die Root-Rechte ab, bevor die Weboberfläche startet. Wird Hangar übernommen,
hat der Angreifer also nur einen normalen Benutzer und kann z. B. weder /etc/shadow noch die SSH-Schlüssel des
Hosts lesen. Notausgang: RUN_AS_ROOT=1 (nicht empfohlen).

MODE=helper: der kleine Helfer mit Docker-Socket (siehe helper.py). Läuft als root, aber ohne Netzwerk.
"""
import datetime
import hashlib
import os
import ssl
import sys

UID = GID = int(os.environ.get("HANGAR_UID", "10001"))
DATA = os.environ.get("DATA_DIR", "/data")
HELPER_SOCK = os.environ.get("HELPER_SOCK", "/run/hangar/helper.sock")
TLS_DIR = os.path.join(DATA, "tls")


# Nur moderne Verschlüsselung für HTTPS (TLS 1.2 mit AEAD/ECDHE und TLS 1.3). Ohne CBC-Modi (LUCKY13, Pentest 0.2.22).
TLS_CIPHERS = "ECDHE+AESGCM:ECDHE+CHACHA20:!aNULL:!MD5:!DSS:!RC4"


def make_cert(cn="hangar-agent"):
    """Selbstsigniertes Zertifikat (10 Jahre). Gibt (Zertifikat, Schlüssel) als PEM zurück."""
    from cryptography import x509
    from cryptography.hazmat.primitives import hashes, serialization
    from cryptography.hazmat.primitives.asymmetric import ec
    from cryptography.x509.oid import NameOID

    pk = ec.generate_private_key(ec.SECP256R1())
    name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, cn)])
    now = datetime.datetime.now(datetime.timezone.utc)
    cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name).public_key(pk.public_key())
            .serial_number(x509.random_serial_number())
            .not_valid_before(now - datetime.timedelta(days=1)).not_valid_after(now + datetime.timedelta(days=3650))
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
            .sign(pk, hashes.SHA256()))
    key = pk.private_bytes(serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption())
    return cert.public_bytes(serialization.Encoding.PEM), key


def ensure_agent_cert():
    """Selbstsigniertes Zertifikat für den Agent (einmalig, 10 Jahre). Das Dashboard merkt es sich beim ersten Kontakt."""
    return ensure_cert("agent", "hangar-agent")


def ensure_cert(prefix, cn):
    """Einmalig ein selbstsigniertes Zertifikat unter /data/tls anlegen (Schlüssel nur für den Benutzer lesbar)."""
    crt, key = os.path.join(TLS_DIR, f"{prefix}.crt"), os.path.join(TLS_DIR, f"{prefix}.key")
    if os.path.exists(crt) and os.path.exists(key):
        return crt, key
    os.makedirs(TLS_DIR, mode=0o700, exist_ok=True)
    cert_pem, key_pem = make_cert(cn)
    with open(os.open(key, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "wb") as f:
        f.write(key_pem)
    with open(crt, "wb") as f:
        f.write(cert_pem)
    d = hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert_pem.decode())).hexdigest().upper()
    fp = ":".join(d[i:i + 2] for i in range(0, len(d), 2))
    print(f"Hangar {prefix}: neues HTTPS-Zertifikat erzeugt, SHA-256 {fp}", flush=True)
    return crt, key


def chown_tree(path, uid, gid):
    for root, dirs, files in os.walk(path):
        for n in [root] + [os.path.join(root, x) for x in dirs + files]:
            try:
                if os.lstat(n).st_uid != uid or os.lstat(n).st_gid != gid:
                    os.lchown(n, uid, gid)
            except OSError:
                pass


def drop_root():
    if os.getuid() != 0 or os.environ.get("RUN_AS_ROOT") == "1":
        return
    os.makedirs(DATA, exist_ok=True)
    chown_tree(DATA, UID, GID)
    os.setgroups([])
    os.setgid(GID)
    os.setuid(UID)       # ab hier: keine Root-Rechte und keine Capabilities mehr, auch nicht zurückholbar
    os.environ["HOME"] = DATA


def open_helper_socket(path):
    """Unix-Socket des Helfers mit Rechten 0770 anlegen (Umask 007). Der Aufrufer hat schon die Gruppe des
    Dashboards gesetzt, damit der Socket dieser Gruppe gehört."""
    import socket as _socket
    os.umask(0o007)
    sock = _socket.socket(_socket.AF_UNIX, _socket.SOCK_STREAM)
    sock.bind(path)
    os.set_inheritable(sock.fileno(), True)
    return sock


def main():
    mode = os.environ.get("MODE", "dashboard")
    if mode == "helper":
        os.makedirs(os.path.dirname(HELPER_SOCK), exist_ok=True)
        try:
            os.unlink(HELPER_SOCK)
        except FileNotFoundError:
            pass
        # Der Socket gehört root und der Gruppe des Dashboards (UID) und ist nur für sie beschreibbar (0770).
        # Vorher war er für jeden Prozess in einem Container mit diesem Volume les- und schreibbar (rw-rw-rw-).
        # Uvicorn würde einen --uds-Socket auf 0666 setzen, deshalb legen wir ihn selbst an und übergeben ihn per --fd.
        os.setgroups([GID])
        os.setgid(GID)
        sock = open_helper_socket(HELPER_SOCK)
        os.execvp("uvicorn", ["uvicorn", "app.helper:app", "--fd", str(sock.fileno()),
                              "--no-access-log", "--log-level", "warning"])

    port = os.environ.get("PORT", "8080")
    args = ["uvicorn", "app.main:app", "--host", os.environ.get("BIND", "0.0.0.0"), "--port", port]  # nosec B104
    if mode == "agent" and os.environ.get("AGENT_TLS", "1") != "0":
        crt, key = ensure_agent_cert()
        args += ["--ssl-certfile", crt, "--ssl-keyfile", key, "--ssl-ciphers", TLS_CIPHERS]
    elif mode == "dashboard" and os.environ.get("HANGAR_TLS") == "1":
        # HTTPS fürs Dashboard: das Sitzungs-Cookie bekommt dann das Attribut Secure. Selbstsigniert, also
        # im Browser einmal bestätigen (oder hinter einem Reverse-Proxy mit echtem Zertifikat betreiben).
        crt, key = ensure_cert("dashboard", "hangar-dashboard")
        args += ["--ssl-certfile", crt, "--ssl-keyfile", key, "--ssl-ciphers", TLS_CIPHERS]
    elif mode == "dashboard":
        print("WARNUNG: Dashboard läuft über HTTP. Passwort und Sitzungs-Cookie gehen im Klartext über das Netz. "
              "Nur hinter Tailscale oder einem VPN nutzen, oder HANGAR_TLS=1 setzen (siehe SECURITY.md).", flush=True)
    if mode == "agent" and os.environ.get("AGENT_TLS", "1") == "0":
        print("WARNUNG: Agent ohne HTTPS (AGENT_TLS=0). Das Token geht im Klartext übers Netz - nur hinter Tailscale "
              "oder zum Testen verwenden.", flush=True)
    if mode == "agent":      # neuerer Code aus einem Update vom Dashboard (siehe selfupdate.py)
        try:
            from . import selfupdate, version
            ov = selfupdate.pick_overlay(version.VERSION)
        except Exception as e:  # noqa: BLE001  nie am Update scheitern
            print("Hangar: Code-Update übersprungen:", repr(e), flush=True)
            ov = None
        if ov:
            args += ["--app-dir", ov]
            print(f"Hangar: starte mit Code aus {ov}", flush=True)
    drop_root()
    sys.stdout.flush()
    os.execvp("uvicorn", args)


if __name__ == "__main__":
    main()
