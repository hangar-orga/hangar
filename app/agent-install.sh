#!/bin/sh
# Installs (or replaces) the Hangar agent on this machine.
# Your Hangar dashboard uploads this script together with the code and its settings, so nothing is downloaded
# from the internet except what Docker needs to build the image. Run it as root.
set -eu
PATH="$PATH:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"
SRC=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
DEST=${HANGAR_AGENT_DIR:-/opt/hangar-agent}
L=en
if grep -q '^HANGAR_LANG=de' "$SRC/agent.env" 2>/dev/null; then L=de; fi
say() { if [ "$L" = de ]; then echo "$1"; else echo "$2"; fi; }

if [ "$(id -u)" != 0 ]; then
  say "Bitte als root ausführen (sudo oder su -)." "Please run as root (sudo or su -)."
  exit 10
fi

# Docker über die Paketverwaltung der Distribution (für Systeme, die get.docker.com nicht kennt)
pm_docker() {
  export DEBIAN_FRONTEND=noninteractive
  if command -v apt-get >/dev/null 2>&1; then apt-get update && apt-get install -y docker.io && { apt-get install -y docker-compose-v2 || apt-get install -y docker-compose; }
  elif command -v dnf >/dev/null 2>&1; then dnf install -y moby-engine docker-compose
  elif command -v pacman >/dev/null 2>&1; then pacman -S --needed --noconfirm docker docker-compose
  elif command -v zypper >/dev/null 2>&1; then zypper --non-interactive install docker docker-compose
  elif command -v apk >/dev/null 2>&1; then apk add docker docker-cli-compose
  else return 1; fi
}
start_docker() {
  if command -v systemctl >/dev/null 2>&1; then systemctl enable --now docker || true
  elif command -v rc-service >/dev/null 2>&1; then rc-update add docker default || true; rc-service docker start || true; fi
  for _ in 1 2 3 4 5 6 7 8 9 10; do docker info >/dev/null 2>&1 && return 0; sleep 2; done
}

if ! command -v docker >/dev/null 2>&1; then
  if [ ! -t 0 ]; then
    say "Docker fehlt auf diesem Gerät." "Docker is missing on this machine."
    exit 11
  fi
  say "Docker fehlt. Jetzt installieren (offizielles Skript von get.docker.com, sonst die Pakete der Distribution)? [j/N]" \
      "Docker is missing. Install it now (official script from get.docker.com, otherwise the distribution's packages)? [y/N]"
  read -r answer || answer=""
  case "$answer" in
    j|J|y|Y)
      if command -v curl >/dev/null 2>&1 || { command -v apt-get >/dev/null 2>&1 && apt-get update && apt-get install -y curl; }; then
        curl -fsSL https://get.docker.com | sh || true
      fi
      command -v docker >/dev/null 2>&1 || {
        say "Das offizielle Skript hat nicht geklappt, ich nehme die Pakete der Distribution ..." \
            "The official script did not work, using the distribution's packages ..."
        # das offizielle Skript lässt auf unbekannten Debian-Ablegern (z. B. Kali) eine kaputte Paketquelle zurück
        rm -f /etc/apt/sources.list.d/docker.list /etc/apt/keyrings/docker.asc
        pm_docker || true
      }
      command -v docker >/dev/null 2>&1 || { say "Docker konnte nicht installiert werden: https://docs.docker.com/engine/install/" "Could not install Docker: https://docs.docker.com/engine/install/"; exit 11; }
      start_docker ;;
    *) exit 11 ;;
  esac
fi
if ! docker compose version >/dev/null 2>&1; then
  say "'docker compose' fehlt (Paket docker-compose-plugin)." "'docker compose' is missing (package docker-compose-plugin)."
  exit 12
fi

say "[1/3] Dateien nach $DEST kopieren ..." "[1/3] Copying files to $DEST ..."
mkdir -p "$DEST"
rm -rf "$DEST/app"
cp -R "$SRC/app" "$DEST/app"
cp "$SRC/Dockerfile" "$SRC/requirements.txt" "$SRC/docker-compose.agent.yml" "$DEST/"
(umask 077; cp "$SRC/agent.env" "$DEST/.env")
chmod 600 "$DEST/.env"
cd "$DEST"

say "[2/3] Agent bauen (beim ersten Mal ein paar Minuten) ..." "[2/3] Building the agent (a few minutes the first time) ..."
docker compose -f docker-compose.agent.yml build

say "[3/3] Agent starten ..." "[3/3] Starting the agent ..."
# An older agent (for example from a copy in a home folder) would block the name and the port
docker rm -f hangar-agent hangar-agent-helper >/dev/null 2>&1 || true
# Certificate created by your dashboard, so it knows this agent from the first connection on
(umask 077; mkdir -p "$DEST/data/tls")
rm -f "$DEST/data/tls/agent.crt" "$DEST/data/tls/agent.key"
(umask 077; cp "$SRC/agent.crt" "$SRC/agent.key" "$DEST/data/tls/")
docker compose -f docker-compose.agent.yml up -d

# The upload folder contains the token: remove it now that everything is in place
case "$SRC" in */.hangar-agent-setup) rm -rf "$SRC" ;; esac
say "Fertig. Hangar erkennt den Agent in wenigen Sekunden." "Done. Hangar will pick up the agent within seconds."
