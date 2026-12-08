#!/bin/sh
# Installs Hangar sensors on a Linux host with systemd (e.g. Proxmox). Run as root from this folder.
#   LISTEN=100.x.y.z ALLOW_IPS=100.a.b.c ./install.sh
# Optional: SENSORS_TOKEN=... (generated if empty), ALLOW_SMART_TESTS=1, ALLOW_FANS=1, FAN_DRIVER=nct6775
# Remove again: ./install.sh --remove
set -e
[ "$(id -u)" = 0 ] || { echo "run as root"; exit 1; }
DIR=/opt/hangar-sensors
ENV=/etc/hangar-sensors.env
UNIT=/etc/systemd/system/hangar-sensors.service

if [ "$1" = "--remove" ]; then
  systemctl disable --now hangar-sensors 2>/dev/null || true
  rm -rf "$DIR" "$ENV" "$UNIT" /var/lib/hangar-sensors /etc/modules-load.d/hangar-sensors.conf /etc/hangar-sensors-tls
  systemctl daemon-reload
  echo "removed"; exit 0
fi

if ! command -v smartctl >/dev/null; then
  if command -v apt-get >/dev/null; then apt-get update && apt-get install -y smartmontools
  elif command -v dnf >/dev/null; then dnf install -y smartmontools
  elif command -v pacman >/dev/null; then pacman -S --needed --noconfirm smartmontools
  elif command -v zypper >/dev/null; then zypper --non-interactive install smartmontools
  else echo "please install smartmontools (disk values stay empty without it)"
  fi
fi
command -v systemctl >/dev/null || { echo "Hangar sensors needs systemd"; exit 1; }
mkdir -p "$DIR"
install -m 755 "$(dirname "$0")/hangar_sensors.py" "$DIR/hangar_sensors.py"

if [ -n "$FAN_DRIVER" ]; then
  modprobe "$FAN_DRIVER"
  echo "$FAN_DRIVER" > /etc/modules-load.d/hangar-sensors.conf
fi

if [ ! -f "$ENV" ]; then
  TOKEN="${SENSORS_TOKEN:-$(od -An -tx1 -N24 /dev/urandom | tr -d ' \n')}"
  (umask 077; cat > "$ENV" <<CONF
SENSORS_TOKEN=$TOKEN
LISTEN=${LISTEN:-127.0.0.1}
PORT=${PORT:-8766}
ALLOW_IPS=$ALLOW_IPS
ALLOW_SMART_TESTS=${ALLOW_SMART_TESTS:-0}
ALLOW_FANS=${ALLOW_FANS:-0}
CONF
  )
  [ -n "$SENSORS_TOKEN" ] || echo "generated a token, see $ENV (put it into the dashboard's .env as SENSORS_TOKEN)"
fi

# HTTPS with a self-signed certificate, so the token is never sent in clear text (also added to older installs).
TLS=/etc/hangar-sensors-tls
if ! grep -q '^TLS_CERT=' "$ENV" && command -v openssl >/dev/null; then
  mkdir -p "$TLS"; chmod 700 "$TLS"
  openssl req -x509 -newkey ec -pkeyopt ec_paramgen_curve:prime256v1 -nodes -days 3650 \
    -subj /CN=hangar-sensors -keyout "$TLS/key.pem" -out "$TLS/cert.pem" 2>/dev/null
  chmod 600 "$TLS/key.pem"
  printf 'TLS_CERT=%s\nTLS_KEY=%s\n' "$TLS/cert.pem" "$TLS/key.pem" >> "$ENV"
  echo "HTTPS on: use https:// for 'sensors:' in the dashboard's config.yml"
  openssl x509 -in "$TLS/cert.pem" -noout -fingerprint -sha256
fi

cat > "$UNIT" <<CONF
[Unit]
Description=Hangar sensors (temperatures, fans, SMART)
After=network-online.target tailscaled.service
Wants=network-online.target
StartLimitIntervalSec=0

[Service]
EnvironmentFile=$ENV
ExecStart=/usr/bin/python3 -u $DIR/hangar_sensors.py
ExecStopPost=/usr/bin/python3 $DIR/hangar_sensors.py --restore
Restart=always
RestartSec=5
StateDirectory=hangar-sensors
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
NoNewPrivileges=yes

[Install]
WantedBy=multi-user.target
CONF
systemctl daemon-reload
systemctl enable hangar-sensors >/dev/null 2>&1
systemctl restart hangar-sensors
sleep 2
systemctl is-active hangar-sensors
