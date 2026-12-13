# Security

Hangar is an alpha. It manages machines, so it needs real permissions. This page says plainly what it can do, how
that is limited, and what is still open. Found a problem? Please open a **private security advisory** on GitHub
instead of a public issue.

## What runs where

| Part | Runs as | Can do |
|---|---|---|
| `hangar` (dashboard) | normal user (uid 10001), no capabilities, `no-new-privileges` | Web UI, collects stats, talks to agents/Proxmox/sensors, SSH terminal |
| `hangar-helper` | root, **no network**, all capabilities dropped except `KILL`, read-only filesystem | Docker socket + reboot. Only reachable through a socket file shared with `hangar` |
| `hangar-agent` (other hosts) | normal user, like the dashboard | Serves this host's stats over **HTTPS** with its own certificate |
| `hangar-agent-helper` | like `hangar-helper` | Docker + reboot on that host, only what `AGENT_ACTIONS` allows |
| `hangar-sensors` (Proxmox/bare Linux, optional) | root (systemd, hardened unit) | Temperatures, SMART, fans. HTTPS when installed with the current `install.sh` |

### The Docker socket

Whoever can talk to the Docker socket is effectively root on that host (they can start a container that mounts `/`).
`:ro` on the mount does not change that. That is why the web app no longer has the socket. Only the helper has it,
and the helper understands exactly these requests:

- list containers (only name, image, state, ports, networks, compose project; **no** environment variables, mounts or other labels)
- Docker version
- start / stop / restart a container: only if allowed (`HELPER_ACTIONS`), never Hangar's own containers
- update a container (`updates`, off unless allowed): pull the same image again and re-create *the same container with its own
  configuration* (rolled back on failure, never Hangar's own containers, never images pinned by digest). This is the one
  place where the helper creates containers, which is why it is a separate permission
- reboot / shut down the host: only if allowed
- read the CPU energy counter (RAPL)

Everything else (starting new or different containers, exec, other images, volumes, copying files out of containers,
inspecting containers) does not exist in the helper. See `app/helper.py`.

The helper on the dashboard host allows `containers` by default. Reboot/shutdown and updates are opt-in:
`HANGAR_HELPER_ACTIONS=containers,power,updates` in `.env`. The buttons still need `features.*` and the host's
`actions` in config.yml. `HANGAR_HELPER_ACTIONS=` (nothing) switches everything off. On agent hosts the helper allows exactly
`AGENT_ACTIONS` (empty by default).

### Running without root

The dashboard and agent containers start as root only long enough to give `./data` to user 10001 (and to create
the agent certificate), then switch to that user for good. They still mount `/`, `/proc` and `/sys` read-only to
read disk usage and stats, but as a normal user (the containers also run with a read-only root file system and all
capabilities dropped except those needed for that one hand-over): `/etc/shadow`, `/root` and the users' `~/.ssh` are not readable.
Emergency switch (not recommended): `RUN_AS_ROOT=1` in `.env`.

## Connections and tokens

- **Agents** speak HTTPS with a self-signed certificate created on first start (`./data/tls`).
- **Pinning (trust on first use).** On first contact the dashboard remembers the certificate of each agent, of
  Proxmox (with `verify_ssl: false`), of the sensors service and of Home Assistant, in `data/tls-pins.json`. It
  works like SSH host keys. If a device later shows a different certificate, Hangar sends **nothing** to it (no
  token) and shows "shows a different HTTPS certificate". After a reinstall you confirm the new certificate in the
  setup assistant under *Self-test → Certificates* (needs a fresh sign-in).
- An `http://` agent address is upgraded to `https://` automatically if the agent speaks HTTPS. This is checked
  without sending the token.
- Requests that carry a token never follow redirects.
- Service checks ("is Jellyfin up?") do not verify certificates. They send no secrets and only check whether
  something answers.
- Over Tailscale everything is encrypted by WireGuard anyway. That is still the recommended setup.

## Installing the agent from the setup assistant

- Hangar copies the agent code, the agent token and a certificate it just created to `~/.hangar-agent-setup` of the
  SSH user (only that user can read it), over SSH.
- It runs the installer itself only if that user is root or has `sudo` without a password. Otherwise you run one line.
  The installer runs **as root from that home folder**: whoever controls that user account could change the script
  before you run it, or read the token. Run the line soon, and only on devices you trust.
- The folder is deleted after a successful install and when you press Cancel.
- Hangar only accepts the certificate it created. Until the new agent answers with it, no token is sent.
- If Docker is missing, the installer asks before running the official script from get.docker.com.

## Connecting Proxmox from the setup assistant

"Connect automatically" runs `pveum` over SSH as root: user `hangar@pve` with the role `PVEAuditor` (read only) and a
new API token. The token secret is stored in `data/setup.json` (readable only by Hangar) and is never sent to the
browser. Disconnecting removes it from Hangar; delete the token in Proxmox yourself.

## Signing in

- One admin account. Password hashed with scrypt, rate-limited sign-in, signed HttpOnly session cookies, optional
  TOTP and passkeys.
- Restart, shutdown, terminal, adding a device with a password, installing agents, connecting Proxmox, Proxmox permission setup and
  certificate resets need a sign-in from the last 10 minutes.
- Use HTTPS for the dashboard itself. Since 0.2.22 you can set `HANGAR_TLS=1` (self-signed certificate, the cookies
  then get the `Secure` flag). `tailscale serve --bg <port>` gives you a real certificate instead. Over plain HTTP on
  the LAN, anyone on the same network can read the password and the cookie. Hangar warns about this in the log.
- The helper may be limited to specific containers: `HANGAR_HELPER_CONTAINERS` (dashboard) and `AGENT_CONTAINERS`
  (agent), comma separated. Empty keeps the old behaviour.

## Security test 0.2.22

On 12 December 2026 we tested Hangar as an attacker, in an isolated lab: a dashboard VM, an agent VM and an attacker VM
on their own network with no route to any real machine, Debian, Hangar 0.2.21 before the fixes. The same
scenarios were run again after the fixes, against the 0.2.22 container images. The results:

| Area | What we did | Result |
|---|---|---|
| Access without sign-in | every API route; path tricks (`//`, `/./`, `%2e%2e`, upper case); spoofed proxy headers (`X-Forwarded-For`, `X-Real-IP`); method override | 401 everywhere, no bypass |
| First-run setup | setup token needed; wrong tokens | the token is only written to the server log; wrong token 403; after 5 tries 429 |
| Sign-in | repeated wrong passwords | 429 after 5 failures; every failure is logged with the source IP |
| Requests from other sites | state-changing request with a foreign `Origin` | 403 |
| Browser protections | security headers; cookie flags | strict CSP, `frame-ancestors 'none'`, `X-Frame-Options: DENY`; cookies `HttpOnly` and `SameSite=strict` |
| LAN attacker (ARP spoofing) | sniffed a sign-in over plain HTTP, then replayed the cookie | **password and cookie readable; cookie gave a signed-in session.** Fixed: with `HANGAR_TLS=1` nothing readable is captured |
| Ports | full port scan of the dashboard and agent VMs | only SSH, the dashboard, the agent and LLMNR (5355) |
| Agent TLS | `testssl` | TLS 1.2 and 1.3 only; no Heartbleed, POODLE, SWEET32, FREAK, LOGJAM, Ticketbleed. CBC ciphers were offered (LUCKY13): removed |
| Agent API | requests without token; every action endpoint; a stolen per-agent token | 401 without token; actions 403 by default; the token only reads stats and capabilities. **Fixed:** API docs were public on the agent; upload size was unlimited |
| Agent certificate | a rogue HTTPS agent that the dashboard was pointed at through ARP spoofing | the dashboard noticed the changed certificate and sent no token. Works as intended |
| SSH | authentication methods on the dashboard VM | public key only |
| Container privileges | capabilities of the dashboard user; reading host files; Docker socket | effective capabilities 0; `/etc/shadow` and `/root/.ssh` denied; no Docker socket in the dashboard. Open: world-readable host files are readable through `/hostfs` |
| Helper | socket access by other users; protected containers; power and updates; invalid names; stopping an unprotected container | **Fixed:** socket was writable by everyone (now `0770`, dashboard group). Protected containers, power and updates refused. Stopping an unprotected container was possible: the optional allowlist now limits it |
| Dependencies | `pip-audit` against the pinned requirements (12 Dec 2026) | no known vulnerabilities |
| Files | permissions of the data directory | secrets `0600`, owned by the dashboard user |

**Not covered by this test**, so treat them as open:

- The notification features of 0.2.21: server-side requests to ntfy, webhooks, SMTP and ping targets (e.g. to internal
  addresses). See the section below.
- The SSH onboarding flow, in which the assistant installs an agent over SSH.
- Accounts with more rights: there is only one admin account in the lab.
- TOTP, passkeys, the Proxmox connection and the Tailscale path.
- Load and denial-of-service tests.
- The lab image was built offline. It used `python:3.13-slim` (tag, no digest) instead of the pinned
  `python:3.12-slim` digest, because the wheels it could carry were built for 3.13. The Python packages came from the
  same hash-pinned requirements. The production build will be done again with the original Dockerfile.

Reproducing it: `tests/test_hardening_0222.py` covers the fixes in code. The attack steps were run by hand; the lab
setup is not part of this repository.

## Security test 0.2.24

On 13 December 2026 we tested the notifications (ntfy, webhook, SMTP, ping targets), the SSH onboarding flow, TOTP,
passkeys and the Tailscale path, in the same isolated lab as the 0.2.22 test, against Hangar 0.2.23 before the fix
and again against 0.2.24 after it.

| Area | What we did | Result |
|---|---|---|
| Notification targets (SSRF) | pointed ntfy, webhook and SMTP at `127.0.0.1`, `localhost`, `::1` and the cloud-metadata address `169.254.169.254` (a loopback listener on the dashboard VM caught the request) | **The server made the request.** A saved webhook kept sending every later alert (including the "too many failed sign-ins" notice) to that address until changed. Fixed: `notify.reject_internal_target()` refuses loopback and link-local hosts for all three channels, resolving hostnames first; LAN addresses (`192.168.x`, `10.x`, your own ntfy/webhook server) are still allowed, since that is a real use case |
| `/api/setup/alerts/test` (legacy single-ntfy-target test) | sent it an attacker-chosen server with a plain session, no fresh sign-in | **It ran anyway** (every other endpoint that changes or tests notification settings already required a fresh sign-in; this one was missed). Fixed: now requires one, like `/alerts` and `/notify` |
| Ping targets as a port/host scanner | added targets at arbitrary internal addresses | works as designed (that is the point of the feature: watching devices on your own network), already needs a fresh sign-in to add |
| Login lockout | 6 wrong passwords in a row | 429 after the 5th, as in the 0.2.22 test |
| Load | 200 concurrent requests to a read endpoint | answered in under a second, no errors, no crash |
| SSH onboarding (code review, not live-attacked this round) | read through `app/onboard.py` and `app/terminal.py`: key generation, TOFU host-key pinning, the WebSocket terminal's own auth and same-origin check (the general middleware does not cover WebSockets) | no injection risk (uses `asyncssh`, never a shell); design looks sound, but this round did not run a live attack against it (e.g. a hostile SSH server during pairing) |
| TOTP, passkeys, Tailscale (code review, not live-attacked this round) | read through `app/auth.py` (password hashing, TOTP window and replay guard, WebAuthn origin/RP-ID checks, elevation and lockout) and the Tailscale status code (`app/setup.py`) | no header-based identity is trusted (no "Tailscale-User" style header), so it cannot be spoofed by a LAN neighbour; everything needing a passkey, TOTP setup or policy change already required a fresh sign-in. Not yet run as a live attack (brute-forcing a real TOTP window, a cloned passkey authenticator, a MITM during initial pairing) |

**Still not covered**, so treat it as open:

- A live attack against SSH onboarding, TOTP and passkeys (only code review so far, see above).
- Accounts with more rights: there is still only one admin account in the lab.
- The Proxmox connection.
- Redirects or slow/hostile servers on the webhook/ntfy/SMTP side (the request is still made; a server that stalls
  or redirects to another internal address was not tried).

Reproducing it: `tests/test_hardening_pentest.py` and `tests/test_notify.py` cover the fixes in code. The attack
steps were run by hand against the lab; the lab setup is not part of this repository.

## Security test 0.3.0

On 13 December 2026 a second pass (a different model, same isolated lab) live-attacked the areas that 0.2.24 had
only code-reviewed — SSH onboarding, TOTP, passkeys, Tailscale — plus the agent/host boundary and load, against
Hangar 0.2.24 before the fix and again against 0.3.0 after it.

| Area | What we did | Result |
|---|---|---|
| Failed-login lockout behind a proxy (`X-Forwarded-For`) | behind a reverse proxy / `tailscale serve` (so the direct peer is loopback), sent repeated wrong logins while **rotating the first `X-Forwarded-For` value** | **The per-sender lockout was bypassed** — 10+ wrong logins in a row, no 429. The per-IP counter was keyed on the first `X-Forwarded-For` entry, which the client can set; only the trusted proxy's appended entry is trustworthy. The global cap (20 failures across all senders / 5 min) still stopped an actual brute-force. Fixed: `_client()` now takes the **last** hop, not the first (`app/auth.py`); re-verified live (locks at 5 again). Note: a direct LAN attacker was never affected — `X-Forwarded-For` is ignored unless the peer is loopback or in `TRUSTED_PROXIES` |
| TOTP (live) | enabled TOTP on the account, then replayed the just-used 6-digit code at login, tried wrong codes | replay **rejected** ("code wrong or expired" — the used-counter guard holds), a fresh code logged in, wrong codes returned 401 and counted toward the lockout |
| Passkeys (live) | started WebAuthn register/login against a bare IP and with spoofed `Host`/`Origin` | login/registration against an IP is **refused** (needs HTTPS with a hostname); the RP-ID follows the validated `Origin`==`Host`, so a passkey cannot be replayed under a different origin and a bare IP cannot start a ceremony |
| SSH onboarding (live + review) | inspected the first-contact host-key flow and the fixed install scripts | TOFU like OpenSSH: the **first** connection accepts any host key, so a MITM present during the very first pairing (while a one-time device password is used) could capture that password — inherent to TOFU, documented, not a code bug. Commands use fixed scripts with regex/`SAFE_PATH`-validated interpolation, run through `asyncssh` (never a shell): no injection |
| Agent / host takeover | hit the agent endpoints without/with a wrong token; reviewed what a **stolen** agent token grants | every agent route needs the token (`hmac.compare_digest`); `power`/`containers`/`updates` are each gated by `AGENT_ACTIONS`; the root helper is limited to a container allow-list and, even with `updates`, only re-creates the **same** container with its **own** config and image (digest-pinned images skipped) — no path from a token to arbitrary host code. The dashboard's TOFU cert-pin **refused a changed agent certificate live** (no token sent to the new cert). Per-agent tokens are HMAC-derived, so one compromised agent cannot talk to another |
| Tailscale | checked where tailnet identity comes from | only from the **local** `tailscaled` (CLI or its Unix socket), never from a network header — a LAN/tailnet neighbour cannot inject a fake peer or spoof a "Tailscale-User" header |
| Load | 50 and 150 concurrent connections for 25 s / 15 s | **0 errors**, no 5xx, no crash; throughput ceiling ~210 req/s (single worker + per-connection TLS), latency degrades gracefully (p99 ≈ 0.37 s at 50, ≈ 1.2 s at 150); memory stable (~150 → ~200 MiB of 2 GiB, no leak) |

**Still open**, so treat it as unverified:

- Accounts with more rights / multi-user: still only one admin account in the lab.
- A real MITM during the very first SSH pairing (the TOFU window above) was reasoned about, not executed.
- The Proxmox connection and redirect/slow hostile servers on the webhook/ntfy/SMTP side (unchanged from 0.2.24).

Reproducing it: `tests/test_auth.py` covers the `X-Forwarded-For` fix and the TOTP replay guard in code. The live
attack steps were run by hand against the lab; the lab setup is not part of this repository.

## Notifications

What the feature can do, so you can judge the risk:

- Whoever can save notification settings (needs a fresh sign-in) makes Hangar send HTTP requests to any address
  outside your own machine (ntfy, webhook), connect to any SMTP server outside your own machine and ping or
  TCP-connect to any host from the machine Hangar runs on. Loopback and link-local addresses (including the
  cloud-metadata address `169.254.169.254`) are refused since the 0.2.24 fix above; everything else, including
  addresses inside your LAN, is still allowed on purpose (a self-hosted ntfy or webhook receiver is a real case).
  Protect the sign-in like the rest of the admin features.
- Error messages of a failed test (for example "connection refused") are shown in the dashboard; they can reveal
  whether an address is reachable.
- Tokens, SMTP passwords and topics are stored **in plain text** in `data/setup.json` (file mode 0600, like the SSH
  key). The browser never gets them back, only "set: yes/no" and, for tokens, the last 4 characters.
- *Send test* works with a plain session (it can only send a fixed test message to channels that are already saved).
  It is not rate-limited. The legacy single-target test (`/api/setup/alerts/test`) now needs a fresh sign-in, like
  everything else that picks the destination.
- Pings use an unprivileged ICMP socket (no root, no extra capability), falling back to TCP connects.
- Incoming-ping detection only reads a counter from `/proc/net/snmp`. It does not capture packets.
- Not covered by tests against attackers yet: abuse via redirects or slow servers on the webhook/ntfy addresses and
  the SMTP dialogue with hostile servers.

If you do not need these features, do not enter any channels or ping targets. If you set up a webhook, ntfy topic or
SMTP account before 0.2.24, it was not pointed at your own machine (that part of the config is unaffected either
way) unless you had deliberately entered a loopback address yourself.

## Known limits, honestly

- **Hangar is a valuable target.** Whoever takes over the dashboard gets its SSH terminal key (`data/ssh`). It
  can log in to every machine where you added it. Add it for a normal user with sudo instead of `root`
  wherever you can, and only where you really want the terminal.
- **One agent token for all agents.** If one agent host is compromised, its `.env` holds the token that the other
  agents accept too. Per-host tokens are planned.
- The Proxmox token can start/stop/reboot VMs once you ran "set up permissions".
- First contact is trusted (TOFU), except for agents installed from the assistant. Add devices while you are in your
  own network or tailnet.
- The dashboard runs with `network_mode: host` (Wake-on-LAN, real client IPs) and `pid: host` (per-container
  stats). Both are needed for features, and both give an attacker more to look at, though not root.
- Keep ports 8080 (or yours) and 8765 inside your LAN or tailnet. Never forward them on your router.
- Secrets live in `.env` and `data/` (including a Proxmox token connected in the assistant). Both are git-ignored. Back up `data/` (login, history, SSH key,
  certificates).

## Web interface discovery (network tab)

To show `IP:port` links, dashboard and agent read the host's listening TCP ports and send an anonymous `GET /` to
each of them **on the same host only** (a few known non-web ports are skipped; TLS certificates are not checked for
this self-request, nothing confidential is sent). For containers in host network mode the helper looks up the port
numbers declared by the image and passes on those numbers only.

## App lock and confirmations

Rules are enforced by the server. The app lock is a signed cookie that expires when the app has not been open for
1–60 minutes; without it no data is served. Unlocking does not count as confirming an action. Changing the rules,
two-factor or passkeys always needs a passkey or password plus code (a code alone is not enough). With "passkey only"
for the app lock, password plus code remains as a way back in. The widget token is unaffected (read-only summary).

## First account and certificates

- The first account needs the setup code printed in the container log (`docker logs hangar | grep Setup-Code`) and by
  `install.sh`; nobody who merely reaches the port first can become admin.
- The agent token is only sent to an https agent whose certificate fingerprint you confirmed (or that is already
  pinned). Adding or changing agents, SSH users and addresses needs a fresh sign-in. So does switching on control
  features or changing the SSH user in the setup assistant.
- Terminal sessions end on sign-out, password change and "sign out everywhere".
- Signing out stays in effect after a restart: revoked sessions are kept in `data/auth.json` (as SHA-256 hashes, not
  the cookies themselves) until they would have expired anyway.

## Requests from other pages

The session cookie is `SameSite=Strict`, but that only keeps out other *sites*. Other services on the same IP (another
port) or under the same domain (`jellyfin.example.com` next to `hangar.example.com`) count as the same site and would
get the cookie sent along. Hangar therefore accepts state-changing requests (anything but `GET`/`HEAD`/`OPTIONS`) only
from its own page: browsers that send `Sec-Fetch-Site` must say `same-origin`, older ones must send an `Origin` that
matches the `Host`. Everything else is refused with 403. Clients that are not browsers (scripts, widgets) send neither
header and still need a valid cookie or token.

## Agent updates push code

"Update agent" sends the dashboard's `app/` folder to the agent (`POST /agent/update`, token, HTTPS with the pinned
certificate), which stores it in `/data/app-update` and restarts into it. That means whoever holds the agent token and
`AGENT_ACTIONS=updates` can run code as the agent's unprivileged user (no root, no Docker socket) on that host. It is
off by default, needs a fresh sign-in in the dashboard, and the agent refuses anything that is not signed by the
dashboard it trusts: the dashboard signs each package with its own Ed25519 key (`data/update-signing.key`), the agent
pins the public key at the first accepted update (or up front with `UPDATE_PUBKEY` in `.env`), so the agent token alone
no longer lets anyone push code. Agents installed from the setup assistant get `UPDATE_PUBKEY` from the start. For
agents set up by hand, add it yourself (see the README), otherwise whoever sends the first update decides which key
is trusted. The agent also refuses anything that is not a plain `app/` tree
with a newer version, falls back to the image if the new code does not import, and never updates the helper.

