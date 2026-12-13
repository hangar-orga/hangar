# Sicherheit

Hangar ist eine Alpha. Es verwaltet Rechner und braucht dafür echte Rechte. Diese Seite sagt offen, was Hangar
darf, wie das begrenzt ist und was noch offen ist. Du hast ein Problem gefunden? Bitte als **private Security
Advisory** auf GitHub melden, nicht als öffentliches Issue.

## Was wo läuft

| Teil | Läuft als | Darf |
|---|---|---|
| `hangar` (Dashboard) | normaler Benutzer (uid 10001), keine Capabilities, `no-new-privileges` | Weboberfläche, Messwerte, Verbindung zu Agents/Proxmox/Sensoren, SSH-Terminal |
| `hangar-helper` | root, **kein Netzwerk**, alle Capabilities bis auf `KILL` entzogen, Dateisystem nur lesend | Docker-Socket + Neustart. Nur über eine Socket-Datei erreichbar, die er mit `hangar` teilt |
| `hangar-agent` (weitere Hosts) | normaler Benutzer wie das Dashboard | Liefert die Werte dieses Hosts über **HTTPS** mit eigenem Zertifikat |
| `hangar-agent-helper` | wie `hangar-helper` | Docker + Neustart auf diesem Host, nur was `AGENT_ACTIONS` erlaubt |
| `hangar-sensors` (Proxmox/Linux ohne Docker, optional) | root (systemd, gehärtete Unit) | Temperaturen, SMART, Lüfter. HTTPS, wenn mit dem aktuellen `install.sh` eingerichtet |

### Der Docker-Socket

Wer mit dem Docker-Socket sprechen kann, ist praktisch root auf dem Host: Er kann einen Container starten, der `/`
einbindet. `:ro` beim Einbinden ändert daran nichts. Deshalb hat die Weboberfläche den Socket nicht mehr. Nur der
Helfer hat ihn, und er versteht genau diese Anfragen:

- Container auflisten (nur Name, Image, Zustand, Ports, Netzwerke, Compose-Projekt; **keine** Umgebungsvariablen,
  Mounts oder sonstigen Labels)
- Docker-Version
- Container starten / stoppen / neu starten: nur wenn erlaubt (`HELPER_ACTIONS`), nie Hangars eigene Container
- Container aktualisieren (`updates`, aus, solange nicht erlaubt): dasselbe Image neu ziehen und *denselben Container mit seiner
  eigenen Konfiguration* neu anlegen (bei Fehler zurückgerollt, nie Hangars eigene Container, nie Images mit festem Digest).
  Das ist die einzige Stelle, an der der Helfer Container anlegt, deshalb ist es eine eigene Berechtigung
- Host neu starten / herunterfahren: nur wenn erlaubt
- CPU-Energiezähler lesen (RAPL)

Alles andere gibt es im Helfer nicht: andere oder neue Container starten, exec, andere Images, Volumes, Dateien aus Containern holen,
Container inspizieren. Siehe `app/helper.py`.

Auf dem Dashboard-Host erlaubt der Helfer standardmäßig nur `containers`. Neustart/Herunterfahren und Updates sind Opt-in:
`HANGAR_HELPER_ACTIONS=containers,power,updates` in der `.env`. Die Knöpfe brauchen trotzdem `features.*` und die
`actions` des Hosts in config.yml. `HANGAR_HELPER_ACTIONS=` (leer) schaltet alles ab. Auf
Agent-Hosts erlaubt der Helfer genau `AGENT_ACTIONS` (standardmäßig nichts).

### Ohne root

Dashboard- und Agent-Container starten nur kurz als root. In dieser Zeit übergeben sie `./data` an Benutzer 10001
(und erzeugen beim Agent das Zertifikat). Danach wechseln sie endgültig zu diesem Benutzer. `/`, `/proc` und `/sys`
sind weiter nur lesend eingebunden, damit Hangar Plattenbelegung und Messwerte lesen kann. Als normaler Benutzer
kommt Hangar aber nicht an `/etc/shadow`, `/root` und die `~/.ssh`-Ordner. Notausgang (nicht empfohlen):
`RUN_AS_ROOT=1` in der `.env`.

## Verbindungen und Tokens

- **Agents** sprechen HTTPS mit einem selbstsignierten Zertifikat. Es entsteht beim ersten Start in `./data/tls`.
- **Zertifikat merken (Trust on first use).** Beim ersten Kontakt merkt sich das Dashboard das Zertifikat jedes
  Agents, von Proxmox (bei `verify_ssl: false`), vom Sensor-Dienst und von Home Assistant, und zwar in
  `data/tls-pins.json`. Das funktioniert wie bei SSH-Host-Schlüsseln. Zeigt ein Gerät später ein anderes
  Zertifikat, schickt Hangar **nichts** mehr dorthin (kein Token) und meldet „zeigt ein anderes HTTPS-Zertifikat“.
  Nach einer Neuinstallation bestätigst du das neue Zertifikat im Assistenten unter *Selbsttest → Zertifikate*
  (dafür ist eine frische Anmeldung nötig).
- Eine `http://`-Agent-Adresse wird automatisch zu `https://`, wenn der Agent HTTPS spricht. Das prüft Hangar,
  ohne das Token zu senden.
- Anfragen mit Token folgen nie Weiterleitungen.
- Dienst-Checks („läuft Jellyfin?“) prüfen keine Zertifikate. Sie senden keine Geheimnisse und schauen nur, ob
  etwas antwortet.
- Über Tailscale ist ohnehin alles durch WireGuard verschlüsselt. Das bleibt die empfohlene Einrichtung.

## Agent über den Einrichtungsassistenten installieren

- Hangar kopiert per SSH den Agent-Code, das Agent-Token und ein eben erzeugtes Zertifikat nach `~/.hangar-agent-setup`
  des SSH-Benutzers (nur dieser Benutzer kann es lesen).
- Selbst ausgeführt wird das Skript nur, wenn dieser Benutzer root ist oder `sudo` ohne Passwort hat. Sonst führst du
  eine Zeile aus. Das Skript läuft dann **als root aus diesem Benutzerordner**: Wer das Benutzerkonto beherrscht,
  könnte es vorher verändern oder das Token lesen. Führe die Zeile zeitnah aus und nur auf Geräten, denen du traust.
- Der Ordner wird nach erfolgreicher Installation und beim Abbrechen gelöscht.
- Hangar akzeptiert nur das Zertifikat, das es selbst erzeugt hat. Bis der neue Agent damit antwortet, geht kein Token
  raus.
- Fehlt Docker, fragt das Skript, bevor es das offizielle Skript von get.docker.com ausführt.

## Proxmox über den Einrichtungsassistenten verbinden

„Automatisch verbinden“ führt per SSH als root `pveum` aus: Benutzer `hangar@pve` mit der Rolle `PVEAuditor` (nur
lesen) und ein neues API-Token. Das Secret liegt in `data/setup.json` (nur für Hangar lesbar) und geht nie an den
Browser. „Trennen“ entfernt es aus Hangar; das Token in Proxmox löschst du selbst.

## Anmeldung

- Ein Admin-Konto. Das Passwort ist mit scrypt gehasht, Anmeldeversuche sind begrenzt, die Sitzungs-Cookies sind
  signiert und HttpOnly. TOTP und Passkeys sind optional.
- Neustart, Herunterfahren, Terminal, Gerät mit Passwort hinzufügen, Agent installieren, Proxmox verbinden, Proxmox-Rechte und
  das Zurücksetzen von Zertifikaten verlangen eine Anmeldung aus den letzten 10 Minuten.
- Nutze HTTPS für das Dashboard selbst. Seit 0.2.22 geht das mit `HANGAR_TLS=1` (selbstsigniertes Zertifikat, die
  Cookies bekommen dann das Attribut `Secure`). `tailscale serve --bg <Port>` liefert stattdessen ein echtes Zertifikat.
  Über HTTP im Heimnetz kann jeder im selben Netz Passwort und Cookie mitlesen. Hangar warnt im Log davor.
- Der Helfer lässt sich auf bestimmte Container begrenzen: `HANGAR_HELPER_CONTAINERS` (Dashboard) und `AGENT_CONTAINERS`
  (Agent), kommagetrennt. Leer bleibt beim alten Verhalten.

## Sicherheitstest 0.2.22

Am 12. Dezember 2026 haben wir Hangar als Angreifer getestet, in einer isolierten Testumgebung: eine Dashboard-VM,
eine Agent-VM und eine Angreifer-VM in einem eigenen Netz ohne Verbindung zu echten Geräten, Debian, Hangar 0.2.21
vor den Korrekturen. Dieselben Szenarien wurden danach gegen die 0.2.22-Images erneut ausgeführt. Ergebnisse:

| Bereich | Was getestet wurde | Ergebnis |
|---|---|---|
| Zugriff ohne Anmeldung | jede API-Route; Pfad-Tricks (`//`, `/./`, `%2e%2e`, Groß-/Kleinschreibung); gefälschte Proxy-Header (`X-Forwarded-For`, `X-Real-IP`); Methoden-Überschreibung | überall 401, keine Umgehung |
| Erst-Einrichtung | Einrichtungscode nötig; falsche Codes | der Code steht nur im Server-Log; falscher Code 403; nach 5 Versuchen 429 |
| Anmeldung | wiederholt falsche Passwörter | 429 nach 5 Fehlversuchen; jeder Fehlversuch wird mit der Quell-IP protokolliert |
| Anfragen von fremden Seiten | ändernde Anfrage mit fremdem `Origin` | 403 |
| Browser-Schutz | Sicherheits-Header; Cookie-Attribute | strikte CSP, `frame-ancestors 'none'`, `X-Frame-Options: DENY`; Cookies `HttpOnly` und `SameSite=strict` |
| Angreifer im LAN (ARP-Spoofing) | Anmeldung über HTTP mitgeschnitten, danach Cookie wiederverwendet | **Passwort und Cookie lesbar; mit dem Cookie war man angemeldet.** Behoben: mit `HANGAR_TLS=1` wird nichts Lesbares mitgeschnitten |
| Ports | vollständiger Port-Scan der Dashboard- und Agent-VM | nur SSH, Dashboard, Agent und LLMNR (5355) |
| TLS des Agenten | `testssl` | nur TLS 1.2 und 1.3; kein Heartbleed, POODLE, SWEET32, FREAK, LOGJAM, Ticketbleed. CBC-Chiffren wurden angeboten (LUCKY13): entfernt |
| Agent-API | Anfragen ohne Token; jeder Aktions-Endpunkt; ein gestohlener Agent-Token | ohne Token 401; Aktionen standardmäßig 403; der Token liest nur Messwerte und Fähigkeiten. **Behoben:** API-Dokumentation war öffentlich; Upload-Größe war unbegrenzt |
| Agent-Zertifikat | ein gefälschter HTTPS-Agent, auf den das Dashboard per ARP-Spoofing umgeleitet wurde | das Dashboard hat das geänderte Zertifikat bemerkt und keinen Token gesendet. Funktioniert wie vorgesehen |
| SSH | Anmeldemethoden auf der Dashboard-VM | nur Public Key |
| Container-Rechte | Fähigkeiten des Dashboard-Benutzers; Zugriff auf Host-Dateien; Docker-Socket | effektive Fähigkeiten 0; `/etc/shadow` und `/root/.ssh` verweigert; kein Docker-Socket im Dashboard. Offen: für alle lesbare Host-Dateien sind über `/hostfs` lesbar |
| Helfer | Socket-Zugriff fremder Benutzer; geschützte Container; Strom und Updates; ungültige Namen; Stoppen eines ungeschützten Containers | **Behoben:** Socket war für alle beschreibbar (jetzt `0770`, Gruppe des Dashboards). Geschützte Container, Strom und Updates abgelehnt. Das Stoppen eines ungeschützten Containers war möglich: die optionale Erlaubnisliste begrenzt es jetzt |
| Abhängigkeiten | `pip-audit` gegen die gepinnten Anforderungen (12.12.2026) | keine bekannten Sicherheitslücken |
| Dateien | Rechte im Datenverzeichnis | Geheimnisse `0600`, gehören dem Dashboard-Benutzer |

**Nicht Teil dieses Tests** und deshalb noch offen:

- Die Benachrichtigungen aus 0.2.21: Anfragen des Servers an ntfy, Webhooks, SMTP und Ping-Ziele (z. B. an interne
  Adressen). Siehe Abschnitt unten.
- Der SSH-Einrichtungsablauf, bei dem der Assistent einen Agenten per SSH installiert.
- Konten mit mehr Rechten: im Lab gab es nur ein Admin-Konto.
- TOTP, Passkeys, die Proxmox-Verbindung und der Tailscale-Weg.
- Last- und Denial-of-Service-Tests.
- Das Docker-Image wurde im Lab offline gebaut. Es nutzte `python:3.13-slim` (Tag, ohne Digest) statt des gepinnten
  `python:3.12-slim`-Digests, weil die mitgebrachten Wheels für 3.13 gebaut waren. Die Python-Pakete stammen aus denselben
  gehashten Anforderungen. Der Produktions-Build wird mit dem originalen Dockerfile neu gemacht.

Nachvollziehen: `tests/test_hardening_0222.py` prüft die Korrekturen im Code. Die Angriffsschritte wurden von Hand
ausgeführt; die Lab-Umgebung ist nicht Teil dieses Repositorys.

## Sicherheitstest 0.2.24

Am 13. Dezember 2026 haben wir die Benachrichtigungen (ntfy, Webhook, SMTP, Ping-Ziele), die SSH-Einrichtung, TOTP,
Passkeys und den Tailscale-Pfad im selben isolierten Lab wie beim Test 0.2.22 getestet, gegen Hangar 0.2.23 vor der
Korrektur und erneut gegen 0.2.24 danach.

| Bereich | Was wir gemacht haben | Ergebnis |
|---|---|---|
| Benachrichtigungsziele (SSRF) | ntfy, Webhook und SMTP auf `127.0.0.1`, `localhost`, `::1` und die Cloud-Metadaten-Adresse `169.254.169.254` gerichtet (ein Mithör-Server auf der Dashboard-VM fing die Anfrage ab) | **Der Server hat die Anfrage geschickt.** Ein gespeicherter Webhook schickte danach jeden weiteren Alarm (auch den Hinweis „zu viele Fehlversuche“) an diese Adresse, bis er geändert wurde. Behoben: `notify.reject_internal_target()` weist Loopback- und Link-Local-Ziele für alle drei Kanäle zurück und löst dafür zuerst den Hostnamen auf; Adressen im eigenen Netz (`192.168.x`, `10.x`, ein eigener ntfy-/Webhook-Server) bleiben erlaubt, das ist ein echter Anwendungsfall |
| `/api/setup/alerts/test` (alter Einzel-ntfy-Test) | mit frei gewähltem Server und ohne frische Anmeldung aufgerufen | **Lief trotzdem.** Jeder andere Endpunkt, der Benachrichtigungen ändert oder testet, verlangte schon eine frische Anmeldung, dieser wurde übersehen. Behoben: verlangt sie jetzt auch, wie `/alerts` und `/notify` |
| Ping-Ziele als Netz-/Portscanner | Ziele auf beliebige interne Adressen gelegt | funktioniert wie vorgesehen (genau dafür ist die Funktion da: Geräte im eigenen Netz beobachten), braucht schon eine frische Anmeldung zum Anlegen |
| Sperre nach Fehlversuchen | 6 falsche Passwörter hintereinander | 429 nach dem 5., wie beim Test 0.2.22 |
| Last | 200 gleichzeitige Anfragen an einen Lese-Endpunkt | in unter einer Sekunde beantwortet, keine Fehler, kein Absturz |
| SSH-Einrichtung (Code-Durchsicht, dieses Mal nicht live angegriffen) | `app/onboard.py` und `app/terminal.py` durchgesehen: Schlüsselerzeugung, TOFU-Host-Key-Pinning, die eigene Prüfung des WebSocket-Terminals (die allgemeine Middleware gilt dort nicht) | kein Injection-Risiko (nutzt `asyncssh`, nie eine Shell); das Design wirkt solide, aber dieser Durchgang hat keinen echten Angriff darauf gefahren (z. B. einen feindlichen SSH-Server während der Einrichtung) |
| TOTP, Passkeys, Tailscale (Code-Durchsicht, dieses Mal nicht live angegriffen) | `app/auth.py` durchgesehen (Passwort-Hashing, TOTP-Zeitfenster und Wiederverwendungsschutz, WebAuthn-Origin-/RP-ID-Prüfung, Bestätigung und Sperre) sowie den Tailscale-Status-Code (`app/setup.py`) | es wird keiner Kopfzeile eine Identität abgenommen (kein „Tailscale-User”-artiger Header), also nichts, was ein Nachbar im LAN fälschen könnte; alles, was einen Passkey, TOTP-Einrichtung oder eine Regeländerung braucht, verlangte schon eine frische Anmeldung. Noch kein echter Angriff (ein echtes TOTP-Zeitfenster brute-forcen, ein nachgebauter Passkey-Authenticator, MITM während der Erstkopplung) |

**Noch nicht erfasst**, also als offen behandeln:

- Ein echter Angriff auf SSH-Einrichtung, TOTP und Passkeys (bisher nur Code-Durchsicht, siehe oben).
- Konten mit mehr Rechten: im Lab gibt es weiterhin nur ein Admin-Konto.
- Die Proxmox-Verbindung.
- Weiterleitungen oder langsame/feindliche Server auf der Webhook-/ntfy-/SMTP-Seite (die Anfrage wird trotzdem
  geschickt; ein Server, der hängen bleibt oder auf eine andere interne Adresse weiterleitet, wurde nicht ausprobiert).

Zum Nachvollziehen: `tests/test_hardening_pentest.py` und `tests/test_notify.py` decken die Korrekturen im Code ab.
Die Angriffsschritte liefen von Hand gegen das Lab; der Lab-Aufbau ist nicht Teil dieses Repos.

## Sicherheitstest 0.3.0

Am 13. Dezember 2026 hat ein zweiter Durchgang (anderes Modell, dasselbe isolierte Lab) die Bereiche, die 0.2.24 nur
per Code-Durchsicht geprüft hatte — SSH-Einrichtung, TOTP, Passkeys, Tailscale — plus die Agent-/Host-Grenze und
Last **live angegriffen**, gegen Hangar 0.2.24 vor der Korrektur und erneut gegen 0.3.0 danach.

| Bereich | Was wir getan haben | Ergebnis |
|---|---|---|
| Anmelde-Sperre hinter einem Proxy (`X-Forwarded-For`) | hinter einem Reverse-Proxy / `tailscale serve` (der direkte Absender ist dann Loopback) Fehllogins geschickt und dabei den **ersten `X-Forwarded-For`-Wert rotiert** | **Die Sperre pro Absender ließ sich umgehen** — 10+ Fehllogins am Stück, kein 429. Der Pro-IP-Zähler hing am ersten `X-Forwarded-For`-Eintrag, den der Client selbst setzen kann; vertrauenswürdig ist nur der vom Proxy angehängte. Der globale Deckel (20 Fehlversuche über alle Absender / 5 min) stoppte die eigentliche Brute-Force weiterhin. Behoben: `_client()` nimmt jetzt den **letzten** Eintrag statt des ersten (`app/auth.py`); live nachgeprüft (sperrt wieder bei 5). Ein direkter LAN-Angreifer war nie betroffen — `X-Forwarded-For` zählt nur, wenn der Absender Loopback oder in `TRUSTED_PROXIES` ist |
| TOTP (live) | TOTP am Konto aktiviert, dann den gerade benutzten 6-stelligen Code beim Login erneut gesendet, Falschcodes probiert | Replay **abgelehnt** („Code falsch oder abgelaufen" — die Zähler-Sperre greift), ein frischer Code meldet an, Falschcodes geben 401 und zählen auf die Sperre |
| Passkeys (live) | WebAuthn-Register/Login gegen eine nackte IP und mit gefälschtem `Host`/`Origin` gestartet | Login/Registrierung über eine IP wird **abgelehnt** (braucht HTTPS mit Hostnamen); die RP-ID folgt dem geprüften `Origin`==`Host`, ein Passkey lässt sich also nicht unter einer anderen Herkunft wiederverwenden und eine nackte IP kann keine Zeremonie starten |
| SSH-Einrichtung (live + Review) | Erstkontakt-Host-Key-Ablauf und die festen Installationsskripte geprüft | TOFU wie bei OpenSSH: der **erste** Connect akzeptiert jeden Host-Key, ein MITM genau beim ersten Koppeln (während das einmalige Geräte-Passwort benutzt wird) könnte dieses Passwort abgreifen — dem TOFU-Prinzip inhärent, dokumentiert, kein Code-Fehler. Befehle nutzen feste Skripte mit per Regex/`SAFE_PATH` geprüfter Einsetzung über `asyncssh` (nie eine Shell): keine Injection |
| Agent-/Host-Übernahme | Agent-Endpunkte ohne/mit falschem Token angesprochen; geprüft, was ein **gestohlenes** Agent-Token erlaubt | jede Agent-Route verlangt das Token (`hmac.compare_digest`); `power`/`containers`/`updates` hängen je an `AGENT_ACTIONS`; der Root-Helfer ist auf eine Container-Erlaubnisliste begrenzt und legt selbst mit `updates` nur **denselben** Container mit **eigener** Konfiguration und eigenem Image neu an (Digest-gepinnte übersprungen) — kein Weg vom Token zu beliebigem Host-Code. Das TOFU-Cert-Pinning des Dashboards **wies live ein geändertes Agent-Zertifikat ab** (kein Token an das neue Zertifikat). Pro-Agent-Tokens sind HMAC-abgeleitet, ein übernommener Agent erreicht keinen anderen |
| Tailscale | geprüft, woher die Tailnet-Identität kommt | nur vom **lokalen** `tailscaled` (CLI oder Unix-Socket), nie aus einem Netzwerk-Header — ein LAN-/Tailnet-Nachbar kann keinen falschen Peer unterschieben und keinen „Tailscale-User"-Header fälschen |
| Last | 50 und 150 parallele Verbindungen für 25 s / 15 s | **0 Fehler**, kein 5xx, kein Crash; Durchsatz-Deckel ~210 req/s (ein Worker + TLS pro Verbindung), Latenz degradiert graceful (p99 ≈ 0,37 s bei 50, ≈ 1,2 s bei 150); Speicher stabil (~150 → ~200 MiB von 2 GiB, kein Leck) |

**Weiterhin offen**, also als ungeprüft behandeln:

- Konten mit mehr Rechten / mehrere Benutzer: im Lab gibt es weiter nur ein Admin-Konto.
- Ein echter MITM genau beim ersten SSH-Koppeln (das TOFU-Fenster oben) wurde durchdacht, nicht ausgeführt.
- Die Proxmox-Verbindung und Weiterleitungen/langsame feindliche Server auf der Webhook-/ntfy-/SMTP-Seite (unverändert zu 0.2.24).

Nachstellen: `tests/test_auth.py` deckt die `X-Forwarded-For`-Korrektur und die TOTP-Replay-Sperre im Code ab. Die
Live-Schritte liefen von Hand gegen das Lab; der Lab-Aufbau ist nicht Teil dieses Repos.

## Benachrichtigungen

Was die Funktion kann, damit du das Risiko einschätzen kannst:

- Wer die Benachrichtigungs-Einstellungen speichern kann (frische Anmeldung nötig), lässt Hangar HTTP-Anfragen an
  jede Adresse außerhalb des eigenen Rechners schicken (ntfy, Webhook), sich mit jedem SMTP-Server außerhalb des
  eigenen Rechners verbinden und beliebige Rechner anpingen oder per TCP ansprechen, von dem Rechner aus, auf dem
  Hangar läuft. Loopback- und Link-Local-Adressen (auch die Cloud-Metadaten-Adresse `169.254.169.254`) weist Hangar
  seit der Korrektur in 0.2.24 (siehe oben) zurück; alles andere, auch Adressen im eigenen Netz, bleibt bewusst
  erlaubt (ein selbst betriebener ntfy- oder Webhook-Server ist ein echter Fall). Schütze die Anmeldung wie die
  übrigen Admin-Funktionen.
- Fehlertexte eines fehlgeschlagenen Tests (z. B. „Verbindung abgelehnt“) erscheinen im Dashboard und können
  verraten, ob eine Adresse erreichbar ist.
- Tokens, SMTP-Passwörter und Themen liegen **im Klartext** in `data/setup.json` (Dateirechte 0600, wie der
  SSH-Schlüssel). Der Browser bekommt sie nie zurück, nur „gesetzt: ja/nein” und bei Tokens die letzten 4 Zeichen.
- *Test senden* geht mit einer normalen Sitzung (es schickt nur eine feste Testnachricht an schon gespeicherte
  Kanäle) und hat keine Begrenzung der Häufigkeit. Der alte Einzel-Test (`/api/setup/alerts/test`) braucht jetzt
  eine frische Anmeldung, wie alles andere, das das Ziel frei wählt.
- Pings laufen über einen unprivilegierten ICMP-Socket (kein root, keine zusätzliche Berechtigung), mit TCP als Rückfall.
- Die Erkennung eingehender Pings liest nur einen Zähler aus `/proc/net/snmp`. Es werden keine Pakete mitgeschnitten.
- Noch nicht gegen Angriffe getestet: Missbrauch über Weiterleitungen oder sehr langsame Server bei Webhook/ntfy
  und der SMTP-Dialog mit feindlichen Servern.

Brauchst du die Funktionen nicht, trage keine Kanäle und keine Ping-Ziele ein. Hattest du vor 0.2.24 schon einen
Webhook, ein ntfy-Thema oder ein SMTP-Konto eingerichtet, zeigte das nicht auf deinen eigenen Rechner (an diesem Teil
der Einstellung ändert sich nichts), außer du hattest selbst bewusst eine Loopback-Adresse eingetragen.

## Grenzen, ehrlich gesagt

- **Hangar ist ein lohnendes Ziel.** Wer das Dashboard übernimmt, bekommt seinen SSH-Terminal-Schlüssel
  (`data/ssh`). Damit kommt er auf jeden Rechner, auf dem du den Schlüssel eingetragen hast. Trag ihn wo
  möglich für einen normalen Benutzer mit sudo ein statt für `root`, und nur dort, wo du das Terminal wirklich
  willst.
- **Ein Agent-Token für alle Agents.** Wird ein Agent-Host übernommen, steht in seiner `.env` das Token, das auch
  die anderen Agents akzeptieren. Eigene Tokens pro Host sind geplant.
- Das Proxmox-Token darf VMs starten, stoppen und neu starten, sobald du „Rechte einrichten“ ausgeführt hast.
- Dem ersten Kontakt wird vertraut (TOFU), außer bei Agents aus dem Assistenten. Füge Geräte hinzu, während du in
  deinem eigenen Netz oder Tailnet bist.
- Das Dashboard läuft mit `network_mode: host` (Wake-on-LAN, echte Client-IPs) und `pid: host` (Werte pro
  Container). Beides wird für Funktionen gebraucht. Ein Angreifer sieht dadurch mehr, wird aber nicht root.
- Lass Port 8080 (oder deinen) und 8765 im LAN oder Tailnet. Leite sie nie am Router nach außen weiter.
- Geheimnisse liegen in `.env` und `data/` (auch ein im Assistenten verbundenes Proxmox-Token). Beides ignoriert git. Sichere `data/` (Login, Verlauf, SSH-Schlüssel,
  Zertifikate).

## Suche nach Weboberflächen (Netzwerk-Tab)

Für die `IP:Port`-Links lesen Dashboard und Agent die lauschenden TCP-Ports des Hosts und rufen jeden **nur auf
demselben Host** anonym mit `GET /` auf (einige bekannte Nicht-Web-Ports werden ausgelassen; bei diesem Selbstaufruf
wird das Zertifikat nicht geprüft, es wird nichts Vertrauliches gesendet). Bei Containern im Host-Netz schlägt der
Helfer die im Image angegebenen Portnummern nach und gibt nur diese Zahlen weiter.

## App-Sperre und Bestätigungen

Die Regeln setzt der Server durch. Die App-Sperre ist ein signiertes Cookie, das abläuft, wenn die App 1–60 Minuten
nicht offen war; ohne gibt es keine Daten. Entsperren zählt nicht als Bestätigung einer Aktion. Regeln, Zwei-Faktor
und Passkeys zu ändern verlangt immer Passkey oder Passwort mit Code (ein Code allein reicht nicht). Bei „nur Passkey“
bleibt für die App-Sperre Passwort mit Code als Rückweg. Das Widget-Token ist nicht betroffen (nur Lesen).

## Erstes Konto und Zertifikate

- Das erste Konto braucht den Setup-Code aus dem Container-Log (`docker logs hangar | grep Setup-Code`) und aus
  `install.sh`. Wer nur zuerst den Port erreicht, wird nicht Admin.
- Das Agent-Token geht nur an einen https-Agent, dessen Zertifikat-Fingerabdruck du bestätigt hast (oder der schon
  gemerkt ist). Agents, SSH-Benutzer und Adressen anlegen oder ändern braucht frische Anmeldung. Das gilt auch, wenn
  du im Einrichtungsassistenten Steuerfunktionen einschaltest oder den SSH-Benutzer änderst.
- Terminal-Sitzungen enden bei Abmelden, Passwortwechsel und „überall abmelden“.
- Abmelden gilt auch nach einem Neustart: Abgemeldete Sitzungen stehen in `data/auth.json` (als SHA-256-Hash, nicht
  das Cookie selbst), bis sie ohnehin abgelaufen wären.
- Agent-Updates sind vom Dashboard mit Ed25519 signiert; der Agent merkt sich den Schlüssel beim ersten angenommenen
  Update (oder vorab per `UPDATE_PUBKEY` in der `.env`). Das Agent-Token allein reicht nicht mehr, um Code einzuschleusen.
  Agents aus dem Einrichtungsassistenten bekommen `UPDATE_PUBKEY` von Anfang an. Bei Agents, die du von Hand
  einrichtest, trägst du es selbst ein (siehe README). Sonst bestimmt das erste Update, welchem Schlüssel vertraut wird.

## Anfragen von anderen Seiten

Das Sitzungs-Cookie ist `SameSite=Strict`, das hält aber nur fremde *Sites* fern. Andere Dienste auf derselben IP
(anderer Port) oder unter derselben Domain (`jellyfin.example.de` neben `hangar.example.de`) zählen als dieselbe Site
und bekämen das Cookie mitgeschickt. Hangar nimmt ändernde Anfragen (alles außer `GET`/`HEAD`/`OPTIONS`) deshalb nur
von der eigenen Seite an: Browser, die `Sec-Fetch-Site` senden, müssen `same-origin` melden, ältere müssen einen
`Origin` senden, der zum `Host` passt. Alles andere wird mit 403 abgewiesen. Programme, die keine Browser sind
(Skripte, Widgets), senden keinen dieser Header und brauchen weiterhin ein gültiges Cookie oder Token.

## Agent-Updates schicken Code

„Agent aktualisieren“ sendet den `app/`-Ordner des Dashboards an den Agent (`POST /agent/update`, Token, HTTPS mit dem
gemerkten Zertifikat). Der Agent legt ihn in `/data/app-update` ab und startet damit neu. Wer Agent-Token und
`AGENT_ACTIONS=updates` hat, kann also auf dem Agent-Host Code als unprivilegierter Benutzer ausführen (kein root, kein
Docker-Socket). Standardmäßig ist das aus, es verlangt eine frische Anmeldung im Dashboard, der Agent nimmt nur einen
reinen `app/`-Baum mit neuerer Version an, fällt auf das Image zurück, wenn der neue Code sich nicht importieren lässt,
und aktualisiert nie den Helfer.

