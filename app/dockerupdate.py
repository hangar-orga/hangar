"""Container-Updates über die Docker-API (Image ziehen, Container mit gleicher Konfiguration neu anlegen).

Läuft nur im Helfer (hat den Docker-Socket) und nur, wenn HELPER_ACTIONS "updates" enthält. Schutz:
- Hangar selbst (Dashboard, Agent, Helfer) wird nie angefasst.
- Bei jedem Fehler wird der alte Container wiederhergestellt (er wird erst nach Erfolg gelöscht).
- Container, die das Netz eines anderen mitbenutzen (network_mode: container:x, z. B. hinter gluetun), werden
  nach dem Update des Netz-Containers mit neu angelegt, sonst hängen sie an einem toten Netz.
- Images mit festem Digest (@sha256:) oder ohne Tag-Quelle werden übersprungen.
"""
import json
import re
import threading
import time

import httpx

SOCK = "/var/run/docker.sock"
_NAME_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,127}$")
_lock = threading.Lock()


def _client(timeout=60):
    return httpx.Client(transport=httpx.HTTPTransport(uds=SOCK), timeout=timeout)


def _check(r, ok=(200, 201, 204)):
    if r.status_code not in ok:
        try:
            msg = r.json().get("message") or r.text
        except ValueError:
            msg = r.text
        raise RuntimeError(f"Docker: {msg or r.status_code}")
    return r


def is_protected(info):
    cfg = info.get("Config") or {}
    labels = cfg.get("Labels") or {}
    image = cfg.get("Image", "")
    return (labels.get("hangar.protect") == "true" or labels.get("homelab.protect") == "true"
            or image.startswith(("hangar", "homelab-dashboard")))


def split_ref(ref):
    """'repo:tag' -> (repo, tag). None, wenn sich daraus nichts ziehen lässt (Digest, nackte ID)."""
    if not ref or "@sha256:" in ref or re.fullmatch(r"(sha256:)?[0-9a-f]{12,64}", ref):
        return None
    last = ref.rsplit("/", 1)[-1]
    if ":" in last:
        repo, tag = ref.rsplit(":", 1)
        return repo, tag
    return ref, "latest"


def inspect(c, name):
    r = c.get(f"http://docker/containers/{name}/json")
    if r.status_code == 404:
        raise LookupError(f"Container {name} nicht gefunden")
    return _check(r).json()


def pull(ref):
    """Zieht das Image. Gibt die Image-ID danach zurück."""
    sp = split_ref(ref)
    if not sp:
        raise ValueError("Dieses Image ist fest an einen Digest gebunden und wird nicht aktualisiert.")
    with _client(None) as c:
        with c.stream("POST", "http://docker/images/create", params={"fromImage": sp[0], "tag": sp[1]}) as r:
            if r.status_code != 200:
                r.read()
                _check(r)
            for line in r.iter_lines():
                try:
                    msg = json.loads(line)
                except ValueError:
                    continue
                if msg.get("error"):
                    raise RuntimeError(f"Docker: {msg['error']}")
        return _check(c.get(f"http://docker/images/{sp[0]}:{sp[1]}/json")).json()["Id"]


def check(name):
    """Zieht das Image und meldet, ob es neuer ist als das des Containers (ändert den Container nicht)."""
    if not _NAME_RE.match(name):
        raise ValueError("ungültiger Containername")
    with _lock, _client() as c:
        info = inspect(c, name)
        if is_protected(info):
            raise PermissionError("Dieser Container ist geschützt (Dashboard/Agent selbst).")
    ref = info["Config"]["Image"]
    latest = pull(ref)
    return {"name": name, "image": ref, "update": latest != info["Image"], "current": info["Image"][7:19], "latest": latest[7:19]}


# ---------------------------------------------------------------- Neu anlegen
def _create_body(info, image_ref, netmode=None):
    cfg = dict(info["Config"])
    cfg["Image"] = image_ref
    host = dict(info["HostConfig"])
    mode = netmode or host.get("NetworkMode") or "default"
    host["NetworkMode"] = mode
    # anonyme Volumes (nur eine lange ID als Name) sonst weg: als Bind wieder anhängen
    binds = list(host.get("Binds") or [])
    taken = {b.split(":")[1] for b in binds if ":" in b} | {m.get("Target") for m in host.get("Mounts") or []}
    for m in info.get("Mounts") or []:
        if m.get("Type") == "volume" and re.fullmatch(r"[0-9a-f]{64}", m.get("Name", "")) and m["Destination"] not in taken:
            binds.append(f'{m["Name"]}:{m["Destination"]}' + ("" if m.get("RW", True) else ":ro"))
    host["Binds"] = binds or None
    extra = {}
    body_net = {}
    if mode.startswith("container:") or mode in ("host", "none"):
        cfg["Hostname"] = cfg["Domainname"] = ""
        cfg["MacAddress"] = ""
        if mode.startswith("container:"):
            cfg["ExposedPorts"] = None
            host["PortBindings"] = None
    else:
        nets = (info.get("NetworkSettings") or {}).get("Networks") or {}
        short = info["Id"][:12]

        def ep(n):
            e = {"Aliases": [a for a in (n.get("Aliases") or []) if a != short], "IPAMConfig": n.get("IPAMConfig"), "Links": n.get("Links")}
            return {k: v for k, v in e.items() if v}
        first = mode if mode in nets else next(iter(nets), None)
        if first:
            body_net = {"EndpointsConfig": {first: ep(nets[first])}}
        extra = {n: ep(v) for n, v in nets.items() if n != first}
    body = {**cfg, "HostConfig": host}
    if body_net:
        body["NetworkingConfig"] = body_net
    return body, extra


def _wait_running(c, cid, seconds=20, health_seconds=90):
    end = time.time() + seconds
    while time.time() < end:
        st = _check(c.get(f"http://docker/containers/{cid}/json")).json()["State"]
        if st.get("Status") in ("exited", "dead"):
            raise RuntimeError(f"Der neue Container beendete sich sofort (Exit-Code {st.get('ExitCode')}).")
        if (st.get("Health") or {}).get("Status") == "unhealthy":
            raise RuntimeError("Der neue Container ist laut Healthcheck nicht gesund.")
        time.sleep(1.5)
    st = _check(c.get(f"http://docker/containers/{cid}/json")).json()["State"]
    if not st.get("Running") or st.get("Restarting"):
        raise RuntimeError("Der neue Container läuft nicht stabil.")
    if st.get("Health"):  # Healthcheck vorhanden: auf "healthy" warten, sonst zurückrollen
        end = time.time() + health_seconds
        while time.time() < end:
            h = (_check(c.get(f"http://docker/containers/{cid}/json")).json()["State"].get("Health") or {}).get("Status")
            if h == "healthy":
                return
            if h == "unhealthy":
                raise RuntimeError("Der neue Container ist laut Healthcheck nicht gesund.")
            time.sleep(2)
        raise RuntimeError("Der Healthcheck des neuen Containers wurde nicht rechtzeitig gesund.")


def recreate(c, info, image_ref, netmode=None):
    """Legt den Container mit gleicher Konfiguration neu an; bei Fehler kommt der alte zurück. Gibt die neue ID zurück."""
    name = info["Name"].lstrip("/")
    old = info["Id"]
    was_running = bool(info["State"].get("Running"))
    body, extra = _create_body(info, image_ref, netmode)
    backup = f"{name}_hangar_old_{int(time.time())}"
    renamed = False
    new = None
    try:
        if was_running:
            _check(c.post(f"http://docker/containers/{old}/stop", params={"t": 20}), (204, 304))
        _check(c.post(f"http://docker/containers/{old}/rename", params={"name": backup}))
        renamed = True
        new = _check(c.post("http://docker/containers/create", params={"name": name}, json=body)).json()["Id"]
        for net, ep in extra.items():
            _check(c.post(f"http://docker/networks/{net}/connect", json={"Container": new, "EndpointConfig": ep}))
        if was_running:
            _check(c.post(f"http://docker/containers/{new}/start"), (204, 304))
            _wait_running(c, new)
    except Exception as e:  # noqa: BLE001  alles zurückdrehen
        if new:
            c.delete(f"http://docker/containers/{new}", params={"force": "true"})
        if renamed:
            c.post(f"http://docker/containers/{old}/rename", params={"name": name})
        if was_running:
            c.post(f"http://docker/containers/{old}/start")
        raise RuntimeError(f"Update fehlgeschlagen, der alte Container läuft wieder: {e}") from e
    c.delete(f"http://docker/containers/{old}", params={"v": "false"})
    return new


def dependents(c, info):
    """Container, die das Netz dieses Containers mitbenutzen."""
    out = []
    names = {info["Id"], info["Name"].lstrip("/")}
    for ct in _check(c.get("http://docker/containers/json", params={"all": "true"})).json():
        mode = (ct.get("HostConfig") or {}).get("NetworkMode") or ""
        if mode.startswith("container:") and mode.split(":", 1)[1] in names:
            out.append(ct["Id"])
    return out


def update(name):
    """Zieht das neueste Image und legt den Container neu an, falls es neuer ist."""
    if not _NAME_RE.match(name):
        raise ValueError("ungültiger Containername")
    with _lock, _client(120) as c:
        info = inspect(c, name)
        if is_protected(info):
            raise PermissionError("Dieser Container ist geschützt (Dashboard/Agent selbst).")
        ref = info["Config"]["Image"]
        latest = pull(ref)
        if latest == info["Image"]:
            return {"name": name, "updated": False, "image": ref}
        deps = [inspect(c, i) for i in dependents(c, info)]
        deps = [d for d in deps if not is_protected(d)]
        for d in deps:
            if d["State"].get("Running"):
                _check(c.post(f"http://docker/containers/{d['Id']}/stop", params={"t": 15}), (204, 304))
        try:
            new = recreate(c, info, ref)
        except Exception:
            for d in deps:                      # Abhängige wieder starten, wenn sie liefen
                if d["State"].get("Running"):
                    c.post(f"http://docker/containers/{d['Id']}/start")
            raise
        redone = []
        for d in deps:
            try:
                d["State"]["Running"] = d["State"].get("Running")
                recreate(c, d, d["Config"]["Image"], netmode=f"container:{new}")
                redone.append(d["Name"].lstrip("/"))
            except Exception as e:  # noqa: BLE001
                redone.append(f"{d['Name'].lstrip('/')} (Fehler: {e})")
        c.delete(f"http://docker/images/{info['Image']}")      # altes Image weg, falls niemand es braucht (sonst 409, egal)
        return {"name": name, "updated": True, "image": ref, "from": info["Image"][7:19], "to": latest[7:19], "dependents": redone}
