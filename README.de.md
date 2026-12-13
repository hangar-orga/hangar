<p align="center"><img src="docs/logo.png" width="96" alt="Hangar-Logo"></p>
<h1 align="center">Hangar</h1>
<p align="center"><b>Dein Homelab, an einem Ort geparkt.</b><br>
Die selbst gehostete Steuerzentrale für dein Homelab: sehen, gewarnt werden und eingreifen, ohne fünf Werkzeuge nebeneinander.</p>
<p align="center"><a href="README.md">English</a> · <a href="#warum-hangar">Warum Hangar</a> · <a href="#schnellstart">Schnellstart</a> · <a href="#highlights">Highlights</a> · <a href="#funktionen">Alle Funktionen</a> · <a href="#sicherheit">Sicherheit</a> · <a href="#wie-es-entstanden-ist">Wie es entstanden ist</a></p>

![Übersicht](docs/overview.png)

> **Neu in 0.3.0: eine zweite Sicherheitstest-Runde.** Wir greifen Hangar immer wieder in einer isolierten Testumgebung
> an und beheben die Befunde — bisher Dashboard, Agent und Helfer (0.2.22), die Benachrichtigungsziele (0.2.24, ein
> SSRF-Fix) sowie SSH-Einrichtung, TOTP/Passkeys, Tailscale und die Agent-/Host-Grenze (0.3.0). Über HTTP im Heimnetz ist
> die Anmeldung lesbar: Nutzt du das Dashboard im Heimnetz, setze `HANGAR_TLS=1`. Was getestet wurde und was offen ist,
> steht in [SECURITY.de.md](SECURITY.de.md).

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

> **Experimentell (Alpha).** Hangar läuft rund um die Uhr in einem Homelab und funktioniert dort gut, hat aber nur wenige
> andere Setups gesehen. Rechne mit Ecken und Kanten, sichere, was dir wichtig ist, und lass die Steuerfunktionen aus,
> solange du sie nicht brauchst. Es ist ein Ein-Personen-Projekt mit KI-Hilfe (siehe
> [Wie es entstanden ist](#wie-es-entstanden-ist)). Am meisten hilft ein Fehlerbericht oder ein „bei mir ging es nicht":
> [Issue öffnen](../../issues/new/choose).

## Highlights

### 📱 Fürs Handy gebaut, mit Adressen und eigenem Widget

Jede Weboberfläche in deinem Netz als antippbares `IP:Port` (automatisch gefunden) und ein **Widget-Editor** mit Vorschau.

![Übersicht, Netzwerk-Seite und Widget-Editor](docs/phones.png)

### 🔐 So abgesichert, wie du es willst

- Passwort, **Authenticator-App** (TOTP) und **Passkeys** (Face ID / Touch ID)
- **App-Sperre**, wenn du die App verlässt
- **„Wann nachfragen?“**: je Bereich (App, Terminal, Neustart, Container) festlegen, was verlangt wird, jedes Mal oder gemerkt
- Steuerfunktionen sind aus, bis du sie einschaltest

![Anmeldung, App-Sperre und Regeln](docs/security.png)

### 🎨 Mach es zu deinem

- Startseite **anordnen**: Bereiche, Kacheln und Host-Karten verschieben (Knopf oben), Überschrift antippen klappt ein
- **17 Themes** inklusive Glas und eigenem Foto, 15 App-Icons, 5 Akzentfarben
- **Vier Schriftgrößen**, einklappbare Einstellungen, nicht benötigte Funktionen abschaltbar

![Kacheln anordnen, Darstellung und ein Glas-Theme](docs/customize.png)

## Funktionen

- **In Minuten eingerichtet.** Ein Installationsskript, danach ein Assistent im Browser: Konto, Selbsttest, Geräte aus
  Tailscale oder per Netzwerk-Scan, Benachrichtigungen. Was eine Maschine nicht kann, wird ausgeblendet.
- **Funktionen nach Wahl.** Unter Einstellungen schaltest du ab, was du nicht brauchst.
- **Geräte ohne Agent.** Ping-Status, Wake-on-LAN, Terminal und Neustart per SSH, für alles mit einer IP.
- **Alles auf einen Blick.** CPU, RAM, Platten, Temperatur, Stromschätzung, Netzwerk, Laufzeit, Container, Proxmox-Nodes, VMs und LXCs.
- **Verlauf** bis 30 Tage, mit Diagrammen für jede Maschine (gespeichert in SQLite).
- **Dienst-Kacheln** mit Erreichbarkeits-Check und Antwortzeit.
- **Geschwindigkeitstests.** Internet (Download, Upload, Latenz) und zwischen Hangar und jedem Agent-Host. Auf Abruf oder
  nach selbst gewähltem Zeitplan, nie dauerhaft (standardmäßig aus).
- **Updates.** Docker-Container auf allen Hosts und die Hangar-Agents aktualisieren: von Hand oder automatisch zu einer
  Uhrzeit, pro Container wählbar. Fehlgeschlagene Updates werden zurückgerollt, Hangar selbst bleibt unberührt.
  Standardmäßig aus ([Details](#updates)).
- **Dienste, die sich selbst pflegen.** Hangar kann die Weboberflächen auf deinen Hosts finden und die Dienste-Liste selbst
  führen (Einträge aus der config.yml haben Vorrang; Einträge ausblenden oder die Liste als YAML kopieren).
- **Netzwerk-Seite.** LAN- und Tailscale-IPs jeder Maschine und zu jeder Weboberfläche ein antippbares `IP:Port`, auch bei
  Containern im Host-Netz und bei Programmen ohne Docker. Neue Dienste erscheinen von selbst.
- **Steuerung, nur wenn du sie freigibst.** Container starten, stoppen und neu starten. Hosts, Proxmox-Nodes und VMs neu starten oder
  herunterfahren. **Wake-on-LAN** mit automatischer MAC-Erkennung.
- **Terminal im Browser.** SSH auf deine Maschinen, mit Befehls-Bausteinen per Fingertipp und einer Sondertasten-Leiste fürs Handy.
  Vorher bestätigst du dich.
- **Hardware-Sensoren** für den Proxmox-Host: Temperaturen, **SMART**-Werte und Selbsttests, Lüfterdrehzahlen und **Lüfterkurven** zum Ziehen mit dem Finger.
- **Push-Nachrichten** über [ntfy](https://ntfy.sh) oder einen Webhook, wenn ein Host, Dienst oder Container ausfällt, eine Platte voll wird
  oder es zu warm wird. Du bekommst eine Nachricht, wenn es kaputtgeht, und eine, wenn es wieder läuft.
- **Anmeldung und App-Sperre.** Passwort, Authenticator-App (TOTP) und **Passkeys** (Face ID / Touch ID). Hangar kann sich
  sperren, wenn du die App verlässt, und du legst je Bereich fest, was verlangt wird ([Details](#app-sperre-und-bestätigungen)).
- **iPhone zuerst.**
  - Lässt sich als Web-App mit eigenem Icon installieren.
  - Zum Aktualisieren herunterziehen.
  - Widgets für Home- und Sperrbildschirm über [Scriptable](https://scriptable.app), mit **Widget-Editor**: Theme, Inhalt,
    Reihenfolge, Werte und Hosts, mit Vorschau.
  - Vier Schriftgrößen, kein versehentliches Zoomen.
- **So angeordnet, wie du willst.** Bereiche einklappen, Bereiche, Kacheln und Host-Karten verschieben.
- **17 Themes** (von OLED-Schwarz bis Glas, auch mit eigenem Foto), 15 App-Icons, 5 Akzentfarben, Deutsch und Englisch.
- **Klein.**
  - Ein Docker-Image mit etwa 60 MB RAM.
  - Kein Build-Schritt, kein Node, kein externes CDN.
  - Python (FastAPI) plus eine einzige Vanilla-JS-Seite.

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

Das **Dashboard** läuft täglich auf Raspberry Pi OS und Debian 13. Auf allen anderen Systemen wurde nur der
Installer-Probelauf geprüft.

### Agent: getestete Systeme

Der Agent wurde auf den folgenden Systemen getestet. Keines davon ist ein Standardsystem des Autors, deshalb wurde jedes als
**frische VM unter Proxmox VE 9.3.1** aufgesetzt (Cloud-Image oder VM-Image des Herstellers, 1 bis 1,5 GB RAM, ohne
Docker, getestet mit v0.2.12 bis v0.2.13). Ein Hangar auf Debian 13 hat die VM mit Benutzername und Passwort
aufgenommen und den Agent mit dem Befehl des Assistenten installiert. Die Docker-Fragen wurden mit Ja beantwortet,
Tailscale wurde nicht installiert. Danach musste der Agent CPU, Speicher und Container melden. Das sind reine VM-Tests,
auf echter Hardware wurde nichts ausprobiert.

| System | Agent | Hinweis |
|---|---|---|
| Debian 12, Debian 13 | geht | Docker von get.docker.com |
| Ubuntu 22.04, Ubuntu 24.04 | geht | Docker von get.docker.com |
| Fedora 44, AlmaLinux 9 | geht | Docker von get.docker.com |
| Arch Linux | geht | Docker per pacman (get.docker.com kennt Arch nicht) |
| openSUSE Leap 15.6 | geht | Docker per zypper (get.docker.com kennt es nicht) |
| Alpine 3.25 | geht | Docker per apk; nutzt `doas` statt `sudo`; Neustart/Herunterfahren nicht getestet (OpenRC) |
| Kali Linux 2026.3 | geht | Docker per apt (das offizielle Skript kennt Kali nicht) |
| Home Assistant OS 18.4 | nein | kein SSH und kein Docker für Add-ons auf dem Host: als „Nur beobachten“ eintragen |
| LibreELEC 12.2.1 | nein | schreibgeschütztes System, Docker nicht installierbar; SSH-Prüfung geht |
| Batocera 44 | nicht getestet | startete in einer Proxmox-VM nicht (schwarzer Bildschirm, kein Netzwerk) |

Die bei diesen Tests gefundenen Probleme stehen im [CHANGELOG](CHANGELOG.md) unter 0.2.13.

Neustart / Herunterfahren braucht systemd (auf Alpine nicht vorhanden, die Knöpfe sind dort ausgeblendet). Rückmeldungen
von anderen Systemen sind willkommen.

## Schnellstart

### Installieren (empfohlen)

Läuft auf Debian, Raspberry Pi OS (64-Bit, Lite reicht) und Ubuntu, auf einem Pi, Mini-PC oder in einer VM.

```bash
sudo apt update && sudo apt install -y git
git clone https://github.com/hangar-orga/hangar.git && cd hangar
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
4. Geräte fertig einrichten: was schon geht und ein nächster Schritt (Anmeldung, Agent, Proxmox)
5. Push-Benachrichtigungen über ntfy, mit Testnachricht
6. Hangar auf den Home-Bildschirm des Handys holen

Unter **Einstellungen → Einrichtung** lässt er sich jederzeit wieder öffnen.
Er speichert in `data/setup.json`; was in `config.yml` steht, hat Vorrang.

Für Status, Wake-on-LAN, Terminal und Neustart brauchen dort hinzugefügte Geräte keinen Agent. Hangar nutzt einen eigenen
SSH-Schlüssel. Ein eingegebenes Passwort dient nur einmal dazu, diesen Schlüssel zu hinterlegen, und wird nie gespeichert.
Neustart und Herunterfahren gibt es nur, wenn `sudo -n` oder root das auf dem Gerät erlauben.

Für CPU, RAM, Platten und Container drückst du bei einem Linux-Gerät **Agent installieren**: Hangar kopiert ihn per SSH
dorthin und führt ihn aus, oder zeigt eine Zeile zum Einfügen, wenn root ein Passwort braucht. Auf dem Gerät muss Docker
laufen (das Skript bietet die Installation an). Für Proxmox drückst du **Automatisch verbinden**: Hangar legt einen
Benutzer und ein API-Token an, die nur lesen dürfen.

### Mit Fake-Daten ausprobieren

```bash
git clone https://github.com/hangar-orga/hangar.git && cd hangar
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
2. **Jeder andere Host.** Das kann der Assistent für dich erledigen (siehe oben). Von Hand: den Ordner mit derselben
   `.env` hinüberkopieren. Trag dort vorher den Update-Schlüssel des Dashboards ein, damit der Agent Code-Updates nur
   von deinem Dashboard annimmt (ausgeben auf dem Dashboard-Host mit
   `docker exec -u hangar hangar python -c "from app import selfupdate; print(selfupdate.public_key())"`):
   ```bash
   UPDATE_PUBKEY=<der ausgegebene Schlüssel>
   ```
   Dann starten:
   ```bash
   docker compose -f docker-compose.agent.yml up -d --build
   ```
   Danach den Host in `config.yml` mit `agent: https://<host>:8765` eintragen (der Agent erzeugt sein eigenes
   Zertifikat, Hangar merkt es sich beim ersten Kontakt).
3. **Proxmox (optional).** Auch das kann der Assistent. Von Hand legst du auf dem Proxmox-Host ein Nur-Lese-API-Token an:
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

Bei Agents kommt der zweite Schalter in die `.env` des jeweiligen Hosts: `AGENT_ACTIONS=containers,power,updates`.
Den eigenen Container lässt Hangar nie stoppen.

### Updates

Aus, bis du sie einschaltest (Einstellungen → Funktionen → „Updates für Container und Agents“), und jeder Host muss sie
erlauben (`AGENT_ACTIONS=updates`; der Helfer des Dashboard-Hosts erlaubt sie standardmäßig). Dann kann der Tab **Updates**:

- ein neueres Image ziehen und den Container mit seinen eigenen Einstellungen neu anlegen (Volumes, Netze, Labels), mit
  Rückrollen, falls der neue Container nicht startet; Container hinter dem Netz eines anderen (z. B. gluetun) werden
  mit neu angelegt
- die Hangar-Agents aktualisieren, indem das Dashboard ihnen seinen Code schickt (ohne Neubau; startet der neue Code nicht,
  bleibt der Agent bei seinem Image)
- das **automatisch** jeden Tag zur gewählten Uhrzeit tun, nur für die Container, die du ankreuzt, und eine Zusammenfassung
  per ntfy oder Webhook schicken

Hangar selbst und Images mit festem Digest werden übersprungen; es funktioniert nur mit öffentlichen Images. Lies bitte,
[was das sicherheitstechnisch ändert](SECURITY.de.md), bevor du es auf Agents einschaltest.

### Weboberflächen auf der Netzwerk-Seite

Es ist nichts einzustellen: Hangar schaut sich die offenen Ports jedes Hosts an und fragt jeden lokal nach einer Webseite.
Wird ein Container im Host-Netz seinem Port nicht zugeordnet, gib ihm das Label `hangar.port: "1234"`.
Agenten brauchen dafür den aktuellen Stand.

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
Hast du Proxmox im Einrichtungsassistenten verbunden, braucht `config.yml` nur die zusätzlichen Zeilen (sie werden zu
dieser Verbindung ergänzt):

```yaml
proxmox:
  sensors: https://<host-ip>:8766
features:
  smart_tests: true
```

`./install.sh --remove` entfernt alles wieder.

**Lüfter** brauchen einen unterstützten Chip. Nuvoton NCT67xx geht mit `FAN_DRIVER=nct6775`. Die Steuerung bleibt aus,
bis du `ALLOW_FANS=1` setzt. Die Kurve wird in die Automatik des Chips geschrieben, die Hardware regelt also auch dann
weiter, wenn Hangar aus ist. Kein Punkt darf unter 20 % liegen, bei spätestens 80 °C müssen 100 % erreicht sein, und
beim Stoppen des Dienstes gilt wieder die BIOS-Kurve. Das Schreiben von Lüfterkurven ist **experimentell**: Es ist bisher nur gegen einen
nachgebauten Chip getestet, noch nicht auf echter Hardware. **Beobachte nach Änderungen die Temperaturen**.

### Benachrichtigungen

> **In 0.2.24 auf Sicherheit getestet.** Eine frühere Version ließ ein Benachrichtigungsziel (ntfy, Webhook, SMTP) auf
> den Server selbst oder sein eigenes Netz zeigen (SSRF); Loopback- und Link-Local-Ziele werden jetzt abgelehnt. Siehe
> [SECURITY.de.md](SECURITY.de.md#benachrichtigungen).

Alles stellst du im Dashboard unter **Einstellungen → Benachrichtigungen** ein:

- **Kanäle:** ntfy, Pushover, E-Mail (SMTP) und Webhook, beliebig gemischt, jeder mit eigenem *Test senden*.
- **Regeln:** jede Art von Alarm ein- oder ausschalten und die Grenzwerte setzen (Speicher, RAM, CPU, Temperaturen, SSD-Verschleiß, Verzögerung …).
- **Ping-Überwachung:** Router, Switches oder das Internet pingen und Bescheid bekommen, wenn eins nicht mehr antwortet.
- **Eingehende Pings** (standardmäßig aus): Bescheid bekommen, wenn einer deiner Rechner angepingt wird.

Speichern braucht eine frische Anmeldung. Was im Dashboard gespeichert ist, überschreibt `config.yml`; der alte Weg geht weiter:

```yaml
alerts:
  ntfy: https://ntfy.sh/dein-langes-geheimes-thema
  lang: de
```

### iPhone

- **Web-App.** Hangar in Safari öffnen, dann Teilen → Zum Home-Bildschirm.
- **HTTPS.** Mit `tailscale serve --bg 8080` bekommt Hangar eine echte `https://…ts.net`-Adresse. HTTPS brauchst du für Passkeys und den Offline-Start.
- **Widgets.** Scriptable installieren, dann in Hangar **Einstellungen → Sicherheit → iPhone-Widget → Skript kopieren** tippen.
  Details stehen in [widgets/README.md](widgets/README.md).

## App-Sperre und Bestätigungen

Unter **Einstellungen → Sicherheit → Wann nachfragen?** legst du je Bereich fest, was Hangar verlangt:

| Bereich | Voreinstellung | Auswahl |
|---|---|---|
| App öffnen | automatisch: Passkey, sobald Zwei-Faktor und ein Passkey da sind | aus, Passkey, Code, Passwort (+ Code), Passkey oder Passwort; Sperre nach 1, 5, 15 oder 60 Minuten Abwesenheit |
| Terminal | Passkey oder Passwort, 10 Minuten gemerkt | nur Passkey, Code, Passwort (+ Code); auf Wunsch jedes Mal |
| Neustart, Ausschalten, Lüfter | wie Terminal | wie Terminal |
| Container starten / stoppen | keine Nachfrage | wie Terminal, oder aus |

„Passkey oder Passwort“ heißt: ein Passkey, oder Passwort plus Code, wenn Zwei-Faktor an ist. Aussperren kannst du dich
nicht: Zum Ändern der Regeln reicht immer Passwort plus Code. Passkeys (Face ID) brauchen eine `https://`-Adresse mit
Namen, z. B. über `tailscale serve`; eine reine IP-Adresse genügt nicht.

## Sicherheit

- **In mehreren Runden im isolierten Lab auf Sicherheit getestet** (0.2.22 Dashboard/Agent/Helfer, 0.2.24
  Benachrichtigungsziele, 0.3.0 SSH-Einrichtung / TOTP / Passkeys / Tailscale / Agent-Host / Last), Befunde jeweils
  behoben; die vollständige Liste steht in [SECURITY.de.md](SECURITY.de.md#sicherheitstest-030).
  - Mit `HANGAR_TLS=1` läuft das Dashboard über HTTPS. Über HTTP im Heimnetz konnte jeder im Netz Anmeldung und
    Sitzungs-Cookie mitlesen.
  - Der Socket des Helfers ist jetzt nur für das Dashboard benutzbar. Optional lässt sich der Helfer mit
    `HANGAR_HELPER_CONTAINERS` auf benannte Container begrenzen.
- Hangar hat ein einziges Admin-Konto.
  - Passwörter werden mit scrypt gehasht.
  - Anmeldeversuche sind begrenzt.
  - Sitzungs-Cookies sind signiert und HttpOnly.
  - TOTP und Passkeys sind optional.
- Neustart, Herunterfahren, Terminal und ähnliche Aktionen verlangen eine frische Bestätigung (Voreinstellung: aus den
  letzten 10 Minuten).
- Optionale App-Sperre, vom Server durchgesetzt. Zwei-Faktor, Passkeys und diese Regeln zu ändern verlangt immer eine Bestätigung.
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
