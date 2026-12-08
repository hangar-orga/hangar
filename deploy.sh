#!/bin/sh
# Copies Hangar to a host via SSH and (re)starts it there with Docker Compose.
# Usage: ./deploy.sh <ssh-host> [remote-dir]            e.g. ./deploy.sh pi@raspberrypi.local hangar
#        ./deploy.sh --fresh <ssh-host> [remote-dir]    new machine: without your .env/config.yml, runs install.sh there
set -e
FRESH=""
if [ "$1" = "--fresh" ]; then FRESH=1; shift; fi
HOST="${1:-$DEPLOY_HOST}"
DIR="${2:-${DEPLOY_DIR:-hangar}}"
[ -n "$HOST" ] || { echo "usage: $0 [--fresh] <ssh-host> [remote-dir]"; exit 1; }
cd "$(dirname "$0")"
EXCL="--exclude .DS_Store --exclude .git --exclude data --exclude docs --exclude widgets --exclude tools --exclude tests
  --exclude .github --exclude deploy-*.sh --exclude .pytest_cache --exclude __pycache__"
[ -n "$FRESH" ] && EXCL="$EXCL --exclude .env --exclude config.yml"
set -f   # keep deploy-*.sh literal for rsync/tar
if ssh "$HOST" "command -v rsync" >/dev/null 2>&1; then
  # shellcheck disable=SC2086
  rsync -az --delete $EXCL ./ "$HOST:$DIR/"
else
  # A brand-new Debian often has no rsync yet: copy with tar instead (no --delete needed on a fresh machine)
  echo "rsync is missing on $HOST - copying with tar"
  # shellcheck disable=SC2086
  COPYFILE_DISABLE=1 tar -czf - --no-xattrs $EXCL . | ssh "$HOST" "mkdir -p ~/$DIR && tar -xzf - -C ~/$DIR"
fi
set +f
if [ -n "$FRESH" ]; then
  ssh -t "$HOST" "cd ~/$DIR && ./install.sh"
else
  ssh "$HOST" "cd ~/$DIR && chmod 600 .env && docker compose up -d --build && docker compose ps"
fi
