#!/bin/sh
# Hangar installer for Linux: Raspberry Pi OS, Debian, Ubuntu (apt), Fedora/RHEL family (dnf), Arch family (pacman),
# openSUSE (zypper) and Alpine (apk). Derivatives are recognised by their package manager.
#
#   ./install.sh                 asks: brand-new device (offers SSH, Docker, Tailscale, ...) or already running device
#   ./install.sh --new           brand-new device, asks before every step
#   ./install.sh --existing      only Hangar (+ Tailscale if you want it)
#   ./install.sh --yes           answer every question with yes (unattended)
#   ./install.sh --dry-run       only show what would happen
#   ./install.sh --lang de|en    language of the messages (default: from $LANG)
#   HANGAR_PORT=8088 ./install.sh   other port (only on the first run, later it is read from .env)
#
# Safe to run again: acts as an update and only offers what is still missing.
set -e
cd "$(dirname "$0")"

MODE=""; YES=""; DRY=""; LANGSEL=""
while [ $# -gt 0 ]; do
  case "$1" in
    --new) MODE=new ;;
    --existing) MODE=existing ;;
    --yes|-y) YES=1 ;;
    --dry-run) DRY=1 ;;
    --lang) shift; LANGSEL="$1" ;;
    --lang=*) LANGSEL="${1#--lang=}" ;;
    -h|--help) sed -n '2,12p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) echo "unknown option: $1 (see --help)"; exit 2 ;;
  esac
  shift
done

DE=""
case "${LANGSEL:-${LC_ALL:-${LANG:-}}}" in de*|DE*) DE=1 ;; esac
say() { if [ -n "$DE" ]; then printf '%s\n' "$1"; else printf '%s\n' "$2"; fi; }
step() { printf '\n== %s\n' "$(say "$1" "$2")"; }
warn() { printf '!! %s\n' "$(say "$1" "$2")"; }
have() { command -v "$1" >/dev/null 2>&1; }

# Questions go to the terminal, so this also works with "curl ... | sh" and "ssh -t".
INTERACTIVE=""
if [ -z "$YES" ] && ( : </dev/tty ) 2>/dev/null; then INTERACTIVE=1; fi
ask() {  # ask "Frage" "question" y|n   -> 0 = yes
  if [ -z "$INTERACTIVE" ]; then [ -n "$YES" ]; return; fi
  if [ "$3" = y ]; then hint=$(say "[J/n]" "[Y/n]"); else hint=$(say "[j/N]" "[y/N]"); fi
  printf '%s %s ' "$(say "$1" "$2")" "$hint" >/dev/tty
  read -r a </dev/tty || a=""
  case "$a" in "") [ "$3" = y ] ;; [JjYy]*) return 0 ;; *) return 1 ;; esac
}
run() {  # runs a command, or only shows it with --dry-run
  if [ -n "$DRY" ]; then printf '   [dry-run] %s\n' "$*"; return 0; fi
  "$@"
}

# --- root / sudo -------------------------------------------------------------------------------
SUDO=""
if [ "$(id -u)" != 0 ]; then
  if have sudo; then SUDO="sudo"; else NOSUDO=1; fi
fi
need_root() {
  if [ -n "${NOSUDO:-}" ]; then
    warn "Dafür braucht es root-Rechte, aber sudo fehlt. Bitte als root starten (su -) oder sudo installieren." \
         "This needs root, but sudo is missing. Run as root (su -) or install sudo."
    exit 1
  fi
}

# --- system ------------------------------------------------------------------------------------
OS_NAME="Linux"; PM=""
if [ -r /etc/os-release ]; then OS_NAME=$(. /etc/os-release; echo "${PRETTY_NAME:-Linux}"); fi
if have apt-get; then PM=apt
elif have dnf; then PM=dnf
elif have pacman; then PM=pacman
elif have zypper; then PM=zypper
elif have apk; then PM=apk
fi
ARCH=$(uname -m)
PM_UPDATED=""
apt_q() { run $SUDO env DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=300 "$@"; }
pkg_install() {  # pkg_install name...
  need_root
  case "$PM" in
    apt)    if [ -z "$PM_UPDATED" ]; then apt_q update -q; PM_UPDATED=1; fi; apt_q install -y -q "$@" ;;
    dnf)    run $SUDO dnf install -y "$@" ;;
    # Arch: never refresh the lists without a full upgrade (partial upgrades break the system)
    pacman) run $SUDO pacman -S --needed --noconfirm "$@" ;;
    zypper) run $SUDO zypper --non-interactive install "$@" ;;
    apk)    run $SUDO apk add "$@" ;;
    *)      warn "Unbekannter Paketmanager – bitte selbst installieren: $*" "Unknown package manager - please install yourself: $*"; return 1 ;;
  esac
}
system_upgrade() {
  need_root
  case "$PM" in
    apt)    apt_q update -q && PM_UPDATED=1
            apt_q -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold upgrade -y -q ;;
    dnf)    run $SUDO dnf upgrade -y ;;
    pacman) run $SUDO pacman -Syu --noconfirm ;;
    zypper) run $SUDO zypper --non-interactive update ;;
    apk)    run $SUDO apk update && run $SUDO apk upgrade ;;
  esac
}
service_on() {  # service_on name   -> start now and on every boot (systemd or OpenRC)
  if have systemctl; then run $SUDO systemctl enable --now "$1"
  elif have rc-update; then run $SUDO rc-update add "$1" default && run $SUDO rc-service "$1" start
  elif [ -n "$DRY" ]; then printf '   [dry-run] enable service %s\n' "$1"
  else return 1; fi
}
SSH_PKG=openssh-server; SSH_SVC=sshd
case "$PM" in
  apt) SSH_SVC=ssh ;;
  pacman|zypper|apk) SSH_PKG=openssh ;;
esac
ensure_curl() {
  have curl && return 0
  pkg_install curl ca-certificates || { warn "curl fehlt – bitte zuerst installieren." "curl is missing - please install it first."; return 1; }
}
install_docker() {
  need_root
  case "$PM" in
    pacman|zypper) pkg_install docker docker-compose ;;
    apk)           pkg_install docker docker-cli-compose ;;
    *)             # Debian, Raspberry Pi OS, Ubuntu, Fedora, CentOS, RHEL: official script
                   ensure_curl
                   if ! run sh -c "curl -fsSL https://get.docker.com | $SUDO sh"; then
                     warn "Das offizielle Skript kennt dieses System nicht – versuche die Pakete der Distribution." \
                          "The official script does not know this system - trying the distribution's packages."
                     # das Skript lässt auf unbekannten Debian-Ablegern (z. B. Kali) eine kaputte Paketquelle zurück
                     [ "$PM" = apt ] && run $SUDO rm -f /etc/apt/sources.list.d/docker.list /etc/apt/keyrings/docker.asc
                     case "$PM" in
                       apt) pkg_install docker.io && { pkg_install docker-compose-v2 || pkg_install docker-compose; } ;;
                       dnf) pkg_install moby-engine docker-compose ;;
                       *)   return 1 ;;
                     esac
                   fi ;;
  esac
}

echo "Hangar installer  ($OS_NAME, $ARCH${PM:+, $PM})"
[ -n "$DRY" ] && say "Probelauf: es wird nichts verändert." "Dry run: nothing will be changed."
if [ "$(uname -s)" != Linux ]; then
  warn "Hangar läuft auf Linux (Raspberry Pi OS, Debian, Ubuntu, Arch, Fedora …). Dieses System ist $(uname -s)." \
       "Hangar runs on Linux (Raspberry Pi OS, Debian, Ubuntu, Arch, Fedora ...). This system is $(uname -s)."
  [ -n "$DRY" ] || exit 1
fi
case "$ARCH" in
  armv6l|armv7l)
    warn "32-Bit-System erkannt. Docker stellt die Unterstützung dafür ein – empfohlen ist ein 64-Bit-Betriebssystem (z. B. Raspberry Pi OS Lite 64-bit)." \
         "32-bit system detected. Docker is dropping support for it - a 64-bit OS is recommended (e.g. Raspberry Pi OS Lite 64-bit)."
    ask "Trotzdem weitermachen?" "Continue anyway?" n || exit 1 ;;
esac

# --- what are we setting up? -------------------------------------------------------------------
if [ -z "$MODE" ]; then
  if [ -n "$INTERACTIVE" ]; then
    echo
    say "Was richtest du ein?" "What are you setting up?"
    say "  1) Ein brandneues Gerät – ich biete SSH, Docker, Tailscale und Systemupdates an (frage vor jedem Schritt)" \
        "  1) A brand-new device - I offer SSH, Docker, Tailscale and system updates (asking before every step)"
    say "  2) Ein Gerät, das schon läuft – nur Hangar (und Tailscale, falls gewünscht)" \
        "  2) A device that is already running - just Hangar (and Tailscale if you want it)"
    printf '%s ' "$(say "Auswahl [1/2]:" "Choice [1/2]:")" >/dev/tty
    read -r c </dev/tty || c=""
    case "$c" in 1) MODE=new ;; *) MODE=existing ;; esac
  elif [ -n "$YES" ]; then MODE=new
  else MODE=existing
  fi
fi

USER_NAME=$(id -un)
DOCKER_GROUP_ADDED=""

# --- brand-new device: system basics ------------------------------------------------------------
if [ "$MODE" = new ] && [ -n "$PM" ]; then
  step "Systemupdate" "System update"
  if ask "Paketlisten aktualisieren und installierte Pakete auf den neuesten Stand bringen? (kann ein paar Minuten dauern)" \
         "Refresh package lists and upgrade installed packages? (can take a few minutes)" y; then
    system_upgrade || warn "Update hat nicht geklappt – mache trotzdem weiter." "Upgrade failed - continuing anyway."
  fi

  step "SSH-Zugang" "SSH access"
  if ! have sshd && [ ! -x /usr/sbin/sshd ]; then
    if ask "OpenSSH-Server installieren? (Fernzugriff per ssh, auch für Hangars Terminal)" \
           "Install the OpenSSH server? (remote access via ssh, also used by Hangar's terminal)" y; then
      pkg_install "$SSH_PKG" && service_on "$SSH_SVC" || warn "SSH-Installation fehlgeschlagen." "SSH install failed."
    fi
  elif have systemctl && ! systemctl is-active --quiet ssh 2>/dev/null && ! systemctl is-active --quiet sshd 2>/dev/null \
       && ! systemctl is-active --quiet ssh.socket 2>/dev/null; then
    if ask "SSH ist installiert, aber aus. Einschalten (auch nach jedem Neustart)?" \
           "SSH is installed but off. Turn it on (also after every reboot)?" y; then
      need_root; service_on "$SSH_SVC" || warn "Konnte SSH nicht starten." "Could not start SSH."
    fi
  else
    say "SSH ist vorhanden." "SSH is present."
  fi
fi

# --- Docker (required) --------------------------------------------------------------------------
step "Docker" "Docker"
if have docker; then
  say "Docker ist installiert." "Docker is installed."
else
  if ask "Docker ist nicht installiert (Hangar braucht es). Jetzt installieren?" \
         "Docker is not installed (Hangar needs it). Install it now?" y; then
    install_docker || { warn "Docker konnte nicht installiert werden: https://docs.docker.com/engine/install/" \
                             "Could not install Docker: https://docs.docker.com/engine/install/"; exit 1; }
    service_on docker || warn "Bitte den Docker-Dienst selbst starten." "Please start the Docker service yourself."
  else
    say "Ohne Docker geht es nicht: https://docs.docker.com/engine/install/" \
        "Hangar cannot run without Docker: https://docs.docker.com/engine/install/"
    exit 1
  fi
fi
if [ "$USER_NAME" != root ] && ! id -nG "$USER_NAME" 2>/dev/null | tr ' ' '\n' | grep -qx docker; then
  if ask "Benutzer $USER_NAME zur Gruppe docker hinzufügen (docker dann ohne sudo)?" \
         "Add user $USER_NAME to the docker group (docker without sudo)?" y; then
    run $SUDO usermod -aG docker "$USER_NAME" && DOCKER_GROUP_ADDED=1
  fi
fi
DSUDO=""
if [ -z "$DRY" ] && ! docker info >/dev/null 2>&1; then DSUDO="$SUDO"; fi
if [ -z "$DRY" ] && ! $DSUDO docker info >/dev/null 2>&1; then
  if ask "Der Docker-Dienst läuft nicht. Jetzt starten (auch nach jedem Neustart)?" \
         "The Docker service is not running. Start it now (also after every reboot)?" y; then
    need_root; service_on docker || true; sleep 3
  fi
fi
if [ -z "$DRY" ] && ! $DSUDO docker compose version >/dev/null 2>&1; then
  if [ -n "$PM" ] && ask "Docker Compose fehlt. Jetzt installieren?" "Docker Compose is missing. Install it now?" y; then
    case "$PM" in
      apt) pkg_install docker-compose-plugin || pkg_install docker-compose-v2 || true ;;
      dnf) pkg_install docker-compose-plugin || pkg_install docker-compose || true ;;
      apk) pkg_install docker-cli-compose || true ;;
      *)   pkg_install docker-compose || true ;;
    esac
  fi
  if ! $DSUDO docker compose version >/dev/null 2>&1; then
    warn "Docker Compose fehlt weiterhin: https://docs.docker.com/compose/install/linux/" \
         "Docker Compose is still missing: https://docs.docker.com/compose/install/linux/"
    exit 1
  fi
fi

# --- Tailscale (optional) -----------------------------------------------------------------------
step "Tailscale" "Tailscale"
TS_UP=""
if have tailscale; then
  if tailscale status >/dev/null 2>&1; then
    say "Tailscale läuft bereits." "Tailscale is already running."; TS_UP=1
  elif ask "Tailscale ist installiert, aber nicht angemeldet. Jetzt anmelden? (es erscheint ein Link zum Öffnen)" \
           "Tailscale is installed but not signed in. Sign in now? (a link to open appears)" y; then
    run $SUDO tailscale up && TS_UP=1 || warn "Anmeldung abgebrochen – später: sudo tailscale up" "Sign-in aborted - later: sudo tailscale up"
  fi
else
  say "Mit Tailscale erreichst du Hangar und deine Geräte sicher von unterwegs, ohne Ports zu öffnen. Optional." \
      "With Tailscale you reach Hangar and your devices securely from anywhere, without opening ports. Optional."
  if ask "Tailscale installieren?" "Install Tailscale?" y; then
    need_root
    if ensure_curl && run sh -c "curl -fsSL https://tailscale.com/install.sh | sh"; then
      if ask "Jetzt bei Tailscale anmelden? (es erscheint ein Link zum Öffnen)" "Sign in to Tailscale now? (a link to open appears)" y; then
        run $SUDO tailscale up && TS_UP=1 || warn "Anmeldung abgebrochen – später: sudo tailscale up" "Sign-in aborted - later: sudo tailscale up"
      fi
    else
      warn "Tailscale-Installation fehlgeschlagen – Hangar läuft auch ohne." "Tailscale install failed - Hangar works without it."
    fi
  fi
fi

# --- brand-new device: helpful extras -----------------------------------------------------------
if [ "$MODE" = new ] && [ -n "$PM" ]; then
  MISSING=""
  have smartctl || MISSING="$MISSING smartmontools"
  have ethtool || MISSING="$MISSING ethtool"
  if [ -n "$MISSING" ]; then
    step "Extras" "Extras"
    if ask "Werkzeuge für Festplatten-Gesundheit und Wake-on-LAN installieren ($MISSING )? Damit kann ein Hangar dieses Gerät per SSH genauer prüfen." \
           "Install tools for disk health and Wake-on-LAN ($MISSING )? Lets a Hangar check this device in more detail over SSH." y; then
      # shellcheck disable=SC2086
      pkg_install $MISSING || warn "Extras konnten nicht installiert werden." "Could not install the extras."
    fi
  fi
fi

# --- Hangar ------------------------------------------------------------------------------------
step "Hangar" "Hangar"
if [ ! -f .env ]; then
  TOKEN=$(head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n')
  if [ -z "$DRY" ]; then
    ( umask 077; cat > .env <<ENV
# Created by install.sh. This is the dashboard's master key: every agent gets its own token derived from it
# (the install wizard does that for you). Do not copy this value to other machines.
AGENT_TOKEN=$TOKEN
HANGAR_PORT=${HANGAR_PORT:-8080}
AGENT_ACTIONS=
PVE_TOKEN_SECRET=
SENSORS_TOKEN=
DEMO=0
ENV
    )
  fi
  say "-> .env mit neuem AGENT_TOKEN angelegt" "-> created .env with a new AGENT_TOKEN"
fi
[ -f .env ] && chmod 600 .env

# config.yml is optional. If it is missing, Docker would create a folder in its place - clean that up.
if [ -d config.yml ]; then run $SUDO rmdir config.yml 2>/dev/null || true; fi
if [ ! -f config.yml ]; then
  if [ -z "$DRY" ]; then
    cat > config.yml <<'CFG'
# Optional. The setup assistant in the browser stores its settings in data/setup.json.
# Anything set here wins (e.g. hosts:, proxmox:, services:, alerts:). Examples: config.example.yml
CFG
  fi
  say "-> leere config.yml angelegt (Einrichtung läuft im Browser)" "-> created an empty config.yml (setup happens in the browser)"
fi
[ -n "$DRY" ] || mkdir -p data

PORT=$(sed -n 's/^HANGAR_PORT=//p' .env 2>/dev/null | tail -n1)
PORT=${PORT:-${HANGAR_PORT:-8080}}
say "-> baue und starte Hangar (beim ersten Mal dauert das auf einem Pi ein paar Minuten) …" \
    "-> building and starting Hangar (the first build takes a few minutes on a Pi) ..."
run $DSUDO docker compose up -d --build

# --- HTTPS via Tailscale (optional) --------------------------------------------------------------
TS_URL=""
if [ -n "$TS_UP" ] || { have tailscale && tailscale status >/dev/null 2>&1; }; then
  step "HTTPS" "HTTPS"
  say "Über Tailscale bekommt Hangar eine https-Adresse. Die brauchst du für Passkeys (Face ID) und die App-Installation unter Android." \
      "Through Tailscale Hangar gets an https address. You need it for passkeys (Face ID) and the app install on Android."
  if ask "HTTPS für Hangar über Tailscale einrichten (tailscale serve)?" "Set up HTTPS for Hangar via Tailscale (tailscale serve)?" y; then
    if run $SUDO tailscale serve --bg "$PORT"; then
      [ -n "$DRY" ] || TS_URL=$($SUDO tailscale serve status 2>/dev/null | grep -o 'https://[^ ]*' | head -n1 || true)
    else
      warn "Hat nicht geklappt. Meist fehlt in der Tailscale-Admin-Konsole unter DNS die Option „HTTPS Certificates“. Danach: sudo tailscale serve --bg $PORT" \
           "That did not work. Usually \"HTTPS Certificates\" is not enabled under DNS in the Tailscale admin console. Then: sudo tailscale serve --bg $PORT"
    fi
  fi
fi

# "hostname -I" does not exist everywhere (Arch, Alpine)
IP=$(ip -4 route get 1.1.1.1 2>/dev/null | sed -n 's/.* src \([0-9.]*\).*/\1/p' | head -n1)
[ -n "$IP" ] || IP=$(hostname -I 2>/dev/null | awk '{print $1}')
echo
say "Fertig! Im Browser öffnen:" "Done! Open in your browser:"
echo "   http://${IP:-<ip>}:$PORT"
[ -n "$TS_URL" ] && echo "   $TS_URL"
if [ -z "$DRY" ]; then
  sleep 3
  CODE=$($DSUDO docker logs hangar 2>&1 | sed -n 's/.*Setup-Code für das Admin-Konto: //p' | tail -n1)
  [ -n "$CODE" ] && say "Setup-Code für das erste Konto: $CODE" "Setup code for the first account: $CODE"
fi
say "Beim ersten Aufruf startet der Einrichtungsassistent (Konto, Selbsttest, Geräte, Benachrichtigungen)." \
    "The setup assistant starts on the first visit (account, self-test, devices, notifications)."
if [ -n "$DOCKER_GROUP_ADDED" ]; then
  say "Hinweis: einmal ab- und wieder anmelden, dann klappt docker ohne sudo." "Note: log out and back in once to use docker without sudo."
fi
