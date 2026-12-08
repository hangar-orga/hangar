// Einrichtungsassistent: erscheint beim allerersten Start (noch kein Konto) und lässt sich über die Einstellungen
// jederzeit wieder öffnen. 6 Schritte: Sicherheit, Selbsttest, Geräte, Fähigkeiten, Benachrichtigungen, App.
// Braucht app.js (t, icon, esc, api, status, toast, elevated, passkey…, loadAuthState, start/stop).

Object.assign(I18N.de, {
  wzTitle: "Einrichtung", wzStepOf: "Schritt {a} von {b}", wzNext: "Weiter", wzBack: "Zurück", wzSkip: "Überspringen",
  wzLater: "Später", wzDone: "Fertig", wzClose: "Assistent schließen", wzOpen: "Einrichtungsassistent öffnen",
  wzOpenText: "Selbsttest, Geräte hinzufügen, Benachrichtigungen und App-Installation.", wzSetupRow: "Einrichtung",
  wzS1: "Sicherheit", wzS2: "Selbsttest", wzS3: "Geräte", wzS4: "Fähigkeiten", wzS5: "Benachrichtigungen", wzS6: "App",
  wzS1Title: "Sicherheit & Anmeldung", wzS2Title: "Was kann dieser Host?", wzS3Title: "Geräte hinzufügen",
  wzS4Title: "Fähigkeiten der Geräte", wzS5Title: "Push-Nachrichten (ntfy)", wzS6Title: "Hangar aufs Handy",
  wzWelcome: "Willkommen bei Hangar! In ein paar Minuten ist dein Homelab startklar. Zuerst das Admin-Konto.",
  wzAccountDone: "Konto {user} ist angelegt und du bist angemeldet.", wzOptional: "Optional, geht auch später in den Einstellungen.",
  wzTotpOn: "Authenticator-App ist eingerichtet.", wzPasskeyCount: "{n} Passkey(s) gespeichert.",
  wzPasskeyText: "Mit Face ID, Touch ID oder Fingerabdruck anmelden – ohne Passwort.",
  wzHostInfo: "Hangar läuft auf {host}", wzInContainer: "im Container", wzRerun: "Erneut prüfen", wzChecking: "Prüfe …",
  wzChecksIntro: "Grün heißt: funktioniert auf diesem Host. Graue Funktionen blendet Hangar im Dashboard aus, statt Fehler zu zeigen.",
  wzFeatures: "Steuerfunktionen einschalten", wzFeaturesText: "Alles ist zunächst aus. Schalte nur ein, was du brauchst.",
  wzLocked: "in config.yml festgelegt", wzHostName: "Name dieses Hosts im Dashboard",
  f_container_actions: "Container starten, stoppen, neu starten", f_wol: "Wake-on-LAN (andere Geräte aufwecken)",
  f_power_actions: "Neustart und Herunterfahren", f_terminal: "SSH-Terminal im Browser",
  f_power_actions_hint: "Gilt für diesen Host und für Geräte, bei denen die SSH-Prüfung es erlaubt. Verlangt immer eine erneute Anmeldung.",
  f_terminal_hint: "Für dieses Gerät selbst: Benutzer, mit dem Hangar sich per SSH anmeldet.",
  wzNotHere: "geht hier nicht",
  ck_smart: "SMART-Werte", ck_fans: "Lüftersteuerung", ck_wol: "Wake-on-LAN senden", ck_nic_wol: "Wake-on-LAN dieser Netzwerkkarte",
  ck_docker: "Docker", ck_power: "Neustart / Herunterfahren", ck_tailscale: "Tailscale", ck_scan: "Netzwerk-Scan",
  sshUser: "SSH-Benutzer", sshPort: "Port", sshPass: "Passwort (nur einmal, wird nicht gespeichert)",
  sshPassHint: "Mit dem Passwort trägt Hangar einmalig seinen eigenen SSH-Schlüssel ein. Danach meldet es sich nur noch mit dem Schlüssel an.",
  sshKeySelf: "Schlüssel lieber selbst eintragen", sshKeyCmd: "Diesen Befehl einmal auf dem Gerät ausführen:",
  ts: "Tailscale", scan: "Netzwerk-Scan", manual: "Manuell",
  tsLoading: "Frage Tailscale …", tsOff: "Tailscale läuft hier nicht", tsOffText: "Kein Problem – du kannst Geräte auch per Scan oder von Hand hinzufügen. So bindest du Tailscale ein:",
  tsStep1: "Am einfachsten im Hangar-Ordner ./install.sh erneut starten – es bietet Tailscale an. Oder von Hand:", tsStep2: "Hangar sieht das Tailnet über den Socket (ist in docker-compose.yml eingebunden). Danach „Neu laden“.",
  tsReload: "Neu laden", tsDevices: "{n} Geräte im Tailnet {net}", tsSelf: "dieser Host", tsAdded: "hinzugefügt", take: "Übernehmen",
  lastSeen: "zuletzt {when}", scanBtn: "Lokales Netzwerk scannen", scanRunning: "Durchsuche {nets} … (dauert ein paar Sekunden)",
  scanText: "Hangar fragt jede Adresse im Heimnetz kurz an (typische Ports und ARP-Tabelle). Kein Root nötig. Manche Router oder Virenscanner melden so etwas – deshalb nur auf Knopfdruck.",
  scanFound: "{n} Geräte in {nets} ({s} s)", scanNone: "Nichts gefunden.", scanNoNet: "Kein lokales Netz (IPv4 mit Standardroute) gefunden – Geräte bitte über Tailscale oder manuell hinzufügen.", scanBridge: "Hinweis: Hangar läuft nicht im Host-Netz – der Scan sieht nur das Docker-Netz.",
  hint_proxmox: "Proxmox", "hint_hangar-agent": "Hangar-Agent", "hint_raspberry-pi": "Raspberry Pi",
  devName: "Name", devAddress: "IP-Adresse oder Hostname", devMac: "MAC-Adresse (für Wake-on-LAN)", devAgent: "Hangar-Agent (optional)",
  devAgentHint: "Nur wenn auf dem Gerät ein Hangar-Agent läuft, z. B. https://192.168.1.20:8765 – dann gibt es CPU, RAM und Container. Das Zertifikat des Agents merkt sich Hangar beim ersten Kontakt.",
  tlsTitle: "Zertifikate", tlsText: "Hangar merkt sich beim ersten Kontakt das HTTPS-Zertifikat jedes Geräts (wie SSH) und schickt Tokens nur an genau dieses Gerät. Hast du ein Gerät neu installiert, bestätige sein neues Zertifikat hier.",
  tlsForget: "Neu bestätigen", tlsConfirm: "Zertifikat von {key} vergessen? Beim nächsten Kontakt merkt sich Hangar das Zertifikat, das das Gerät dann zeigt. Mach das nur, wenn du das Gerät neu installiert hast.",
  tlsForgotten: "Vergessen – wird beim nächsten Kontakt neu gemerkt.",
  devAdvanced: "Erweitert", devAdd: "Hinzufügen und prüfen", devAdding: "Füge hinzu und prüfe …", devAdded: "{name} hinzugefügt.",
  devList: "Hinzugefügt", devNone: "Noch keine Geräte. Du kannst diesen Schritt auch überspringen.", devRemove: "Entfernen",
  devRemoveAsk: "{name} entfernen?", keyInstalled: "Schlüssel eingetragen.", keyFailed: "Schlüssel nicht eingetragen: {err}",
  devFormTitle: "Gerät", devFromTs: "aus Tailscale", devFromScan: "aus dem Scan",
  ckAll: "Alle prüfen", ckDevice: "Prüfen", ckNone: "Keine Geräte zum Prüfen. Geräte kannst du jederzeit über die Einstellungen hinzufügen.",
  ckActive: "Im Dashboard aktiv: {list}", ckNothing: "Im Dashboard: nur Status", ckFromConfig: "aus config.yml",
  ckAction_wake: "Aufwecken", ckAction_power: "Neustart/Aus", ckAction_terminal: "Terminal", ckAction_stats: "CPU/RAM/Container",
  ckReach: "Erreichbar", ckSsh: "SSH", ckAgent: "Agent", ckMac: "MAC", ckMacMissing: "unbekannt – für Wake-on-LAN von Hand eintragen",
  ntfyText: "Hangar meldet Ausfälle, volle Platten, Hitze und mehr per Push. Dafür die kostenlose App ntfy (iPhone/Android) installieren und dort dasselbe Thema abonnieren.",
  ntfyServer: "ntfy-Server", ntfyTopic: "Thema", ntfyRandom: "Zufällig", ntfyTopicHint: "Das Thema ist wie ein Passwort: Wer es kennt, liest mit. Lang und zufällig wählen.",
  ntfyTest: "Test-Benachrichtigung senden", ntfySent: "Gesendet – kommt sie auf dem Handy an?", ntfyLocked: "Benachrichtigungen sind in config.yml eingerichtet.",
  ntfySubscribe: "In der ntfy-App: + → Thema abonnieren → {topic}", ntfyOpen: "Im Browser öffnen",
  ntfySaved: "Gespeichert.", ntfyOff: "Ohne Thema bleiben Push-Nachrichten aus.",
  pwaText: "Als App auf dem Homebildschirm startet Hangar im Vollbild – ohne Browser-Leisten.",
  pwaIos: "iPhone & iPad (Safari)", pwaAndroid: "Android (Chrome)",
  pwaIos1: "Hangar in Safari öffnen.", pwaIos2: "Unten auf das Teilen-Symbol tippen.", pwaIos3: "„Zum Home-Bildschirm“ wählen, dann „Hinzufügen“.",
  pwaAnd1: "Hangar in Chrome öffnen.", pwaAnd2: "Oben rechts auf das Drei-Punkte-Menü tippen.", pwaAnd3: "„App installieren“ oder „Zum Startbildschirm hinzufügen“ wählen.",
  pwaHttps: "Android installiert eine echte App nur über HTTPS (z. B. „tailscale serve“). Über http entsteht ein Lesezeichen-Icon.",
  pwaInstallNow: "Jetzt installieren", pwaStandalone: "Hangar läuft schon als App.", pwaHelp: "App auf den Homebildschirm", pwaHelpText: "Anleitung für iPhone und Android.",
  wzFinished: "Fertig! Viel Spaß mit Hangar.", show_: "Anleitung",
  cap_smart_container: "smartctl gibt es im Container nicht. SMART liefert der Sensor-Dienst direkt auf dem Host (sensors/install.sh).",
  cap_smart_missing: "smartctl ist nicht installiert (Paket smartmontools).", cap_smart_nodisks: "smartctl findet keine Laufwerke.",
  cap_smart_noperm: "Keine Rechte auf die Laufwerke (root nötig).", cap_smart_ok: "{n} Laufwerk(e) lesbar.",
  cap_fans_ctrl: "{n} Lüfter steuerbar ({chips}).", cap_fans_readonly: "{n} Lüfter erkannt ({chips}), aber nur lesbar: /sys ist im Container schreibgeschützt.",
  cap_fans_speed: "Drehzahl von {n} Lüfter(n) lesbar, keine Steuerung.", cap_fans_firmware: "Der Lüfter wird vom System selbst geregelt.",
  cap_fans_none: "Keine Lüfter-Sensoren gefunden.",
  cap_wol_ok: "Magic Packets gehen ins Heimnetz (Broadcast {bcast}).", cap_wol_bridge: "Container läuft nicht im Host-Netz (network_mode: host fehlt).",
  cap_wol_nolan: "Kein Heimnetz gefunden.", cap_wol_error: "Senden nicht möglich: {err}",
  cap_nicwol_on: "Wake-on-LAN ist auf {nic} aktiv.", cap_nicwol_off: "{nic} kann Wake-on-LAN, es ist aber aus (sudo ethtool -s {nic} wol g).",
  cap_nicwol_nosupport: "{nic} unterstützt kein Wake-on-LAN.", cap_nicwol_perm: "Für {nic} im Container nicht lesbar (bräuchte NET_ADMIN). Nur wichtig, wenn dieser Host selbst aufgeweckt werden soll.",
  cap_nicwol_bridge: "Im Container ohne Host-Netz nicht prüfbar.", cap_nicwol_noiface: "Keine Netzwerkkarte mit Standardroute gefunden.",
  cap_docker_ok: "Docker {version} erreichbar.", cap_docker_nosocket: "Docker-Socket ist nicht eingebunden.",
  cap_docker_perm: "Keine Rechte auf den Docker-Socket.", cap_docker_error: "Docker antwortet nicht: {err}",
  cap_power_ok: "Neustart und Herunterfahren über systemd möglich.", cap_power_pidhost: "Container läuft ohne pid: host.",
  cap_power_nosystemd: "Kein systemd als PID 1 – Neustart nicht möglich.",
  cap_ts_ok: "Tailscale läuft ({n} weitere Geräte).", cap_ts_stopped: "Tailscale ist installiert, aber nicht verbunden ({state}).",
  cap_ts_missing: "Tailscale nicht gefunden (optional).",
  cap_scan_ok: "Scan möglich ({nets}).", cap_scan_bridge: "Container läuft nicht im Host-Netz: der Scan sieht nur das Docker-Netz.",
  cap_scan_nolan: "Kein Heimnetz gefunden.", cap_error: "Prüfung fehlgeschlagen: {err}",
  cap_rwol_on: "Wake-on-LAN ist auf {nic} aktiv.", cap_rwol_off: "{nic} kann Wake-on-LAN, es ist aber aus. Einschalten: sudo ethtool -s {nic} wol g",
  cap_rwol_nosupport: "{nic} unterstützt kein Wake-on-LAN (WLAN oder virtuelle Karte?).",
  cap_rwol_noethtool: "ethtool fehlt – Status unbekannt (Paket „ethtool“ installieren).", cap_rwol_perm: "ethtool braucht root – Status unbekannt.",
  cap_rsmart_ok: "SMART lesbar.", cap_rsmart_sudo: "SMART lesbar (über sudo).", cap_rsmart_noperm: "smartctl ist da, aber keine Rechte (root/sudo nötig).",
  cap_rsmart_nodisks: "Keine Laufwerke gefunden.", cap_rsmart_missing: "smartctl fehlt (Paket „smartmontools“ installieren).",
  cap_rfans_ctrl: "{n} Lüfter steuerbar.", cap_rfans_read: "{n} Lüfter-Sensor(en), keine Steuerrechte.", cap_rfans_none: "Keine Lüfter-Sensoren.",
  cap_rpower_root: "Neustart/Herunterfahren möglich (root).", cap_rpower_sudo: "Neustart/Herunterfahren möglich (sudo).",
  cap_rpower_noperm: "{user} darf nicht neu starten (sudo ohne Passwort nötig).", cap_rpower_nosystemd: "Kein systemctl gefunden.",
  cap_rdocker_ok: "Docker nutzbar.", cap_rdocker_sudo: "Docker nutzbar (über sudo).", cap_rdocker_perm: "Docker ist da, aber keine Rechte.",
  cap_rdocker_missing: "Kein Docker.",
  cap_ssh_ok: "Anmeldung als {user} klappt.", cap_ssh_denied: "Hangars Schlüssel ist noch nicht eingetragen.",
  cap_ssh_unreachable: "Nicht erreichbar: {err}", cap_ssh_hostkey: "Host-Schlüssel hat sich geändert! (Terminal → Schlüssel vergessen)",
  cap_ssh_none: "Kein SSH-Zugang angegeben – nur Status und Wake-on-LAN.",
  cap_agent_ok: "Agent antwortet.", cap_agent_old: "Agent ist älter und kennt die Prüfung noch nicht – bitte aktualisieren.",
  cap_agent_auth: "Agent lehnt das Token ab (AGENT_TOKEN prüfen).", cap_agent_plain: "Agent antwortet, aber unverschlüsselt (http) im Heimnetz – das Token kann mitgelesen werden. Agent aktualisieren (spricht dann HTTPS) oder über Tailscale verbinden.", cap_agent_unreachable: "Agent nicht erreichbar.",
  cap_reach_ok: "Antwortet ({ms} ms).", cap_reach_off: "Antwortet nicht.", cap_not_checked: "Nicht geprüft.",
});
Object.assign(I18N.en, {
  wzTitle: "Setup", wzStepOf: "Step {a} of {b}", wzNext: "Next", wzBack: "Back", wzSkip: "Skip",
  wzLater: "Later", wzDone: "Done", wzClose: "Close setup", wzOpen: "Open setup assistant",
  wzOpenText: "Self-test, add devices, notifications and app installation.", wzSetupRow: "Setup",
  wzS1: "Security", wzS2: "Self-test", wzS3: "Devices", wzS4: "Capabilities", wzS5: "Notifications", wzS6: "App",
  wzS1Title: "Security & sign-in", wzS2Title: "What can this host do?", wzS3Title: "Add devices",
  wzS4Title: "Device capabilities", wzS5Title: "Push notifications (ntfy)", wzS6Title: "Hangar on your phone",
  wzWelcome: "Welcome to Hangar! Your homelab is ready in a few minutes. First, the admin account.",
  wzAccountDone: "Account {user} is created and you are signed in.", wzOptional: "Optional, can also be done later in Settings.",
  wzTotpOn: "Authenticator app is set up.", wzPasskeyCount: "{n} passkey(s) saved.",
  wzPasskeyText: "Sign in with Face ID, Touch ID or fingerprint – no password.",
  wzHostInfo: "Hangar runs on {host}", wzInContainer: "in a container", wzRerun: "Check again", wzChecking: "Checking …",
  wzChecksIntro: "Green means: works on this host. Hangar hides grey features in the dashboard instead of showing errors.",
  wzFeatures: "Turn on control features", wzFeaturesText: "Everything starts off. Only turn on what you need.",
  wzLocked: "set in config.yml", wzHostName: "Name of this host in the dashboard",
  f_container_actions: "Start, stop, restart containers", f_wol: "Wake-on-LAN (wake other devices)",
  f_power_actions: "Restart and shut down", f_terminal: "SSH terminal in the browser",
  f_power_actions_hint: "Applies to this host and to devices where the SSH check allows it. Always asks you to sign in again.",
  f_terminal_hint: "For this machine itself: the user Hangar signs in as via SSH.",
  wzNotHere: "not possible here",
  ck_smart: "SMART values", ck_fans: "Fan control", ck_wol: "Send Wake-on-LAN", ck_nic_wol: "Wake-on-LAN of this network card",
  ck_docker: "Docker", ck_power: "Restart / shut down", ck_tailscale: "Tailscale", ck_scan: "Network scan",
  sshUser: "SSH user", sshPort: "Port", sshPass: "Password (only once, not stored)",
  sshPassHint: "With the password Hangar adds its own SSH key once. After that it only signs in with the key.",
  sshKeySelf: "Add the key yourself instead", sshKeyCmd: "Run this command once on the device:",
  ts: "Tailscale", scan: "Network scan", manual: "Manual",
  tsLoading: "Asking Tailscale …", tsOff: "Tailscale is not running here", tsOffText: "No problem – you can add devices via scan or manually. To connect Tailscale:",
  tsStep1: "Easiest: run ./install.sh again in the Hangar folder - it offers Tailscale. Or by hand:", tsStep2: "Hangar sees the tailnet through the socket (mounted in docker-compose.yml). Then “Reload”.",
  tsReload: "Reload", tsDevices: "{n} devices in tailnet {net}", tsSelf: "this host", tsAdded: "added", take: "Use",
  lastSeen: "last seen {when}", scanBtn: "Scan local network", scanRunning: "Scanning {nets} … (takes a few seconds)",
  scanText: "Hangar briefly contacts every address in your LAN (common ports and the ARP table). No root needed. Some routers or virus scanners report this – so only on request.",
  scanFound: "{n} devices in {nets} ({s} s)", scanNone: "Nothing found.", scanNoNet: "No local network (IPv4 with a default route) found – please add devices via Tailscale or manually.", scanBridge: "Note: Hangar does not run in the host network – the scan only sees the Docker network.",
  hint_proxmox: "Proxmox", "hint_hangar-agent": "Hangar agent", "hint_raspberry-pi": "Raspberry Pi",
  devName: "Name", devAddress: "IP address or hostname", devMac: "MAC address (for Wake-on-LAN)", devAgent: "Hangar agent (optional)",
  devAgentHint: "Only if a Hangar agent runs on the device, e.g. https://192.168.1.20:8765 – then you get CPU, RAM and containers. Hangar remembers the agent's certificate on first contact.",
  tlsTitle: "Certificates", tlsText: "On first contact Hangar remembers each device's HTTPS certificate (like SSH) and sends tokens only to exactly that device. If you reinstalled a device, confirm its new certificate here.",
  tlsForget: "Confirm again", tlsConfirm: "Forget the certificate of {key}? On the next contact Hangar remembers whatever certificate the device shows then. Only do this if you reinstalled the device.",
  tlsForgotten: "Forgotten – will be remembered again on next contact.",
  devAdvanced: "Advanced", devAdd: "Add and check", devAdding: "Adding and checking …", devAdded: "{name} added.",
  devList: "Added", devNone: "No devices yet. You can also skip this step.", devRemove: "Remove",
  devRemoveAsk: "Remove {name}?", keyInstalled: "Key added.", keyFailed: "Key not added: {err}",
  devFormTitle: "Device", devFromTs: "from Tailscale", devFromScan: "from scan",
  ckAll: "Check all", ckDevice: "Check", ckNone: "No devices to check. You can add devices any time via Settings.",
  ckActive: "Active in the dashboard: {list}", ckNothing: "In the dashboard: status only", ckFromConfig: "from config.yml",
  ckAction_wake: "Wake", ckAction_power: "Restart/off", ckAction_terminal: "Terminal", ckAction_stats: "CPU/RAM/containers",
  ckReach: "Reachable", ckSsh: "SSH", ckAgent: "Agent", ckMac: "MAC", ckMacMissing: "unknown – enter it manually for Wake-on-LAN",
  ntfyText: "Hangar reports outages, full disks, heat and more via push. Install the free ntfy app (iPhone/Android) and subscribe to the same topic there.",
  ntfyServer: "ntfy server", ntfyTopic: "Topic", ntfyRandom: "Random", ntfyTopicHint: "The topic is like a password: anyone who knows it can read along. Make it long and random.",
  ntfyTest: "Send test notification", ntfySent: "Sent – did it arrive on your phone?", ntfyLocked: "Notifications are set up in config.yml.",
  ntfySubscribe: "In the ntfy app: + → subscribe to topic → {topic}", ntfyOpen: "Open in browser",
  ntfySaved: "Saved.", ntfyOff: "Without a topic push notifications stay off.",
  pwaText: "On the home screen Hangar starts full screen – without browser bars.",
  pwaIos: "iPhone & iPad (Safari)", pwaAndroid: "Android (Chrome)",
  pwaIos1: "Open Hangar in Safari.", pwaIos2: "Tap the Share icon at the bottom.", pwaIos3: "Choose “Add to Home Screen”, then “Add”.",
  pwaAnd1: "Open Hangar in Chrome.", pwaAnd2: "Tap the three-dot menu at the top right.", pwaAnd3: "Choose “Install app” or “Add to Home screen”.",
  pwaHttps: "Android only installs a real app over HTTPS (e.g. “tailscale serve”). Over http you get a bookmark icon.",
  pwaInstallNow: "Install now", pwaStandalone: "Hangar already runs as an app.", pwaHelp: "App on the home screen", pwaHelpText: "Guide for iPhone and Android.",
  wzFinished: "Done! Enjoy Hangar.", show_: "Guide",
  cap_smart_container: "smartctl is not available in the container. SMART comes from the sensor service on the host (sensors/install.sh).",
  cap_smart_missing: "smartctl is not installed (package smartmontools).", cap_smart_nodisks: "smartctl finds no disks.",
  cap_smart_noperm: "No permission for the disks (root needed).", cap_smart_ok: "{n} disk(s) readable.",
  cap_fans_ctrl: "{n} fan(s) controllable ({chips}).", cap_fans_readonly: "{n} fan(s) found ({chips}), but read-only: /sys is read-only in the container.",
  cap_fans_speed: "Speed of {n} fan(s) readable, no control.", cap_fans_firmware: "The fan is controlled by the system itself.",
  cap_fans_none: "No fan sensors found.",
  cap_wol_ok: "Magic packets reach the LAN (broadcast {bcast}).", cap_wol_bridge: "Container does not use the host network (network_mode: host missing).",
  cap_wol_nolan: "No LAN found.", cap_wol_error: "Cannot send: {err}",
  cap_nicwol_on: "Wake-on-LAN is on for {nic}.", cap_nicwol_off: "{nic} supports Wake-on-LAN but it is off (sudo ethtool -s {nic} wol g).",
  cap_nicwol_nosupport: "{nic} does not support Wake-on-LAN.", cap_nicwol_perm: "Not readable for {nic} inside the container (would need NET_ADMIN). Only matters if this host itself should be woken.",
  cap_nicwol_bridge: "Cannot be checked in a container without host network.", cap_nicwol_noiface: "No network card with a default route found.",
  cap_docker_ok: "Docker {version} reachable.", cap_docker_nosocket: "Docker socket is not mounted.",
  cap_docker_perm: "No permission for the Docker socket.", cap_docker_error: "Docker does not answer: {err}",
  cap_power_ok: "Restart and shutdown via systemd possible.", cap_power_pidhost: "Container runs without pid: host.",
  cap_power_nosystemd: "PID 1 is not systemd – restart not possible.",
  cap_ts_ok: "Tailscale is running ({n} other devices).", cap_ts_stopped: "Tailscale is installed but not connected ({state}).",
  cap_ts_missing: "Tailscale not found (optional).",
  cap_scan_ok: "Scan possible ({nets}).", cap_scan_bridge: "Container does not use the host network: the scan only sees the Docker network.",
  cap_scan_nolan: "No LAN found.", cap_error: "Check failed: {err}",
  cap_rwol_on: "Wake-on-LAN is on for {nic}.", cap_rwol_off: "{nic} supports Wake-on-LAN but it is off. Turn on: sudo ethtool -s {nic} wol g",
  cap_rwol_nosupport: "{nic} does not support Wake-on-LAN (Wi-Fi or virtual card?).",
  cap_rwol_noethtool: "ethtool missing – status unknown (install the package “ethtool”).", cap_rwol_perm: "ethtool needs root – status unknown.",
  cap_rsmart_ok: "SMART readable.", cap_rsmart_sudo: "SMART readable (via sudo).", cap_rsmart_noperm: "smartctl is there, but no permission (root/sudo needed).",
  cap_rsmart_nodisks: "No disks found.", cap_rsmart_missing: "smartctl missing (install the package “smartmontools”).",
  cap_rfans_ctrl: "{n} fan(s) controllable.", cap_rfans_read: "{n} fan sensor(s), no control permission.", cap_rfans_none: "No fan sensors.",
  cap_rpower_root: "Restart/shutdown possible (root).", cap_rpower_sudo: "Restart/shutdown possible (sudo).",
  cap_rpower_noperm: "{user} may not restart (passwordless sudo needed).", cap_rpower_nosystemd: "No systemctl found.",
  cap_rdocker_ok: "Docker usable.", cap_rdocker_sudo: "Docker usable (via sudo).", cap_rdocker_perm: "Docker is there, but no permission.",
  cap_rdocker_missing: "No Docker.",
  cap_ssh_ok: "Signing in as {user} works.", cap_ssh_denied: "Hangar's key is not added yet.",
  cap_ssh_unreachable: "Unreachable: {err}", cap_ssh_hostkey: "Host key changed! (Terminal → forget host key)",
  cap_ssh_none: "No SSH access given – status and Wake-on-LAN only.",
  cap_agent_ok: "Agent answers.", cap_agent_old: "Agent is older and does not know the check yet – please update it.",
  cap_agent_auth: "Agent rejects the token (check AGENT_TOKEN).", cap_agent_plain: "Agent answers, but unencrypted (http) on your LAN – the token can be sniffed. Update the agent (it then speaks HTTPS) or connect via Tailscale.", cap_agent_unreachable: "Agent unreachable.",
  cap_reach_ok: "Answers ({ms} ms).", cap_reach_off: "Does not answer.", cap_not_checked: "Not checked.",
});

const WZ_STEPS = [["wzS1", "shield"], ["wzS2", "cpu"], ["wzS3", "plusbox"], ["wzS4", "check"], ["wzS5", "bell"], ["wzS6", "phone"]];
const CHECK_ORDER = ["docker", "wol", "nic_wol", "power", "smart", "fans", "tailscale", "scan"];
const CHECK_ICON = { smart: "disk", fans: "fan", wol: "power", nic_wol: "net", docker: "box", power: "restart", tailscale: "mesh", scan: "radar" };
const WZ = { open: false, first: false, step: 0, st: null, ts: null, tsLoading: false, scan: null, scanning: false, src: "ts",
  form: null, busy: false, msg: "", checking: new Set(), alertsDraft: null };
let installPrompt = null;
window.addEventListener("beforeinstallprompt", (e) => { e.preventDefault(); installPrompt = e; });

const wzEl = () => {
  let el = $("wizard");
  if (!el) { el = document.createElement("div"); el.id = "wizard"; el.className = "wizard"; el.hidden = true; document.body.appendChild(el); }
  return el;
};
const loggedIn = () => !!(authState && authState.logged_in);
const randTopic = () => "hangar-" + Array.from(crypto.getRandomValues(new Uint8Array(10)), (b) => b.toString(16).padStart(2, "0")).join("");

async function loadSetup() {
  try { WZ.st = await api("/api/setup/state"); } catch (e) { if (e.status !== 401) toast(e.message, true); }
  return WZ.st;
}

async function openWizard(opts = {}) {
  WZ.open = true; WZ.first = !!opts.first; WZ.msg = "";
  stop();
  document.body.classList.add("locked");
  $("auth").hidden = true; $("auth").innerHTML = "";
  if ($("settings").open) $("settings").close();
  await loadAuthState().catch(() => {});
  if (loggedIn()) await loadSetup();
  WZ.step = opts.step ?? (loggedIn() && WZ.first ? 1 : 0);
  wzEl().hidden = false;
  renderWizard();
}
window.openWizard = openWizard;

function closeWizard() {
  WZ.open = false;
  wzEl().hidden = true; wzEl().innerHTML = "";
  document.body.classList.remove("locked");
  if (!loggedIn()) { showAuth(false); return; }
  start(); setTimeout(tick, 300);
}

// Nach der Anmeldung: Assistent fortsetzen, solange er auf einem frisch eingerichteten Host nicht abgeschlossen ist
let resumeChecked = false;
async function maybeResumeWizard() {
  if (resumeChecked || WZ.open) return;
  resumeChecked = true;
  if (sessionStorage.getItem("wzLater")) return;
  const st = await loadSetup();
  if (st && !st.completed && st.managed_hosts) openWizard({ step: 1 });
}
window.maybeResumeWizard = maybeResumeWizard;

// ---------------------------------------------------------------- Gerüst
function renderWizard() {
  if (!WZ.open) return;
  const el = wzEl(), n = WZ_STEPS.length, s = WZ.step;
  const canJump = loggedIn();
  const canClose = loggedIn();
  el.innerHTML = `<div class="wz-card" role="dialog" aria-modal="true" aria-labelledby="wz-h">
    <header class="wz-head">
      <span class="logo big">${icon("logo")}</span>
      <div class="wz-title"><p class="wz-kicker">${t("wzTitle")} · ${t("wzStepOf", { a: s + 1, b: n })}</p><h1 id="wz-h">${t(`wzS${s + 1}Title`)}</h1></div>
      ${s === 0 ? `<div class="seg small wz-lang">${[["de", "DE"], ["en", "EN"]].map(([k, l]) => `<button type="button" data-lang="${k}" aria-pressed="${k === lang}">${l}</button>`).join("")}</div>` : ""}
      ${canClose ? `<button type="button" class="icon-btn" data-wz="close" aria-label="${t("wzClose")}" title="${t("wzClose")}">${icon("x")}</button>` : ""}
    </header>
    <ol class="wz-steps">${WZ_STEPS.map(([k, ic], i) => `<li><button type="button" ${canJump ? `data-wz-go="${i}"` : "disabled"}
      class="${i === s ? "cur" : i < s ? "done" : ""}" aria-current="${i === s ? "step" : "false"}" aria-label="${t(k)}">
      <span class="wz-dot">${i < s ? icon("check") : icon(ic)}</span><span class="wz-lbl">${t(k)}</span></button></li>`).join("")}</ol>
    <div class="wz-body" id="wz-body">${[step1, step2, step3, step4, step5, step6][s]()}</div>
    <footer class="wz-foot">
      ${s > 0 ? `<button type="button" class="btn" data-wz="back">${t("wzBack")}</button>` : `<span></span>`}
      <span class="wz-grow"></span>
      ${s > 0 && s < n - 1 ? `<button type="button" class="btn ghost" data-wz="skip">${t("wzSkip")}</button>` : ""}
      ${s === n - 1 ? `<button type="button" class="btn primary" data-wz="finish">${icon("check")}${t("wzDone")}</button>`
        : `<button type="button" class="btn primary" data-wz="next" ${s === 0 && !loggedIn() ? "disabled" : ""}>${t("wzNext")}</button>`}
    </footer></div>`;
  afterRender[s]?.();
}

// ---------------------------------------------------------------- Schritt 1: Konto, 2FA, Passkey
function step1() {
  if (!loggedIn()) {
    return `<p class="muted wz-lead">${t("wzWelcome")}</p>
      <form id="wz-account" class="wz-form" autocomplete="on">
        <label>${t("username")}<input name="username" autocomplete="username" required autocapitalize="none" spellcheck="false" value="admin"></label>
        <label>${t("password")}<input name="password" type="password" autocomplete="new-password" required minlength="10"></label>
        <label>${t("passwordRepeat")}<input name="password2" type="password" autocomplete="new-password" required minlength="10"></label>
        <p class="muted">${t("pwRule")}</p>
        <p class="auth-error" id="wz-err" role="alert"></p>
        <button class="btn primary wide" type="submit">${icon("key")}${t("createAccount")}</button>
      </form>`;
  }
  const a = authState;
  return `<div class="wz-ok">${icon("check")}<span>${esc(t("wzAccountDone", { user: a.user }))}</span></div>
    <p class="muted">${t("wzOptional")}</p>
    <section class="wz-box"><div class="wz-box-head"><span class="wz-ic">${icon("shield")}</span><div><b>${t("twoFactor")}</b></div>${a.totp ? status("good", t("tfaOn"), true) : status("idle", t("tfaOff"), true)}</div>
      <p class="muted">${a.totp ? t("wzTotpOn") : t("tfaScan")}</p>
      <div id="wz-tfa">${a.totp ? "" : `<button type="button" class="btn small primary" data-wz="tfa">${t("tfaSetup")}</button>`}</div></section>
    <section class="wz-box"><div class="wz-box-head"><span class="wz-ic">${icon("key")}</span><div><b>${t("passkeysTitle")}</b></div>
      ${a.passkeys?.length ? status("good", t("wzPasskeyCount", { n: a.passkeys.length }), true) : status("idle", t("tfaOff"), true)}</div>
      <p class="muted">${passkeyPossible() ? t("wzPasskeyText") : t("passkeyHttps")}</p>
      ${passkeyPossible() ? `<form id="wz-pk" class="set-form"><input name="name" placeholder="${t("passkeyName")}" value="${esc(/iPhone|iPad/.test(navigator.userAgent) ? "iPhone" : /Android/.test(navigator.userAgent) ? "Android" : /Mac/.test(navigator.userAgent) ? "Mac" : "")}">
        <button class="btn small primary">${t("passkeyAdd")}</button><span class="msg" id="wz-pk-msg"></span></form>` : ""}</section>`;
}

// ---------------------------------------------------------------- Schritt 2: Selbsttest + Funktionen
function checkRow(key, c) {
  const st = c?.state || "unknown";
  return `<div class="wz-check ${st === "ok" ? "ok" : ""}"><span class="wz-ic">${icon(CHECK_ICON[key] || "check")}</span>
    <div><b>${t("ck_" + key)}</b><p class="muted">${esc(capText(c))}</p></div>${capBadge(c)}</div>`;
}
function tlsPins() {
  const pins = WZ.st?.tls_pins || [];
  if (!pins.length) return "";
  return `<h3 class="wz-h3">${t("tlsTitle")}</h3><p class="muted">${t("tlsText")}</p>
    <div class="wz-checks">${pins.map((p) => `<div class="wz-check"><span class="wz-ic">${icon("server")}</span>
      <div><b>${esc(p.key)}</b><p class="muted"><code>SHA-256 ${esc((p.sha256 || "").slice(0, 23))}…</code></p></div>
      <button type="button" class="btn small" data-wz="tlsforget" data-key="${esc(p.key)}">${t("tlsForget")}</button></div>`).join("")}</div>`;
}

function step2() {
  const st = WZ.st?.selftest;
  if (!st) return `<p class="muted wz-loading">${icon("restart")}${t("wzChecking")}</p>`;
  const h = st.host || {}, C = st.checks || {};
  const hostTxt = [h.hostname, h.model, h.os, h.arch, h.container ? t("wzInContainer") : ""].filter(Boolean).join(" · ");
  const F = WZ.st.features || {}, locked = new Set(WZ.st.features_locked || []);
  const unavailable = { container_actions: C.docker?.state === "off", wol: C.wol?.state === "off" };
  const feat = (k) => {
    if (unavailable[k]) return "";     // was das System nicht kann, nicht anzeigen (die Prüfliste oben erklärt warum)
    const dis = locked.has(k);
    const note = locked.has(k) ? t("wzLocked") : "";
    return `<label class="wz-toggle ${dis ? "dis" : ""}"><input type="checkbox" name="${k}" ${F[k] ? "checked" : ""} ${dis ? "disabled" : ""}>
      <span class="sw" aria-hidden="true"></span><span><b>${t("f_" + k)}</b>${note ? ` <small class="muted">(${note})</small>` : ""}
      ${t("f_" + k + "_hint") !== "f_" + k + "_hint" ? `<small class="muted d">${t("f_" + k + "_hint")}</small>` : ""}</span></label>`;
  };
  return `<div class="wz-hostline"><span class="wz-ic">${icon("server")}</span><span>${esc(t("wzHostInfo", { host: hostTxt || "?" }))}</span>
      <button type="button" class="btn small" data-wz="rerun">${icon("restart")}${t("wzRerun")}</button></div>
    <p class="muted">${t("wzChecksIntro")}</p>
    <div class="wz-checks">${CHECK_ORDER.map((k) => checkRow(k, C[k])).join("")}</div>
    ${tlsPins()}
    <h3 class="wz-h3">${t("wzFeatures")}</h3><p class="muted">${t("wzFeaturesText")}</p>
    <form id="wz-local" class="wz-form" autocomplete="off">
      ${WZ.st.managed_hosts ? `<label>${t("wzHostName")}<input name="name" value="${esc(WZ.st.local?.name || h.hostname || "")}" maxlength="40"></label>` : ""}
      <div class="wz-toggles">${["container_actions", "wol", "power_actions", "terminal"].map(feat).join("")}</div>
      <div class="wz-sub" id="wz-term-local" ${F.terminal ? "" : "hidden"}>
        <p class="muted">${t("f_terminal_hint")}</p>
        <div class="wz-row2"><label>${t("sshUser")}<input name="ssh_user" value="${esc(WZ.st.local?.ssh_user || "")}" autocapitalize="none" spellcheck="false" placeholder="pi"></label>
          <label class="port">${t("sshPort")}<input name="ssh_port" type="number" min="1" max="65535" value="22"></label></div>
        <label>${t("sshPass")}<input name="password" type="password" autocomplete="off"></label>
        <p class="hint">${t("sshPassHint")}</p>
        ${WZ.st.local?.ssh_check ? `<p class="muted">${capBadge(WZ.st.local.ssh_check)} ${esc(capText(WZ.st.local.ssh_check))}</p>` : ""}
      </div>
      <p class="auth-error" id="wz-err" role="alert"></p>
    </form>`;
}
async function saveLocal() {
  const f = $("wz-local"); if (!f) return true;
  const features = {};
  ["container_actions", "wol", "power_actions", "terminal"].forEach((k) => { const i = f.elements[k]; if (i && !i.disabled) features[k] = i.checked; });
  const body = { name: f.elements.name?.value || "", features, ssh_user: features.terminal ? f.elements.ssh_user.value : "",
    ssh_port: Number(f.elements.ssh_port?.value || 22), password: features.terminal ? f.elements.password.value : "" };
  const r = await elevated(() => api("/api/setup/local", body));
  if (r.ssh && r.ssh.state !== "ok") toast(capText(r.ssh), true);
  await loadSetup();
  return true;
}

// ---------------------------------------------------------------- Schritt 3: Geräte (Tailscale, Scan, manuell)
const addedAddr = () => new Set((WZ.st?.hosts || []).map((h) => h.address));
function devForm() {
  const f = WZ.form || { source: "manual" };
  const pub = WZ.st?.pubkey || "";
  const cmd = `mkdir -p ~/.ssh && echo '${pub}' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys`;
  return `<form id="wz-dev" class="wz-form wz-box" autocomplete="off">
    <div class="wz-box-head"><span class="wz-ic">${icon(f.source === "tailscale" ? "mesh" : f.source === "scan" ? "radar" : "pen")}</span>
      <div><b>${t("devFormTitle")}</b>${f.source !== "manual" ? ` <small class="muted">${t(f.source === "tailscale" ? "devFromTs" : "devFromScan")}</small>` : ""}</div></div>
    <input type="hidden" name="source" value="${esc(f.source)}"><input type="hidden" name="os" value="${esc(f.os || "")}">
    <div class="wz-row2"><label>${t("devName")}<input name="name" required maxlength="40" value="${esc(f.name || "")}" placeholder="NAS"></label>
      <label>${t("devAddress")}<input name="address" required value="${esc(f.address || "")}" autocapitalize="none" spellcheck="false" placeholder="192.168.1.20"></label></div>
    <label>${t("devMac")}<input name="mac" value="${esc(f.mac || "")}" autocapitalize="none" spellcheck="false" placeholder="a8:a1:59:12:34:56"></label>
    <div class="wz-row2"><label>${t("sshUser")}<input name="ssh_user" value="${esc(f.ssh_user || "")}" autocapitalize="none" spellcheck="false" placeholder="root"></label>
      <label class="port">${t("sshPort")}<input name="ssh_port" type="number" min="1" max="65535" value="${esc(f.ssh_port || 22)}"></label></div>
    <label>${t("sshPass")}<input name="password" type="password" autocomplete="off"></label>
    <p class="hint">${t("sshPassHint")}</p>
    <details class="wz-more"><summary>${t("sshKeySelf")}</summary><p class="muted">${t("sshKeyCmd")}</p>
      <pre class="snippet selectable" id="wz-keycmd">${esc(cmd)}</pre>
      <button type="button" class="btn small" data-wz="copykey">${t("termCopyCmd")}</button></details>
    <details class="wz-more"><summary>${t("devAdvanced")}</summary>
      <label>${t("devAgent")}<input name="agent" value="${esc(f.agent || "")}" autocapitalize="none" spellcheck="false" placeholder="https://192.168.1.20:8765"></label>
      <p class="hint">${t("devAgentHint")}</p></details>
    <p class="auth-error" id="wz-err" role="alert">${esc(WZ.msg)}</p>
    <button class="btn primary wide" type="submit" ${WZ.busy ? "disabled" : ""}>${WZ.busy ? `${icon("restart")}${t("devAdding")}` : `${icon("plusbox")}${t("devAdd")}`}</button>
  </form>`;
}
function tsPanel() {
  if (WZ.tsLoading || !WZ.ts) return `<p class="muted wz-loading">${icon("restart")}${t("tsLoading")}</p>`;
  const ts = WZ.ts;
  if (!ts.running) {
    return `<div class="wz-note"><b>${t("tsOff")}</b>${ts.state ? ` <small class="muted">(${esc(ts.state)})</small>` : ""}<p class="muted">${t("tsOffText")}</p>
      <ol class="wz-ol"><li>${t("tsStep1")}<pre class="snippet selectable">curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up</pre></li><li>${t("tsStep2")}</li></ol>
      <button type="button" class="btn small" data-wz="ts">${icon("restart")}${t("tsReload")}</button></div>`;
  }
  const have = addedAddr();
  return `<p class="muted">${esc(t("tsDevices", { n: ts.peers.length, net: ts.tailnet || "" }))}</p>
    <div class="wz-list">${ts.peers.map((p, i) => {
      const added = have.has(p.ip);
      return `<div class="wz-item"><span class="dot ${p.online ? "s-good" : "s-idle"}"></span>
        <div class="wz-item-main"><b>${esc(p.name)}</b><small class="muted">${esc([p.ip, osLabel(p.os), p.online ? t("online") : t("offline")].filter(Boolean).join(" · "))}</small></div>
        ${added ? `<span class="chip muted-chip">${t("tsAdded")}</span>` : `<button type="button" class="btn small" data-wz-take="ts:${i}">${t("take")}</button>`}</div>`;
    }).join("") || `<p class="muted">—</p>`}</div>`;
}
function scanPanel() {
  const sc = WZ.scan;
  const head = `<p class="muted">${t("scanText")}</p>
    <button type="button" class="btn ${sc ? "" : "primary"}" data-wz="scan" ${WZ.scanning ? "disabled" : ""}>${icon("radar")}${t("scanBtn")}</button>`;
  if (WZ.scanning) return head + `<p class="muted wz-loading">${icon("restart")}${esc(t("scanRunning", { nets: WZ.st?.selftest?.checks?.scan?.vars?.nets || "LAN" }))}</p>`;
  if (!sc) return head;
  const have = addedAddr();
  return head + `${sc.host_network === false ? `<p class="hint">${t("scanBridge")}</p>` : ""}
    ${!sc.networks?.length ? `<p class="wz-note">${t("scanNoNet")}</p>` : !sc.devices.length ? `<p class="muted">${t("scanNone")}</p>` : `<p class="muted">${esc(t("scanFound", { n: sc.devices.length, nets: sc.networks.join(", "), s: sc.seconds }))}</p>`}
    <div class="wz-list">${sc.devices.map((d, i) => {
      const chips = [d.hint && t("hint_" + d.hint), ...d.ports.filter((p) => p === "ssh").map(() => "SSH")].filter(Boolean);
      return `<div class="wz-item"><span class="dot s-good"></span>
        <div class="wz-item-main"><b>${esc(d.name || d.ip)}</b><small class="muted">${esc([d.name ? d.ip : "", d.mac || "", d.self ? t("tsSelf") : ""].filter(Boolean).join(" · "))}</small>
          ${chips.length ? `<span class="wz-chips">${chips.map((c) => `<span class="chip">${esc(c)}</span>`).join("")}</span>` : ""}</div>
        ${d.self ? "" : have.has(d.ip) ? `<span class="chip muted-chip">${t("tsAdded")}</span>` : `<button type="button" class="btn small" data-wz-take="scan:${i}">${t("take")}</button>`}</div>`;
    }).join("")}</div>`;
}
function addedList() {
  const hs = WZ.st?.hosts || [];
  return `<h3 class="wz-h3">${t("devList")}</h3>${hs.length ? `<div class="wz-list">${hs.map((h) => `<div class="wz-item">
      <span class="wz-ic sm">${icon(h.agent ? "server" : "monitor")}</span>
      <div class="wz-item-main"><b>${esc(h.name)}</b><small class="muted">${esc([h.address, h.mac, h.ssh ? `SSH ${h.ssh.user}` : ""].filter(Boolean).join(" · "))}</small></div>
      <button type="button" class="btn small danger" data-wz-del="${esc(h.name)}">${t("devRemove")}</button></div>`).join("")}</div>`
    : `<p class="muted">${t("devNone")}</p>`}`;
}
function step3() {
  return `<div class="seg wz-src" role="group">${[["ts", "mesh", "ts"], ["scan", "radar", "scan"], ["manual", "pen", "manual"]].map(([k, ic, l]) =>
      `<button type="button" data-wz-src="${k}" aria-pressed="${WZ.src === k}">${icon(ic)}${t(l)}</button>`).join("")}</div>
    <div class="wz-panel">${WZ.src === "ts" ? tsPanel() : WZ.src === "scan" ? scanPanel() : ""}</div>
    ${WZ.src === "manual" || WZ.form ? devForm() : ""}
    ${addedList()}`;
}
async function loadTs() {
  WZ.tsLoading = true; renderWizard();
  try { WZ.ts = await api("/api/setup/tailscale"); } catch (e) { WZ.ts = { running: false, peers: [], state: e.message }; }
  WZ.tsLoading = false; if (WZ.step === 2) renderWizard();
}

// ---------------------------------------------------------------- Schritt 4: Fähigkeiten je Gerät
function activeActions(h, c) {
  const F = WZ.st?.features || {}, caps = c?.caps || {}, out = [];
  if (F.wol && (h.mac || c?.mac) && caps.wol?.state !== "off") out.push("wake");
  if (F.power_actions && c?.ssh?.state === "ok" && caps.power?.state === "ok") out.push("power");
  if (F.terminal && c?.ssh?.state === "ok") out.push("terminal");
  if (h.agent && c?.agent?.state === "ok") out.push("stats");
  return out;
}
function deviceCheckCard(h, machine, fromConfig) {
  const c = h.check, busy = WZ.checking.has(machine);
  const acts = c ? activeActions(h, c) : [];
  const rows = c ? [
    ["ckReach", c.reach], ["ckSsh", c.ssh], h.agent ? ["ckAgent", c.agent] : null,
  ].filter((r) => r && r[1]).map(([k, v]) => `<div class="cap-row"><div><b>${t(k)}</b><p class="muted">${esc(capText(v))}</p></div>${capBadge(v)}</div>`).join("")
    + `<div class="cap-row"><div><b>${t("ckMac")}</b><p class="muted">${esc(h.mac || c.mac || t("ckMacMissing"))}</p></div>${status((h.mac || c.mac) ? "good" : "idle", (h.mac || c.mac) ? t("capst_ok") : t("capst_unknown"), true)}</div>`
    + capRows(c.caps, CAP_KEYS) : "";
  const pub = WZ.st?.pubkey || "";
  return `<section class="wz-box wz-dev"><div class="wz-box-head"><span class="wz-ic">${icon(h.agent ? "server" : "monitor")}</span>
      <div><b>${esc(h.name)}</b><p class="muted">${esc([h.address, fromConfig ? t("ckFromConfig") : ""].filter(Boolean).join(" · "))}</p></div>
      <button type="button" class="btn small" data-wz-check="${esc(machine)}" ${busy ? "disabled" : ""}>${busy ? `${icon("restart")}${t("wzChecking")}` : `${icon("restart")}${c ? t("recheck") : t("ckDevice")}`}</button></div>
    ${rows ? `<div class="cap-list">${rows}</div>` : ""}
    ${c?.ssh?.code === "ssh_denied" ? `<p class="muted">${t("sshKeyCmd")}</p><pre class="snippet selectable">mkdir -p ~/.ssh && echo '${esc(pub)}' >> ~/.ssh/authorized_keys</pre>` : ""}
    ${c ? `<p class="wz-active">${acts.length ? `${icon("check")}${esc(t("ckActive", { list: acts.map((a) => t("ckAction_" + a)).join(", ") }))}` : t("ckNothing")}</p>` : ""}
  </section>`;
}
function step4() {
  const own = (WZ.st?.hosts || []).map((h) => deviceCheckCard(h, `${h.agent ? "host" : "dev"}:${h.name}`, false));
  const cfg = (WZ.st?.config_hosts || []).map((h) => deviceCheckCard({ name: h.name, agent: h.agent, check: h.check }, h.machine, true));
  const all = own.concat(cfg);
  if (!all.length) return `<p class="muted">${t("ckNone")}</p>`;
  return `<div class="wz-actions"><button type="button" class="btn small" data-wz="checkall">${icon("restart")}${t("ckAll")}</button></div>${all.join("")}`;
}
async function runCheck(machine) {
  WZ.checking.add(machine); renderWizard();
  try { await api("/api/setup/check", { machine }); await loadSetup(); } catch (e) { toast(e.message, true); }
  WZ.checking.delete(machine); renderWizard();
}

// ---------------------------------------------------------------- Schritt 5: ntfy
function step5() {
  const a = WZ.st?.alerts || {};
  if (a.locked) {
    return `<p class="muted">${t("ntfyText")}</p><div class="wz-ok">${icon("check")}<span>${t("ntfyLocked")}</span></div>
      <button type="button" class="btn" data-wz="ntfytest-cfg">${icon("bell")}${t("ntfyTest")}</button>`;
  }
  const d = WZ.alertsDraft || { server: a.server || "https://ntfy.sh", topic: a.topic || "" };
  const subUrl = d.topic ? `${d.server.replace(/\/+$/, "")}/${d.topic}` : "";
  return `<p class="muted">${t("ntfyText")}</p>
    <form id="wz-ntfy" class="wz-form" autocomplete="off">
      <label>${t("ntfyServer")}<input name="server" value="${esc(d.server)}" autocapitalize="none" spellcheck="false" inputmode="url"></label>
      <label>${t("ntfyTopic")}<span class="wz-inline"><input name="topic" value="${esc(d.topic)}" autocapitalize="none" spellcheck="false" maxlength="64" placeholder="hangar-…">
        <button type="button" class="btn small" data-wz="rand">${t("ntfyRandom")}</button></span></label>
      <p class="hint">${t("ntfyTopicHint")}</p>
      ${d.topic ? `<p class="muted">${esc(t("ntfySubscribe", { topic: d.topic }))} · <a class="link" href="${esc(subUrl)}" target="_blank" rel="noopener">${t("ntfyOpen")}</a></p>` : `<p class="muted">${t("ntfyOff")}</p>`}
      <p class="auth-error" id="wz-err" role="alert"></p>
      <button type="button" class="btn" data-wz="ntfytest">${icon("bell")}${t("ntfyTest")}</button>
    </form>`;
}
const ntfyValues = () => { const f = $("wz-ntfy"); return f ? { server: f.elements.server.value.trim(), topic: f.elements.topic.value.trim(), lang } : null; };
async function saveNtfy() {
  const v = ntfyValues(); if (!v) return true;
  await api("/api/setup/alerts", v); await loadSetup(); WZ.alertsDraft = null;
  return true;
}

// ---------------------------------------------------------------- Schritt 6: App aufs Handy
function pwaGuide() {
  const standalone = matchMedia("(display-mode: standalone)").matches || navigator.standalone;
  const ios = /iPhone|iPad|iPod/.test(navigator.userAgent), android = /Android/.test(navigator.userAgent);
  const step = (n, ic, text) => `<li><span class="pwa-n">${n}</span><span class="pwa-ic">${icon(ic)}</span><span>${text}</span></li>`;
  const card = (cls, title, ic, steps, extra = "") => `<section class="pwa-card ${cls}"><h3>${icon(ic)}${title}</h3><ol>${steps}</ol>${extra}</section>`;
  const iosCard = card(ios ? "mine" : "", t("pwaIos"), "phone",
    step(1, "globe", t("pwaIos1")) + step(2, "share", t("pwaIos2")) + step(3, "plusbox", t("pwaIos3")));
  const andCard = card(android ? "mine" : "", t("pwaAndroid"), "phone",
    step(1, "globe", t("pwaAnd1")) + step(2, "dots", t("pwaAnd2")) + step(3, "download", t("pwaAnd3")),
    location.protocol !== "https:" ? `<p class="hint">${t("pwaHttps")}</p>` : "");
  return `${standalone ? `<div class="wz-ok">${icon("check")}<span>${t("pwaStandalone")}</span></div>` : `<p class="muted">${t("pwaText")}</p>`}
    ${installPrompt && !standalone ? `<button type="button" class="btn primary" data-wz="install">${icon("download")}${t("pwaInstallNow")}</button>` : ""}
    <div class="pwa-grid">${android ? andCard + iosCard : iosCard + andCard}</div>`;
}
function step6() { return pwaGuide(); }

function openPwaHelp() {
  let dlg = $("pwa-help");
  if (!dlg) { dlg = document.createElement("dialog"); dlg.id = "pwa-help"; dlg.className = "sheet wide"; document.body.appendChild(dlg); }
  dlg.innerHTML = `<div class="sheet-head"><h2>${icon("phone")} ${t("pwaHelp")}</h2>
    <button type="button" class="icon-btn" data-close aria-label="${t("close")}">${icon("x")}</button></div>
    <div class="sheet-body">${pwaGuide()}</div>`;
  dlg.querySelector("[data-close]").onclick = () => dlg.close();
  dlg.onclick = (e) => { if (e.target === dlg) dlg.close(); };
  if ($("settings").open) $("settings").close();
  dlg.showModal();
}
window.openPwaHelp = openPwaHelp;

// Einstellungen: Einstiege
function renderSetupSettings() {
  const el = $("setup-set"); if (!el) return;
  el.innerHTML = `<h3>${t("wzSetupRow")}</h3>
    <div class="set-row"><span>${icon("wand")} ${t("wzOpenText")}</span><span class="btns"><button type="button" class="btn small primary" data-wz="open">${t("wzOpen")}</button></span></div>
    <div class="set-row"><span>${icon("phone")} ${t("pwaHelpText")}</span><span class="btns"><button type="button" class="btn small" data-wz="pwa">${t("pwaHelp")}</button></span></div>`;
}
window.renderSetupSettings = renderSetupSettings;

// ---------------------------------------------------------------- Ereignisse
const afterRender = {
  0: () => {
    const f = $("wz-account");
    if (f) setTimeout(() => f.elements.password.focus(), 60);
    f?.addEventListener("submit", async (e) => {
      e.preventDefault(); const err = $("wz-err"); err.textContent = "";
      const btn = f.querySelector("[type=submit]"); btn.disabled = true;
      try {
        if (f.elements.password.value !== f.elements.password2.value) throw new Error(t("pwMismatch"));
        await api("/api/auth/setup", { username: f.elements.username.value, password: f.elements.password.value });
        await loadAuthState(); await loadSetup(); renderWizard();
      } catch (ex) { err.textContent = ex.message; btn.disabled = false; }
    });
    $("wz-pk")?.addEventListener("submit", async (e) => {
      e.preventDefault(); const m = $("wz-pk-msg");
      try { await passkeyRegister(e.target.elements.name.value || "Passkey"); await loadAuthState(); renderWizard(); }
      catch (ex) { if (ex.name !== "NotAllowedError" && m) { m.textContent = ex.message; m.classList.add("bad"); } }
    });
  },
  1: () => {
    if (!WZ.st?.selftest || Date.now() / 1000 - (WZ.st.selftest.ts || 0) > 120) runSelftest();
    const f = $("wz-local");
    f?.elements.terminal?.addEventListener("change", (e) => { $("wz-term-local").hidden = !e.target.checked; });
  },
  2: () => {
    if (WZ.src === "ts" && !WZ.ts && !WZ.tsLoading) loadTs();
    $("wz-dev")?.addEventListener("submit", async (e) => {
      e.preventDefault();
      const f = e.target, v = Object.fromEntries(new FormData(f).entries());
      WZ.form = { ...v, password: "" }; WZ.busy = true; WZ.msg = ""; renderWizard();
      try {
        const r = await elevated(() => api("/api/setup/hosts", { ...v, ssh_port: Number(v.ssh_port || 22) }));
        if (r.key_installed) toast(t("keyInstalled"));
        else if (r.key_error) toast(t("keyFailed", { err: r.key_error }), true);
        else toast(t("devAdded", { name: r.name }));
        WZ.form = null; await loadSetup();
      } catch (ex) { WZ.msg = ex.cancelled ? "" : ex.message; }
      WZ.busy = false; renderWizard();
    });
  },
  4: () => {
    $("wz-ntfy")?.addEventListener("input", () => { WZ.alertsDraft = ntfyValues(); });
  },
};

async function runSelftest() {
  if (WZ.selftesting) return;
  WZ.selftesting = true;
  if (!WZ.st) WZ.st = {};
  try { WZ.st.selftest = await api("/api/setup/selftest", {}); }
  catch (e) { toast(e.message, true); WZ.st.selftest = { ts: Date.now() / 1000, host: {}, checks: {} }; } // kein Endlos-Neuversuch
  WZ.selftesting = false;
  if (WZ.step === 1) { const keep = $("wz-local") ? new FormData($("wz-local")) : null; renderWizard(); restoreForm("wz-local", keep); }
}
function restoreForm(id, fd) {
  const f = $(id); if (!f || !fd) return;
  for (const [k, v] of fd.entries()) { const i = f.elements[k]; if (i && i.type !== "checkbox") i.value = v; }
  ["container_actions", "wol", "power_actions", "terminal"].forEach((k) => { const i = f.elements[k]; if (i && !i.disabled) i.checked = fd.has(k); });
  if ($("wz-term-local")) $("wz-term-local").hidden = !fd.has("terminal");
}

async function leaveStep(skip) {
  if (skip) return true;
  if (WZ.step === 1) return saveLocal();
  if (WZ.step === 4) return saveNtfy();
  return true;
}

document.addEventListener("click", async (e) => {
  const take = e.target.closest("[data-wz-take]"), go = e.target.closest("[data-wz-go]"), src = e.target.closest("[data-wz-src]");
  const del = e.target.closest("[data-wz-del]"), chk = e.target.closest("[data-wz-check]"), dchk = e.target.closest("[data-dev-check]");
  const b = e.target.closest("[data-wz]");
  if (dchk) {
    dchk.disabled = true; dchk.classList.add("busy");
    try { await api("/api/setup/check", { machine: dchk.dataset.devCheck }); toast(t("saved")); setTimeout(tick, 300); }
    catch (ex) { toast(ex.message, true); } finally { dchk.disabled = false; dchk.classList.remove("busy"); }
    return;
  }
  if (e.target.closest("[data-lang]") && WZ.open) { setTimeout(renderWizard, 0); return; }
  if (!b && !take && !go && !src && !del && !chk) return;
  try {
    if (src) { WZ.src = src.dataset.wzSrc; if (WZ.src === "manual" && !WZ.form) WZ.form = { source: "manual" }; if (WZ.src !== "manual" && WZ.form?.source === "manual" && !WZ.form.name) WZ.form = null; WZ.msg = ""; renderWizard(); return; }
    if (take) {
      const [kind, i] = take.dataset.wzTake.split(":");
      if (kind === "ts") { const p = WZ.ts.peers[+i]; WZ.form = { source: "tailscale", name: (p.name || "").slice(0, 40), address: p.ip, os: p.os }; }
      else { const d = WZ.scan.devices[+i]; WZ.form = { source: "scan", name: ((d.name || "").split(".")[0] || (d.hint ? t("hint_" + d.hint) : d.ip)).slice(0, 40), address: d.ip, mac: d.mac || "" }; }
      WZ.msg = ""; renderWizard();
      setTimeout(() => { $("wz-dev")?.scrollIntoView({ behavior: "smooth", block: "start" }); }, 30);
      return;
    }
    if (go) { const to = +go.dataset.wzGo; if (to !== WZ.step && await leaveStep(to < WZ.step)) { WZ.step = to; WZ.msg = ""; renderWizard(); $("wz-body")?.scrollTo?.(0, 0); } return; }
    if (del) { if (!confirm(t("devRemoveAsk", { name: del.dataset.wzDel }))) return; await api(`/api/setup/hosts/${encodeURIComponent(del.dataset.wzDel)}`, undefined, "DELETE"); await loadSetup(); renderWizard(); return; }
    if (chk) { await runCheck(chk.dataset.wzCheck); return; }
    const act = b.dataset.wz;
    if (act === "open") { openWizard({ step: 0 }); return; }
    if (act === "pwa") { openPwaHelp(); return; }
    if (act === "close") { if (!WZ.first || WZ.st?.completed) { closeWizard(); return; } sessionStorage.setItem("wzLater", "1"); closeWizard(); return; }
    if (act === "next" || act === "skip") {
      b.disabled = true;
      try { if (await leaveStep(act === "skip")) { WZ.step = Math.min(WZ.step + 1, WZ_STEPS.length - 1); WZ.msg = ""; renderWizard(); wzEl().scrollTo?.(0, 0); } }
      finally { b.disabled = false; }
      return;
    }
    if (act === "back") { WZ.step = Math.max(0, WZ.step - 1); renderWizard(); return; }
    if (act === "finish") { await api("/api/setup/complete", { completed: true }); toast(t("wzFinished")); WZ.first = false; closeWizard(); return; }
    if (act === "tfa") {
      const r = await elevated(() => api("/api/auth/totp/begin", {}));
      $("wz-tfa").innerHTML = `${r.qr_svg ? `<div class="qr">${r.qr_svg}</div>` : ""}
        <p class="muted">${t("tfaManual")} <code class="secret">${esc(r.secret.replace(/(.{4})/g, "$1 ").trim())}</code></p>
        <form id="wz-tfa-on" class="set-form"><input name="code" inputmode="numeric" autocomplete="one-time-code" maxlength="7" placeholder="123456" required>
          <button class="btn small primary">${t("tfaConfirm")}</button><span class="msg" id="wz-tfa-msg"></span></form>`;
      $("wz-tfa-on").addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const code = ev.target.elements.code.value;
        try { await elevated(() => api(`/api/auth/totp/enable?flow=${encodeURIComponent(r.flow)}`, { code })); await loadAuthState(); renderWizard(); }
        catch (ex) { const m = $("wz-tfa-msg"); m.textContent = ex.message; m.classList.add("bad"); }
      });
      return;
    }
    if (act === "rerun") { WZ.st.selftest = null; renderWizard(); return; }
    if (act === "tlsforget") {
      if (!confirm(t("tlsConfirm", { key: b.dataset.key }))) return;
      await elevated(() => api("/api/setup/tls-forget", { key: b.dataset.key }));
      await loadSetup(); renderWizard(); toast(t("tlsForgotten")); return;
    }
    if (act === "ts") { WZ.ts = null; loadTs(); return; }
    if (act === "scan") {
      WZ.scanning = true; renderWizard();
      try { WZ.scan = await api("/api/setup/scan", {}); } catch (ex) { toast(ex.message, true); }
      WZ.scanning = false; renderWizard(); return;
    }
    if (act === "copykey") { const ok = await copyText($("wz-keycmd").textContent); b.textContent = ok ? t("copied") : t("copyManual"); return; }
    if (act === "checkall") {
      const ms = [...(WZ.st?.hosts || []).map((h) => `${h.agent ? "host" : "dev"}:${h.name}`), ...(WZ.st?.config_hosts || []).map((h) => h.machine)];
      ms.forEach((m) => WZ.checking.add(m)); renderWizard();
      await Promise.all(ms.map((m) => api("/api/setup/check", { machine: m }).catch((ex) => toast(ex.message, true))));
      ms.forEach((m) => WZ.checking.delete(m)); await loadSetup(); renderWizard(); return;
    }
    if (act === "rand") { const f = $("wz-ntfy"); f.elements.topic.value = randTopic(); WZ.alertsDraft = ntfyValues(); renderWizard(); return; }
    if (act === "ntfytest" || act === "ntfytest-cfg") {
      b.disabled = true; b.classList.add("busy");
      try {
        await api(act === "ntfytest" ? "/api/setup/alerts/test" : "/api/alerts/test", act === "ntfytest" ? ntfyValues() : {});
        toast(t("ntfySent"));
      } finally { b.disabled = false; b.classList.remove("busy"); }
      return;
    }
    if (act === "install" && installPrompt) { installPrompt.prompt(); await installPrompt.userChoice.catch(() => {}); installPrompt = null; renderWizard(); return; }
  } catch (ex) {
    if (ex.cancelled) return;
    const err = $("wz-err");
    if (err) err.textContent = ex.message; else toast(ex.message, true);
  }
});
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && WZ.open && loggedIn() && !document.querySelector("dialog[open]")) closeWizard();
});

// Falls app.js den Erststart schon vor diesem Skript erkannt hat
if (typeof authMode !== "undefined" && authMode === "setup" && !$("auth").hidden) openWizard({ first: true });
