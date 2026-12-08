#!/bin/sh
# Hangar installer for Debian, Raspberry Pi OS and Ubuntu (other Linux: Docker/Tailscale still work, extras are skipped).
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
OS_NAME="Linux"; APT=""
if [ -r /etc/os-release ]; then OS_NAME=$(. /etc/os-release; echo "${PRETTY_NAME:-Linux}"); fi
have apt-get && APT=1
ARCH=$(uname -m)
APT_UPDATED=""
apt_install() {
  need_root
  if [ -z "$APT_UPDATED" ]; then
    run $SUDO apt-get -o DPkg::Lock::Timeout=300 update -q; APT_UPDATED=1
  fi
  run $SUDO env DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=300 install -y -q "$@"
}
ensure_curl() {
  have curl && return 0
  if [ -n "$APT" ]; then apt_install curl ca-certificates; else
    warn "curl fehlt – bitte zuerst installieren." "curl is missing - please install it first."; return 1
  fi
}

echo "Hangar installer  ($OS_NAME, $ARCH)"
[ -n "$DRY" ] && say "Probelauf: es wird nichts verändert." "Dry run: nothing will be changed."
if [ "$(uname -s)" != Linux ]; then
  warn "Hangar läuft auf Linux (Debian, Raspberry Pi OS, Ubuntu …). Dieses System ist $(uname -s)." \
       "Hangar runs on Linux (Debian, Raspberry Pi OS, Ubuntu ...). This system is $(uname -s)."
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
if [ "$MODE" = new ] && [ -n "$APT" ]; then
  step "Systemupdate" "System update"
  if ask "Paketlisten aktualisieren und installierte Pakete auf den neuesten Stand bringen? (kann ein paar Minuten dauern)" \
         "Refresh package lists and upgrade installed packages? (can take a few minutes)" y; then
    need_root
    run $SUDO apt-get -o DPkg::Lock::Timeout=300 update -q && APT_UPDATED=1
    run $SUDO env DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=300 \
      -o Dpkg::Options::=--force-confdef -o Dpkg::Options::=--force-confold upgrade -y -q \
      || warn "Update hat nicht geklappt – mache trotzdem weiter." "Upgrade failed - continuing anyway."
  fi

  step "SSH-Zugang" "SSH access"
  if [ ! -x /usr/sbin/sshd ]; then
    if ask "OpenSSH-Server installieren? (Fernzugriff per ssh, auch für Hangars Terminal)" \
           "Install the OpenSSH server? (remote access via ssh, also used by Hangar's terminal)" y; then
      apt_install openssh-server || warn "SSH-Installation fehlgeschlagen." "SSH install failed."
      run $SUDO systemctl enable --now ssh || true
    fi
  elif have systemctl && ! systemctl is-active --quiet ssh 2>/dev/null && ! systemctl is-active --quiet sshd 2>/dev/null; then
    if ask "SSH ist installiert, aber aus. Einschalten (auch nach jedem Neustart)?" \
           "SSH is installed but off. Turn it on (also after every reboot)?" y; then
      need_root; run $SUDO systemctl enable --now ssh || warn "Konnte SSH nicht starten." "Could not start SSH."
    fi
  else
    say "SSH läuft bereits." "SSH is already running."
  fi
fi

# --- Docker (required) --------------------------------------------------------------------------
step "Docker" "Docker"
if have docker; then
  say "Docker ist installiert." "Docker is installed."
else
  if ask "Docker ist nicht installiert (Hangar braucht es). Jetzt mit dem offiziellen Skript von get.docker.com installieren?" \
         "Docker is not installed (Hangar needs it). Install it now with the official script from get.docker.com?" y; then
    need_root; ensure_curl
    run sh -c "curl -fsSL https://get.docker.com | $SUDO sh"
  else
    say "Ohne Docker geht es nicht. Manuell: curl -fsSL https://get.docker.com | sudo sh" \
        "Hangar cannot run without Docker. Manually: curl -fsSL https://get.docker.com | sudo sh"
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
if [ -z "$DRY" ] && ! $DSUDO docker compose version >/dev/null 2>&1; then
  if [ -n "$APT" ] && ask "Docker Compose fehlt. Paket docker-compose-plugin installieren?" \
                          "Docker Compose is missing. Install the docker-compose-plugin package?" y; then
    apt_install docker-compose-plugin || true
  fi
  if ! $DSUDO docker compose version >/dev/null 2>&1; then
    warn "Docker Compose fehlt weiterhin. Am einfachsten Docker über get.docker.com installieren (bringt Compose mit)." \
         "Docker Compose is still missing. Easiest fix: install Docker via get.docker.com (includes Compose)."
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
if [ "$MODE" = new ] && [ -n "$APT" ]; then
  MISSING=""
  have smartctl || MISSING="$MISSING smartmontools"
  have ethtool || MISSING="$MISSING ethtool"
  if [ -n "$MISSING" ]; then
    step "Extras" "Extras"
    if ask "Werkzeuge für Festplatten-Gesundheit und Wake-on-LAN installieren ($MISSING )? Damit kann ein Hangar dieses Gerät per SSH genauer prüfen." \
           "Install tools for disk health and Wake-on-LAN ($MISSING )? Lets a Hangar check this device in more detail over SSH." y; then
      # shellcheck disable=SC2086
      apt_install $MISSING || warn "Extras konnten nicht installiert werden." "Could not install the extras."
    fi
  fi
fi

# --- Hangar ------------------------------------------------------------------------------------
step "Hangar" "Hangar"
if [ ! -f .env ]; then
  TOKEN=$(head -c 24 /dev/urandom | od -An -tx1 | tr -d ' \n')
  if [ -z "$DRY" ]; then
    ( umask 077; cat > .env <<ENV
# Created by install.sh. Other machines running the Hangar agent need the same AGENT_TOKEN.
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

IP=$(hostname -I 2>/dev/null | awk '{print $1}')
echo
say "Fertig! Im Browser öffnen:" "Done! Open in your browser:"
echo "   http://${IP:-<ip>}:$PORT"
[ -n "$TS_URL" ] && echo "   $TS_URL"
say "Beim ersten Aufruf startet der Einrichtungsassistent (Konto, Selbsttest, Geräte, Benachrichtigungen)." \
    "The setup assistant starts on the first visit (account, self-test, devices, notifications)."
if [ -n "$DOCKER_GROUP_ADDED" ]; then
  say "Hinweis: einmal ab- und wieder anmelden, dann klappt docker ohne sudo." "Note: log out and back in once to use docker without sudo."
fi
