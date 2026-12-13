<p align="center"><img src="docs/logo.png" width="96" alt="Hangar logo"></p>
<h1 align="center">Hangar</h1>
<p align="center"><b>Your homelab, parked in one place.</b><br>
The self-hosted control centre for your homelab: watch, get alerted and act, without five tools side by side.</p>
<p align="center"><a href="README.de.md">Deutsch</a> · <a href="#why-hangar">Why Hangar</a> · <a href="#quick-start">Quick start</a> · <a href="#highlights">Highlights</a> · <a href="#features">All features</a> · <a href="#security">Security</a> · <a href="#how-it-was-made">How it was made</a></p>

![Overview](docs/overview.png)

> **New in 0.3.0: a second security-test round.** We keep attacking Hangar in an isolated lab and fixing what we find —
> so far the dashboard, agent and helper (0.2.22), the notification targets (0.2.24, an SSRF fix), and SSH onboarding,
> TOTP/passkeys, Tailscale and the agent/host boundary (0.3.0). Plain HTTP on your LAN exposes the sign-in: set
> `HANGAR_TLS=1` if you run the dashboard on the LAN. What was tested, and what is still open, is in [SECURITY.md](SECURITY.md).

## Why Hangar

I was looking for a dashboard and control centre that fits my homelab. After working through Open Pi, Beszel and other
tools, I noticed that many of their features are really good, but not a single one met all my requirements.

You end up with one service for monitoring, a second for uptime, a third for notifications, and even more to control
things. At some point you lose track. So I built Hangar.

**With Hangar everything is in one place:**

| 👀 Watch | 🔔 Get alerted | 🎛️ Act | 🧩 Only what you need |
|---|---|---|---|
| Machines, containers, VMs, services, disks and temperatures | A message on your phone when something goes down or fills up | Start and stop containers, machines and VMs, Wake-on-LAN, terminal | Control starts switched off, unused things disappear |

Specialised tools can do more in their own field. Hangar wants to be the one place you check and act from day to day.

> **Experimental (alpha).** Hangar runs 24/7 in one homelab and works well there, but it has seen few other setups.
> Expect rough edges, back up what matters, and keep control features off unless you need them. It is a one-person
> project built with AI help (see [How it was made](#how-it-was-made)). Bug reports and "it didn't work on my setup"
> are the most useful thing you can give: [open an issue](../../issues/new/choose).

## Highlights

### 📱 Built for the phone, with live addresses and your own widgets

Every web interface in your network as a tappable `IP:port` (found automatically), and a **widget editor** with preview.

![Overview, network page and widget editor](docs/phones.png)

### 🔐 Locked down the way you want it

- Password, **authenticator app** (TOTP) and **passkeys** (Face ID / Touch ID)
- **App lock** when you leave the app
- **"When to ask?"**: choose per area (app, terminal, power, containers) what is required, every time or remembered
- Control features are off until you turn them on

![Sign-in, app lock and confirmation rules](docs/security.png)

### 🎨 Make it yours

- **Arrange** the start page: move sections, tiles and host cards (button at the top), tap a heading to collapse it
- **17 themes** including glass and your own photo, 15 app icons, 5 accent colours
- **Four text sizes**, collapsible settings, switch off features you don't need

![Arranging tiles, appearance settings and a glass theme](docs/customize.png)

## Features

- **Set up in minutes.** One install script, then a setup assistant in the browser: account, self-test, devices from
  Tailscale or a network scan, notifications. Whatever a machine can't do is hidden.
- **Pick your features.** Switch off what you don't need in the settings.
- **Devices without an agent.** Ping status, Wake-on-LAN, terminal and restart over SSH, for anything with an IP.
- **Everything at a glance.** CPU, RAM, disks, temperature, power estimate, network, uptime, containers, Proxmox nodes, VMs and LXCs.
- **History** for up to 30 days, with charts for every machine (stored in SQLite).
- **Service tiles** with a reachability check and response time.
- **Speed tests.** Internet (down, up, latency) and between Hangar and every agent host. On demand, or on a schedule you
  choose; never continuously (off by default).
- **Updates.** Update Docker containers on all hosts and the Hangar agents: by hand, or automatically at a time you set,
  chosen per container. Failed updates roll back; Hangar itself is never touched. Off by default
  ([details](#updates)).
- **Services that keep themselves up to date.** Hangar can find the web interfaces on your hosts and maintain the
  services list itself (config.yml entries win; hide any entry, or copy the list as YAML).
- **Network page.** LAN and Tailscale IPs of every machine and a tappable `IP:port` for every web interface, including
  containers in host network mode and programs installed without Docker. New services show up by themselves.
- **Control, opt-in only.** Start, stop and restart containers. Restart or shut down hosts, Proxmox nodes and VMs.
  **Wake-on-LAN** with automatic MAC detection.
- **Terminal in the browser.** SSH into your machines, with one-tap command snippets and a special-key bar for the phone.
  It asks you to confirm first.
- **Hardware sensors** for the Proxmox host: temperatures, **SMART** values and self-tests, fan speeds and **fan curves** you drag with your finger.
- **Push notifications** via [ntfy](https://ntfy.sh) or a webhook when a host, service or container goes down, a disk fills up or it gets hot.
  You get one message when it breaks and another when it's fine again.
- **Sign-in and app lock.** Password, authenticator app (TOTP) and **passkeys** (Face ID / Touch ID). Hangar can lock
  itself when you leave the app, and you choose what each area asks for ([details](#app-lock-and-confirmations)).
- **Phone first.**
  - Installs as an app with its own icon on iPhone and Android.
  - Pull to refresh.
  - Home and lock screen **widgets** via [Scriptable](https://scriptable.app), with a **widget editor**: theme, content,
    order, values and hosts, with a live preview.
  - Four text sizes; no accidental zooming.
- **Arrange it your way.** Collapse sections, move sections, tiles and host cards.
- **17 themes** (from OLED black to glass, even with your own photo), 15 app icons, 5 accent colours, German and English.
- **Small.**
  - One Docker image of about 60 MB RAM.
  - No build step, no Node, no external CDN.
  - Python (FastAPI) plus a single vanilla-JS page.

| | |
|---|---|
| ![Host detail](docs/host.png) | ![Light theme](docs/light.png) |

New in 0.2: speed tests, updates and automatic service discovery.

![Speed tests, updates and automatic services](docs/new-features.png)

## How it works

There is one image with three modes:

| Mode | Where | What |
|---|---|---|
| `dashboard` | one always-on machine (e.g. a Pi) | Web UI. Polls everything every few seconds and reads its own host directly. |
| `agent` | every other Linux host (VMs, more Pis, NAS) | Serves only `/agent/stats` on port 8765 over HTTPS. Protected by a shared token. |
| `helper` | next to dashboard and agent | The only part with the Docker socket, no network, fixed list of allowed requests. |

Proxmox needs no agent, because Hangar talks to its API. Hangar is designed for a private network such as your LAN or
[Tailscale](https://tailscale.com). Don't expose it to the internet.

## Supported systems

Hangar runs in Docker on 64-bit Linux (arm64 / x86-64).

The **dashboard** is in daily use on Raspberry Pi OS and Debian 13. On all other systems only the installer dry run was
checked.

### Agent: tested systems

The agent was tested on the systems below. None of them is a default system of the author, so each was set up as a
**fresh VM under Proxmox VE 9.3.1** (cloud image or the vendor's VM image, 1 to 1.5 GB RAM, no Docker, tested in
v0.2.12 to v0.2.13). A Hangar on Debian 13 added the VM with user name and password and installed the agent with the
assistant's command; Docker questions were answered with yes, Tailscale was not installed. Afterwards the agent had to
report CPU, memory and containers. These are VM tests only, nothing was tried on real hardware.

| System | Agent | Note |
|---|---|---|
| Debian 12, Debian 13 | works | Docker from get.docker.com |
| Ubuntu 22.04, Ubuntu 24.04 | works | Docker from get.docker.com |
| Fedora 44, AlmaLinux 9 | works | Docker from get.docker.com |
| Arch Linux | works | Docker from pacman (get.docker.com does not know Arch) |
| openSUSE Leap 15.6 | works | Docker from zypper (get.docker.com does not know it) |
| Alpine 3.25 | works | Docker from apk; uses `doas` instead of `sudo`; restart/shut down not tested (OpenRC) |
| Kali Linux 2026.3 | works | Docker from apt (the official script does not know Kali) |
| Home Assistant OS 18.4 | no | no SSH and no Docker for add-ons on the host: add it as "watch only" |
| LibreELEC 12.2.1 | no | read-only system, Docker cannot be installed; SSH check works |
| Batocera 44 | not tested | did not start in a Proxmox VM (black screen, no network) |

Problems found during these tests are listed in the [CHANGELOG](CHANGELOG.md) under 0.2.13.

Restart / shut down needs systemd (not available on Alpine; the buttons are hidden there). Reports from other systems are welcome.

## Quick start

### Install (recommended)

Runs on Debian, Raspberry Pi OS (64-bit, Lite is fine) and Ubuntu, on a Pi, a mini PC or a VM.

```bash
sudo apt update && sudo apt install -y git
git clone https://github.com/hangar-orga/hangar.git && cd hangar
./install.sh
```

`install.sh` first asks whether this is a **brand-new device** or one that **is already running**.

- **Brand-new device:** it offers a system update, the SSH server, Docker with Compose, Tailscale (with sign-in) and a
  few helper tools. It asks before each one.
- **Already running:** just Hangar, plus Tailscale if you want it.

Nothing is installed without asking. Other options:

- `--dry-run` shows what would happen.
- `--yes` answers everything with yes.
- `--help` lists all options.

Running the script again is safe and works as an update.

Then open `http://<device>:8080`. A **setup assistant** walks you through six steps:

1. Admin account, with optional authenticator app and passkeys
2. Self-test of this machine (Docker, Wake-on-LAN, restart, SMART, fans)
3. Adding devices from your tailnet, a network scan or by hand
4. Finishing each device: what works already, and one next step (sign-in, agent, Proxmox)
5. Push notifications via ntfy, with a test message
6. Installing Hangar on your phone's home screen

You can reopen it any time under **Settings → Setup**.
Its settings live in `data/setup.json`; anything you put in `config.yml` takes precedence.

Devices added there need no agent for status, Wake-on-LAN, terminal and restart. Hangar uses its own SSH key. If you
type a password, it is used once to install that key and is never stored. Restart and shut down are only offered when
`sudo -n` or root allows them on the device.

For CPU, RAM, disks and containers, press **Install agent** on a Linux device: Hangar copies it there over SSH and
runs it, or shows one line to paste when root needs a password. The device needs Docker (the installer offers to
install it). For Proxmox, press **Connect automatically**: Hangar creates a read-only user and API token.

### Try it with fake data

```bash
git clone https://github.com/hangar-orga/hangar.git && cd hangar
cp .env.example .env && sed -i.bak 's/^DEMO=0/DEMO=1/' .env
touch config.yml
docker compose up -d --build      # then open http://<host>:8080
```

### Real setup (by hand)

1. **Dashboard host.** Create the settings:
   ```bash
   cp .env.example .env              # set AGENT_TOKEN: openssl rand -hex 24
   cp config.example.yml config.yml  # list your machines and services
   docker compose up -d --build
   ```
2. **Every other host.** The assistant can do this for you (see above). By hand: copy the folder there with the same
   `.env`. Add the dashboard's update key to that `.env` first, so the agent only accepts code updates from your
   dashboard (print it on the dashboard host with
   `docker exec -u hangar hangar python -c "from app import selfupdate; print(selfupdate.public_key())"`):
   ```bash
   UPDATE_PUBKEY=<the printed key>
   ```
   Then run:
   ```bash
   docker compose -f docker-compose.agent.yml up -d --build
   ```
   Then add the host to `config.yml` with `agent: https://<host>:8765` (the agent creates its own certificate,
   Hangar remembers it on first contact).
3. **Proxmox (optional).** The assistant can do this too. By hand, create a read-only API token on the Proxmox host:
   ```bash
   pveum user add hangar@pve
   pveum acl modify / --users hangar@pve --roles PVEAuditor
   pveum user token add hangar@pve hangar --privsep 0
   ```
   Put the secret into `.env` as `PVE_TOKEN_SECRET` and fill in the `proxmox:` block in `config.yml`.
   The power buttons can set up their own narrow role later, with one click.

Hangar re-reads `config.yml` on every poll, so changes need no restart.
To update, run `git pull && docker compose up -d --build`. Your history, account and keys stay in `./data`.

### Turning on control features

Control features are **off by default**, and each one needs two switches:

```yaml
features:            # 1. globally in config.yml
  container_actions: true
  wol: true
  power_actions: true
  terminal: true

hosts:
  - name: pi
    local: true
    actions: [containers, power]   # 2a. per local host
    ssh: { user: pi }              #     terminal access
```

For agents, the second switch goes in that host's `.env`: `AGENT_ACTIONS=containers,power,updates`.
Hangar never lets you stop its own container.

### Updates

Off until you turn it on (Settings → Features → "Updates for containers and agents"), and each host must allow it
(`AGENT_ACTIONS=updates`; the dashboard host's helper allows it by default). Then the **Updates** tab can:

- pull a newer image and re-create a container with its own settings (volumes, networks, labels), with rollback if the
  new container does not start; containers behind another one's network (e.g. gluetun) are re-created with it
- update the Hangar agents by sending them the dashboard's code (no rebuild needed; the agent falls back to its image if
  the new code does not start)
- do it **automatically** every day at the time you choose, only for the containers you tick, and send a summary via
  ntfy or webhook

It skips Hangar itself and images pinned by digest, and only works for public images. Please read
[what it changes security-wise](SECURITY.md#agent-updates-push-code) before enabling it on agents.

### Web interfaces on the network page

Nothing to configure: Hangar looks at the listening ports of each host and asks each one locally for a web page.
If a container in host network mode is not matched to its port, give it the label `hangar.port: "1234"`.
Agents need the current version for this.

### Terminal

The first time you open a terminal, Hangar creates its own SSH key and shows the matching `authorized_keys` line to copy.
It remembers host keys on first use and warns you loudly if one changes.

### Hardware sensors (Proxmox or any systemd Linux)

A single Python file without dependencies runs on the host itself (not in Docker) and needs `smartmontools`.
Copy the `sensors/` folder there and run as root:

```bash
LISTEN=<host-ip> ALLOW_IPS=<dashboard-ip> ALLOW_SMART_TESTS=1 ./install.sh
```

Put the generated token from `/etc/hangar-sensors.env` into the dashboard's `.env` as `SENSORS_TOKEN`, add
`proxmox.sensors: http://<host-ip>:8766` to `config.yml` and turn on `features.smart_tests` / `features.fan_control`.
If you connected Proxmox in the setup assistant, `config.yml` only needs the extra lines (they are added to that
connection):

```yaml
proxmox:
  sensors: https://<host-ip>:8766
features:
  smart_tests: true
```

`./install.sh --remove` uninstalls everything.

**Fans** need a supported chip. Nuvoton NCT67xx works with `FAN_DRIVER=nct6775`. Control stays off until you add
`ALLOW_FANS=1`. The curve is written into the chip's own automatic mode, so the hardware keeps regulating even if
Hangar is down. No point may go below 20 %, the curve has to reach 100 % by 80 °C, and the firmware curve comes back
when the service stops. Writing fan curves is **experimental**: it has only been tested against a simulated chip, not yet on real
hardware. **Watch your temperatures** after changing anything.

### Notifications

> **Security-tested in 0.2.24.** An earlier version let a notification target (ntfy, webhook, SMTP) point at the server
> itself or its own network (SSRF); loopback and link-local targets are now refused. See [SECURITY.md](SECURITY.md#notifications).

Everything is set up in the dashboard under **Settings → Notifications**:

- **Channels:** ntfy, Pushover, email (SMTP) and webhook, any mix, each with its own *Send test*.
- **Rules:** switch every kind of alert on or off and set the limits (storage, RAM, CPU, temperatures, SSD wear, delay …).
- **Ping monitoring:** ping routers, switches or the internet and get told when one stops answering.
- **Incoming pings** (off by default): get told when one of your machines is being pinged.

Saving needs a fresh sign-in. Values saved in the dashboard override `config.yml`; the old way still works:

```yaml
alerts:
  ntfy: https://ntfy.sh/your-long-secret-topic
  lang: en
```

### iPhone

- **Web app.** Open Hangar in Safari, then tap Share → Add to Home Screen.
- **HTTPS.** Run `tailscale serve --bg 8080` to give Hangar a real `https://…ts.net` address. You need HTTPS for passkeys and offline start.
- **Widgets.** Install Scriptable, then in Hangar tap **Settings → Security → iPhone widget → Copy script**. Details are in [widgets/README.md](widgets/README.md).

## App lock and confirmations

**Settings → Security → When to ask?** sets per area what Hangar asks for:

| Area | Default | Choices |
|---|---|---|
| Opening the app | automatic: passkey, once two-factor and a passkey exist | off, passkey, authenticator code, password (+ code), passkey or password; locks after 1, 5, 15 or 60 minutes away |
| Terminal | passkey or password, remembered 10 minutes | passkey only, code, password (+ code); optionally every time |
| Reboot, shutdown, fans | same as terminal | same |
| Starting / stopping containers | no confirmation | same, or off |

"Passkey or password" means a passkey, or the password plus the code if two-factor is on. You cannot lock yourself out:
changing the rules always accepts password plus code. Passkeys (Face ID) need an `https://` address with a host name,
for example via `tailscale serve`; a plain IP address is not enough.

## Security

- **Security-tested across several rounds in an isolated lab** (0.2.22 dashboard/agent/helper, 0.2.24 notification
  targets, 0.3.0 SSH onboarding / TOTP / passkeys / Tailscale / agent-host / load), with the findings fixed each time;
  the full list of what was tested is in [SECURITY.md](SECURITY.md#security-test-030).
  - Set `HANGAR_TLS=1` to serve the dashboard over HTTPS. Over plain HTTP on the LAN, anyone on the network could read
    the sign-in and the session cookie.
  - The helper's socket is now only usable by the dashboard. Optionally limit the helper to named containers with
    `HANGAR_HELPER_CONTAINERS`.
- Hangar has a single admin account.
  - Passwords are hashed with scrypt.
  - Sign-in is rate-limited.
  - Session cookies are signed and HttpOnly.
  - Optional TOTP and passkeys.
- Restart, shutdown, the terminal and similar actions need a fresh confirmation (by default from the last 10 minutes).
- Optional app lock, enforced by the server. Changing two-factor, passkeys or these rules always needs a confirmation.
- Hangar itself runs as a normal user. Only a small helper without network access has the Docker socket, and it
  allows nothing but listing and start/stop/restart.
- Agents speak HTTPS. Hangar remembers every device's certificate on first contact and never sends a token to a
  different one.
- Keep port 8080 and agent port 8765 inside your LAN or tailnet. Control features stay off until you turn them on.
- Details, including what is still open: [SECURITY.md](SECURITY.md).
- Secrets live in `.env` and `data/`. Both are git-ignored.

Found a security issue? Please open a private security advisory instead of a public issue.

## Development

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt pytest
pytest -q
mkdir -p /tmp/h && DEMO=1 CONFIG=/nonexistent AUTH_FILE=/tmp/h/auth.json HISTORY_DB=/tmp/h/h.db uvicorn app.main:app --reload --port 8080
```

The front end is `app/static/` (`app.js`, `style.css`) with no build step. To regenerate the icons, run `python tools/make_icons.py` (needs Pillow).

## Roadmap

Planned next: see [ROADMAP.md](ROADMAP.md).

## How it was made

Hangar started as "I'd like my own homelab dashboard" from someone with **barely any coding experience**.
The ideas, the testing on real hardware and the endless "no, make it nicer" came from me.
Most of the code was written by [Claude Code](https://claude.com/claude-code): the backend, the UI, the installer
and the tests.
It turned into a real project much faster than I would have thought possible.

## License

MIT, see [LICENSE](LICENSE). xterm.js is vendored under its own MIT license (`app/static/vendor/xterm`).
