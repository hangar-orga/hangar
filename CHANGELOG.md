# Changelog

## 0.3.0-alpha – security test (round 2): SSH, TOTP/passkeys, Tailscale, agent/host, load

A second pass with a different model live-attacked the areas 0.2.24 had only code-reviewed, in the same isolated
lab. What was tested, and with what result, is in [SECURITY.md](SECURITY.md#security-test-030).

- **Fixed (low/medium):** behind a reverse proxy or `tailscale serve` (where the direct peer is loopback), the
  failed-login lockout keyed its per-sender counter on the **first** `X-Forwarded-For` value, which the client can
  set. Rotating it bypassed the per-5-attempts lockout (the global 20-per-5-min cap still stopped an actual
  brute-force). `_client()` now takes the **last** forwarded hop — the one the trusted proxy appends — not the
  first. A direct LAN attacker was never affected (`X-Forwarded-For` is only trusted from loopback/`TRUSTED_PROXIES`).
- **Verified, no change needed:** TOTP replay guard, WebAuthn origin/RP-ID enforcement, SSH onboarding (fixed
  scripts, TOFU host keys), the agent/host boundary (stolen-token scope, helper limits, faithful container
  re-create, TOFU cert-pinning), Tailscale identity from the local daemon only, and behaviour under 50/150
  concurrent load (no errors, graceful degradation, stable memory).

## 0.2.24-alpha – security test: notifications, SSH, TOTP/passkeys, Tailscale, load

We attacked the parts the 0.2.22 test had left open, in the same isolated lab. What was tested, and with what
result, is in [SECURITY.md](SECURITY.md#security-test-0224).

- **Fixed (medium, SSRF):** a notification target (ntfy, webhook or SMTP server) could point at `127.0.0.1`,
  `localhost`, `::1` or the cloud-metadata address `169.254.169.254`, and Hangar would make the request. A saved
  webhook kept sending every later alert there. `notify.reject_internal_target()` now refuses loopback and
  link-local hosts for all three channels (addresses on your own LAN are still allowed on purpose).
- **Fixed (low):** `/api/setup/alerts/test` (the legacy single-ntfy-target test) could be called with a plain
  session, without a fresh sign-in, unlike every other endpoint that changes or tests notification settings. It now
  needs one too.
- **Checked, no change needed:** the ping-target scanner, the login lockout, 200 concurrent requests to a read
  endpoint (no errors), and — by code review rather than a live attack this round — the SSH onboarding flow, TOTP,
  passkeys and the Tailscale status code. Details and what is still open in SECURITY.md.
- **Tests:** 18 new tests in `tests/test_hardening_pentest.py` and `tests/test_notify.py`. The suite has 223 tests,
  all passing.

## 0.2.23-alpha – clearer "resolved" notifications

- **Fixed:** the "resolved" notification repeated the original problem text after "Back to normal", e.g. "Back to normal:
  VM x is no longer running", which read like a contradiction. It now says "Back to normal (was: VM x is no longer
  running)" (German: "Wieder in Ordnung (vorher: …)").

## 0.2.22-alpha – security test and fixes

We attacked Hangar ourselves in an isolated lab: a dashboard VM, an agent VM and an attacker VM on a separate network
with no route to any real machine. The findings below are fixed in this release. What was tested, and with what result,
is in [SECURITY.md](SECURITY.md#security-test-0222).

- **Fixed (high on a hostile LAN):** the dashboard only spoke HTTP, so a sign-in on the LAN could be read: the password
  and the session cookie. Set `HANGAR_TLS=1` to serve HTTPS (self-signed certificate in `data/tls`; cookies get the
  `Secure` flag). Hangar also writes a warning to the log while it runs over plain HTTP. Behind a reverse proxy with a
  real certificate, keep your setup.
- **Fixed (medium):** the helper's Unix socket was writable by every process in a container that shares the volume.
  It is now `0770` and belongs to the dashboard's group. The helper gets the `SETGID` capability for this; both compose
  files are updated.
- **New (medium, optional):** an allowlist for the helper. Set `HANGAR_HELPER_CONTAINERS` (dashboard) or
  `AGENT_CONTAINERS` (agent) to a comma list, and only those containers can be started, stopped or updated. Empty keeps
  the old behaviour (every container except protected ones).
- **Fixed (low):** the agent no longer publishes its API documentation (`/docs`, `/openapi.json`).
- **Fixed (low):** the agent's speed-test upload takes at most 64 MB within 60 seconds.
- **Hardened:** HTTPS (agent, and the dashboard with `HANGAR_TLS=1`) only offers TLS 1.2 and 1.3 with AEAD ciphers. No CBC.
- **Tests:** 9 new tests in `tests/test_hardening_0222.py`. The suite has 205 tests, all passing.

Still open, on purpose (details in SECURITY.md):

- The helper can still stop every container that is not protected and not on the allowlist. Set the allowlist if that is
  more than you want a compromised dashboard to reach.
- The dashboard container sees the host's root filesystem read-only (`/hostfs`), so world-readable files on the host are
  readable from it.
- Sessions last 30 days.
- The notification features of 0.2.21 were not part of this test. Their server-side request surface (ntfy, webhook,
  SMTP, ping targets) still needs its own test.
- Debian VMs listen on LLMNR (port 5355) by default. Disable it on hosts you do not need it on.

Upgrade notes:

- Use the new `docker-compose.yml` and `docker-compose.agent.yml`. The helper needs the `SETGID` capability. Rebuild with
  `docker compose up -d --build`.
- Existing installations keep working over HTTP. Add `HANGAR_TLS=1` to switch the dashboard to HTTPS.
- Agents need the update from the dashboard as usual, so they get the upload limit and the docs change.

## 0.2.21-alpha – notifications you can set up in the dashboard

> **Not security-tested yet.** The notification editor, the ping monitor and the incoming-ping counter are new code
> that only got the author's own review and tests. An independent security review is still to come and will be done
> as soon as possible. Until then treat these features as untested against attackers (see `SECURITY.md`,
> *Notifications*), and switch off what you do not use.

- **New:** *Settings → Notifications* is now a full editor. Channels: **ntfy, Pushover, email (SMTP) and webhook**, any
  mix at once, each with its own *send test* button and an optional "important messages only" level. Secrets (tokens,
  passwords, topics) are stored in `data/setup.json` and are never sent back to the browser.
- **New:** every alert rule can be switched off, and the limits are editable: storage %, RAM/CPU % and duration,
  device / Proxmox CPU / disk temperature, SSD wear, "back to normal" messages, reboots, SMART self-tests, locked
  sign-ins. Also the delay before a problem is reported, the language and a list of exceptions
- **New:** *ping monitoring*: ping any host or IP (router, switch, 1.1.1.1 …) at your own interval, alert after N failed
  pings and when it answers again, optional latency limit. Real ICMP without root (falls back to a TCP check where the
  kernel does not allow it)
- **New:** *incoming pings* (off by default): an agent reports how often its machine was pinged during the last minute
  (counter `InEchos` from `/proc/net/snmp`); you set the limit and a pause between messages. The kernel does not say who
  pinged. Needs the updated agent on remote machines
- Settings saved in the dashboard override `config.yml` key by key; everything in `config.yml` keeps working
- Saving needs a fresh sign-in, like the other settings that can redirect messages
- Own review before release: malformed input answers 400 instead of crashing; an unreachable ping target can no longer hold up the polling round (pings run in the background)
- Tests: `tests/test_notify.py`

## 0.2.20-alpha – security fixes from an outside review

- **Fixed:** state-changing requests are only accepted from Hangar's own page (`Sec-Fetch-Site` / `Origin`). Before,
  another service on the same IP or domain could make your browser restart or stop containers (same-site CSRF;
  `SameSite=Strict` does not cover other ports or sibling subdomains)
- **Fixed:** the setup assistant (`/api/setup/local`) switched on control features and changed the SSH user with a
  plain session; it now needs a fresh sign-in like *Settings → Features*
- **Fixed:** agents installed from the assistant get `UPDATE_PUBKEY` in their `.env`, so the first code update can
  no longer pin a foreign signing key. Agents set up by hand: add `UPDATE_PUBKEY` yourself (README, *Real setup
  (by hand)*, shows how to print the key)
- **Fixed:** signing out stays in effect after a restart (revoked sessions are kept as hashes in `auth.json`)
- Tests: `tests/test_same_origin.py`, `tests/test_hardening_pentest.py`

## 0.2.19-alpha – one token per agent

- **Changed:** every agent now gets its own token, derived (HMAC-SHA256) from the dashboard's `AGENT_TOKEN` and the agent's
  address. A taken-over agent can no longer talk to any other agent. Agents installed with the wizard from this version on
  get theirs automatically. Older agents keep working: the dashboard tries the own token first and, only for agents that
  never answered to it, the old one. Set `AGENT_LEGACY_TOKEN=0` once all agents are re-installed to switch that off
- Fixed: service checks no longer follow redirects (blind SSRF to internal addresses)
- Fixed: the sign-in lock counter is thread-safe
- Fixed: a container update is rolled back when its health check reports `unhealthy` or does not turn `healthy` within 90 s
- Tests: `tests/test_hardening_0219.py`; verified on a fresh Debian 13 VM (145 tests, real agents with own/old token, real Docker health checks)

## 0.2.18-alpha – security release

Fixes from a security review (login bypass, token leaks, update channel, hardening). **Behaviour changes are marked.** After updating: rebuild the dashboard, then update the agents.

- Fixed (critical): the login could be bypassed with a forged `Host` header (e.g. `Host: x/static/?`). The login
  check now uses the path the router really uses. Regression test added. Dependencies updated (Starlette 1.10,
  FastAPI 0.166, asyncssh 2.24, ...), `pip-audit` finds nothing
- **Changed:** the first account needs a setup code (container log / `install.sh`). Existing installs are unaffected
- **Changed:** agent code updates are signed by the dashboard (Ed25519). The agent pins the key at the first update
  (or via `UPDATE_PUBKEY`). Agents older than 0.2.18 still take the first push (they ignore the signature); from 0.2.18 on the token alone no longer pushes code
- **Changed:** the dashboard's helper allows only `containers` by default. For reboot/shutdown and updates set
  `HANGAR_HELPER_ACTIONS=containers,power,updates` in `.env`
- New: adding an agent shows the https certificate fingerprint; the token is only sent after you confirm it
- Fixed: adding a device with an agent URL / SSH user, or changing agent, address or SSH user, needs a fresh sign-in.
  Deleting a device, saving alert settings and renewing the widget token too
- Fixed: agent code updates are import-checked as the unprivileged user, never as root
- Fixed: `X-Forwarded-For` is only trusted from loopback (e.g. `tailscale serve`) or from `TRUSTED_PROXIES`
- Fixed: open terminals close on sign-out, password change and "sign out everywhere"; sign-out really revokes the cookie
- Hardened: security headers; container names, actions and Proxmox node names are validated; link schemes from agents
  are limited to http/https; dashboard and agent run with a read-only root file system and minimal capabilities
- Hardened: Content-Security-Policy with `script-src 'self'` plus the hash of the one inline script (no `unsafe-inline`);
  the iPhone widget sends its token as a header, not in the URL (old widgets keep working); speedtest settings and widget
  config need a fresh sign-in; `config.yml` only expands `${NAME}`, a plain `$` in a password stays as typed
- Fixed: a container update whose stop/rename step fails now starts the old container again (rollback)
- Supply chain: hash-locked `requirements.txt` (`requirements.in` is the source), GitHub Actions pinned by commit,
  Dependabot, `pip-audit` and `bandit` in CI

## 0.2.17-alpha – services keep themselves up to date

- New: "Detect services automatically" on the Services tab. Hangar finds the web interfaces on every host with an agent
  and keeps the list itself: named after the container that publishes the port, otherwise the page title; new
  containers appear, removed ones disappear. Entries in config.yml win, any entry can be hidden (x), and "Copy as YAML"
  gives you the list for config.yml if you want to pin it. Nothing is written to config.yml (it stays yours)

## 0.2.16-alpha – updates

- New: "Updates" tab: update the Docker containers on all hosts and the Hangar agents, by hand (per container, "check
  all", "update all") or automatically at a set time. Per container you choose whether it is updated automatically; the
  schedule can be switched off. A history shows what happened; ntfy/webhook gets a summary of automatic runs
- Containers are re-created with their own configuration (volumes incl. anonymous ones, networks, labels); on any error
  the old container is restored. Containers that share another one's network (`network_mode: container:…`, e.g. behind
  gluetun) are re-created with it. Hangar itself and images pinned by digest are skipped. New permission `updates`
  (helper and agent, `AGENT_ACTIONS=updates`), asked for in the setup assistant and under Settings → Features
- Agents report their version; "Update agent" pushes the current code and restarts the agent into it (no rebuild
  needed). Agents older than 0.2.16 must be rebuilt once by hand; the helper is not updated this way
- Changed: the dashboard host's helper allows `containers,power,updates` by default (copy the new docker-compose.yml)

## 0.2.15-alpha – speed tests

- New: speed tests in the network tab: internet (download, upload, latency) and between Hangar and every agent host
  (LAN or Tailscale, whichever the agent is reached by). Never continuous: a "Test now" button, plus an optional
  schedule (off, hourly … weekly; default off). Latest values per link and a small history of the internet speed
- Agents need this version for the device tests (older agents show "Agent is too old – please update")
- The internet test uses the public Cloudflare speed endpoint (random bytes only, no data about you); set
  `SPEEDTEST_URL` to use a compatible server of your own

## 0.2.14-alpha – SAS disks, PCIe devices, network page, duplicates

- Fixed: self-tests on SAS/SCSI disks (also SATA disks behind a SAS HBA) never showed a result, because only ATA and
  NVMe logs were read. Hangar now reads the SCSI self-test log, error counters and grown defects, and shows "running"
  while a test is active (these disks report no percentage)
- New: PCIe devices in Hangar sensors and on the node page: driver, link speed/width, and a temperature where the
  hardware has one (hwmon, or the controller chip of Broadcom/LSI SAS HBAs via `/dev/mpt2ctl`/`mpt3ctl`)
- Fixed: the network tab now lists everything Hangar knows: Proxmox node, VMs/containers (IP from the guest agent when
  available) and devices without agent, with the web ports that answer
- Fixed: a Proxmox host added in the assistant and also set in config.yml appeared twice; devices whose address is
  already a host or the Proxmox node are no longer listed again
- New: "Remove device" on a device's page; fixed back button: a fixed "‹ parent" button, and a tap right after a
  page change (iOS back swipe) no longer opens a card again

## 0.2.13-alpha – agent tested on many systems

The agent was installed from the assistant on Debian 12 and 13, Ubuntu 22.04 and 24.04, Fedora 44, AlmaLinux 9,
Arch, openSUSE Leap 15.6, Alpine 3.25 and Kali 2026.3 (all as VMs under Proxmox). Home Assistant OS and LibreELEC were
added as watch-only or SSH devices. Problems found and fixed:

- Fixed: the agent installer stopped on systems that `get.docker.com` does not know (Arch, openSUSE, Alpine, Kali). It
  now falls back to the distribution's Docker packages (apt, dnf, pacman, zypper, apk) and starts the service
- Fixed: on Kali the official Docker script left a broken package source behind, which made every later `apt update`
  fail. The leftover is removed before the fallback; package installs no longer ask questions (debconf)
- Fixed: Alpine has `doas` instead of `sudo`. Hangar now detects it and shows `doas` in the command to paste
- Known limit: Batocera did not start in a Proxmox VM (black screen, no network), so it was not tested.
  LibreELEC cannot run Docker; the installer says so and stops cleanly

## 0.2.12-alpha – fixes from a fresh install

Found by installing Hangar from scratch on a clean Debian VM and trying everything:

- Fixed: the totals at the top of the start page ("CPU total", "RAM total") were empty when Hangar runs inside a VM
  and Proxmox is not connected
- Fixed: devices without a name showed "." in the network scan
- Fixed: "switched off" messages for Wake-on-LAN, restart and terminal pointed to `config.yml`; they now say where
  to turn the feature on in the assistant

## 0.2.11-alpha – guided setup for every device

- Adding a device starts with "What is this?" (Linux, Proxmox, watch only). The sign-in is explained, mistakes are
  shown in the form, and nothing is saved when the password is rejected
- Devices can be edited
- Each device shows what works and one next step. Things a VM or Raspberry Pi cannot do are left out, fixable gaps
  come with a complete command to copy
- **Install the agent from the assistant:** Hangar copies it over SSH. Where root needs a password, you get one line
  to paste. The dashboard creates the agent's certificate itself, so there is no trust-on-first-use step
- **Connect Proxmox from the assistant:** one click creates a read-only user and token, or enter your own
- Tailscale devices are added with their home network address (needed for Wake-on-LAN)
- A VM with an agent is recognised as the same machine as in Proxmox (by MAC address)
- `config.yml` can add `proxmox.sensors` to the Proxmox connection made in the assistant (no full `proxmox:` block needed)

## 0.2.10-alpha – "Arrange" where you can find it

- The Arrange button moved from the bottom of the start page to the top, with a short hint while arranging

## 0.2.9-alpha – app lock and "when to ask"

- App lock: with two-factor and a passkey set up, opening the app asks for Face ID (configurable, enforced by the server)
- Settings → Security → "When to ask?": method per area (app, terminal, power, containers), every time or remembered
- Sign-in shows the authenticator code field right away (optional)
- Security: adding/removing passkeys and changing two-factor now need a fresh confirmation
- Fixed: a second confirmation dialog could close itself immediately

## 0.2.8-alpha – web addresses for every service

- Network tab shows a tappable `IP:port` for each web interface, including containers in host network mode and
  programs installed without Docker. Found automatically, no configuration (`hangar.port` label as override)

## 0.2.6-alpha – text size, no accidental zoom

- Double-tap, pinch and input-focus zoom are switched off; Settings → Appearance has four text sizes instead
- The settings sheet keeps its title and close button while scrolling

## 0.2.5-alpha – widget editor

- Settings → Widget: theme, accent colour, content blocks and their order, shown values, hosts and heading of the
  Scriptable widget, with a live preview. Copy the widget script once again; later changes apply by themselves

## 0.2.4-alpha – tidier

- Settings are grouped into collapsible sections
- Overview sections can be collapsed; "Arrange" lets you reorder sections, total tiles and host cards (saved per device)

## 0.2.3-alpha – looks

- New themes: iOS system look (follows light/dark), glass light, glass dark, and your own photo with glass surfaces
  and an accent colour taken from the picture (the photo never leaves the device)
- App icon: 3 shapes in 5 colours, selectable in the settings
- The dashboard is blurred behind the settings sheet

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
