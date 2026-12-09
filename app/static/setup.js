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
  f_power_actions: "Neustart und Herunterfahren", f_updates: "Updates für Container und Agents", f_terminal: "SSH-Terminal im Browser",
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
  f_power_actions: "Restart and shut down", f_updates: "Updates for containers and agents", f_terminal: "SSH terminal in the browser",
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

// ---------------------------------------------------------------- Texte: Anmeldung, nächste Schritte, Agent, Proxmox
Object.assign(I18N.de, {
  wzS4Title: "Geräte fertig einrichten",
  devKind: "Was ist das für ein Gerät?", kind_linux: "Linux", kind_proxmox: "Proxmox", kind_watch: "Nur beobachten",
  kindHint_linux: "Raspberry Pi, VM, NAS oder Server mit Linux. Mit Anmeldung gibt es Terminal und mehr.",
  kindHint_proxmox: "Der Proxmox-Host selbst. Danach lassen sich VMs und Container anzeigen.",
  kindHint_watch: "Router, TV, Smart-Home-Geräte, Home Assistant OS, Windows: Hangar zeigt nur, ob es erreichbar ist. Keine Anmeldung nötig.",
  loginTitle: "Anmeldung auf dem Gerät",
  loginText: "Hangar meldet sich einmal damit an und hinterlegt seinen eigenen Schlüssel. Das Passwort wird nicht gespeichert.",
  loginUser: "Benutzername auf dem Gerät", loginUserPh: "z. B. pi oder dein Name", loginPass: "Passwort dieses Benutzers",
  loginSame: "Dieselben Daten wie bei:", loginPhUser: "benutzer", loginPhAddr: "adresse",
  loginNoPass: "Passwort leer lassen nur, wenn du Hangars Schlüssel schon selbst eingetragen hast.",
  loginKeep: "Passwort leer lassen, wenn die Anmeldung schon klappt.",
  loginRootWarn: "root darf sich auf Debian und Ubuntu meist nicht mit Passwort anmelden. Nimm besser deinen normalen Benutzer.",
  sshPortLabel: "SSH-Port", devEditTitle: "{name} bearbeiten", devSave: "Speichern und prüfen", devEdit: "Bearbeiten",
  devAdd: "Hinzufügen und prüfen", devLogin: "Anmeldung als {user}", devNextHint: "Weiter zeigt für jedes Gerät, was schon geht und was noch fehlt.",
  devLanFound: "Heimnetz-Adresse statt der Tailscale-Adresse {ts} eingetragen.",
  devTsWarn: "Das ist eine Tailscale-Adresse. Wake-on-LAN geht damit nicht, und Tailscale SSH kann Hangars Schlüssel ignorieren. Trag besser die Adresse aus dem Heimnetz ein (meist 192.168.…).",
  errNameAddr: "Bitte Name und Adresse eintragen.",
  errUser: "Es fehlt der Benutzername. Graue Beispiele im Feld zählen nicht. Ohne Anmeldung wähle „Nur beobachten“.",
  devRemoveAsk: "{name} entfernen? Eine Proxmox-Verbindung über dieses Gerät wird dabei getrennt.",
  ckIntro: "Pro Gerät siehst du, was schon geht, und darunter den nächsten Schritt.",
  ckWorks: "Geht:", ckNothingYet: "Noch keine Werte.", ckDetails: "Alle Prüfungen",
  ckAction_status: "An/Aus-Status", ckAction_pve: "VMs und Container", ckAction_stats: "CPU/RAM/Container",
  watchTitle: "Nur beobachten", watchText: "Hangar zeigt, ob das Gerät erreichbar ist. Mehr ist nicht eingerichtet.",
  watchNoSsh: "Kein SSH-Dienst auf diesem Gerät (bei Home Assistant OS normal). Hangar zeigt, ob es erreichbar ist.",
  watchAddLogin: "Doch eine Anmeldung einrichten",
  todoLogin: "Nächster Schritt: Anmeldung einrichten", todoLoginBtn: "Anmeldung einrichten",
  todoLoginDenied: "Trag Benutzername und Passwort ein, dann hinterlegt Hangar den Schlüssel selbst.",
  agentTitle: "Nächster Schritt: Agent installieren", agentRepair: "Agent neu installieren",
  agentText: "Ein kleines Programm auf dem Gerät. Damit zeigt Hangar CPU, RAM, Speicher und Container. Hangar kopiert alles selbst dorthin.",
  agentOpt_containers: "Hangar darf Container starten und stoppen", agentOpt_power: "Hangar darf das Gerät neu starten und ausschalten", agentOpt_updates: "Hangar darf Container und den Agent aktualisieren",
  agentBtn: "Agent installieren", agentCopying: "Kopiere auf das Gerät …", agentRunning: "Agent wird installiert",
  agentRunningText: "Beim ersten Mal dauert das ein paar Minuten.",
  agentManual: "Noch eine Zeile von dir",
  agentStep1: "Öffne auf deinem Computer das Terminal (Mac) oder PowerShell (Windows).",
  agentStep2: "Diese Zeile einfügen und Enter drücken:",
  agentStep3: "Er fragt nach dem Passwort von {user}. Beim Tippen sieht man nichts, das ist normal.",
  agentStep3Root: "Er fragt zuerst nach dem Passwort von {user}, dann nach dem root-Passwort. Beim Tippen sieht man nichts, das ist normal.",
  agentStepDocker: "Fehlt Docker, fragt er, ob er es installieren soll: j eingeben.",
  agentWaiting: "Hangar wartet auf den Agent und merkt selbst, wenn er läuft.",
  agentOnDevice: "Du bist schon auf dem Gerät angemeldet?",
  agentOk: "Agent läuft.", agentFailed: "Das hat nicht geklappt", agentRetry: "Nochmal versuchen",
  agentErr_install: "Die Installation auf dem Gerät ist abgebrochen. Die letzten Zeilen:",
  agentErr_timeout: "Der Agent hat sich nicht gemeldet. Lief der Befehl bis „Fertig“ durch? Eine Firewall darf Port 8765 nicht sperren.",
  agentErr_error: "Es ist ein Fehler aufgetreten.",
  agentNoToken: "In der .env dieses Hangar fehlt AGENT_TOKEN. Mit ./install.sh wird es angelegt.",
  pveTitle: "Nächster Schritt: Proxmox verbinden", pveText: "Dann zeigt Hangar den Host, alle VMs und Container.",
  pveAuto: "Automatisch verbinden", pveWorking: "Verbinde …",
  pveAutoHint: "Hangar legt auf Proxmox den Benutzer hangar@pve an, der nur lesen darf, samt eigenem Token.",
  pveNeedRoot: "Automatisch geht das mit der Anmeldung als root.",
  pveManual: "Token lieber selbst anlegen", pveManualText: "In der Proxmox-Shell ausführen, dann ID und Secret (Zeile „value“) hier eintragen:",
  pveTokenId: "Token-ID", pveSecret: "Secret", pveConnect: "Verbinden",
  pveOk: "Proxmox ist verbunden.", pveOff: "Trennen", pveLocked: "Proxmox ist in config.yml eingerichtet.",
  pveOffAsk: "Proxmox-Verbindung trennen? Das Token auf Proxmox bleibt bestehen, bis du es dort löschst.",
  featOff: "Ausgeschaltet: {list}.", featOn: "Einschalten", fixHint: "So behebst du das (auf deinem Computer ausführen):",
  virtualNote: "Das ist eine VM oder ein Container: Wake-on-LAN, SMART und Lüfter gibt es dort nicht.",
  cap_ssh_denied: "Die Anmeldung wurde abgelehnt: Hangars Schlüssel ist dort noch nicht hinterlegt.",
  cap_ssh_none: "Keine Anmeldung eingerichtet.", cap_ssh_refused: "Auf diesem Gerät läuft kein SSH-Dienst.",
  cap_virtual: "Gibt es in einer VM nicht.", cap_wol_rpi: "Ein Raspberry Pi lässt sich nicht per Netzwerk aufwecken.",
});
Object.assign(I18N.en, {
  wzS4Title: "Finish setting up devices",
  devKind: "What kind of device is this?", kind_linux: "Linux", kind_proxmox: "Proxmox", kind_watch: "Watch only",
  kindHint_linux: "Raspberry Pi, VM, NAS or server running Linux. With a sign-in you get a terminal and more.",
  kindHint_proxmox: "The Proxmox host itself. After this, VMs and containers can be shown.",
  kindHint_watch: "Router, TV, smart home devices, Home Assistant OS, Windows: Hangar only shows whether it is reachable. No sign-in needed.",
  loginTitle: "Sign-in on the device",
  loginText: "Hangar signs in once with this and adds its own key. The password is not stored.",
  loginUser: "User name on the device", loginUserPh: "e.g. pi or your name", loginPass: "Password of this user",
  loginSame: "The same as for:", loginPhUser: "user", loginPhAddr: "address",
  loginNoPass: "Leave the password empty only if you already added Hangar's key yourself.",
  loginKeep: "Leave the password empty if signing in already works.",
  loginRootWarn: "On Debian and Ubuntu root usually cannot sign in with a password. Better use your normal user.",
  sshPortLabel: "SSH port", devEditTitle: "Edit {name}", devSave: "Save and check", devEdit: "Edit",
  devAdd: "Add and check", devLogin: "Signs in as {user}", devNextHint: "Next shows for every device what already works and what is missing.",
  devLanFound: "Using the home network address instead of the Tailscale address {ts}.",
  devTsWarn: "This is a Tailscale address. Wake-on-LAN does not work with it, and Tailscale SSH may ignore Hangar's key. Better enter the address in your home network (usually 192.168.…).",
  errNameAddr: "Please enter name and address.",
  errUser: "The user name is missing. Grey examples in the field do not count. Without a sign-in choose “Watch only”.",
  devRemoveAsk: "Remove {name}? A Proxmox connection through this device is removed as well.",
  ckIntro: "For every device you see what already works, and below it the next step.",
  ckWorks: "Works:", ckNothingYet: "No values yet.", ckDetails: "All checks",
  ckAction_status: "On/off status", ckAction_pve: "VMs and containers", ckAction_stats: "CPU/RAM/containers",
  watchTitle: "Watch only", watchText: "Hangar shows whether the device is reachable. Nothing else is set up.",
  watchNoSsh: "No SSH service on this device (normal for Home Assistant OS). Hangar shows whether it is reachable.",
  watchAddLogin: "Set up a sign-in after all",
  todoLogin: "Next step: set up the sign-in", todoLoginBtn: "Set up sign-in",
  todoLoginDenied: "Enter user name and password and Hangar adds its key itself.",
  agentTitle: "Next step: install the agent", agentRepair: "Reinstall the agent",
  agentText: "A small program on the device. With it Hangar shows CPU, RAM, disks and containers. Hangar copies everything there itself.",
  agentOpt_containers: "Hangar may start and stop containers", agentOpt_power: "Hangar may restart and shut down the device", agentOpt_updates: "Hangar may update containers and the agent",
  agentBtn: "Install agent", agentCopying: "Copying to the device …", agentRunning: "Installing the agent",
  agentRunningText: "The first time this takes a few minutes.",
  agentManual: "One line left for you",
  agentStep1: "On your computer open Terminal (Mac) or PowerShell (Windows).",
  agentStep2: "Paste this line and press Enter:",
  agentStep3: "It asks for the password of {user}. Nothing shows while typing, that is normal.",
  agentStep3Root: "It first asks for the password of {user}, then for the root password. Nothing shows while typing, that is normal.",
  agentStepDocker: "If Docker is missing it asks whether to install it: type y.",
  agentWaiting: "Hangar is waiting for the agent and notices by itself when it runs.",
  agentOnDevice: "Already signed in on the device?",
  agentOk: "Agent is running.", agentFailed: "That did not work", agentRetry: "Try again",
  agentErr_install: "The installation on the device stopped. The last lines:",
  agentErr_timeout: "The agent did not show up. Did the command run until “Done”? A firewall must not block port 8765.",
  agentErr_error: "Something went wrong.",
  agentNoToken: "AGENT_TOKEN is missing in this Hangar's .env. ./install.sh creates it.",
  pveTitle: "Next step: connect Proxmox", pveText: "Then Hangar shows the host, all VMs and containers.",
  pveAuto: "Connect automatically", pveWorking: "Connecting …",
  pveAutoHint: "Hangar creates the read-only user hangar@pve on Proxmox, with its own token.",
  pveNeedRoot: "This works automatically with a sign-in as root.",
  pveManual: "Create the token yourself instead", pveManualText: "Run this in the Proxmox shell, then enter ID and secret (line “value”) here:",
  pveTokenId: "Token ID", pveSecret: "Secret", pveConnect: "Connect",
  pveOk: "Proxmox is connected.", pveOff: "Disconnect", pveLocked: "Proxmox is set up in config.yml.",
  pveOffAsk: "Disconnect Proxmox? The token stays on Proxmox until you delete it there.",
  featOff: "Switched off: {list}.", featOn: "Turn on", fixHint: "How to fix it (run on your computer):",
  virtualNote: "This is a VM or container: there is no Wake-on-LAN, SMART or fan control.",
  cap_ssh_denied: "Sign-in rejected: Hangar's key is not on the device yet.",
  cap_ssh_none: "No sign-in set up.", cap_ssh_refused: "No SSH service runs on this device.",
  cap_virtual: "Does not exist in a VM.", cap_wol_rpi: "A Raspberry Pi cannot be woken over the network.",
});

const WZ_STEPS = [["wzS1", "shield"], ["wzS2", "cpu"], ["wzS3", "plusbox"], ["wzS4", "check"], ["wzS5", "bell"], ["wzS6", "phone"]];
const CHECK_ORDER = ["docker", "wol", "nic_wol", "power", "smart", "fans", "tailscale", "scan"];
const CHECK_ICON = { smart: "disk", fans: "fan", wol: "power", nic_wol: "net", docker: "box", power: "restart", tailscale: "mesh", scan: "radar" };
const WZ = { open: false, first: false, step: 0, st: null, ts: null, tsLoading: false, scan: null, scanning: false, src: "ts",
  form: null, busy: false, msg: "", checking: new Set(), alertsDraft: null,
  opened: new Set(), working: new Set(), refreshed: new Set(), jobTimer: null };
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
        ${authState?.setup_token_required ? `<label>${t("setupCode")}<input name="setup_token" autocomplete="off" required autocapitalize="none" spellcheck="false"></label><p class="muted">${t("setupCodeHint")}</p>` : ""}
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
      <div class="wz-toggles">${["container_actions", "wol", "power_actions", "terminal", "updates"].map(feat).join("")}</div>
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
  ["container_actions", "wol", "power_actions", "terminal", "updates"].forEach((k) => { const i = f.elements[k]; if (i && !i.disabled) features[k] = i.checked; });
  const body = { name: f.elements.name?.value || "", features, ssh_user: features.terminal ? f.elements.ssh_user.value : "",
    ssh_port: Number(f.elements.ssh_port?.value || 22), password: features.terminal ? f.elements.password.value : "" };
  const r = await elevated(() => api("/api/setup/local", body));
  if (r.ssh && r.ssh.state !== "ok") toast(capText(r.ssh), true);
  await loadSetup();
  return true;
}

// ---------------------------------------------------------------- Schritt 3: Geräte (Tailscale, Scan, manuell)
const addedAddr = () => new Set((WZ.st?.hosts || []).flatMap((h) => [h.address, h.lan_ip]));
const isTailscaleAddr = (a) => /^100\.(6[4-9]|[7-9]\d|1[01]\d|12[0-7])\./.test(a || "") || /^fd7a:115c:a1e0:/i.test(a || "") || /\.ts\.net$/i.test(a || "");
const hostKind = (h) => h.kind || (WZ.st?.proxmox?.device === h.name ? "proxmox" : h.ssh ? "linux" : "watch");
const machineOf = (h) => `${h.agent ? "host" : "dev"}:${h.name}`;
const snippet = (cmd) => `<div class="wz-cmd"><pre class="snippet selectable">${esc(cmd)}</pre>
  <button type="button" class="btn small" data-wz="copy" data-cmd="${esc(cmd)}">${t("termCopyCmd")}</button></div>`;

function devForm() {
  const f = WZ.form || { source: "manual" };
  const kind = f.kind || "linux", login = kind !== "watch";
  const pub = WZ.st?.pubkey || "";
  const cmd = `mkdir -p ~/.ssh && echo '${pub}' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys`;
  return `<form id="wz-dev" class="wz-form wz-box" autocomplete="off" novalidate>
    <div class="wz-box-head"><span class="wz-ic">${icon(f.source === "tailscale" ? "mesh" : f.source === "scan" ? "radar" : "pen")}</span>
      <div><b>${f.previous ? esc(t("devEditTitle", { name: f.previous })) : t("devFormTitle")}</b>${!f.previous && f.source !== "manual" ? ` <small class="muted">${t(f.source === "tailscale" ? "devFromTs" : "devFromScan")}</small>` : ""}</div></div>
    <input type="hidden" name="source" value="${esc(f.source)}"><input type="hidden" name="os" value="${esc(f.os || "")}">
    <input type="hidden" name="previous" value="${esc(f.previous || "")}"><input type="hidden" name="kind" value="${esc(kind)}">
    <div class="wz-row2"><label>${t("devName")}<input name="name" required maxlength="40" value="${esc(f.name || "")}" placeholder="NAS"></label>
      <label>${t("devAddress")}<input name="address" required value="${esc(f.address || "")}" autocapitalize="none" spellcheck="false" placeholder="192.168.1.20"></label></div>
    ${f.lanFrom ? `<p class="hint">${esc(t("devLanFound", { ts: f.lanFrom }))}</p>` : ""}
    <p class="wz-warn" id="wz-tswarn" ${isTailscaleAddr(f.address) ? "" : "hidden"}>${t("devTsWarn")}</p>
    <div class="wz-field"><span class="wz-label">${t("devKind")}</span>
      <div class="seg wz-kind" role="group">${["linux", "proxmox", "watch"].map((k) =>
        `<button type="button" data-wz="kind" data-kind="${k}" aria-pressed="${k === kind}">${t("kind_" + k)}</button>`).join("")}</div>
      <p class="hint">${t("kindHint_" + kind)}</p></div>
    ${login ? `<div class="wz-login">
      <b>${t("loginTitle")}</b>
      <p class="muted">${t("loginText")}</p>
      <label>${t("loginUser")}<input name="ssh_user" value="${esc(f.ssh_user || "")}" autocapitalize="none" autocorrect="off" spellcheck="false" placeholder="${esc(t("loginUserPh"))}"></label>
      <label>${t("loginPass")}<input name="password" type="password" autocomplete="off"></label>
      <p class="wz-warn" id="wz-rootwarn" ${kind === "linux" && f.ssh_user === "root" ? "" : "hidden"}>${t("loginRootWarn")}</p>
      <p class="wz-example">${t("loginSame")} <code id="wz-sshline"></code></p>
      <p class="hint">${t(f.previous && f.had_ssh ? "loginKeep" : "loginNoPass")}</p>
      <details class="wz-more" data-wz-open="keyself" ${WZ.opened.has("keyself") ? "open" : ""}><summary>${t("sshKeySelf")}</summary><p class="muted">${t("sshKeyCmd")}</p>${snippet(cmd)}</details>
    </div>` : ""}
    <details class="wz-more" data-wz-open="adv" ${WZ.opened.has("adv") ? "open" : ""}><summary>${t("devAdvanced")}</summary>
      ${login ? `<label>${t("sshPortLabel")}<input name="ssh_port" type="number" min="1" max="65535" value="${esc(f.ssh_port || 22)}"></label>` : ""}
      <label>${t("devMac")}<input name="mac" value="${esc(f.mac || "")}" autocapitalize="none" spellcheck="false" placeholder="a8:a1:59:12:34:56"></label>
      ${login ? `<label>${t("devAgent")}<input name="agent" value="${esc(f.agent || "")}" autocapitalize="none" spellcheck="false" placeholder="https://192.168.1.20:8765"></label>
      <p class="hint">${t("devAgentHint")}</p>` : ""}</details>
    <p class="wz-error" id="wz-err" role="alert">${esc(WZ.msg)}</p>
    <button class="btn primary wide" type="submit" ${WZ.busy ? "disabled" : ""}>${WZ.busy ? `${icon("restart")}${t("devAdding")}` : `${icon("check")}${t(f.previous ? "devSave" : "devAdd")}`}</button>
    ${f.previous ? `<button type="button" class="btn ghost wide" data-wz="formclose">${t("cancel")}</button>` : ""}
  </form>`;
}
// Was gerade im Formular steht (beim Umschalten der Geräteart darf nichts verloren gehen)
function formValues() {
  const f = $("wz-dev"); if (!f) return WZ.form;
  const v = Object.fromEntries(new FormData(f).entries());
  return { ...WZ.form, ...v };
}
function bindDevForm() {
  const f = $("wz-dev"); if (!f) return;
  if (f.elements.password && WZ.form?.password) f.elements.password.value = WZ.form.password;
  const live = () => {
    const user = f.elements.ssh_user?.value.trim(), addr = f.elements.address.value.trim();
    if ($("wz-sshline")) $("wz-sshline").textContent = `ssh ${user || t("loginPhUser")}@${addr || t("loginPhAddr")}`;
    if ($("wz-rootwarn")) $("wz-rootwarn").hidden = !(user === "root" && f.elements.kind.value === "linux");
    $("wz-tswarn").hidden = !isTailscaleAddr(addr);
  };
  f.addEventListener("input", () => { WZ.form = formValues(); live(); });
  live();
  f.addEventListener("submit", async (e) => {
    e.preventDefault();
    const v = formValues();
    WZ.form = v; WZ.msg = "";
    const login = v.kind !== "watch";
    if (!String(v.name || "").trim() || !String(v.address || "").trim()) WZ.msg = t("errNameAddr");
    else if (login && !String(v.ssh_user || "").trim()) WZ.msg = t("errUser");
    if (WZ.msg) { renderWizard(); showFormError(); return; }
    WZ.busy = true; renderWizard();
    try {
      const body = { name: v.name, address: v.address, mac: v.mac || "", source: v.source, os: v.os || "", kind: v.kind, previous: v.previous || "",
        ssh_user: login ? v.ssh_user : "", ssh_port: Number(v.ssh_port || 22), password: login ? v.password || "" : "", agent: login ? v.agent || "" : "" };
      let r;
      try { r = await elevated(() => api("/api/setup/hosts", body)); }
      catch (ex) {
        const fp = ex.status === 409 && ex.data?.detail?.confirm_cert;
        if (!fp || !window.confirm(t("certConfirm", { fp }))) throw ex;
        r = await elevated(() => api("/api/setup/hosts", { ...body, agent_fp: fp }));
      }
      toast(r.key_installed ? t("keyInstalled") : t("devAdded", { name: r.name }));
      WZ.form = null; WZ.busy = false; if (WZ.src === "manual") WZ.src = "ts";
      await loadSetup(); renderWizard();
      setTimeout(() => $("wz-added")?.scrollIntoView({ behavior: "smooth", block: "start" }), 30);
      return;
    } catch (ex) { WZ.msg = ex.cancelled ? "" : ex.message; }
    WZ.busy = false; renderWizard(); showFormError();
  });
}
const showFormError = () => setTimeout(() => $("wz-err")?.scrollIntoView({ behavior: "smooth", block: "center" }), 30);
function editDevice(name) {
  const h = (WZ.st?.hosts || []).find((x) => x.name === name); if (!h) return;
  WZ.step = 2; WZ.msg = ""; WZ.src = "none";
  const kind = h.kind || (WZ.st?.proxmox?.device === h.name ? "proxmox" : "linux");
  WZ.form = { source: h.source || "manual", os: h.os || "", previous: h.name, name: h.name, address: h.address, mac: h.mac || "",
    kind, ssh_user: h.ssh?.user || (kind === "proxmox" ? "root" : ""), ssh_port: h.ssh?.port || 22, agent: h.agent || "", had_ssh: !!h.ssh };
  renderWizard();
  setTimeout(() => $("wz-dev")?.scrollIntoView({ behavior: "smooth", block: "start" }), 30);
}
function formFromFound(kind, i) {
  if (kind === "ts") {
    const p = WZ.ts.peers[+i];
    const os = String(p.os || "").toLowerCase();
    return { source: "tailscale", name: (p.name || "").slice(0, 40), address: p.lan || p.ip, lanFrom: p.lan ? p.ip : "", os: p.os,
      kind: os === "linux" ? "linux" : "watch" };
  }
  const d = WZ.scan.devices[+i];
  const k = d.hint === "proxmox" ? "proxmox" : d.ports.includes("ssh") ? "linux" : "watch";
  return { source: "scan", name: ((d.name || "").split(".")[0] || (d.hint ? t("hint_" + d.hint) : d.ip)).slice(0, 40), address: d.ip,
    mac: d.mac || "", kind: k, ssh_user: k === "proxmox" ? "root" : "" };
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
      const added = have.has(p.ip) || (p.lan && have.has(p.lan));
      return `<div class="wz-item"><span class="dot ${p.online ? "s-good" : "s-idle"}"></span>
        <div class="wz-item-main"><b>${esc(p.name)}</b><small class="muted">${esc([p.lan || p.ip, osLabel(p.os), p.online ? t("online") : t("offline")].filter(Boolean).join(" · "))}</small></div>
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
  return `<h3 class="wz-h3" id="wz-added">${t("devList")}</h3>${hs.length ? `<div class="wz-list">${hs.map((h) => `<div class="wz-item">
      <span class="wz-ic sm">${icon(h.agent ? "server" : "monitor")}</span>
      <div class="wz-item-main"><b>${esc(h.name)}</b><small class="muted">${esc(h.address)}</small>
        <small class="muted">${esc(h.ssh ? t("devLogin", { user: h.ssh.user }) : t("kind_watch"))}</small></div>
      <div class="wz-item-btns"><button type="button" class="btn small" data-wz="edit" data-name="${esc(h.name)}">${t("devEdit")}</button>
        <button type="button" class="btn small danger" data-wz-del="${esc(h.name)}" aria-label="${t("devRemove")}" title="${t("devRemove")}">${icon("x")}</button></div></div>`).join("")}</div>
      <p class="hint">${t("devNextHint")}</p>`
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

// ---------------------------------------------------------------- Schritt 4: je Gerät, was geht und was der nächste Schritt ist
const jobOf = (name) => (WZ.st?.jobs || {})[name];
const pveHere = (h) => WZ.st?.proxmox?.device === h.name && WZ.st?.proxmox?.connected;
const looksLikePve = (h, c) => hostKind(h) === "proxmox" || !!c?.system?.pveum;

function activeActions(h, c) {
  const F = WZ.st?.features || {}, caps = c?.caps || {}, out = [];
  if (c?.reach?.state === "ok") out.push("status");
  if (F.wol && (h.mac || c?.mac) && caps.wol?.state !== "off") out.push("wake");
  if (F.power_actions && ((c?.ssh?.state === "ok" && caps.power?.state === "ok") || (c?.caps?.agent_actions || []).includes("power"))) out.push("power");
  if (F.terminal && c?.ssh?.state === "ok") out.push("terminal");
  if (h.agent && c?.agent?.state === "ok") out.push("stats");
  if (pveHere(h)) out.push("pve");
  return out;
}
const todo = (ic, title, body, cls = "") => `<div class="wz-todo ${cls}"><span class="wz-ic sm">${icon(ic)}</span><div><b>${title}</b>${body}</div></div>`;
const done = (text) => `<p class="wz-active">${icon("check")}<span>${text}</span></p>`;
const editBtn = (h, label, primary = true) => `<button type="button" class="btn ${primary ? "primary" : ""} wide" data-wz="edit" data-name="${esc(h.name)}">${label}</button>`;

function loginBlock(h, c) {
  if (c.ssh?.state === "ok") return "";
  if (hostKind(h) === "watch") {
    return todo("monitor", t("watchTitle"), `<p class="muted">${t(c.ssh?.code === "ssh_refused" ? "watchNoSsh" : "watchText")}</p>
      <button type="button" class="btn small" data-wz="edit" data-name="${esc(h.name)}">${t("watchAddLogin")}</button>`, "calm");
  }
  return todo("shield", t("todoLogin"), `<p class="muted">${esc(capText(c.ssh))}</p>
    ${c.ssh?.code === "ssh_denied" ? `<p class="muted">${t("todoLoginDenied")}</p>` : ""}${editBtn(h, t("todoLoginBtn"))}`);
}

function jobBlock(h, job) {
  if (job.state === "running") return todo("box", t("agentRunning"), `<p class="muted wz-loading">${icon("restart")}${t("agentRunningText")}</p>`);
  if (job.state === "done") return "";
  if (job.state === "failed") {
    return todo("box", t("agentFailed"), `<p class="muted">${t("agentErr_" + (job.error || "error"))}</p>
      ${job.log ? `<pre class="snippet selectable wz-log">${esc(job.log)}</pre>` : ""}
      <button type="button" class="btn small" data-wz="agentcancel" data-name="${esc(h.name)}">${t("agentRetry")}</button>`, "bad");
  }
  return todo("box", t("agentManual"), `<ol class="wz-ol">
      <li>${t("agentStep1")}</li>
      <li>${t("agentStep2")}${snippet(job.command)}</li>
      <li>${esc(t(job.asks_root ? "agentStep3Root" : "agentStep3", { user: job.user }))}${job.docker ? "" : ` ${t("agentStepDocker")}`}</li></ol>
    <p class="muted wz-loading">${icon("restart")}${t("agentWaiting")}</p>
    <details class="wz-more" data-wz-open="dev-${esc(h.name)}" ${WZ.opened.has("dev-" + h.name) ? "open" : ""}><summary>${t("agentOnDevice")}</summary>${snippet(job.device_command)}</details>
    <button type="button" class="btn small ghost" data-wz="agentcancel" data-name="${esc(h.name)}">${t("cancel")}</button>`);
}

function agentBlock(h, c) {
  const job = jobOf(h.name);
  if (job && job.state !== "done") return jobBlock(h, job);
  if (c.ssh?.state !== "ok" || looksLikePve(h, c)) return "";
  if (h.agent && c.agent?.state === "ok") return done(t("agentOk"));
  if (!WZ.st?.agent_possible) return todo("box", t("agentTitle"), `<p class="muted">${t("agentNoToken")}</p>`, "bad");
  const F = WZ.st?.features || {};
  const opt = (k, on) => `<label class="wz-opt"><input type="checkbox" data-agent-opt="${k}" ${on ? "checked" : ""}><span>${t("agentOpt_" + k)}</span></label>`;
  return todo("box", t(h.agent ? "agentRepair" : "agentTitle"), `<p class="muted">${h.agent ? esc(capText(c.agent)) : t("agentText")}</p>
    ${opt("containers", F.container_actions)}${opt("power", F.power_actions)}${opt("updates", F.updates)}
    <button type="button" class="btn primary wide" data-wz="agent" data-name="${esc(h.name)}" ${WZ.working.has(h.name) ? "disabled" : ""}>
      ${WZ.working.has(h.name) ? `${icon("restart")}${t("agentCopying")}` : `${icon("download")}${t("agentBtn")}`}</button>`);
}

function proxmoxBlock(h, c) {
  if (!looksLikePve(h, c)) return "";
  const P = WZ.st?.proxmox || {};
  if (P.locked) return done(t("pveLocked"));
  if (pveHere(h)) return done(t("pveOk")) + `<button type="button" class="btn small ghost" data-wz="pveoff">${t("pveOff")}</button>`;
  if (P.connected) return "";
  const asRoot = c.ssh?.state === "ok" && (h.ssh?.user === "root" || c.system?.sudo_nopw);
  const manualCmd = "pveum user add hangar@pve\npveum acl modify / --users hangar@pve --roles PVEAuditor\npveum user token add hangar@pve hangar --privsep 0";
  return todo("server", t("pveTitle"), `<p class="muted">${t("pveText")}</p>
    ${asRoot ? `<button type="button" class="btn primary wide" data-wz="pve" data-name="${esc(h.name)}" ${WZ.working.has(h.name) ? "disabled" : ""}>
        ${WZ.working.has(h.name) ? `${icon("restart")}${t("pveWorking")}` : `${icon("check")}${t("pveAuto")}`}</button><p class="hint">${t("pveAutoHint")}</p>`
      : `<p class="muted">${t("pveNeedRoot")}</p>${editBtn(h, t("todoLoginBtn"))}`}
    <details class="wz-more" data-wz-open="pve-${esc(h.name)}" ${WZ.opened.has("pve-" + h.name) ? "open" : ""}><summary>${t("pveManual")}</summary>
      <p class="muted">${t("pveManualText")}</p>${snippet(manualCmd)}
      <div class="wz-form"><label>${t("pveTokenId")}<input data-pve="id" autocapitalize="none" spellcheck="false" placeholder="hangar@pve!hangar"></label>
        <label>${t("pveSecret")}<input data-pve="secret" type="password" autocomplete="off"></label>
        <button type="button" class="btn small" data-wz="pvemanual" data-name="${esc(h.name)}">${t("pveConnect")}</button></div></details>`);
}

function featureHints(h, c) {
  const F = WZ.st?.features || {};
  const off = c.ssh?.state === "ok" ? [!F.terminal && t("f_terminal"), !F.power_actions && c.caps?.power?.state === "ok" && t("f_power_actions")].filter(Boolean) : [];
  return off.length ? `<p class="hint">${esc(t("featOff", { list: off.join(", ") }))} <button type="button" class="linkbtn" data-wz="features">${t("featOn")}</button></p>` : "";
}

function detailRows(h, c) {
  const row = (label, v) => (v ? `<div class="cap-row"><div><b>${label}</b><p class="muted">${esc(capText(v))}</p></div>${capBadge(v)}</div>` : "");
  const mac = h.mac || c.mac;
  const caps = CAP_KEYS.filter((k) => c.ssh?.state === "ok" || h.agent).map((k) => {
    const v = c.caps?.[k];
    if (!capKnown(v) || v.code === "virtual") return "";
    return row(capLabel(k), v) + (c.fixes?.[k] ? `<div class="wz-fix"><p class="hint">${t("fixHint")}</p>${snippet(c.fixes[k])}</div>` : "");
  }).join("");
  return `<div class="cap-list">${row(t("ckReach"), c.reach)}${hostKind(h) === "watch" ? "" : row(t("ckSsh"), c.ssh)}${h.agent ? row(t("ckAgent"), c.agent) : ""}
    <div class="cap-row"><div><b>${t("ckMac")}</b><p class="muted">${esc(mac || t("ckMacMissing"))}</p></div>${status(mac ? "good" : "idle", mac ? t("capst_ok") : t("capst_unknown"), true)}</div>
    ${caps}</div>${c.virtual ? `<p class="hint">${t("virtualNote")}</p>` : ""}`;
}

function deviceCheckCard(h, machine, fromConfig) {
  const c = h.check, busy = WZ.checking.has(machine);
  const acts = c ? activeActions(h, c) : [];
  const head = `<div class="wz-box-head"><span class="wz-ic">${icon(h.agent ? "server" : "monitor")}</span>
      <div><b>${esc(h.name)}</b><p class="muted">${esc([h.address, fromConfig ? t("ckFromConfig") : ""].filter(Boolean).join(" · "))}</p></div>
      <button type="button" class="btn small" data-wz-check="${esc(machine)}" ${busy ? "disabled" : ""} aria-label="${t("recheck")}" title="${t("recheck")}">${icon("restart")}${c ? "" : t("ckDevice")}</button></div>`;
  if (!c) return `<section class="wz-box wz-dev" data-device="${esc(h.name)}">${head}</section>`;
  const works = acts.length ? `<div class="cap-chips"><span class="wz-label">${t("ckWorks")}</span>${acts.map((a) => `<span class="cap-chip ok">${icon("check")}${t("ckAction_" + a)}</span>`).join("")}</div>`
    : `<p class="muted">${t("ckNothingYet")}</p>`;
  const next = fromConfig ? "" : loginBlock(h, c) + proxmoxBlock(h, c) + agentBlock(h, c) + featureHints(h, c);
  return `<section class="wz-box wz-dev" data-device="${esc(h.name)}">${head}${works}${next}
    <details class="wz-more" data-wz-open="all-${esc(h.name)}" ${WZ.opened.has("all-" + h.name) || fromConfig ? "open" : ""}><summary>${t("ckDetails")}</summary>${detailRows(h, c)}</details>
  </section>`;
}
function step4() {
  const own = (WZ.st?.hosts || []).map((h) => deviceCheckCard(h, machineOf(h), false));
  const cfg = (WZ.st?.config_hosts || []).map((h) => deviceCheckCard({ name: h.name, agent: h.agent, check: h.check, ssh: h.ssh }, h.machine, true));
  const all = own.concat(cfg);
  if (!all.length) return `<p class="muted">${t("ckNone")}</p>`;
  return `<p class="muted">${t("ckIntro")}</p><div class="wz-actions"><button type="button" class="btn small" data-wz="checkall">${icon("restart")}${t("ckAll")}</button></div>${all.join("")}`;
}
async function runCheck(machine) {
  WZ.checking.add(machine); renderWizard();
  try { await api("/api/setup/check", { machine }); await loadSetup(); } catch (e) { toast(e.message, true); }
  WZ.checking.delete(machine); renderWizard();
}
// Prüfungen aus einer älteren Version kennen das System noch nicht: einmal nachholen
function refreshOldChecks() {
  for (const h of WZ.st?.hosts || []) {
    if (h.check?.ssh?.state === "ok" && !h.check.system && !WZ.refreshed.has(h.name)) { WZ.refreshed.add(h.name); runCheck(machineOf(h)); }
  }
}
// Solange eine Installation läuft, den Stand nachsehen; neu zeichnen nur, wenn sich etwas geändert hat
function watchJobs() {
  const open = () => Object.values(WZ.st?.jobs || {}).some((j) => j.state === "running" || j.state === "manual");
  if (WZ.jobTimer || !open()) return;
  WZ.jobTimer = setTimeout(async () => {
    WZ.jobTimer = null;
    if (!WZ.open) return;
    try {
      const { jobs } = await api("/api/setup/jobs");
      const changed = Object.entries(jobs).filter(([n, j]) => WZ.st.jobs?.[n]?.state !== j.state);
      if (changed.length) {
        await loadSetup();
        if (changed.some(([, j]) => j.state === "done")) toast(t("agentOk"));
        if (WZ.step === 3) renderWizard();
      }
    } catch { /* nächste Runde */ }
    watchJobs();
  }, 4000);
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
        await api("/api/auth/setup", { username: f.elements.username.value, password: f.elements.password.value, setup_token: f.elements.setup_token?.value || "" });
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
    bindDevForm();
  },
  3: () => { refreshOldChecks(); watchJobs(); },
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
  ["container_actions", "wol", "power_actions", "terminal", "updates"].forEach((k) => { const i = f.elements[k]; if (i && !i.disabled) i.checked = fd.has(k); });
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
    if (src) { WZ.src = src.dataset.wzSrc; if (WZ.src === "manual" && (!WZ.form || WZ.form.previous)) WZ.form = { source: "manual" }; if (WZ.src !== "manual" && (WZ.form?.previous || (WZ.form?.source === "manual" && !WZ.form.name))) WZ.form = null; WZ.msg = ""; renderWizard(); return; }
    if (take) {
      const [kind, i] = take.dataset.wzTake.split(":");
      WZ.form = formFromFound(kind, i);
      WZ.msg = ""; renderWizard();
      setTimeout(() => { $("wz-dev")?.scrollIntoView({ behavior: "smooth", block: "start" }); }, 30);
      return;
    }
    if (go) { const to = +go.dataset.wzGo; if (to !== WZ.step && await leaveStep(to < WZ.step)) { WZ.step = to; WZ.msg = ""; renderWizard(); $("wz-body")?.scrollTo?.(0, 0); } return; }
    if (del) { if (!confirm(t("devRemoveAsk", { name: del.dataset.wzDel }))) return; await api(`/api/setup/hosts/${encodeURIComponent(del.dataset.wzDel)}`, undefined, "DELETE"); await loadSetup(); renderWizard(); return; }
    if (chk) { await runCheck(chk.dataset.wzCheck); return; }
    const act = b.dataset.wz;
    if (act === "open") { openWizard({ step: 0 }); return; }
    if (act === "device") { await openWizard({ step: 3 }); focusDevice(b.dataset.name); return; }
    if (act === "edit") { editDevice(b.dataset.name); return; }
    if (act === "formclose") { WZ.form = null; WZ.msg = ""; WZ.step = 3; renderWizard(); return; }
    if (act === "kind") {
      const v = formValues(), kind = b.dataset.kind;
      if (kind === "proxmox" && !v.ssh_user) v.ssh_user = "root";
      if (kind !== "proxmox" && v.kind === "proxmox" && v.ssh_user === "root") v.ssh_user = "";
      WZ.form = { ...v, kind }; WZ.msg = ""; renderWizard(); return;
    }
    if (act === "features") { WZ.step = 1; renderWizard(); wzEl().scrollTo?.(0, 0); return; }
    if (act === "agent") {
      const name = b.dataset.name, box = b.closest(".wz-todo");
      const opt = (k) => !!box.querySelector(`[data-agent-opt="${k}"]`)?.checked;
      const body = { name, containers: opt("containers"), power: opt("power"), updates: opt("updates"), lang };
      WZ.working.add(name); renderWizard();
      try { await elevated(() => api("/api/setup/agent", body)); }
      catch (ex) { if (!ex.cancelled) toast(ex.message, true); }
      WZ.working.delete(name); await loadSetup(); renderWizard(); focusDevice(name); return;
    }
    if (act === "agentcancel") { await api(`/api/setup/agent/${encodeURIComponent(b.dataset.name)}`, undefined, "DELETE"); await loadSetup(); renderWizard(); return; }
    if (act === "pve" || act === "pvemanual") {
      const name = b.dataset.name, box = b.closest(".wz-todo");
      const body = { name };
      if (act === "pvemanual") {
        body.token_id = box.querySelector('[data-pve="id"]').value; body.token_secret = box.querySelector('[data-pve="secret"]').value;
        if (!body.token_id || !body.token_secret) { toast(t("pveManualText"), true); return; }
      }
      if (act === "pve") { WZ.working.add(name); renderWizard(); }
      try { await elevated(() => api("/api/setup/proxmox", body)); toast(t("pveOk")); }
      catch (ex) { if (!ex.cancelled) toast(ex.message, true); if (act === "pvemanual") return; }
      WZ.working.delete(name); await loadSetup(); renderWizard(); focusDevice(name); return;
    }
    if (act === "pveoff") {
      if (!confirm(t("pveOffAsk"))) return;
      await elevated(() => api("/api/setup/proxmox", undefined, "DELETE")); await loadSetup(); renderWizard(); return;
    }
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
    if (act === "copy") { const ok = await copyText(b.dataset.cmd); b.textContent = ok ? t("copied") : t("copyManual"); return; }
    if (act === "checkall") {
      const ms = [...(WZ.st?.hosts || []).map(machineOf), ...(WZ.st?.config_hosts || []).map((h) => h.machine)];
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
// Aufgeklappte Bereiche bleiben beim Neuzeichnen offen
document.addEventListener("toggle", (e) => {
  const key = e.target.dataset?.wzOpen;
  if (key) { if (e.target.open) WZ.opened.add(key); else WZ.opened.delete(key); }
}, true);
function focusDevice(name) {
  setTimeout(() => [...document.querySelectorAll(".wz-dev")].find((el) => el.dataset.device === name)?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
}
document.addEventListener("keydown", (e) => {
  if (e.key === "Escape" && WZ.open && loggedIn() && !document.querySelector("dialog[open]")) closeWizard();
});

// Falls app.js den Erststart schon vor diesem Skript erkannt hat
if (typeof authMode !== "undefined" && authMode === "setup" && !$("auth").hidden) openWizard({ first: true });
