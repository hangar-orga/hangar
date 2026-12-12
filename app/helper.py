"""Hangar-Helfer (MODE=helper): der einzige Teil von Hangar mit Docker-Socket und Root-Rechten.

Warum: Wer den Docker-Socket hat, kann einen Container mit dem ganzen Host-Dateisystem starten und ist damit root
auf dem Host. Deshalb bekommt die Weboberfläche den Socket nicht mehr. Sie fragt stattdessen diesen Helfer, der
  - kein Netzwerk hat (network_mode: none) und nur über einen Unix-Socket im gemeinsamen Volume erreichbar ist,
  - genau diese Dinge kann und sonst nichts:
      GET  /docker/containers                      Container auflisten (nur die Felder, die Hangar anzeigt)
      GET  /docker/version                         Docker-Version (Selbsttest)
      POST /docker/containers/{name}/{action}      start, stop, restart (nur wenn HELPER_ACTIONS "containers" enthält,
                                                   nie für geschützte Container wie Hangar selbst)
      POST /docker/containers/{name}/update        Image ziehen und Container neu anlegen (nur mit "updates",
                                                   siehe dockerupdate.py; nie für geschützte Container)
      POST /power/{action}                         reboot, shutdown (nur mit "power" in HELPER_ACTIONS)
      GET  /rapl                                   Energiezähler der CPU (auf neuen Kerneln nur für root lesbar)
Ohne "updates" in HELPER_ACTIONS (Standard auf Agents) sind neue Container, Images, Volumes und exec nicht möglich;
auch mit "updates" gibt es nur: dasselbe Image neu ziehen und denselben Container mit gleicher Konfiguration neu anlegen.
Dateien aus Containern holen oder Umgebungsvariablen anderer Container lesen geht nie.
"""
import os

import httpx
from fastapi import FastAPI, HTTPException

from . import dockerupdate, hoststats, power

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)
ACTIONS = {a for a in os.environ.get("HELPER_ACTIONS", "").replace(" ", "").split(",") if a}
# Optional: nur diese Container darf der Helfer anfassen (kommagetrennte Namen). Leer = alle außer geschützten.
# Begrenzt, was ein übernommenes Dashboard stoppen kann (Pentest 0.2.22: ein fremder Container ließ sich stoppen).
ALLOWED_CONTAINERS = {x.strip() for x in os.environ.get("HELPER_CONTAINER_ALLOW", "").split(",") if x.strip()}


def _container_allowed(name):
    if ALLOWED_CONTAINERS and name not in ALLOWED_CONTAINERS:
        raise HTTPException(403, "Dieser Container steht nicht auf der Erlaubnisliste des Helfers (HELPER_CONTAINER_ALLOW).")
KEEP_LABELS = ("com.docker.compose.project", "hangar.protect", "homelab.protect", "hangar.port")


def _slim(ct):
    nets = ((ct.get("NetworkSettings") or {}).get("Networks") or {})
    return {
        "Id": ct.get("Id", ""), "Names": ct.get("Names") or [], "Image": ct.get("Image", ""),
        "State": ct.get("State", ""), "Status": ct.get("Status", ""),
        "Labels": {k: v for k, v in (ct.get("Labels") or {}).items() if k in KEEP_LABELS},
        "Ports": [{k: p.get(k) for k in ("PublicPort", "PrivatePort", "Type")} for p in ct.get("Ports") or []],
        "NetworkSettings": {"Networks": {n: {"IPAddress": v.get("IPAddress")} for n, v in nets.items()}},
        "HostConfig": {"NetworkMode": (ct.get("HostConfig") or {}).get("NetworkMode")},
        "Exposed": ct.get("Exposed") or [],       # nur Portnummern (Host-Netz)
    }


@app.get("/docker/containers")
def docker_containers():
    try:
        return [_slim(ct) for ct in hoststats.docker_list_direct()]
    except (OSError, RuntimeError) as e:
        raise HTTPException(502, f"Docker: {e}")


@app.get("/docker/version")
def docker_version():
    try:
        return {"Version": hoststats.docker_version_direct()}
    except PermissionError:
        raise HTTPException(403, "docker_perm")
    except (OSError, RuntimeError) as e:
        raise HTTPException(502, f"Docker: {e}")


def _updates(fn, name, *a):
    if "updates" not in ACTIONS:
        raise HTTPException(403, "Updates sind auf diesem Host aus.")
    try:
        return fn(name, *a)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except LookupError as e:
        raise HTTPException(404, str(e))
    except PermissionError as e:
        raise HTTPException(403, str(e))
    except (OSError, RuntimeError, httpx.HTTPError) as e:
        raise HTTPException(502, str(e) if isinstance(e, RuntimeError) else f"Docker: {e}")


@app.post("/docker/containers/{name}/update")
def docker_update(name: str, check: bool = False):
    """Image ziehen; ohne check=1 den Container bei neuem Image neu anlegen (siehe dockerupdate.py)."""
    _container_allowed(name)
    return _updates(dockerupdate.check if check else dockerupdate.update, name)


@app.post("/docker/containers/{name}/{action}")
def docker_action(name: str, action: str):
    if "containers" not in ACTIONS:
        raise HTTPException(403, "Container-Aktionen sind auf diesem Host aus.")
    _container_allowed(name)
    try:
        return hoststats.docker_action_direct(name, action)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except LookupError as e:
        raise HTTPException(404, str(e))
    except PermissionError as e:
        raise HTTPException(403, str(e))
    except (OSError, RuntimeError) as e:
        raise HTTPException(502, f"Docker: {e}")


@app.post("/power/{action}")
def power_action(action: str):
    if "power" not in ACTIONS:
        raise HTTPException(403, "Neustart/Herunterfahren ist auf diesem Host aus.")
    try:
        return power.host_power_direct(action)
    except ValueError as e:
        raise HTTPException(400, str(e))
    except (RuntimeError, OSError) as e:
        raise HTTPException(502, str(e))


@app.get("/rapl")
def rapl():
    return {"energy_uj": hoststats.rapl_total_direct()}
