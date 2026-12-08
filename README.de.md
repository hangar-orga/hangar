<p align="center"><img src="docs/logo.png" width="96" alt="Hangar-Logo"></p>
<h1 align="center">Hangar</h1>
<p align="center"><b>Dein Homelab, an einem Ort geparkt.</b><br>
Die selbst gehostete Steuerzentrale für dein Homelab: sehen, gewarnt werden und eingreifen, ohne fünf Werkzeuge nebeneinander.</p>
<p align="center"><a href="README.md">English</a> · <a href="#warum-hangar">Warum Hangar</a> · <a href="#schnellstart">Schnellstart</a> · <a href="#funktionen">Funktionen</a> · <a href="#sicherheit">Sicherheit</a> · <a href="#wie-es-entstanden-ist">Wie es entstanden ist</a></p>

![Übersicht](docs/overview.png)

## Warum Hangar

Ich habe für mein Homelab ein passendes Dashboard und eine Steuerzentrale gesucht. Nachdem ich Open Pi, Beszel und
weitere Dienste durch hatte, ist mir aufgefallen: Viele Funktionen sind richtig gut, aber kein einziges Werkzeug hat
alle meine Anforderungen erfüllt.

Am Ende läuft ein Dienst fürs Monitoring, ein zweiter für die Erreichbarkeit, ein dritter für Benachrichtigungen, und
zum Steuern kommen noch mehr dazu. Irgendwann verliert man den Überblick. Deshalb habe ich Hangar gebaut.

**Mit Hangar ist alles an einem Ort:**

| 👀 Sehen | 🔔 Gewarnt werden | 🎛️ Eingreifen | 🧩 Nur was du brauchst |
|---|---|---|---|
| Rechner, Container, VMs, Dienste, Festplatten und Temperaturen | Nachricht aufs Handy, wenn etwas ausfällt oder voll läuft | Container, Rechner und VMs starten und stoppen, Wake-on-LAN, Terminal | Steuerung ist anfangs aus, Ungenutztes verschwindet |

Spezialwerkzeuge können in ihrem Gebiet mehr. Hangar will die eine Stelle sein, an der du im Alltag nachschaust und handelst.

> **Alpha.** Hangar läuft rund um die Uhr in einem Homelab und funktioniert dort gut. Andere Setups hat es aber noch nicht
> viele gesehen. Fehlerberichte sind sehr willkommen.

## Funktionen

- **In Minuten eingerichtet.** Ein Installationsskript, danach ein Assistent im Browser: Konto, Selbsttest, Geräte aus
  Tailscale oder per Netzwerk-Scan, Benachrichtigungen. Was eine Maschine nicht kann, wird ausgeblendet.
- **Funktionen nach Wahl.** Unter Einstellungen schaltest du ab, was du nicht brauchst.
- **Geräte ohne Agent.** Ping-Status, Wake-on-LAN, Terminal und Neustart per SSH, für alles mit einer IP.
- **Alles auf einen Blick.** CPU, RAM, Platten, Temperatur, Stromschätzung, Netzwerk, Laufzeit, Container, Proxmox-Nodes, VMs und LXCs.
- **Verlauf** bis 30 Tage, mit Diagrammen für jede Maschine (gespeichert in SQLite).
- **Dienst-Kacheln** mit Erreichbarkeits-Check und Antwortzeit.
- **Netzwerk-Seite.** LAN- und Tailscale-IPs jeder Maschine und die Ports, die jeder Container öffnet. Ein Tipp auf einen Port öffnet ihn.
- **Steuerung, nur wenn du sie freigibst.** Container starten, stoppen und neu starten. Hosts, Proxmox-Nodes und VMs neu starten oder
  herunterfahren. **Wake-on-LAN** mit automatischer MAC-Erkennung.
- **Terminal im Browser.** SSH auf deine Maschinen, mit Befehls-Bausteinen per Fingertipp und einer Sondertasten-Leiste fürs Handy.
  Dafür musst du dich frisch anmelden.
- **Hardware-Sensoren** für den Proxmox-Host: Temperaturen, **SMART**-Werte und Selbsttests, Lüfterdrehzahlen und **Lüfterkurven** zum Ziehen mit dem Finger.
- **Push-Nachrichten** über [ntfy](https://ntfy.sh) oder einen Webhook, wenn ein Host, Dienst oder Container ausfällt, eine Platte voll wird
  oder es zu warm wird. Du bekommst eine Nachricht, wenn es kaputtgeht, und eine, wenn es wieder läuft.
- **Anmeldung.** Passwort, Authenticator-App (TOTP) und **Passkeys** (Face ID / Touch ID). Heikle Aktionen fragen nach einer erneuten Anmeldung.
- **iPhone zuerst.**
  - Lässt sich als Web-App mit eigenem Icon installieren.
  - Zum Aktualisieren herunterziehen.
  - Widgets für Home- und Sperrbildschirm über [Scriptable](https://scriptable.app).
- **13 Themes** (von OLED-Schwarz bis Synthwave), 5 Akzentfarben, Deutsch und Englisch.
- **Klein.**
  - Ein Docker-Image mit etwa 60 MB RAM.
  - Kein Build-Schritt, kein Node, kein externes CDN.
  - Python (FastAPI) plus eine einzige Vanilla-JS-Seite.

![Auf dem iPhone](docs/phones.png)

## Wie es funktioniert

Es gibt ein Image mit drei Modi:

| Modus | Wo | Was |
|---|---|---|
| `dashboard` | ein Gerät, das immer läuft (z. B. ein Pi) | Weboberfläche. Fragt alle paar Sekunden alles ab und liest den eigenen Host direkt. |
| `agent` | jeder weitere Linux-Host (VMs, weitere Pis, NAS) | Liefert nur `/agent/stats` auf Port 8765 über HTTPS. Geschützt durch ein gemeinsames Token. |
| `helper` | neben Dashboard und Agent | Einziger Teil mit Docker-Socket, ohne Netzwerk, feste Liste erlaubter Befehle. |

Proxmox braucht keinen Agent, weil Hangar mit seiner API spricht. Hangar ist für ein privates Netz gedacht, also dein LAN oder
[Tailscale](https://tailscale.com). Stell es nicht ins Internet.

## Unterstützte Systeme

Hangar läuft in Docker auf 64-Bit-Linux (arm64 / x86-64).

| System | Stand |
|---|---|
| Raspberry Pi OS, Debian | im täglichen Einsatz |
| Ubuntu Server, Fedora, openSUSE, Alpine | Installer im Probelauf und Paketnamen geprüft, komplette Installation noch nicht getestet |
| Arch und Verwandte | Installer-Weg nur nachgestellt |

Neustart / Herunterfahren braucht systemd (auf Alpine nicht vorhanden, die Knöpfe sind dort ausgeblendet). Rückmeldungen
von anderen Systemen sind willkommen.

## Schnellstart

### Installieren (empfohlen)

Läuft auf Debian, Raspberry Pi OS (64-Bit, Lite reicht) und Ubuntu, auf einem Pi, Mini-PC oder in einer VM.

```bash
sudo apt update && sudo apt install -y git
git clone https://github.com/aaron-delo/hangar.git && cd hangar
./install.sh
```

`install.sh` fragt zuerst, ob du ein **brandneues Gerät** einrichtest oder eines, das **schon läuft**.

- **Brandneues Gerät:** Es bietet Systemupdate, SSH-Server, Docker mit Compose, Tailscale (mit Anmeldung) und ein paar
  Hilfswerkzeuge an. Vor jedem Schritt fragt es nach.
- **Läuft schon:** nur Hangar, dazu Tailscale, wenn du willst.

Ohne Rückfrage wird nichts installiert. Weitere Optionen:

- `--dry-run` zeigt nur an, was passieren würde.
- `--yes` beantwortet alles mit Ja.
- `--help` listet alle Optionen.

Erneut ausführen schadet nicht und dient als Update.

Danach `http://<gerät>:8080` öffnen. Ein **Einrichtungsassistent** führt durch sechs Schritte:

1. Admin-Konto, optional mit Authenticator-App und Passkeys
2. Selbsttest dieser Maschine (Docker, Wake-on-LAN, Neustart, SMART, Lüfter)
3. Geräte hinzufügen: aus dem Tailnet, per Netzwerk-Scan oder von Hand
4. Prüfen, was jedes Gerät kann, per SSH
5. Push-Benachrichtigungen über ntfy, mit Testnachricht
6. Hangar auf den Home-Bildschirm des Handys holen

Unter **Einstellungen → Einrichtung** lässt er sich jederzeit wieder öffnen.
Er speichert in `data/setup.json`; was in `config.yml` steht, hat Vorrang.

Dort hinzugefügte Geräte brauchen keinen Agent. Hangar nutzt einen eigenen SSH-Schlüssel. Ein eingegebenes Passwort dient
nur einmal dazu, diesen Schlüssel zu hinterlegen, und wird nie gespeichert. Neustart und Herunterfahren gibt es nur, wenn
`sudo -n` oder root das auf dem Gerät erlauben.

### Mit Fake-Daten ausprobieren

```bash
git clone https://github.com/aaron-delo/hangar.git && cd hangar
cp .env.example .env && sed -i.bak 's/^DEMO=0/DEMO=1/' .env
touch config.yml
docker compose up -d --build      # danach http://<host>:8080 öffnen
```

### Echter Betrieb (von Hand)

1. **Dashboard-Host.** Lege die Einstellungen an:
   ```bash
   cp .env.example .env              # AGENT_TOKEN setzen: openssl rand -hex 24
   cp config.example.yml config.yml  # Maschinen und Dienste eintragen
   docker compose up -d --build
   ```
2. **Jeder andere Host.** Kopiere den Ordner mit derselben `.env` hinüber und starte dort:
   ```bash
   docker compose -f docker-compose.agent.yml up -d --build
   ```
   Danach den Host in `config.yml` mit `agent: https://<host>:8765` eintragen (der Agent erzeugt sein eigenes
   Zertifikat, Hangar merkt es sich beim ersten Kontakt).
3. **Proxmox (optional).** Lege auf dem Proxmox-Host ein Nur-Lese-API-Token an:
   ```bash
   pveum user add hangar@pve
   pveum acl modify / --users hangar@pve --roles PVEAuditor
   pveum user token add hangar@pve hangar --privsep 0
   ```
   Trage das Secret als `PVE_TOKEN_SECRET` in die `.env` ein und fülle den `proxmox:`-Block in `config.yml` aus.
   Für die Energie-Knöpfe richtet Hangar später per Klick eine eigene, eng begrenzte Rolle ein.

Hangar liest `config.yml` bei jeder Abfrage neu, Änderungen brauchen also keinen Neustart.
Zum Aktualisieren: `git pull && docker compose up -d --build`. Verlauf, Konto und Schlüssel bleiben in `./data`.

### Steuerung einschalten

Die Steuerung ist **standardmäßig aus**, und jede Funktion braucht zwei Schalter:

```yaml
features:            # 1. global in config.yml
  container_actions: true
  wol: true
  power_actions: true
  terminal: true

hosts:
  - name: pi
    local: true
    actions: [containers, power]   # 2a. pro lokalem Host
    ssh: { user: pi }              #     Terminal-Zugang
```

Bei Agents kommt der zweite Schalter in die `.env` des jeweiligen Hosts: `AGENT_ACTIONS=containers,power`.
Den eigenen Container lässt Hangar nie stoppen.

### Terminal

Beim ersten Öffnen eines Terminals erzeugt Hangar einen eigenen SSH-Schlüssel und zeigt die passende `authorized_keys`-Zeile zum Kopieren.
Host-Schlüssel merkt es sich bei der ersten Verbindung und warnt deutlich, wenn sich einer ändert.

### Hardware-Sensoren (Proxmox oder jedes Linux mit systemd)

Eine einzelne Python-Datei ohne Abhängigkeiten läuft direkt auf dem Host (nicht in Docker) und braucht `smartmontools`.
Kopiere den Ordner `sensors/` dorthin und starte als root:

```bash
LISTEN=<host-ip> ALLOW_IPS=<dashboard-ip> ALLOW_SMART_TESTS=1 ./install.sh
```

Trage das erzeugte Token aus `/etc/hangar-sensors.env` als `SENSORS_TOKEN` in die `.env` des Dashboards ein, ergänze
`proxmox.sensors: http://<host-ip>:8766` in `config.yml` und schalte `features.smart_tests` / `features.fan_control` ein.
`./install.sh --remove` entfernt alles wieder.

**Lüfter** brauchen einen unterstützten Chip. Nuvoton NCT67xx geht mit `FAN_DRIVER=nct6775`. Die Steuerung bleibt aus,
bis du `ALLOW_FANS=1` setzt. Die Kurve wird in die Automatik des Chips geschrieben, die Hardware regelt also auch dann
weiter, wenn Hangar aus ist. Kein Punkt darf unter 20 % liegen, bei spätestens 80 °C müssen 100 % erreicht sein, und
beim Stoppen des Dienstes gilt wieder die BIOS-Kurve. Das Schreiben von Lüfterkurven ist **experimentell**: Es ist bisher nur gegen einen
nachgebauten Chip getestet, noch nicht auf echter Hardware. **Beobachte nach Änderungen die Temperaturen**.

### Benachrichtigungen

1. Installiere die ntfy-App.
2. Abonniere ein langes, zufälliges Thema.
3. Trage das Thema in `config.yml` ein:

```yaml
alerts:
  ntfy: https://ntfy.sh/dein-langes-geheimes-thema
  lang: de
```

Unter **Einstellungen → Benachrichtigungen → Test senden** prüfst du, ob es klappt.

### iPhone

- **Web-App.** Hangar in Safari öffnen, dann Teilen → Zum Home-Bildschirm.
- **HTTPS.** Mit `tailscale serve --bg 8080` bekommt Hangar eine echte `https://…ts.net`-Adresse. HTTPS brauchst du für Passkeys und den Offline-Start.
- **Widgets.** Scriptable installieren, dann in Hangar **Einstellungen → Sicherheit → iPhone-Widget → Skript kopieren** tippen.
  Details stehen in [widgets/README.md](widgets/README.md).

## Sicherheit

- Hangar hat ein einziges Admin-Konto.
  - Passwörter werden mit scrypt gehasht.
  - Anmeldeversuche sind begrenzt.
  - Sitzungs-Cookies sind signiert und HttpOnly.
  - TOTP und Passkeys sind optional.
- Neustart, Herunterfahren, Terminal und ähnliche Aktionen verlangen eine Anmeldung aus den letzten 10 Minuten.
- Hangar selbst läuft als normaler Benutzer. Den Docker-Socket hat nur ein kleiner Helfer ohne Netzwerk, und der
  erlaubt nichts außer Auflisten und Starten/Stoppen/Neustarten.
- Agents sprechen HTTPS. Hangar merkt sich beim ersten Kontakt das Zertifikat jedes Geräts und schickt nie ein
  Token an ein anderes.
- Port 8080 und Agent-Port 8765 nur im LAN oder Tailnet lassen. Die Steuerung bleibt aus, bis du sie einschaltest.
- Details, auch was noch offen ist: [SECURITY.de.md](SECURITY.de.md).
- Geheimnisse liegen in `.env` und `data/`. Beides ignoriert git.

## Roadmap

Was als Nächstes kommt: [ROADMAP.de.md](ROADMAP.de.md).

## Wie es entstanden ist

Hangar fing an mit „Ich hätte gern ein eigenes Homelab-Dashboard“, und zwar von jemandem mit **kaum Programmiererfahrung**.
Die Ideen, das Testen auf echter Hardware und das ständige „nee, schöner“ kamen von mir.
Den Großteil des Codes hat [Claude Code](https://claude.com/claude-code) geschrieben: Backend, Oberfläche, Installer
und Tests.
Daraus ist viel schneller ein richtiges Projekt geworden, als ich es für möglich gehalten hätte.

## Lizenz

MIT, siehe [LICENSE](LICENSE).
