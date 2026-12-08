# Changelog

## 0.2.2-alpha – features on/off, more Linux systems

- Settings → Features: switch off container actions, Wake-on-LAN, restart/shut down, terminal, temperatures/fans,
  disks (SMART), power usage, network page and services. Off means gone on all devices; actions are also refused by the server
- Things your system cannot do are hidden instead of shown greyed out
- `install.sh` now also handles Fedora/RHEL (dnf), Arch (pacman), openSUSE (zypper) and Alpine (apk);
  sensors installer too
- Fixed: an empty screen-high area below the content (hidden sign-in screen still took up space), noticeable on phones
- Helper containers set `apparmor:unconfined` so restart/shut down can reach systemd on Debian/Ubuntu (not yet tested there)

## 0.2.1-alpha – security hardening

- Docker socket moved out of the web app into a small helper container (`hangar-helper`) without network. It only
  lists containers and starts/stops/restarts them (never Hangar itself); environment variables and mounts of
  other containers are no longer visible to Hangar
- Dashboard and agent drop root at start (user 10001, no capabilities, `no-new-privileges`)
- Agents speak HTTPS with their own certificate; the dashboard remembers certificates of agents, Proxmox, the
  sensors service and Home Assistant on first contact and refuses to send tokens to a different one.
  Certificates can be confirmed again in the setup assistant. `http://` agent addresses are upgraded automatically
- Requests carrying tokens no longer follow redirects; setup assistant warns about agents reachable only via plain HTTP on the LAN
- Hangar sensors: optional HTTPS (`install.sh` creates a certificate)
- New SECURITY.md / SECURITY.de.md
- Update note: run `docker compose up -d --build` (dashboard) or `docker compose -f docker-compose.agent.yml up -d --build`
  (agents) - the helper container is new

## 0.2.0-alpha – setup assistant

- New: setup assistant on first start (and from Settings): account with TOTP/passkeys, host self-test, devices from
  Tailscale / LAN scan / manual entry, per-device capability check over SSH, ntfy with test message, phone install guide
- New: devices without an agent (ping status, Wake-on-LAN, SSH terminal, restart / shut down when permitted)
- New: `install.sh` asks "brand-new device or already running?" and, after asking each time, installs a system update,
  SSH, Docker + Compose, Tailscale (incl. sign-in and HTTPS via `tailscale serve`) and smartmontools/ethtool;
  `--dry-run`, `--yes`, German/English. `deploy.sh --fresh` (falls back to tar when rsync is missing)
- Dashboard hides or greys out features the self-test found unsupported instead of showing errors
- Help → "App on the home screen" guide for iPhone and Android

## 0.1.2-alpha – first public version

- Fixed: browsers could keep an outdated start page after an update and then miss new features (app files are now always revalidated).

- Overview, host, Proxmox node and VM pages with live values and history up to 30 days (SQLite)
- Services with reachability check, network page with IPs and container ports
- Container actions, Wake-on-LAN with MAC detection, restart / shutdown of hosts, Proxmox nodes and VMs (all opt-in)
- SSH terminal in the browser with snippets and a key bar for phones
- Push notifications via ntfy or webhook: outages, stopped containers and VMs, restarts, storage, temperature, sustained RAM/CPU, Pi undervoltage, locked sign-ins
- Sign-in with password, TOTP and passkeys; re-authentication for risky actions
- iPhone web app with pull-to-refresh, Scriptable widgets for home and lock screen
- 13 themes, 5 accent colours, German and English (UI, server messages, widget)
- Hangar sensors for Proxmox / bare Linux: temperatures, SMART values and self-tests, fan speeds and fan curves
- Demo mode with 30 days of made-up history
