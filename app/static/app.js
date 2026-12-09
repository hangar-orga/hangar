const REFRESH_MS = 5000;
const openDetails = new Set();
const $ = (id) => document.getElementById(id);
const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const store = { get: (k, d) => localStorage.getItem(k) ?? d, set: (k, v) => localStorage.setItem(k, v) };

// ---------------------------------------------------------------- Sprache
const I18N = {
  de: {
    loading: "lädt …", asOf: "Stand {time}", unreachableRetry: "Dashboard nicht erreichbar, versuche es erneut …",
    modTitle: "Funktionen", modText: "Was du ausschaltest, verschwindet auf allen Geräten. Was dein System nicht kann, steht hier gar nicht.",
    mod_container_actions: "Container starten und stoppen", mod_wol: "Wake-on-LAN", mod_power_actions: "Neustart und Herunterfahren", mod_updates: "Updates",
    mod_terminal: "Terminal", mod_sensors: "Temperaturen und Lüfter", mod_smart: "Festplatten (SMART)", mod_energy: "Stromverbrauch",
    mod_network: "Seite „Netzwerk“", mod_services: "Dienste",
    arrange: "Anordnen", arrangeHint: "Mit den Pfeilen verschieben, Überschrift antippen klappt ein.", arrangeDone: "Fertig", arrangeReset: "Zurücksetzen", moveUp: "Nach vorne", moveDown: "Nach hinten",
    ws_small: "Klein", ws_medium: "Mittel", ws_large: "Groß", wNone: "Ohne", wBlocks: "Inhalt und Reihenfolge", wMetrics: "Werte", wTitle: "Überschrift",
    wb_hosts: "Hosts", wb_services: "Dienste-Liste", wb_problems: "Probleme", wb_counts: "Zähler", wm_cpu: "CPU", wm_mem: "RAM", wm_disk: "Platte", wm_temp: "Temperatur",
    wAllGood: "Alles läuft", wHint: "Die Vorschau ist eine Annäherung. Auf kleinen und mittleren Widgets passt die Dienste-Liste nur, wenn Hosts aus sind. Das echte Widget übernimmt Änderungen beim nächsten Aktualisieren (iOS entscheidet wann, meist in einigen Minuten). Einmalig nötig: das Skript unter Sicherheit → iPhone-Widget neu kopieren. Sperrbildschirm-Widgets färbt iOS selbst.",
    optional: "optional", lockedTitle: "Hangar ist gesperrt", usePassword: "Mit Passwort entsperren", needPasskeyHere: "Laut deiner Regel geht das nur mit Passkey (Face ID). Auf diesem Gerät oder unter dieser Adresse gibt es keinen.",
    polTitle: "Wann nachfragen?", pa_app: "App öffnen", pa_terminal: "Terminal", pa_power: "Neustart, Ausschalten, Lüfter", pa_containers: "Container starten/stoppen",
    pm_auto: "Automatisch", pm_off: "Nicht nachfragen", pm_passkey: "Nur Face ID / Passkey", pm_totp: "Code aus der Authenticator-App", pm_password: "Passwort (+ Code)", pm_strong: "Face ID oder Passwort",
    lockAfter: "Sperren nach {n} Min. weg", everyTime: "Jedes Mal fragen", remember10: "10 Minuten merken",
    polHint: "„Automatisch“ sperrt die App mit Face ID, sobald Zwei-Faktor und ein Passkey eingerichtet sind. Beim Ändern dieser Regeln wird immer Face ID oder Passwort mit Code verlangt, so kannst du dich nicht aussperren.",
    polNoPasskey: "Face ID ist noch nicht wählbar: Dafür unter „Passkeys“ zuerst einen anlegen (geht nur über eine HTTPS-Adresse).",
    textSize: "Schriftgröße", colors: "Farben", size_s: "Klein", size_m: "Normal", size_l: "Groß", size_xl: "Sehr groß",
    overview: "Übersicht", services: "Dienste", network: "Netzwerk", updates: "Updates", refresh: "Aktualisieren", pullRefresh: "Loslassen zum Aktualisieren",
    err_timeout: "antwortet nicht (Zeitüberschreitung)", err_unreachable: "ist nicht erreichbar", err_auth: "lehnt den Zugriff ab (Token falsch?)", err_tls_changed: "zeigt ein anderes HTTPS-Zertifikat als sonst",
    err_http: "meldet einen Fehler", err_other: "Abfrage fehlgeschlagen",
    errHint_timeout: "Startet gerade, ist aus oder Tailscale ist getrennt.", errHint_unreachable: "Aus, Agent gestoppt oder falsche Adresse.", errHint_tls_changed: "Hangar sendet dorthin nichts mehr. Neu installiert? Dann im Assistenten unter Selbsttest > Zertifikate neu bestätigen.",
    errHint_auth: "AGENT_TOKEN bzw. Proxmox-Token prüfen.", errHint_http: "Details im Log des Dashboards.", errHint_other: "Details im Log des Dashboards.",
    ports: "Ports", actions: "Aktionen", ctStart: "Starten", ctStop: "Stoppen", ctRestart: "Neu starten",
    confirmStop: "Container „{name}“ auf {host} stoppen?", confirmRestart: "Container „{name}“ auf {host} neu starten?",
    actionDone: "{name}: {action} ausgeführt", actionFailed: "{name}: {err}", protectedCt: "Geschützt (Dashboard/Agent)",
    hostNet: "Host-Netz", noPorts: "–", ipLan: "LAN", ipTailscale: "Tailscale", ipDocker: "Docker",
    updTitle: "Updates", updIntro: "Container aller Hosts und die Hangar-Agents aktualisieren: von Hand oder automatisch zur eingestellten Uhrzeit. Nur öffentliche Images; Hangar selbst wird nie angefasst.",
    updOff: "Updates sind ausgeschaltet. Einschalten unter Einstellungen → Funktionen („Updates für Container und Agents“).", updVersion: "Hangar {v}",
    updCheckAll: "Alle prüfen", updRunAll: "Alle aktualisieren", updRun: "Aktualisieren", updCheck: "Prüfen", updAvail: "Update verfügbar", updCurrent: "aktuell", updUnknown: "nicht geprüft",
    updAgent: "Agent", updAgentOld: "Agent {v}: veraltet", updAgentNew: "Agent aktuell", updAgentRun: "Agent aktualisieren", updAgentUnknown: "Agent: Version unbekannt (alt)",
    updNotAllowed: "Auf diesem Host sind Updates nicht erlaubt (Agent mit AGENT_ACTIONS=updates neu starten und Hangar auf dem Host neu bauen).",
    updAuto: "Automatisch aktualisieren", updAutoAt: "Uhrzeit", updAutoAgents: "Hangar-Agents mitaktualisieren", updAutoHint: "Zeitzone des Servers. Aktualisiert werden nur die Container, bei denen „Automatisch“ angehakt ist.",
    updAutoCt: "Automatisch", updLog: "Verlauf", updNoLog: "Noch nichts aktualisiert.", updProgress: "Aktualisiere {a} von {b}: {c}", updStarted: "Gestartet",
    updRes_updated: "aktualisiert", updRes_current: "war aktuell", updRes_available: "Update verfügbar", updRes_failed: "fehlgeschlagen", updAutoRun: "automatisch", updSaved: "Gespeichert", updNoCt: "Keine Container.",
    updConfirm: "Container jetzt aktualisieren? Sie werden kurz neu gestartet.", updConfirmAll: "Alle Container und veralteten Agents jetzt aktualisieren? Sie werden kurz neu gestartet.",
    svcAuto: "Dienste automatisch erkennen", svcAutoHint: "Hangar sucht die Weboberflächen auf deinen Hosts und pflegt diese Liste selbst. Einträge aus config.yml haben Vorrang.",
    svcYaml: "Als YAML kopieren", svcHidden: "{n} ausgeblendet · zurücksetzen", svcHide: "Ausblenden", svcHiddenDone: "Ausgeblendet", svcYamlDone: "{n} Dienste als YAML kopiert (für config.yml)", svcNoneYet: "Noch nichts gefunden. Es dauert einen Moment, bis die Hosts ihre Weboberflächen gemeldet haben.",
    speedTitle: "Geschwindigkeit", speedIntro: "Misst nur auf Abruf oder im gewählten Abstand – nie dauerhaft. Jeder Test überträgt kurz einige Dutzend MB.",
    speedInternet: "Internet", speedDown: "Download", speedUp: "Upload", speedPing: "Latenz", speedNow: "Jetzt testen", speedRunning: "Test läuft …",
    speedEvery: "Automatisch", speedOff: "Aus (nur auf Abruf)", speedHours: "alle {n} Std.", speedDay: "täglich", speedWeek: "wöchentlich",
    speedDevices: "Zwischen den Geräten", speedFrom: "Hangar → {name}", speedNone: "Noch kein Test gelaufen.", speedAgentOld: "Agent ist zu alt – bitte aktualisieren",
    speedFail: "Test fehlgeschlagen ({e})", speedLast: "Zuletzt {t}", speedHist: "Verlauf Internet", speedDone: "Test fertig",
    netIntro: "Adressen der Maschinen und ihrer Dienste. Antippen öffnet die Weboberfläche. Neue Dienste erscheinen von selbst.", netOther: "Weitere Weboberflächen",
    netNoData: "Keine Daten (Agent offline).", internalOnly: "nur intern", servicesConfigured: "Dienste aus config.yml", homelabAll: "Alle Maschinen", chooseMachine: "Maschine wählen",
    totals: "Gesamt", hosts: "Hosts", grouped: "Gruppiert", flat: "Alle einzeln", settings: "Einstellungen", close: "Schließen",
    machines: "Maschinen", online: "online", offline: "offline", plusGuests: "+ {a}/{b} VMs/LXCs",
    cpuTotal: "CPU gesamt", ramTotal: "RAM gesamt", avgOver: "Ø über {n} Kerne", ofTotal: "{a} von {b}",
    power: "Strom", powerOf: "{a} von {b} Maschinen", partlyEstimated: ", teils geschätzt",
    containers: "Container", running: "laufen", reachable: "erreichbar", unreachable: "nicht erreichbar",
    topConsumers: "Top-Verbraucher", topCpuNote: "Anteil an der CPU des jeweiligen Hosts · Container und VMs",
    topMemNote: "Belegter Arbeitsspeicher · Container und VMs", noValuesYet: "Noch keine Werte (kommen ab der zweiten Messung).",
    sortBy: "Sortieren nach", view: "Ansicht", container: "Container",
    cores: "{n} Kerne", threads: "{n} Threads", load: "Last", uptime: "Laufzeit", temp: "Temperatur",
    disk: "Platte", system: "System", systemDisk: "Systemplatte", swap: "Swap {a} / {b}", noSwap: "kein Swap",
    agentDown: "Agent antwortet nicht. Läuft der Container und stimmt das Token?",
    containersRunning: "Container: {a}/{b} laufen", withProblem: "{n} mit Problem", allOk: "alles ok",
    stateRunning: "läuft", stateStopped: "gestoppt", healthy: "gesund", unhealthy: "gestört",
    vmsContainers: "VMs & Container", nRunning: "{a}/{b} laufen", nOnline: "{a}/{b} online", noGuests: "Keine Gäste",
    vmsEntered: "{n} VM eingetragen", vmsEnteredPl: "{n} VMs eingetragen",
    groupHint: "Werte des Hosts selbst und alle übrigen VMs erscheinen, sobald das Proxmox-Token eingetragen ist.",
    groupHintLong: "Für die Werte des Proxmox-Hosts selbst (CPU, RAM, Speicher) und eine Liste aller VMs das Proxmox-Token anlegen und in config.yml unter <code>proxmox:</code> eintragen (siehe README).",
    guestHint: "Für Container, Disk und Netzwerk: die VM unter Einrichtung → Geräte hinzufügen und den Agent installieren.",
    guestHintLong: "Werte von Proxmox. Für Container, Disk, Netzwerk und Dienste diese VM unter Einrichtung → Geräte hinzufügen und dort den Agent installieren. Hangar erkennt von selbst, dass es dieselbe Maschine ist.",
    ramAssigned: "RAM zugewiesen: {v}", assigned: "{v} zugewiesen", ofCores: "von {n} Kernen",
    typeOn: "{type} auf {parent}", agent: "Agent", host: "Host", proxmox: "Proxmox", storage: "Speicher",
    servicesOnMachine: "Dienste auf dieser Maschine", noServices: "Keine Dienste in config.yml eingetragen.",
    unassigned: "Ohne Zuordnung", nReachable: "{a}/{b} erreichbar", ms: "{n} ms",
    history: "Verlauf", range: "Zeitraum", cpuUsage: "CPU-Auslastung", ramUsage: "RAM-Auslastung",
    powerEst: "Strom (geschätzt)", network: "Netzwerk", received: "↓ empfangen", sent: "↑ gesendet", rx: "empfangen", tx: "gesendet",
    noData: "Noch keine Daten in diesem Zeitraum.", sparkTitle: "Verlauf (letzte {n} Messungen, %)", agoN: "vor {n} Messungen",
    name: "Name", image: "Image", state: "Zustand", noContainers: "Keine Container",
    vmsLxcs: "VMs & LXCs", notFound: "Diese Maschine gibt es (gerade) nicht.", toOverview: "Zur Übersicht",
    path: "Pfad", detailsFor: "Details zu {name}", aboveThreshold: "über Warnschwelle",
    language: "Sprache", theme: "Darstellung", accent: "Akzentfarbe",
    th_auto: "Automatisch", th_light: "Hell", th_dark: "Dunkel", th_midnight: "Mitternacht", th_nord: "Nord", th_sand: "Sand", th_oled: "OLED-Schwarz",
    th_forest: "Wald", th_ember: "Glut", th_aurora: "Aurora", th_synth: "Synthwave", th_mint: "Minze", th_paper: "Papier",
    th_ios: "iOS", "th_glass-day": "Glas hell", "th_glass-night": "Glas dunkel", th_photo: "Eigenes Foto",
    photoPick: "Foto wählen", photoChange: "Anderes Foto", photoRemove: "Foto entfernen", photoFailed: "Das Bild konnte nicht übernommen werden.",
    photoHint: "Tipp: Nimm dasselbe Bild wie auf deinem Startbildschirm. Es bleibt nur auf diesem Gerät, die Akzentfarbe wird daraus abgeleitet.",
    appIcon: "App-Icon", appIconHint: "Für den iPhone-Startbildschirm: erst in Safari das Icon wählen, dann Hangar dort neu hinzufügen (Teilen → Zum Home-Bildschirm).",
    ac_blue: "Blau", ac_violet: "Violett", ac_teal: "Petrol", ac_pink: "Pink", ac_orange: "Orange",
    ps_estimated: "geschätzt", ps_rapl: "CPU-Paket (RAPL)", ps_plug: "Steckdose",
    r15m: "15 min", r1h: "1 h", r6h: "6 h", r24h: "24 h", r7d: "7 T", r30d: "30 T",
    d: "T", h: "h", min: "min",
    back: "Zurück", netGuestNoIp: "IP unbekannt (VM ohne Gast-Agent)", netNoAddr: "Keine Adresse bekannt.", devRemove: "Gerät entfernen", devRemoved: "{name} wurde entfernt.",
    devRemoveAsk: "{name} aus Hangar entfernen? Das Gerät selbst bleibt unverändert.",
    device: "Gerät", reachability: "Erreichbarkeit", macFor: "für Wake-on-LAN", capabilities: "Fähigkeiten", recheck: "Erneut prüfen", deviceSetup: "Mehr einrichten", wolTailscale: "Für Wake-on-LAN braucht Hangar die Adresse aus dem Heimnetz: Gerät in der Einrichtung bearbeiten.",
    capsNone: "Noch nicht geprüft.", capsWatch: "Nur An/Aus-Status, keine Anmeldung eingerichtet.", deviceHint: "Gerät ohne Agent: Hangar sieht, ob es erreichbar ist. Was sonst noch geht und der nächste Schritt stehen in der Einrichtung.",
    wolBlocked: "Von diesem Host aus nicht möglich (siehe Einrichtung → Selbsttest).",
    capk_wol: "Wake-on-LAN", capk_power: "Neustart/Aus", capk_smart: "SMART", capk_fans: "Lüfter", capk_docker: "Docker",
    capst_ok: "verfügbar", capst_partial: "eingeschränkt", capst_off: "nicht verfügbar", capst_unknown: "unbekannt",
  },
  en: {
    loading: "loading …", asOf: "Updated {time}", unreachableRetry: "Dashboard unreachable, retrying …",
    modTitle: "Features", modText: "What you switch off disappears on all your devices. What your system cannot do is not listed at all.",
    mod_container_actions: "Start and stop containers", mod_wol: "Wake-on-LAN", mod_power_actions: "Restart and shut down", mod_updates: "Updates",
    mod_terminal: "Terminal", mod_sensors: "Temperatures and fans", mod_smart: "Disks (SMART)", mod_energy: "Power usage",
    mod_network: "Network page", mod_services: "Services",
    arrange: "Arrange", arrangeHint: "Move with the arrows, tap a heading to collapse it.", arrangeDone: "Done", arrangeReset: "Reset", moveUp: "Move earlier", moveDown: "Move later",
    ws_small: "Small", ws_medium: "Medium", ws_large: "Large", wNone: "None", wBlocks: "Content and order", wMetrics: "Values", wTitle: "Heading",
    wb_hosts: "Hosts", wb_services: "Service list", wb_problems: "Problems", wb_counts: "Counters", wm_cpu: "CPU", wm_mem: "RAM", wm_disk: "Disk", wm_temp: "Temperature",
    wAllGood: "All good", wHint: "The preview is an approximation. On small and medium widgets the service list only fits with hosts switched off. The real widget picks up changes at its next refresh (iOS decides when, usually within minutes). Needed once: copy the script again under Security → iPhone widget. iOS tints lock screen widgets itself.",
    optional: "optional", lockedTitle: "Hangar is locked", usePassword: "Unlock with password", needPasskeyHere: "Your rule requires a passkey (Face ID). There is none on this device or under this address.",
    polTitle: "When to ask?", pa_app: "Opening the app", pa_terminal: "Terminal", pa_power: "Reboot, shutdown, fans", pa_containers: "Starting/stopping containers",
    pm_auto: "Automatic", pm_off: "Do not ask", pm_passkey: "Face ID / passkey only", pm_totp: "Authenticator code", pm_password: "Password (+ code)", pm_strong: "Face ID or password",
    lockAfter: "Lock after {n} min away", everyTime: "Ask every time", remember10: "Remember for 10 minutes",
    polHint: "“Automatic” locks the app with Face ID once two-factor and a passkey are set up. Changing these rules always asks for Face ID or password plus code, so you cannot lock yourself out.",
    polNoPasskey: "Face ID cannot be chosen yet: add a passkey first (needs an HTTPS address).",
    textSize: "Text size", colors: "Colours", size_s: "Small", size_m: "Normal", size_l: "Large", size_xl: "Very large",
    overview: "Overview", services: "Services", network: "Network", refresh: "Refresh", pullRefresh: "Release to refresh",
    err_timeout: "is not responding (timeout)", err_unreachable: "is unreachable", err_auth: "denies access (wrong token?)", err_tls_changed: "shows a different HTTPS certificate than before",
    err_http: "reports an error", err_other: "query failed",
    errHint_timeout: "Booting, switched off or Tailscale disconnected.", errHint_unreachable: "Off, agent stopped or wrong address.", errHint_tls_changed: "Hangar sends nothing there anymore. Reinstalled? Then confirm it again in the assistant under Self-test > Certificates.",
    errHint_auth: "Check AGENT_TOKEN or the Proxmox token.", errHint_http: "See the dashboard log.", errHint_other: "See the dashboard log.",
    ports: "Ports", actions: "Actions", ctStart: "Start", ctStop: "Stop", ctRestart: "Restart",
    confirmStop: "Stop container “{name}” on {host}?", confirmRestart: "Restart container “{name}” on {host}?",
    actionDone: "{name}: {action} done", actionFailed: "{name}: {err}", protectedCt: "Protected (dashboard/agent)",
    hostNet: "Host network", noPorts: "–", ipLan: "LAN", ipTailscale: "Tailscale", ipDocker: "Docker",
    updTitle: "Updates", updIntro: "Update containers on all hosts and the Hangar agents: by hand or automatically at a set time. Public images only; Hangar itself is never touched.",
    updOff: "Updates are off. Turn them on under Settings → Features (“Updates for containers and agents”).", updVersion: "Hangar {v}",
    updCheckAll: "Check all", updRunAll: "Update all", updRun: "Update", updCheck: "Check", updAvail: "Update available", updCurrent: "up to date", updUnknown: "not checked",
    updAgent: "Agent", updAgentOld: "Agent {v}: outdated", updAgentNew: "Agent up to date", updAgentRun: "Update agent", updAgentUnknown: "Agent: version unknown (old)",
    updNotAllowed: "Updates are not allowed on this host (restart the agent with AGENT_ACTIONS=updates and rebuild Hangar there).",
    updAuto: "Update automatically", updAutoAt: "Time", updAutoAgents: "Update Hangar agents too", updAutoHint: "Server time zone. Only containers with “Automatic” ticked are updated.",
    updAutoCt: "Automatic", updLog: "History", updNoLog: "Nothing updated yet.", updProgress: "Updating {a} of {b}: {c}", updStarted: "Started",
    updRes_updated: "updated", updRes_current: "was up to date", updRes_available: "update available", updRes_failed: "failed", updAutoRun: "automatic", updSaved: "Saved", updNoCt: "No containers.",
    updConfirm: "Update this container now? It restarts briefly.", updConfirmAll: "Update all containers and outdated agents now? They restart briefly.",
    svcAuto: "Detect services automatically", svcAutoHint: "Hangar finds the web interfaces on your hosts and keeps this list up to date itself. Entries from config.yml win.",
    svcYaml: "Copy as YAML", svcHidden: "{n} hidden · reset", svcHide: "Hide", svcHiddenDone: "Hidden", svcYamlDone: "{n} services copied as YAML (for config.yml)", svcNoneYet: "Nothing found yet. It takes a moment until the hosts report their web interfaces.",
    speedTitle: "Speed", speedIntro: "Measures only on demand or at the interval you choose – never continuously. Each test briefly transfers a few dozen MB.",
    speedInternet: "Internet", speedDown: "Download", speedUp: "Upload", speedPing: "Latency", speedNow: "Test now", speedRunning: "Testing …",
    speedEvery: "Automatic", speedOff: "Off (on demand only)", speedHours: "every {n} h", speedDay: "daily", speedWeek: "weekly",
    speedDevices: "Between devices", speedFrom: "Hangar → {name}", speedNone: "No test has run yet.", speedAgentOld: "Agent is too old – please update",
    speedFail: "Test failed ({e})", speedLast: "Last {t}", speedHist: "Internet history", speedDone: "Test finished",
    netIntro: "Addresses of your machines and their services. Tap to open the web interface. New services appear by themselves.", netOther: "More web interfaces",
    netNoData: "No data (agent offline).", internalOnly: "internal only", servicesConfigured: "Services from config.yml", homelabAll: "All machines", chooseMachine: "Choose machine",
    totals: "Totals", hosts: "Hosts", grouped: "Grouped", flat: "All separate", settings: "Settings", close: "Close",
    machines: "Machines", online: "online", offline: "offline", plusGuests: "+ {a}/{b} VMs/LXCs",
    cpuTotal: "CPU total", ramTotal: "RAM total", avgOver: "avg. over {n} cores", ofTotal: "{a} of {b}",
    power: "Power", powerOf: "{a} of {b} machines", partlyEstimated: ", partly estimated",
    containers: "Containers", running: "running", reachable: "reachable", unreachable: "unreachable",
    topConsumers: "Top consumers", topCpuNote: "Share of the host's CPU · containers and VMs",
    topMemNote: "Memory in use · containers and VMs", noValuesYet: "No values yet (available from the second sample).",
    sortBy: "Sort by", view: "View", container: "Container",
    cores: "{n} cores", threads: "{n} threads", load: "Load", uptime: "Uptime", temp: "Temperature",
    disk: "Disk", system: "System", systemDisk: "System disk", swap: "Swap {a} / {b}", noSwap: "no swap",
    agentDown: "Agent not responding. Is the container running and the token correct?",
    containersRunning: "Containers: {a}/{b} running", withProblem: "{n} with issues", allOk: "all good",
    stateRunning: "running", stateStopped: "stopped", healthy: "healthy", unhealthy: "unhealthy",
    vmsContainers: "VMs & containers", nRunning: "{a}/{b} running", nOnline: "{a}/{b} online", noGuests: "No guests",
    vmsEntered: "{n} VM configured", vmsEnteredPl: "{n} VMs configured",
    groupHint: "Host values and all other VMs appear once the Proxmox token is configured.",
    groupHintLong: "To see the Proxmox host's own values (CPU, RAM, storage) and all VMs, create the Proxmox token and add it to config.yml under <code>proxmox:</code> (see README).",
    guestHint: "For containers, disk and network: add the VM under Setup → Devices and install the agent.",
    guestHintLong: "Values from Proxmox. For containers, disk, network and services add this VM under Setup → Devices and install the agent there. Hangar recognises by itself that it is the same machine.",
    ramAssigned: "RAM assigned: {v}", assigned: "{v} assigned", ofCores: "of {n} cores",
    typeOn: "{type} on {parent}", agent: "Agent", host: "Host", proxmox: "Proxmox", storage: "Storage",
    servicesOnMachine: "Services on this machine", noServices: "No services configured in config.yml.",
    unassigned: "Unassigned", nReachable: "{a}/{b} reachable", ms: "{n} ms",
    history: "History", range: "Time range", cpuUsage: "CPU usage", ramUsage: "RAM usage",
    powerEst: "Power (estimated)", network: "Network", received: "↓ received", sent: "↑ sent", rx: "received", tx: "sent",
    noData: "No data in this time range yet.", sparkTitle: "History (last {n} samples, %)", agoN: "{n} samples ago",
    name: "Name", image: "Image", state: "State", noContainers: "No containers",
    vmsLxcs: "VMs & LXCs", notFound: "This machine doesn't exist (right now).", toOverview: "Back to overview",
    path: "Path", detailsFor: "Details for {name}", aboveThreshold: "above warning threshold",
    language: "Language", theme: "Appearance", accent: "Accent color",
    th_auto: "Automatic", th_light: "Light", th_dark: "Dark", th_midnight: "Midnight", th_nord: "Nord", th_sand: "Sand", th_oled: "OLED black",
    th_forest: "Forest", th_ember: "Ember", th_aurora: "Aurora", th_synth: "Synthwave", th_mint: "Mint", th_paper: "Paper",
    th_ios: "iOS", "th_glass-day": "Glass light", "th_glass-night": "Glass dark", th_photo: "My photo",
    photoPick: "Choose photo", photoChange: "Other photo", photoRemove: "Remove photo", photoFailed: "Could not use that picture.",
    photoHint: "Tip: use the same picture as your home screen. It stays on this device only; the accent colour is derived from it.",
    appIcon: "App icon", appIconHint: "For the iPhone home screen: pick the icon in Safari first, then add Hangar again from there (Share → Add to Home Screen).",
    ac_blue: "Blue", ac_violet: "Violet", ac_teal: "Teal", ac_pink: "Pink", ac_orange: "Orange",
    ps_estimated: "estimated", ps_rapl: "CPU package (RAPL)", ps_plug: "smart plug",
    r15m: "15 min", r1h: "1 h", r6h: "6 h", r24h: "24 h", r7d: "7 d", r30d: "30 d",
    d: "d", h: "h", min: "min",
    back: "Back", netGuestNoIp: "IP unknown (VM without guest agent)", netNoAddr: "No address known.", devRemove: "Remove device", devRemoved: "{name} was removed.",
    devRemoveAsk: "Remove {name} from Hangar? The device itself is not changed.",
    device: "Device", reachability: "Reachability", macFor: "for Wake-on-LAN", capabilities: "Capabilities", recheck: "Check again", deviceSetup: "Set up more", wolTailscale: "Wake-on-LAN needs the home network address: edit the device in the setup.",
    capsNone: "Not checked yet.", capsWatch: "On/off status only, no sign-in set up.", deviceHint: "Device without an agent: Hangar sees whether it is reachable. What else is possible, and the next step, is in the setup.",
    wolBlocked: "Not possible from this host (see Setup → self-test).",
    capk_wol: "Wake-on-LAN", capk_power: "Restart/off", capk_smart: "SMART", capk_fans: "Fans", capk_docker: "Docker",
    capst_ok: "available", capst_partial: "limited", capst_off: "not available", capst_unknown: "unknown",
  },
};
let lang = document.documentElement.lang === "en" ? "en" : "de";
const locale = () => (lang === "de" ? "de-DE" : "en-GB");
function t(key, vars) {
  const s = I18N[lang][key] ?? I18N.de[key] ?? key;
  return vars ? s.replace(/\{(\w+)\}/g, (_, k) => vars[k] ?? "") : s;
}

// ---------------------------------------------------------------- Icons (einfache Linien-Icons, 24er Raster)
const ICONS = {
  fan: '<circle cx="12" cy="12" r="2"/><path d="M12 10c-1-4 0-7 2.5-7S18 6 14 10.5M14 12c4-1 7 0 7 2.5S18 18 13.500 14M12 14c1 4 0 7-2.500 7S6 18 10 13.500M10 12c-4 1-7 0-7-2.500S6 6 10.500 10"/>',
  bell: '<path d="M6 8a6 6 0 0 1 12 0c0 7 3 9 3 9H3s3-2 3-9"/><path d="M10.3 21a1.94 1.94 0 0 0 3.4 0"/>',
  logo: '<path d="M4.5 19.5v-8a7.5 7.5 0 0 1 15 0v8"/><path d="M2.8 19.5h18.4"/><path d="M9 12.6h6M9 16h6"/>',
  cpu: '<rect x="6" y="6" width="12" height="12" rx="2"/><rect x="9.5" y="9.5" width="5" height="5" rx=".5"/><path d="M9 2v3M15 2v3M9 19v3M15 19v3M2 9h3M2 15h3M19 9h3M19 15h3"/>',
  ram: '<rect x="2" y="7" width="20" height="10" rx="1.5"/><path d="M6 11v2M10 11v2M14 11v2M18 11v2M5 17v2M19 17v2"/>',
  disk: '<ellipse cx="12" cy="6" rx="8" ry="3"/><path d="M4 6v12c0 1.7 3.6 3 8 3s8-1.3 8-3V6M4 12c0 1.7 3.6 3 8 3s8-1.3 8-3"/>',
  power: '<path d="M13 2 4 14h7l-1 8 9-12h-7z"/>',
  temp: '<path d="M14 14.8V4a2 2 0 0 0-4 0v10.8a4 4 0 1 0 4 0Z"/><path d="M12 10v6"/>',
  net: '<path d="M7 4v16M7 20l-3-3M7 20l3-3M17 20V4M17 4l-3 3M17 4l3 3"/>',
  clock: '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
  server: '<rect x="3" y="4" width="18" height="7" rx="1.5"/><rect x="3" y="13" width="18" height="7" rx="1.5"/><path d="M7 7.5h.01M7 16.5h.01M11 7.5h6M11 16.5h6"/>',
  board: '<rect x="3" y="5" width="18" height="14" rx="2"/><rect x="7" y="9" width="6" height="6" rx="1"/><path d="M16 9h2M16 12h2M16 15h2M6 5V3M10 5V3M14 5V3M18 5V3"/>',
  vm: '<rect x="3" y="3" width="13" height="13" rx="2"/><path d="M8 21h11a2 2 0 0 0 2-2V8"/>',
  box: '<path d="M21 8 12 3 3 8v8l9 5 9-5z"/><path d="M3 8l9 5 9-5M12 13v8"/>',
  globe: '<circle cx="12" cy="12" r="9"/><path d="M3 12h18M12 3a14 14 0 0 1 0 18M12 3a14 14 0 0 0 0 18"/>',
  gear: '<circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9a1.7 1.7 0 0 0 1.5 1H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1Z"/>',
  x: '<path d="M6 6l12 12M18 6 6 18"/>',
  grid: '<rect x="3" y="3" width="7" height="7" rx="1.5"/><rect x="14" y="3" width="7" height="7" rx="1.5"/><rect x="3" y="14" width="7" height="7" rx="1.5"/><rect x="14" y="14" width="7" height="7" rx="1.5"/>',
  chart: '<path d="M3 3v18h18"/><path d="m7 15 4-4 3 3 6-6"/>',
  terminal: '<rect x="2.5" y="4" width="19" height="16" rx="2.5"/><path d="m7 9 3 3-3 3M12.5 15H17"/>',
  play: '<path d="M7 4.5v15l12.5-7.5z"/>',
  stop: '<rect x="6" y="6" width="12" height="12" rx="2"/>',
  restart: '<path d="M20 12a8 8 0 1 1-2.3-5.6"/><path d="M20 4v4.5h-4.5"/>',
  lock: '<rect x="5" y="11" width="14" height="9" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
  link: '<path d="M10 14a4 4 0 0 0 5.7 0l3-3a4 4 0 0 0-5.7-5.7l-1 1"/><path d="M14 10a4 4 0 0 0-5.7 0l-3 3a4 4 0 0 0 5.7 5.7l1-1"/>',
  key: '<circle cx="8" cy="15" r="4"/><path d="m10.8 12.2 9.2-9.2M17 6l3 3M15 8l2 2"/>',
  shield: '<path d="M12 3 4 6v6c0 4.4 3.4 8.3 8 9 4.6-.7 8-4.6 8-9V6z"/><path d="m9 12 2 2 4-4"/>',
  phone: '<rect x="7" y="2" width="10" height="20" rx="2.5"/><path d="M11 18h2"/>',
  check: '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
  minus: '<path d="M6 12h12"/>',
  monitor: '<rect x="3" y="4" width="18" height="12" rx="2"/><path d="M8 20h8M12 16v4"/>',
  wand: '<path d="m4 20 11-11M14 4v2M18 6l-1.5 1.5M20 10h-2M9 5l.5 1.5M17 14l.5 1.5"/><path d="m13 8 3 3"/>',
  radar: '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><path d="M12 12 18 6"/><circle cx="12" cy="12" r="1"/>',
  mesh: '<circle cx="5" cy="6" r="2"/><circle cx="19" cy="6" r="2"/><circle cx="12" cy="18" r="2"/><path d="M7 6h10M6 8l5 8.3M18 8l-5 8.3"/>',
  pen: '<path d="M4 20h4L19 9l-4-4L4 16z"/><path d="m13.5 6.5 4 4"/>',
  share: '<rect x="5" y="9" width="14" height="12" rx="2"/><path d="M12 3v11M8.5 6.5 12 3l3.5 3.5"/>',
  dots: '<circle cx="12" cy="5" r="1.4" fill="currentColor"/><circle cx="12" cy="12" r="1.4" fill="currentColor"/><circle cx="12" cy="19" r="1.4" fill="currentColor"/>',
  plusbox: '<rect x="4" y="4" width="16" height="16" rx="3"/><path d="M12 8v8M8 12h8"/>',
  download: '<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5M5 20h14"/>',
  trophy: '<path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 0 1-10 0z"/><path d="M17 5h3v2a3 3 0 0 1-3 3M7 5H4v2a3 3 0 0 0 3 3"/>',
};
const icon = (name) => `<svg class="icon" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name] || ""}</svg>`;

// Metriken: feste Farbe + Icon (Farbe steht nie allein, immer mit Beschriftung)
const METRIC = {
  cpu: { c: "var(--c-cpu)", i: "cpu" }, mem: { c: "var(--c-mem)", i: "ram" }, disk: { c: "var(--c-disk)", i: "disk" },
  power: { c: "var(--c-power)", i: "power" }, temp: { c: "var(--c-temp)", i: "temp" }, net: { c: "var(--c-rx)", i: "net" },
  uptime: { c: "var(--text-secondary)", i: "clock" },
};

// ---------------------------------------------------------------- Einstellungen (Sprache, Theme, Akzent)
const THEMES = [ // Vorschau: Hintergrund, Karte
  ["auto", ["#f3f4f6", "#8a8d94"]], ["light", ["#f3f4f6", "#ffffff"]], ["dark", ["#0f1012", "#26272b"]],
  ["midnight", ["#0a1020", "#19233a"]], ["nord", ["#2e3440", "#434c5e"]], ["sand", ["#f4efe6", "#fffcf5"]],
  ["oled", ["#000000", "#1a1a1d"]], ["forest", ["#0c1410", "#1f3027"]], ["ember", ["#140f0c", "#3a2a20"]],
  ["aurora", ["linear-gradient(135deg,#0b2b32,#1b1f4a)", "#2dd4bf"]], ["synth", ["linear-gradient(135deg,#2a0f3d,#0f0a1c)", "#ff4fa3"]],
  ["mint", ["#eaf4ef", "#fbfefc"]], ["paper", ["#fafaf8", "#ffffff"]],
  ["ios", ["linear-gradient(135deg, #f2f2f7 50%, #000 50%)", "#8e8e93"]],
  ["glass-day", ["linear-gradient(135deg,#9cc0ff,#ffc2dd 55%,#b5ecdc)", "rgba(255,255,255,.6)"]],
  ["glass-night", ["linear-gradient(135deg,#27459c,#5b2a72 55%,#0f4f55)", "rgba(255,255,255,.18)"]],
  ["photo", ["linear-gradient(160deg,#f6b26b,#8e6bd1 55%,#2b6c9e)", "rgba(255,255,255,.35)"]],
];
const ICON_SHAPES = ["hangar", "line", "plane"], ICON_COLORS = ["night", "light", "black", "sunset", "ocean"];
const iconFile = (name) => `/static/icons/choice/${name}.png`;
const validIcon = (name) => ICON_SHAPES.some((s) => ICON_COLORS.some((c) => name === `${s}-${c}`));

// Gewähltes App-Icon: Kopfzeile, Browser-Tab und das Symbol für "Zum Home-Bildschirm"
function applyIcon() {
  const name = store.get("appicon", ""), ok = validIcon(name);
  $("logo").innerHTML = ok ? `<img src="${iconFile(name)}" alt="">` : icon("logo");
  document.querySelector('link[rel="apple-touch-icon"]').href = ok ? iconFile(name) : "/static/icons/apple-touch-icon.png";
  document.querySelector('link[rel="icon"]').href = ok ? iconFile(name) : "/static/icons/favicon-32.png";
}

// ---------------------------------------------------------------- Eigenes Foto als Hintergrund (bleibt auf dem Gerät)
function hslHex(h, s, l) {
  const f = (n) => { const k = (n + h / 30) % 12; return l - s * Math.min(l, 1 - l) * Math.max(-1, Math.min(k - 3, 9 - k, 1)); };
  return "#" + [f(0), f(8), f(4)].map((v) => Math.round(v * 255).toString(16).padStart(2, "0")).join("");
}
// Helligkeit (hell/dunkel) und kräftigste häufige Farbe (Akzent) aus den Pixeln bestimmen
function readColors(px) {
  const bins = Array.from({ length: 24 }, () => 0);
  let lum = 0, n = 0;
  for (let i = 0; i < px.length; i += 4) {
    const r = px[i] / 255, g = px[i + 1] / 255, b = px[i + 2] / 255;
    lum += 0.2126 * r + 0.7152 * g + 0.0722 * b; n++;
    const max = Math.max(r, g, b), min = Math.min(r, g, b), d = max - min;
    if (d < 0.18 || max < 0.2) continue;
    const h = (max === r ? ((g - b) / d + 6) % 6 : max === g ? (b - r) / d + 2 : (r - g) / d + 4) * 60;
    bins[Math.floor(h / 15) % 24] += d;
  }
  const best = bins.indexOf(Math.max(...bins));
  return { mode: lum / Math.max(n, 1) > 0.58 ? "light" : "dark", accent: bins[best] ? hslHex(best * 15 + 7, 0.72, 0.4)   /* dunkel genug für weiße Knopfschrift */ : "" };
}
async function usePhoto(file) {
  const url = URL.createObjectURL(file);
  try {
    const img = new Image();
    img.src = url; await img.decode();
    const scale = Math.min(1, 1400 / Math.max(img.width, img.height));
    const c = document.createElement("canvas");
    c.width = Math.round(img.width * scale); c.height = Math.round(img.height * scale);
    c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
    const small = document.createElement("canvas"); small.width = small.height = 48;
    const sx = small.getContext("2d"); sx.drawImage(c, 0, 0, 48, 48);
    const info = readColors(sx.getImageData(0, 0, 48, 48).data);
    const data = c.toDataURL("image/jpeg", 0.78);
    localStorage.setItem("photo", data);                 // wirft, wenn der Browser-Speicher voll ist
    store.set("photoMode", info.mode); store.set("photoAccent", info.accent);
    store.set("theme", "photo");
  } finally { URL.revokeObjectURL(url); }
}
const ACCENTS = [["blue", "#257de0"], ["violet", "#6a4ce2"], ["teal", "#00897b"], ["pink", "#d63c80"], ["orange", "#e0611f"]];

function applyTheme() {
  const th = store.get("theme", "auto"), root = document.documentElement;
  if (th === "auto") root.removeAttribute("data-theme"); else root.setAttribute("data-theme", th);
  root.setAttribute("data-accent", store.get("accent", "blue"));
  const photo = th === "photo" ? store.get("photo", "") : "";
  if (photo) {
    root.setAttribute("data-photo", store.get("photoMode", "dark"));
    root.style.setProperty("--photo", `url("${photo}")`);
  } else {
    root.removeAttribute("data-photo"); root.style.removeProperty("--photo");
    if (th === "photo") root.setAttribute("data-theme", "glass-night");   // noch kein Bild gewählt
  }
  const tint = photo && store.get("photoAccent", "");
  if (tint) root.style.setProperty("--accent", tint); else root.style.removeProperty("--accent");
  // Statusleiste/Browserleiste in Hintergrundfarbe
  requestAnimationFrame(() => $("theme-color").setAttribute("content", getComputedStyle(document.body).backgroundColor));
}
matchMedia("(prefers-color-scheme: dark)").addEventListener?.("change", applyTheme);

function renderSettings() {
  const th = store.get("theme", "auto"), ac = store.get("accent", "blue");
  $("settings-title").textContent = t("settings");
  $("close-settings").innerHTML = icon("x"); $("close-settings").setAttribute("aria-label", t("close"));
  const size = store.get("textsize", "m");
  const openSecs = new Set(store.get("openSecs", "").split(",").filter(Boolean));
  const sec = (key, title, ic, body) => `<details class="set-sec" data-set="${key}" ${openSecs.has(key) ? "open" : ""}>
    <summary>${icon(ic)}<span>${title}</span><span class="chev" aria-hidden="true">›</span></summary><div class="set-sec-body">${body}</div></details>`;
  $("settings-body").innerHTML = sec("lang", t("language"), "globe", `
    <div class="seg" role="group" aria-label="${t("language")}">
      ${[["de", "Deutsch"], ["en", "English"]].map(([k, l]) => `<button type="button" data-lang="${k}" aria-pressed="${k === lang}">${l}</button>`).join("")}</div>`)
    + sec("theme", t("theme"), "grid", `
    <h3 class="size-h">${t("textSize")}</h3>
    <div class="seg" role="group" aria-label="${t("textSize")}">${["s", "m", "l", "xl"].map((k) => `<button type="button" data-textsize="${k}" aria-pressed="${k === size}">${t("size_" + k)}</button>`).join("")}</div>
    <h3>${t("colors")}</h3>
    <div class="themes">${THEMES.map(([k, [bg, card]]) => `<button type="button" class="theme-opt" data-theme-opt="${k}" aria-pressed="${k === th}">
      <span class="theme-prev" style="background:${k === "auto" ? "linear-gradient(135deg, #f3f4f6 50%, #0f1012 50%)" : bg}">
        <i style="background:${card}"></i><i style="background:${card}; border-top:3px solid var(--accent)"></i></span>
      <span>${t("th_" + k)}</span></button>`).join("")}</div>
    ${th === "photo" ? `<div class="photo-row"><label class="btn small primary">${t(store.get("photo", "") ? "photoChange" : "photoPick")}
        <input type="file" accept="image/*" id="photo-input" class="sr"></label>
      ${store.get("photo", "") ? `<button type="button" class="btn small" data-photo-remove>${t("photoRemove")}</button>` : ""}
      <p class="hint">${t("photoHint")}</p></div>` : ""}
    <h3>${t("accent")}</h3>
    <div class="accents">${ACCENTS.map(([k, c]) => `<button type="button" class="accent-opt" data-accent-opt="${k}" aria-pressed="${k === ac}"
      style="background:${c}" aria-label="${t("ac_" + k)}" title="${t("ac_" + k)}"></button>`).join("")}</div>`)
    + sec("icon", t("appIcon"), "phone", `
    <div class="icon-choices">${ICON_SHAPES.flatMap((s) => ICON_COLORS.map((c) => `${s}-${c}`)).map((n) => `<button type="button" class="icon-opt"
      data-icon-opt="${n}" aria-pressed="${n === store.get("appicon", "")}" aria-label="${n}"><img src="${iconFile(n)}" alt="" loading="lazy"></button>`).join("")}</div>
    <p class="hint">${t("appIconHint")}</p>`)
    + sec("modules", t("modTitle"), "gear", `<div id="modules-set"></div>`)
    + sec("widget", "Widget", "phone", `<div id="widget-set"></div>`)
    + sec("setup", t("wzSetupRow"), "wand", `<div id="setup-set"></div>`)
    + sec("alerts", t("alerts"), "bell", `<div id="alerts-set"></div>`)
    + sec("security", t("security"), "shield", `<div id="security"></div>`);
  document.querySelectorAll(".set-sec").forEach((d) => d.addEventListener("toggle", () => {
    store.set("openSecs", [...document.querySelectorAll(".set-sec[open]")].map((x) => x.dataset.set).join(","));
  }));
  if (typeof renderSetupSettings === "function") renderSetupSettings();
  renderModules();
  renderWidgetEditor();
  renderAlerts();
  renderSecurity();
}

// ---------------------------------------------------------------- Widget-Editor (mit Vorschau)
const WIDGET_BLOCKS = ["hosts", "services", "problems", "counts"], WIDGET_METRICS = ["cpu", "mem", "disk", "temp"];
let widgetCfg = null, widgetSize = "medium";
async function renderWidgetEditor() {
  const el = $("widget-set"); if (!el) return;
  if (!widgetCfg) widgetCfg = await api("/api/widget-config").catch(() => null);
  if (!widgetCfg) { el.innerHTML = ""; return; }
  drawWidgetEditor();
}
function drawWidgetEditor() {
  const el = $("widget-set"); if (!el || !widgetCfg) return;
  const c = widgetCfg.config, names = (last?.hosts || []).map((h) => h.name);
  const chosen = c.hosts.length ? c.hosts.filter((n) => names.includes(n)) : names;
  const blocks = [...c.blocks, ...WIDGET_BLOCKS.filter((b) => !c.blocks.includes(b))];
  const chip = (attr, key, on, label) => `<button type="button" class="chip" ${attr}="${esc(key)}" aria-pressed="${on}">${esc(label)}</button>`;
  el.innerHTML = `
    <div class="seg small" role="group">${["small", "medium", "large"].map((k) => `<button type="button" data-wsize="${k}" aria-pressed="${k === widgetSize}">${t("ws_" + k)}</button>`).join("")}</div>
    <div class="wprev-wrap">${widgetPreview(c, chosen)}</div>
    <h3>${t("theme")}</h3>
    <div class="chips">${Object.keys(widgetCfg.themes).map((k) => { const p = widgetCfg.themes[k][1];
      return `<button type="button" class="swatch" data-wtheme="${k}" aria-pressed="${k === c.theme}" title="${t("th_" + k)}" aria-label="${t("th_" + k)}"
        style="background:linear-gradient(135deg, ${k === "auto" ? "#ffffff 50%, #111214 50%" : `${p.bg}, ${p.bg2}`})"></button>`; }).join("")}</div>
    <h3>${t("accent")}</h3>
    <div class="chips">${chip("data-waccent", "", !c.accent, t("wNone"))}${ACCENTS.map(([k, col]) => `<button type="button" class="swatch" data-waccent="${col}"
      aria-pressed="${c.accent === col}" aria-label="${t("ac_" + k)}" style="background:${col}"></button>`).join("")}</div>
    <h3>${t("wBlocks")}</h3>
    <div class="wblocks">${blocks.map((b) => { const i = c.blocks.indexOf(b), on = i >= 0;
      return `<div class="wblock"><label class="wz-toggle"><input type="checkbox" data-wblock="${b}" ${on ? "checked" : ""}><span class="sw" aria-hidden="true"></span><span><b>${t("wb_" + b)}</b></span></label>
        <span class="move"><button type="button" data-wmove="-1" data-b="${b}" ${on && i > 0 ? "" : "disabled"} aria-label="${t("moveUp")}">↑</button>
        <button type="button" data-wmove="1" data-b="${b}" ${on && i < c.blocks.length - 1 ? "" : "disabled"} aria-label="${t("moveDown")}">↓</button></span></div>`; }).join("")}</div>
    <h3>${t("wMetrics")}</h3>
    <div class="chips">${WIDGET_METRICS.map((m) => chip("data-wmetric", m, c.metrics.includes(m), t("wm_" + m))).join("")}</div>
    ${names.length > 1 ? `<h3>${t("hosts")}</h3><div class="chips">${names.map((n) => chip("data-whost", n, chosen.includes(n), n)).join("")}</div>` : ""}
    <h3>${t("wTitle")}</h3>
    <input class="wtitle" id="wtitle" maxlength="24" value="${esc(c.title)}" placeholder="${esc(last?.title || "Hangar")}">
    <p class="hint">${t("wHint")}</p>`;
}
function widgetPreview(c, chosen) {
  const dark = matchMedia("(prefers-color-scheme: dark)").matches;
  const p = widgetCfg.themes[c.theme][dark ? 1 : 0];
  const large = widgetSize === "large", small = widgetSize === "small";
  const hosts = chosen.map((n) => (last?.hosts || []).find((h) => h.name === n)).filter(Boolean).slice(0, large ? 4 : 3);
  const bar = (v, col) => `<i class="wp-bar" style="background:${p.track}"><i style="width:${Math.max(4, Math.min(v, 100))}%;background:var(${col})"></i></i>`;
  const hostRows = hosts.map((h) => {
    const s = h.stats || {};
    const vals = [["cpu", "CPU", Math.round(s.cpu || 0), "--c-cpu"], ["mem", "RAM", Math.round(pct(s.mem_used, s.mem_total)), "--c-mem"],
      ["disk", "Disk", Math.round(pct(s.disk_used, s.disk_total)), "--c-disk"]].filter((x) => c.metrics.includes(x[0]));
    const head = [!large && c.metrics.includes("cpu") ? `${Math.round(s.cpu || 0)}%` : "", c.metrics.includes("temp") && s.temp != null ? `${Math.round(s.temp)}°` : ""].filter(Boolean).join(" · ");
    return `<div class="wp-host"><div class="wp-line"><b><i class="wp-dot" style="background:var(${h.online ? "--good" : "--critical"})"></i>${esc(h.name)}</b><small style="color:${p.muted}">${head}</small></div>
      ${!h.online ? "" : large ? `<div class="wp-cols">${vals.map((v) => `<span>${bar(v[2], v[3])}<small style="color:${p.muted}">${v[1]} ${v[2]}%</small></span>`).join("")}</div>`
        : vals[0] ? bar(vals[0][2], vals[0][3]) : ""}</div>`;
  }).join("");
  const svc = (last?.services || []);
  const parts = {
    hosts: hostRows,
    services: `<div class="wp-svc${large ? " two" : ""}">${svc.slice(0, large ? 8 : 6).map((s) => `<small><i class="wp-dot" style="background:var(${s.up ? "--good" : "--critical"})"></i>${esc(s.name)}</small>`).join("")}</div>`,
    problems: `<small class="wp-ok">✓ ${t("wAllGood")}</small>`,
    counts: `<small style="color:${p.muted}">${t("services")} ${svc.filter((s) => s.up).length}/${svc.length}</small>`,
  };
  let blocks = c.blocks.filter((b) => !(b === "services" && !large && c.blocks.includes("hosts")) && !(b === "counts" && small));
  let body;
  if (widgetSize === "medium") {
    const main = blocks.filter((b) => b !== "counts");
    body = `<div class="wp-two"><div>${main[0] ? parts[main[0]] : ""}</div><div>${main.slice(1).map((b) => parts[b]).join("")}</div></div>
      <div class="wp-foot">${blocks.includes("counts") ? parts.counts : ""}</div>`;
  } else body = blocks.map((b) => parts[b]).join("");
  return `<div class="wprev ${widgetSize}" style="background:linear-gradient(135deg, ${p.bg}, ${p.bg2});color:${p.text}">
    <div class="wp-line"><b style="${c.accent ? `color:${c.accent}` : ""}">${esc(c.title || last?.title || "Hangar")}</b></div>${body}</div>`;
}
async function saveWidget(change) {
  Object.assign(widgetCfg.config, change);
  drawWidgetEditor();
  try { widgetCfg.config = (await api("/api/widget-config", widgetCfg.config)).config; }
  catch (ex) { toast(ex.message, true); widgetCfg = null; renderWidgetEditor(); }
}
document.addEventListener("click", (e) => {
  const b = e.target.closest?.("#widget-set button"); if (!b || !widgetCfg) return;
  const c = widgetCfg.config, ds = b.dataset;
  const names = (last?.hosts || []).map((h) => h.name);
  if (ds.wsize) { widgetSize = ds.wsize; drawWidgetEditor(); }
  else if (ds.wtheme) saveWidget({ theme: ds.wtheme });
  else if (ds.waccent !== undefined) saveWidget({ accent: ds.waccent });
  else if (ds.wmetric) saveWidget({ metrics: WIDGET_METRICS.filter((m) => (m === ds.wmetric) !== c.metrics.includes(m)) });
  else if (ds.whost) {
    const now = c.hosts.length ? c.hosts : names;
    const next = now.includes(ds.whost) ? now.filter((n) => n !== ds.whost) : [...now, ds.whost];
    if (next.length) saveWidget({ hosts: next });          // mindestens ein Host bleibt
  } else if (ds.wmove) {
    const list = c.blocks.slice(), i = list.indexOf(ds.b), j = i + Number(ds.wmove);
    if (i >= 0 && j >= 0 && j < list.length) { [list[i], list[j]] = [list[j], list[i]]; saveWidget({ blocks: list }); }
  }
});
document.addEventListener("change", (e) => {
  if (!widgetCfg) return;
  const blk = e.target.dataset?.wblock;
  if (blk) saveWidget({ blocks: e.target.checked ? [...widgetCfg.config.blocks, blk] : widgetCfg.config.blocks.filter((b) => b !== blk) });
  else if (e.target.id === "wtitle") saveWidget({ title: e.target.value });
});

async function renderModules(list) {
  const el = $("modules-set"); if (!el) return;
  list = list || (await api("/api/setup/modules").catch(() => null))?.modules;
  if (!list?.length) { el.innerHTML = ""; return; }
  el.innerHTML = `<h3>${t("modTitle")}</h3><p class="muted small">${t("modText")}</p>
    <div class="wz-toggles">${list.map((m) => `<label class="wz-toggle"><input type="checkbox" data-module="${m.key}" ${m.on ? "checked" : ""}>
      <span class="sw" aria-hidden="true"></span><span><b>${t("mod_" + m.key)}</b></span></label>`).join("")}</div>`;
}
document.addEventListener("change", async (e) => {
  if (e.target.id !== "photo-input" || !e.target.files?.[0]) return;
  try { await usePhoto(e.target.files[0]); applyTheme(); renderSettings(); }
  catch { toast(t("photoFailed"), true); }
});
document.addEventListener("click", (e) => {
  const sz = e.target.closest?.("[data-textsize]");
  if (sz) {
    store.set("textsize", sz.dataset.textsize); document.documentElement.setAttribute("data-size", sz.dataset.textsize);
    renderSettings(); if (last) render(last);        // Diagramme passend neu zeichnen
  }
  const pick = e.target.closest?.("[data-icon-opt]");
  if (pick) { store.set("appicon", pick.dataset.iconOpt); applyIcon(); renderSettings(); }
  if (e.target.closest?.("[data-photo-remove]")) {
    localStorage.removeItem("photo"); store.set("theme", "auto"); applyTheme(); renderSettings();
  }
});
document.addEventListener("change", async (e) => {
  const box = e.target.closest?.("[data-module]"); if (!box) return;
  try {
    const r = await elevated(() => api("/api/setup/modules", { key: box.dataset.module, on: box.checked }));
    termInfo = null;
    await loadTermInfo(true);
    await renderModules(r.modules);
    setTimeout(tick, 600);
  } catch (ex) {
    box.checked = !box.checked;
    if (!ex.cancelled) toast(ex.message, true);
  }
});

// Feste Texte im Gerüst (ändern sich nur beim Sprachwechsel)
function renderChrome() {
  document.documentElement.lang = lang;
  applyIcon();
  $("refresh-btn").innerHTML = icon("restart");
  $("refresh-btn").setAttribute("aria-label", t("refresh")); $("refresh-btn").title = t("refresh");
  $("open-settings").innerHTML = icon("gear");
  $("open-settings").setAttribute("aria-label", t("settings")); $("open-settings").title = t("settings");
  $("tabs").setAttribute("aria-label", t("view"));
  $("tabs").innerHTML = [["#/", "overview", "grid"], ["#/dienste", "services", "globe"], ["#/netz", "network", "net"], ["#/updates", "updates", "download"]]
    .map(([h, k, ic]) => `<a href="${h}" data-tab="${k}" aria-label="${t(k)}">${icon(ic)}<span class="lbl">${t(k)}</span></a>`).join("");
  $("jump-label").textContent = t("chooseMachine"); $("jump").setAttribute("aria-label", t("chooseMachine"));
  $("h-totals").innerHTML = `${icon("chart")}${t("totals")}`;
  $("h-hosts").innerHTML = `${icon("server")}${t("hosts")}`;
  $("h-top").innerHTML = `${icon("trophy")}${t("topConsumers")}`;
  applyLayout();
  $("host-view").setAttribute("aria-label", t("view"));
  $("jump").dataset.html = "";
}

// ---------------------------------------------------------------- Formatierung
const num = (v, d = 0) => Number(v).toLocaleString(locale(), { minimumFractionDigits: d, maximumFractionDigits: d });
function bytes(n) {
  if (n == null) return "–";
  const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
  return `${num(n, n < 10 && i > 0 ? 1 : 0)} ${u[i]}`;
}
const rate = (n) => (n == null ? "–" : bytes(n) + "/s");
function uptime(s) {
  if (!s) return "–";
  const d = Math.floor(s / 86400), h = Math.floor((s % 86400) / 3600), m = Math.floor((s % 3600) / 60);
  return d ? `${d} ${t("d")} ${h} ${t("h")}` : h ? `${h} ${t("h")} ${m} ${t("min")}` : `${m} ${t("min")}`;
}
const pct = (used, total) => (total ? (100 * used) / total : 0);
const pctTxt = (p) => `${num(p)} %`;
const watts = (w) => (w == null ? "–" : `${num(w, w < 10 ? 1 : 0)} W`);
const hhmm = (ts) => new Date(ts * 1000).toLocaleTimeString(locale(), { hour: "2-digit", minute: "2-digit" });
const ddmm = (ts) => new Date(ts * 1000).toLocaleDateString(locale(), { day: "2-digit", month: "2-digit" });
const ddmmhh = (ts) => `${ddmm(ts)} ${hhmm(ts)}`;
const lvl = (p, warn = 80, crit = 90) => (p >= crit ? "critical" : p >= warn ? "warning" : "");
// Stromquelle: neue Kennungen und alte deutsche Texte älterer Agents
const PS = { estimated: "estimated", "geschätzt": "estimated", rapl: "rapl", "CPU-Paket (RAPL)": "rapl", plug: "plug", "Steckdose": "plug" };
const psKey = (s) => PS[s] || s;
const psLabel = (s) => (PS[s] ? t("ps_" + PS[s]) : s || "");
const powerTxt = (s) => `${psKey(s.power_source) === "estimated" ? "≈ " : ""}${watts(s.power)}`;

// Statusfarbe nie allein: immer Punkt + Text
function status(kind, text, chip) {
  const cls = chip ? ` chip${kind === "good" || kind === "critical" ? ` s-${kind}-chip` : ""}` : "";
  return `<span class="status${cls}"><span class="dot s-${kind}"></span><span class="st-txt">${esc(text)}</span></span>`;
}

function meter(label, p, valueHtml, metric) {
  const l = lvl(p), m = METRIC[metric];
  return `<div class="meter" ${m ? `style="--c:${m.c}"` : ""}><span class="label">${m ? icon(m.i) : ""}${label}</span>
    <div class="track" role="meter" aria-valuenow="${p.toFixed(0)}" aria-valuemin="0" aria-valuemax="100" aria-label="${esc(label)}">
      <div class="fill ${l}" style="width:${Math.min(p, 100).toFixed(1)}%"></div></div>
    <span class="val">${valueHtml}${l ? " ⚠" : ""}</span></div>`;
}
const usage = (used, total) => `<b>${pctTxt(pct(used, total))}</b> <span class="sub">${bytes(used)} / ${bytes(total)}</span>`;

function kpi(metric, label, p, sub) {
  const m = METRIC[metric], l = lvl(p);
  return `<div class="kpi" style="--c:${m.c}"><div class="k-label">${icon(m.i)}${label}</div>
    <div class="k-value">${num(p)}<small> %</small>${l ? " ⚠" : ""}</div>
    <span class="track"><span class="fill ${l}" style="width:${Math.min(p, 100).toFixed(1)}%"></span></span>
    ${sub ? `<div class="k-sub">${sub}</div>` : ""}</div>`;
}

function sparkline(id, hist) {
  const cpu = hist?.cpu || [], mem = hist?.mem || [];
  const n = Math.max(cpu.length, 2), W = 300, H = 52;
  const pts = (arr) => arr.map((v, i) => `${((i / (n - 1)) * W).toFixed(1)},${(H - (v / 100) * H).toFixed(1)}`).join(" ");
  return `<div class="spark" data-spark="${esc(id)}">
    <div class="spark-head"><span>${t("sparkTitle", { n: cpu.length })}</span>
      <span class="legend"><span><i style="background:var(--c-cpu)"></i>CPU</span><span><i style="background:var(--c-mem)"></i>RAM</span></span></div>
    <svg viewBox="0 0 ${W} ${H}" preserveAspectRatio="none">
      <line class="grid-line" x1="0" x2="${W}" y1="${H / 2}" y2="${H / 2}" vector-effect="non-scaling-stroke"/>
      <polyline fill="none" stroke="var(--c-mem)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke" points="${pts(mem)}"/>
      <polyline fill="none" stroke="var(--c-cpu)" stroke-width="2" stroke-linejoin="round" stroke-linecap="round" vector-effect="non-scaling-stroke" points="${pts(cpu)}"/>
      <line class="crosshair" y1="0" y2="${H}" x1="-10" x2="-10" vector-effect="non-scaling-stroke"/>
      <rect x="0" y="0" width="${W}" height="${H}" fill="transparent"/>
    </svg></div>`;
}

function ctKind(c) { return c.state !== "running" ? "critical" : c.health === "unhealthy" ? "serious" : "good"; }
function containerState(c) {
  if (c.state !== "running") return status("critical", c.state === "exited" ? t("stateStopped") : c.state);
  if (c.health === "unhealthy") return status("serious", t("unhealthy"));
  return status("good", c.health === "healthy" ? t("healthy") : t("stateRunning"));
}
const guestState = (g) => (g.status === "stopped" ? t("stateStopped") : g.status === "running" ? t("stateRunning") : g.status);

// ---------------------------------------------------------------- Maschinen-Modell
// Physische Hosts (Pi, Proxmox-Node) mit ihren VMs/LXCs darunter. Hat eine VM einen Agent
// (config: vmid oder gleicher Name), wird beides zu einer Maschine zusammengeführt.
// id: "host:<name>" | "node:<name>" | "vm:<node>:<vmid>" | "group:<parent>"
let M = { list: [], byId: new Map(), alias: new Map() };

function buildMachines(d) {
  const list = [], byId = new Map(), alias = new Map();
  const used = new Set();
  const norm = (s) => String(s || "").toLowerCase();
  const add = (m) => { list.push(m); byId.set(m.id, m); return m; };
  for (const n of d.proxmox || []) {
    const node = add({ id: `node:${n.name}`, kind: "node", name: n.label || n.name, node: n, children: [] });
    for (const g of n.guests || []) {
      const h = d.hosts.find((h) => !used.has(h.name) && (
        (h.vmid != null && h.vmid === g.vmid) ||
        (h.vmid == null && ((h.mac && (g.macs || []).includes(norm(h.mac)))
          || norm(h.name) === norm(g.name) || (h.online && norm(h.stats.hostname) === norm(g.name))))));
      if (h) { used.add(h.name); alias.set(`host:${h.name}`, `vm:${n.name}:${g.vmid}`); }
      const vm = add({ id: `vm:${n.name}:${g.vmid}`, kind: "guest", name: h ? h.name : g.name, guest: g, host: h || null,
        parent: node, nodeData: n });
      node.children.push(vm);
    }
  }
  // Übrige Hosts. Mit "parent:" in config.yml hängen sie unter ihrem physischen Host: unter dem
  // Proxmox-Node, oder (solange Proxmox noch nicht eingetragen ist) unter einem Platzhalter.
  const nodes = list.filter((m) => m.kind === "node");
  const findParent = (p) => nodes.find((n) => norm(n.name) === norm(p))
    || (norm(p).includes("proxmox") && nodes.length === 1 ? nodes[0] : null);
  const top = [];
  for (const h of d.hosts.filter((h) => !used.has(h.name))) {
    const m = { id: `host:${h.name}`, kind: "host", name: h.name, host: h, children: [] };
    if (h.parent) {
      let p = findParent(h.parent) || top.find((x) => x.kind === "group" && norm(x.name) === norm(h.parent));
      if (!p) { p = { id: `group:${h.parent}`, kind: "group", name: h.parent, children: [] }; top.push(p); }
      m.parent = p; p.children.push(m);
    }
    top.push(m);
  }
  // Geräte ohne Agent (aus dem Einrichtungsassistenten): nur Status, Wake-on-LAN, Terminal, Neustart über SSH
  for (const dv of d.devices || []) top.push({ id: `dev:${dv.name}`, kind: "device", name: dv.name, device: dv, children: [] });
  list.unshift(...top); top.forEach((m) => byId.set(m.id, m));
  // Reihenfolge: physische Hosts zuerst wie in config.yml, Proxmox danach
  list.sort((a, b) => (a.kind === "node" || a.kind === "group") - (b.kind === "node" || b.kind === "group"));
  return { list, byId, alias };
}
const isTop = (m) => !m.parent;
// Eine VM zählt nur dann nicht als eigene Maschine, wenn Proxmox sie ohnehin liefert (sonst wären die Summen leer)
const isPhysical = (m) => m.kind === "node" || m.kind === "group" || m.kind === "device"
  || (!m.parent && m.kind === "host" && !(m.host.online && m.host.stats.virtual && M.list.some((x) => x.kind === "node")));
const href = (m) => `#/m/${encodeURIComponent(m.id)}`;
const histKey = (m) => (m.kind === "device" ? null : m.host ? m.host.name : m.kind === "node" ? `pve:${m.node.name}` : `vm:${m.parent.node.name}:${m.guest.vmid}`);
function online(m) {
  if (m.kind === "device") return m.device.online;
  if (m.kind === "node") return m.node.online;
  if (m.kind === "group") return m.children.some(online);
  if (m.host) return m.host.online;
  return m.guest.status === "running";
}
function cpuMem(m) { // aktuelle Werte für Listen/Summen
  if (m.host?.online) { const s = m.host.stats; return { cpu: s.cpu, cores: s.cores, used: s.mem_used, total: s.mem_total }; }
  if (m.kind === "node" && m.node.online) return { cpu: m.node.cpu, cores: m.node.cores, used: m.node.mem_used, total: m.node.mem_total };
  if (m.guest) return { cpu: m.guest.cpu, cores: m.guest.cpus, used: m.guest.mem_used, total: m.guest.mem_total };
  return null;
}
const isVirtual = (m) => !!m.guest || !!m.parent || !!(m.host?.online && m.host.stats.virtual);
const typeLabel = (m) => (m.kind === "device" ? t("device") : m.kind === "node" || m.kind === "group" ? t("proxmox") : m.guest ? (m.guest.type === "vm" ? "VM" : "LXC")
  : isVirtual(m) ? "VM" : t("host"));
function typeIcon(m) {
  if (m.kind === "device") return /ios|android/i.test(m.device.os) ? "phone" : /windows|mac/i.test(m.device.os) ? "monitor" : "server";
  if (m.kind === "node" || m.kind === "group") return "server";
  if (m.guest?.type === "lxc") return "box";
  if (isVirtual(m)) return "vm";
  return /raspberry/i.test(m.host?.stats?.model || "") ? "board" : "server";
}
const typeChip = (m) => `<span class="type-icon">${icon(typeIcon(m))}</span>`;

// ---------------------------------------------------------------- Übersicht
const disksOf = (s) => (s.disks?.length ? s.disks : [{ mount: "/", used: s.disk_used, total: s.disk_total }]);
const diskLabel = (dk) => (dk.mount === "/" ? t("system") : dk.mount);

function cardOpen(m, title, sub, st) {
  return `<div class="card link" data-href="${href(m)}" tabindex="0" role="link" aria-label="${esc(t("detailsFor", { name: m.name }))}">
    <div class="card-head"><div class="card-title">${typeChip(m)}<div><h3>${esc(title)} <span class="chev" aria-hidden="true">›</span></h3>
      <p class="muted">${sub}</p></div></div>${st}</div>`;
}

function hostCard(m) {
  const h = m.host;
  const where = m.parent ? `<span class="badge">${esc(t("typeOn", { type: typeLabel(m), parent: m.parent.name }))}</span>` : "";
  if (!h.online) return cardOpen(m, h.name, where, status("critical", t("unreachable"), true)) + `<p class="muted">${t("agentDown")}</p></div>`;
  const s = h.stats, cts = s.containers || [], ds = disksOf(s);
  const running = cts.filter((c) => c.state === "running").length;
  const bad = cts.filter((c) => c.state !== "running" || c.health === "unhealthy").length;
  const open = openDetails.has(h.name) ? "open" : "";
  const sub = `${where || (s.virtual ? `<span class="badge">VM</span>` : "")}${esc(s.hostname)} · ${t("cores", { n: s.cores })}`;
  const main = ds[0];
  return cardOpen(m, h.name, sub, status("good", t("online"), true)) + `
    <div class="kpis">
      ${kpi("cpu", "CPU", s.cpu, `${t("load")} ${num(s.load[0], 2)}`)}
      ${kpi("mem", "RAM", pct(s.mem_used, s.mem_total), `${bytes(s.mem_used)} / ${bytes(s.mem_total)}`)}
      ${kpi("disk", ds.length > 1 ? t("system") : t("disk"), pct(main.used, main.total), `${bytes(main.used)} / ${bytes(main.total)}`)}
    </div>
    ${ds.length > 1 ? `<div class="disks">${ds.slice(1).map((dk) => meter(esc(diskLabel(dk)), pct(dk.used, dk.total), usage(dk.used, dk.total), "disk")).join("")}</div>` : ""}
    <div class="facts">
      ${s.power != null ? `<span title="${esc(psLabel(s.power_source))}"><span style="color:var(--c-power)">${icon("power")}</span><b>${powerTxt(s)}</b></span>` : ""}
      ${s.temp != null ? `<span><span style="color:var(--c-temp)">${icon("temp")}</span><b>${num(s.temp)} °C</b>${s.temp >= 70 ? " ⚠" : ""}</span>` : ""}
      <span>${icon("clock")}<b>${uptime(s.uptime)}</b></span>
      <span>${icon("net")}↓ <b>${rate(s.net_rx)}</b> ↑ <b>${rate(s.net_tx)}</b></span>
    </div>
    ${sparkline(h.name, h.history)}
    ${s.containers == null ? "" : `<details class="cts" data-host="${esc(h.name)}" ${open}>
      <summary><span>${icon("box")}${t("containersRunning", { a: running, b: cts.length })}</span>${bad ? status("serious", t("withProblem", { n: bad })) : status("good", t("allOk"))}</summary>
      ${cts.map((c) => `<div class="ct"><div>${esc(c.name)}<small title="${esc(c.image)}">${esc(c.image)}</small></div>${containerState(c)}</div>`).join("")}
    </details>`}
  </div>`;
}

function guestRow(vm) { // eine VM/LXC in der Liste unter ihrem Proxmox-Host
  const g = vm.guest, run = online(vm), v = cpuMem(vm);
  const state = g ? guestState(g) : t("unreachable");
  const bar = (metric, p) => `<span class="g-val" style="--c:${METRIC[metric].c}"><span>${metric === "cpu" ? "CPU" : "RAM"} <b>${pctTxt(p)}</b></span>
    <span class="track"><span class="fill ${lvl(p)}" style="width:${Math.min(p, 100).toFixed(1)}%"></span></span></span>`;
  return `<a class="guest" href="${href(vm)}">
    <span class="g-name">${run ? status("good", "") : status(g ? "idle" : "critical", "")}${icon(typeIcon(vm))}<b>${esc(vm.name)}</b>
      <small>${typeLabel(vm)}${g ? ` ${g.vmid}` : ""}${vm.host ? ` · ${t("agent")}` : ""}</small></span>
    ${run && v ? bar("cpu", v.cpu) + bar("mem", pct(v.used, v.total)) : `<span class="g-val"><span>${esc(state)}</span></span><span></span>`}
    <span class="chev" aria-hidden="true">›</span></a>`;
}

function nodeCard(m, withGuests) {
  const n = m.node;
  if (!n.online) return cardOpen(m, m.name, t("proxmox"), status("critical", t("offline"), true))
    + `<p class="muted">${t("wolOfflineHint")}</p>${wakeButton(m, "primary") ? `<div class="card-actions">${wakeButton(m, "primary")}</div>` : ""}</div>`;
  const run = n.guests.filter((g) => g.status === "running").length;
  const st = [...n.storage].sort((a, b) => b.total - a.total);
  return cardOpen(m, m.name, `<span class="badge">Proxmox</span>${t("threads", { n: n.cores })} · ${n.temp != null ? `${num(n.temp)} °C · ` : ""}${t("uptime")} ${uptime(n.uptime)}`, status("good", t("online"), true)) + `
    <div class="kpis">
      ${kpi("cpu", "CPU", n.cpu, t("threads", { n: n.cores }))}
      ${kpi("mem", "RAM", pct(n.mem_used, n.mem_total), `${bytes(n.mem_used)} / ${bytes(n.mem_total)}`)}
      ${st[0] ? kpi("disk", esc(st[0].name), pct(st[0].used, st[0].total), `${bytes(st[0].used)} / ${bytes(st[0].total)}`) : ""}
    </div>
    ${st.length > 1 ? `<div class="disks">${st.slice(1).map((x) => meter(esc(x.name), pct(x.used, x.total), usage(x.used, x.total), "disk")).join("")}</div>` : ""}
    ${sparkline(`pve:${n.name}`, n.history)}
    ${withGuests ? `<div class="guests"><div class="guests-head"><span>${t("vmsContainers")}</span><span>${t("nRunning", { a: run, b: n.guests.length })}</span></div>
      ${m.children.map(guestRow).join("") || `<p class="muted">${t("noGuests")}</p>`}</div>` : ""}
  </div>`;
}

function groupCard(m) { // Proxmox-Host, solange kein API-Token eingetragen ist
  const on = m.children.filter(online).length, n = m.children.length;
  return cardOpen(m, m.name, `<span class="badge">Proxmox</span>${t(n === 1 ? "vmsEntered" : "vmsEnteredPl", { n })}`,
    status(on ? "good" : "critical", on ? t("reachable") : t("unreachable"), true)) + `
    <div class="guests"><div class="guests-head"><span>${t("vmsContainers")}</span><span>${t("nOnline", { a: on, b: n })}</span></div>
      ${m.children.map(guestRow).join("")}</div>
    <p class="hint">${t("groupHint")}</p></div>`;
}

function guestCard(m) { // VM ohne Agent: nur Proxmox-Werte
  const g = m.guest, run = g.status === "running";
  return cardOpen(m, m.name, `<span class="badge">${esc(t("typeOn", { type: typeLabel(m), parent: m.parent.name }))}</span>ID ${g.vmid} · ${t("cores", { n: g.cpus ?? "?" })}`,
    run ? status("good", t("stateRunning"), true) : status("idle", guestState(g), true)) + `
    ${run ? `<div class="kpis">${kpi("cpu", "CPU", g.cpu)}${kpi("mem", "RAM", pct(g.mem_used, g.mem_total), `${bytes(g.mem_used)} / ${bytes(g.mem_total)}`)}</div>
      <div class="facts"><span>${icon("clock")}<b>${uptime(g.uptime)}</b></span></div>`
      : `<p class="muted">${t("ramAssigned", { v: bytes(g.mem_total) })}</p>`}
    <p class="hint">${t("guestHint")}</p></div>`;
}

// ---------------------------------------------------------------- Geräte ohne Agent
const CAP_KEYS = ["wol", "power", "smart", "fans", "docker"];
const capLabel = (k) => t("capk_" + k);
const capText = (c) => (c ? t("cap_" + c.code, c.vars || {}) : t("cap_not_checked"));
function capBadge(c) {
  const st = c?.state || "unknown";
  return status(st === "ok" ? "good" : "idle", t("capst_" + st), true);
}
const capKnown = (c) => c && c.code !== "not_checked" && c.code !== "virtual";   // in VMs gibt es das nicht: weglassen
// Ohne Anmeldung gibt es nichts zu prüfen: dann nicht "Noch nicht geprüft" behaupten
const capsEmpty = (dv) => `<p class="muted">${t(dv && !dv.ssh ? "capsWatch" : "capsNone")}</p>`;
function capChips(caps, dv) {
  const ks = CAP_KEYS.filter((k) => capKnown(caps?.[k]));
  if (!ks.length) return capsEmpty(dv);
  return `<div class="cap-chips">${ks.map((k) => `<span class="cap-chip ${caps[k].state === "ok" ? "ok" : ""}" title="${esc(capText(caps[k]))}">
    ${caps[k].state === "ok" ? icon("check") : icon("minus")}${capLabel(k)}</span>`).join("")}</div>`;
}
function capRows(caps, keys) {
  return keys.filter((k) => capKnown(caps?.[k])).map((k) => `<div class="cap-row"><div><b>${capLabel(k)}</b><p class="muted">${esc(capText(caps[k]))}</p></div>
    ${capBadge(caps[k])}</div>`).join("");
}
const osLabel = (os) => ({ linux: "Linux", windows: "Windows", macOS: "macOS", iOS: "iOS", android: "Android" }[os] || os || "");
function deviceCard(m) {
  const dv = m.device, on = dv.online, wake = !on ? wakeButton(m, "primary") : "";
  const sub = `<span class="badge">${t("device")}</span>${[dv.address, osLabel(dv.os)].filter(Boolean).map(esc).join(" · ")}`;
  return cardOpen(m, dv.name, sub, on ? status("good", t("online"), true) : status("critical", t("offline"), true)) + `
    <div class="facts">${on && dv.ms != null ? `<span>${icon("clock")}<b>${t("ms", { n: dv.ms })}</b></span>` : ""}
      ${dv.mac ? `<span>${icon("net")}<b>${esc(dv.mac)}</b></span>` : ""}${dv.ssh ? `<span>${icon("terminal")}<b>SSH</b></span>` : ""}</div>
    ${capChips(dv.caps, dv)}
    ${wake ? `<div class="card-actions">${wake}</div>` : ""}</div>`;
}
function deviceDetail(m) {
  const dv = m.device;
  const sub = [t("device"), dv.address, osLabel(dv.os)].filter(Boolean).map(esc).join(" · ");
  return detailHead(m, sub, dv.online ? status("good", t("online"), true) : status("critical", t("offline"), true)) + `
    <div class="stats">
      ${statTile("net", t("reachability"), dv.online ? (dv.ms != null ? t("ms", { n: dv.ms }) : t("online")) : t("offline"), esc(dv.address || ""), !dv.online, dv.online ? "var(--good)" : "var(--critical)")}
      ${statTile("power", "MAC", dv.mac ? `<span class="selectable mac">${esc(dv.mac)}</span>` : "–", t("macFor"), false, "var(--accent-ui)")}
    </div>
    ${powerSection(m)}
    ${sectionTitle("shield", t("capabilities"))}<div class="card cap-card">${capRows(dv.caps, CAP_KEYS) || capsEmpty(dv)}
      <div class="card-actions"><button type="button" class="btn small primary" data-wz="device" data-name="${esc(dv.name)}">${icon("wand")}${t("deviceSetup")}</button>
        <button type="button" class="btn small" data-dev-check="${esc(m.id)}">${icon("restart")}${t("recheck")}</button>
        ${dv.managed ? `<button type="button" class="btn small danger" data-dev-del="${esc(dv.name)}">${icon("x")}${t("devRemove")}</button>` : ""}</div>
      <p class="hint">${t("deviceHint")}</p></div>
    ${servicesBlock(m)}`;
}

function machineCard(m, grouped) {
  if (m.kind === "device") return deviceCard(m);
  if (m.kind === "node") return nodeCard(m, grouped);
  if (m.kind === "group") return groupCard(m);
  if (m.host) return hostCard(m);
  return guestCard(m);
}

let hostView = store.get("hostView", "grouped");
function renderHosts() {
  const grouped = hostView === "grouped";
  const ms = grouped ? M.list.filter(isTop)
    : M.list.filter(isTop).flatMap((m) => (m.kind === "group" ? m.children : [m, ...m.children]));
  $("host-view").innerHTML = [["grouped", t("grouped")], ["flat", t("flat")]].map(([k, l]) =>
    `<button type="button" data-hostview="${k}" aria-pressed="${k === hostView}">${l}</button>`).join("");
  $("hosts").innerHTML = ms.map((m) => machineCard(m, grouped)).join("") || `<p class="muted">—</p>`;
  applyLayout();
}

// ---------------------------------------------------------------- Startseite anordnen (pro Gerät gespeichert)
// Reihenfolge nur über CSS "order": Die Elemente bleiben, wo sie sind, neues Zeichnen stört nicht.
let arranging = false;
const layout = (() => { try { return JSON.parse(localStorage.getItem("layout")) || {}; } catch { return {}; } })();
const saveLayout = () => store.set("layout", JSON.stringify(layout));
const LISTS = {
  sections: { items: () => [...document.querySelectorAll("#overview > section[data-sec]")], key: (el) => el.dataset.sec },
  tiles: { items: () => [...document.querySelectorAll("#totals .stat[data-k]")], key: (el) => el.dataset.k },
  hosts: { items: () => [...document.querySelectorAll("#hosts > .card[data-href]")], key: (el) => el.dataset.href },
};
function ordered(name) {
  const { items, key } = LISTS[name], saved = layout[name] || [];
  const pos = (el, i) => { const p = saved.indexOf(key(el)); return p < 0 ? saved.length + i : p; };
  return items().map((el, i) => [pos(el, i), el]).sort((a, b) => a[0] - b[0]).map((x) => x[1]);
}
function applyLayout() {
  for (const name of Object.keys(LISTS)) {
    const list = ordered(name);
    list.forEach((el, i) => {
      el.style.order = i;
      el.querySelector(":scope > .move")?.remove();
      el.querySelector(":scope > .section-head > .move")?.remove();
      if (!arranging) return;
      const up = name === "sections" ? "↑" : "←", down = name === "sections" ? "↓" : "→";
      const box = document.createElement("span");
      box.className = "move";
      box.innerHTML = `<button type="button" data-move="-1" data-list="${name}" ${i ? "" : "disabled"} aria-label="${t("moveUp")}">${up}</button>
        <button type="button" data-move="1" data-list="${name}" ${i < list.length - 1 ? "" : "disabled"} aria-label="${t("moveDown")}">${down}</button>`;
      (name === "sections" ? el.querySelector(":scope > .section-head") : el).appendChild(box);
    });
  }
  for (const sec of LISTS.sections.items()) {
    const closed = !!layout.closed?.[sec.dataset.sec];
    sec.classList.toggle("closed", closed);
    sec.querySelector(".sec-toggle").setAttribute("aria-expanded", String(!closed));
  }
  document.body.classList.toggle("arranging", arranging);
  // "Fertig" bleibt beim Verschieben unter der Kopfleiste stehen
  if (arranging) document.documentElement.style.setProperty("--appbar-h", `${document.querySelector(".appbar")?.offsetHeight || 0}px`);
  const btn = $("arrange-btn");
  if (btn) {
    btn.innerHTML = arranging ? t("arrangeDone") : `${icon("grid")}${t("arrange")}`;
    btn.classList.toggle("primary", arranging);
    $("arrange-reset").textContent = t("arrangeReset");
    $("arrange-reset").hidden = !arranging;
    $("arrange-hint").textContent = t("arrangeHint");
    $("arrange-hint").hidden = !arranging;
  }
}
function moveItem(btn) {
  const name = btn.dataset.list, { key } = LISTS[name];
  const item = name === "sections" ? btn.closest("section[data-sec]") : btn.closest(name === "tiles" ? ".stat" : ".card");
  const list = ordered(name), i = list.indexOf(item), j = i + Number(btn.dataset.move);
  if (i < 0 || j < 0 || j >= list.length) return;
  [list[i], list[j]] = [list[j], list[i]];
  // gemerkte Einträge, die gerade nicht sichtbar sind (z. B. andere Ansicht), behalten
  layout[name] = [...list.map(key), ...(layout[name] || []).filter((k) => !list.some((el) => key(el) === k))];
  saveLayout(); applyLayout();
}
// "capture": läuft vor allen anderen Klick-Handlern, damit beim Anordnen keine Karte geöffnet wird
document.addEventListener("click", (e) => {
  const el = e.target;
  if (!el.closest?.("#overview")) return;
  const stop = () => { e.preventDefault(); e.stopPropagation(); };
  const mv = el.closest("[data-move]");
  if (mv) { stop(); moveItem(mv); return; }
  const tg = el.closest(".sec-toggle");
  if (tg) {
    stop();
    const k = tg.closest("section").dataset.sec;
    layout.closed = { ...layout.closed, [k]: !layout.closed?.[k] };
    saveLayout(); applyLayout(); return;
  }
  if (el.closest("#arrange-btn")) { stop(); arranging = !arranging; applyLayout(); return; }
  if (el.closest("#arrange-reset")) { stop(); delete layout.sections; delete layout.tiles; delete layout.hosts; delete layout.closed; saveLayout(); applyLayout(); return; }
  if (arranging && el.closest("#hosts .card, #totals .stat")) stop();
}, true);

function statTile(metric, label, value, sub, warn, color) {
  const m = METRIC[metric] || { i: metric };
  const c = color || m.c;
  return `<div class="stat" data-k="${metric}" ${c ? `style="--c:${c}"` : ""}><span class="s-icon">${icon(m.i)}</span>
    <span class="label">${label}</span>
    <span class="value">${String(value).replace(/(\d)\/(\d)/g, '$1<span class="sl">/</span>$2')}${warn ? ` <span class="warn" title="${t("aboveThreshold")}">⚠</span>` : ""}</span>
    <span class="sub">${sub || "&nbsp;"}</span></div>`;
}

// Gesamt: nur physische Maschinen zählen (eine VM steckt schon in ihrem Proxmox-Host)
function renderTotals(d) {
  const phys = M.list.filter(isPhysical), on = phys.filter(online);
  const vals = on.map(cpuMem).filter(Boolean);
  const cores = vals.reduce((a, v) => a + (v.cores || 1), 0);
  const cpu = cores ? vals.reduce((a, v) => a + v.cpu * (v.cores || 1), 0) / cores : 0;
  const used = vals.reduce((a, v) => a + v.used, 0), total = vals.reduce((a, v) => a + v.total, 0);
  const pw = d.hosts.filter((h) => h.online && h.stats.power != null && !h.stats.virtual).map((h) => h.stats);
  const estimated = pw.some((s) => psKey(s.power_source) === "estimated");
  const guests = M.list.filter((m) => m.kind === "guest" || (m.parent && m.kind === "host"));
  const cts = d.hosts.flatMap((h) => h.stats?.containers || []);
  const up = d.services.filter((s) => s.up).length;
  const ok = (good) => (good ? "var(--good)" : "var(--critical)");
  $("totals").innerHTML = `<div class="stats">
    ${statTile("server", t("machines"), `${on.length}/${phys.length}`, guests.length ? t("plusGuests", { a: guests.filter(online).length, b: guests.length }) : t("online"), on.length < phys.length, ok(on.length === phys.length))}
    ${statTile("cpu", t("cpuTotal"), pctTxt(cpu), t("avgOver", { n: cores }), lvl(cpu))}
    ${statTile("mem", t("ramTotal"), pctTxt(pct(used, total)), t("ofTotal", { a: bytes(used), b: bytes(total) }), lvl(pct(used, total)))}
    ${pw.length ? statTile("power", t("power"), `${estimated ? "≈ " : ""}${watts(pw.reduce((a, s) => a + s.power, 0))}`, t("powerOf", { a: pw.length, b: phys.length }) + (estimated ? t("partlyEstimated") : "")) : ""}
    ${cts.length ? statTile("box", t("containers"), `${cts.filter((c) => c.state === "running").length}/${cts.length}`, t("running"),
      cts.some((c) => c.state !== "running" || c.health === "unhealthy"), "var(--accent-ui)") : ""}
    ${statTile("globe", t("services"), `${up}/${d.services.length}`, t("reachable"), up < d.services.length, ok(up === d.services.length))}
  </div>`;
}

// Top-Verbraucher: Container (von Agents) und VMs/LXCs (von Proxmox), CPU als Anteil am jeweiligen Host
let topBy = store.get("topBy", "cpu");
function consumers() {
  const out = [];
  for (const m of M.list) {
    if (m.host?.online) for (const c of m.host.stats.containers || []) {
      if (c.state === "running") out.push({ name: c.name, where: m.name, type: t("container"), ic: "box", cpu: c.cpu, mem: c.mem, m });
    }
    if (m.guest?.status === "running") {
      const n = m.nodeData;
      out.push({ name: m.name, where: m.parent.name, type: typeLabel(m), ic: typeIcon(m), m,
        cpu: n.cores ? (m.guest.cpu * (m.guest.cpus || 1)) / n.cores : m.guest.cpu, mem: m.guest.mem_used });
    }
  }
  return out;
}
function renderTop() {
  const all = consumers().filter((c) => c[topBy] != null).sort((a, b) => b[topBy] - a[topBy]).slice(0, 8);
  const max = Math.max(...all.map((c) => c[topBy]), 0.0001);
  const fmt = (c) => (topBy === "cpu" ? `${num(c.cpu, c.cpu < 10 ? 1 : 0)} %` : bytes(c.mem));
  const col = topBy === "cpu" ? "var(--c-cpu)" : "var(--c-mem)";
  $("top").innerHTML = `<div class="card">
    <div class="chart-head"><span></span><div class="seg small" role="group" aria-label="${t("sortBy")}">
      ${[["cpu", "CPU"], ["mem", "RAM"]].map(([k, l]) => `<button type="button" data-topby="${k}" aria-pressed="${k === topBy}">${l}</button>`).join("")}</div></div>
    <p class="muted">${topBy === "cpu" ? t("topCpuNote") : t("topMemNote")}</p>
    <div class="top-list" style="--c:${col}">${all.map((c, i) => `<a class="top-row" href="${href(c.m)}">
      <span class="t-rank">${i + 1}</span>
      <span class="t-name"><b>${esc(c.name)}</b><small>${icon(c.ic)}${esc(c.type)} · ${esc(c.where)}</small></span>
      <span class="track"><span class="fill" style="width:${Math.max((c[topBy] / max) * 100, 1).toFixed(1)}%"></span></span>
      <span class="t-val">${fmt(c)}</span></a>`).join("") || `<p class="muted">${t("noValuesYet")}</p>`}</div>
  </div>`;
}

function serviceTile(s) {
  return `<a class="svc${s.up ? "" : " down"}${s.auto ? " auto" : ""}" href="${esc(s.url)}" target="_blank" rel="noopener">
      ${s.auto ? `<button type="button" class="svc-hide" data-svc-hide="${esc(s.url)}" aria-label="${t("svcHide")}" title="${t("svcHide")}">${icon("x")}</button>` : ""}
      <span class="s-ic" aria-hidden="true">${esc((s.name || "?").slice(0, 1).toUpperCase())}</span>
      <span class="name">${esc(s.name)}</span><span class="group">${esc(s.group || "")}</span>
      ${s.up ? status("good", `${t("reachable")} · ${t("ms", { n: s.ms })}`) : status("critical", t("unreachable"))}</a>`;
}
// Dienst gehört zu einer Maschine, wenn "host:" in config.yml ihrem Namen entspricht
function machineForService(s) {
  if (!s.host) return null;
  const k = s.host.toLowerCase();
  return M.list.find((m) => m.name.toLowerCase() === k || (m.host && m.host.name.toLowerCase() === k)
    || (m.guest && m.guest.name.toLowerCase() === k))
    || (k.includes("proxmox") ? M.list.find((m) => m.kind === "node" || m.kind === "group") : null) || null;
}
function servicesOf(m) { return last.services.filter((s) => machineForService(s) === m); }

function autoSvcBar(d) {
  const a = d.services_auto || {};
  return `<section class="card svc-auto"><label class="wz-toggle"><input type="checkbox" id="svc-auto-en" ${a.enabled ? "checked" : ""}>
      <span class="sw" aria-hidden="true"></span><span><b>${t("svcAuto")}</b><small class="muted d">${t("svcAutoHint")}</small></span></label>
    ${a.enabled ? `<div class="svc-auto-act"><button type="button" class="btn small" id="svc-yaml">${icon("link")}${t("svcYaml")}</button>
      ${a.hidden ? `<button type="button" class="btn small ghost" id="svc-unhide">${t("svcHidden", { n: a.hidden })}</button>` : ""}</div>` : ""}</section>`;
}
function renderServicesPage(d) {
  const groups = new Map();
  for (const s of d.services) {
    const m = machineForService(s), key = m ? m.id : `x:${s.host || ""}`;
    if (!groups.has(key)) groups.set(key, { m, label: m ? m.name : s.host || t("unassigned"), items: [] });
    groups.get(key).items.push(s);
  }
  return autoSvcBar(d) + [...groups.values()].map((g) => {
    const up = g.items.filter((s) => s.up).length;
    return `<section><div class="svc-group-head">
        <h2>${g.m ? `${typeChip(g.m)}<a href="${href(g.m)}">${esc(g.label)} ›</a>` : esc(g.label)}</h2>
        ${g.m ? `<span class="badge">${typeLabel(g.m)}${g.m.parent ? ` · ${esc(g.m.parent.name)}` : ""}</span>` : ""}
        ${status(up === g.items.length ? "good" : "critical", t("nReachable", { a: up, b: g.items.length }), true)}</div>
      <div class="services">${g.items.map(serviceTile).join("")}</div></section>`;
  }).join("") || `<p class="muted">${t(d.services_auto?.enabled ? "svcNoneYet" : "noServices")}</p>`;
}
document.addEventListener("click", async (e) => {
  const hide = e.target.closest("[data-svc-hide]");
  if (hide) { e.preventDefault(); e.stopPropagation();
    try { await api("/api/services/auto", { hide: hide.dataset.svcHide }); toast(t("svcHiddenDone")); setTimeout(tick, 300); } catch (ex) { toast(ex.message, true); } return; }
  if (e.target.closest("#svc-unhide")) { try { await api("/api/services/auto", { reset: true }); setTimeout(tick, 300); } catch (ex) { toast(ex.message, true); } return; }
  if (e.target.closest("#svc-yaml")) {
    try { const r = await api("/api/services/auto/yaml"); await copyText(r.yaml); toast(t("svcYamlDone", { n: r.count })); } catch (ex) { toast(ex.message, true); } }
}, true);
document.addEventListener("change", async (e) => {
  if (e.target.id !== "svc-auto-en") return;
  try { await api("/api/services/auto", { enabled: e.target.checked }); setTimeout(tick, 500); } catch (ex) { toast(ex.message, true); }
});

function renderErrors(list) {
  const el = $("errors");
  el.hidden = !list.length;
  el.innerHTML = list.map((e) => {
    if (typeof e === "string") return `<div class="err">${icon("x")}<span>${esc(e)}</span></div>`;
    return `<div class="err">${icon("x")}<span><b>${esc(e.source)}</b> ${esc(t("err_" + e.code))}</span>
      <span class="err-detail" title="${esc(e.detail || "")}">${esc(t("errHint_" + e.code))}</span></div>`;
  }).join("");
}

function renderSummary(d) {
  const phys = M.list.filter(isPhysical), on = phys.filter(online).length;
  const up = d.services.filter((s) => s.up).length;
  const pill = (ok, label, a, b) => `<span class="pill"><span class="dot s-${ok ? "good" : "serious"}"></span>${label} <b>${a}/${b}</b></span>`;
  $("summary").innerHTML = pill(on === phys.length, t("hosts"), on, phys.length)
    + pill(up === d.services.length, t("services"), up, d.services.length);
}

// Auswahl-Menü oben: "Alle Maschinen" und die physischen Hosts. VMs findet man auf der Seite ihres Hosts.
function renderJump(route) {
  let cur = route?.kind === "m" ? route.id : "";
  const rm = cur && M.byId.get(cur);
  if (rm?.parent) cur = rm.parent.id; // auf einer VM-Seite steht ihr Host im Menü
  const opt = (v, label) => `<option value="${esc(v)}">${esc(label)}</option>`;
  const html = opt("", t("homelabAll")) + M.list.filter(isTop).map((m) =>
    opt(m.id, `${m.name}${m.kind === "node" && !/proxmox/i.test(m.name) ? " (Proxmox)" : ""}`)).join("");
  const sel = $("jump");
  if (sel.dataset.html !== html) { sel.innerHTML = html; sel.dataset.html = html; }
  sel.value = cur;
}

// ---------------------------------------------------------------- Diagramme
// Ein Diagramm = eine Größe mit einer y-Achse. Mehrere Linien nur bei gleicher Einheit (Netzwerk).
const charts = new Map(); // id -> {spec, el}

function niceMax(v) {
  if (!v || v <= 0) return 1;
  const p = 10 ** Math.floor(Math.log10(v)), m = v / p;
  return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p;
}

function drawChart(el, spec) {
  const { t: ts, series, fmt } = spec;
  const W = Math.max(el.clientWidth, 240), H = 150, R = 10, T = 10, B = 22;
  const all = series.flatMap((s) => s.values).filter((v) => v != null);
  if (!ts.length || !all.length) {
    el.innerHTML = `<div class="chart-empty">${esc(spec.empty)}</div>`;
    charts.set(el.id, { spec, el, ok: false });
    return;
  }
  let lo = spec.min ?? 0, hi = spec.max ?? niceMax(Math.max(...all) * 1.1);
  if (spec.min === "auto") { lo = Math.floor((Math.min(...all) - 3) / 10) * 10; hi = Math.max(hi, lo + 10); }
  // linker Rand so breit wie die längste Achsenbeschriftung (z. B. "177 KB/s"), damit nichts abgeschnitten wird
  const L = Math.max(34, Math.ceil(Math.max(...[lo, (lo + hi) / 2, hi].map((v) => fmt(v).length)) * 6.2) + 12);
  const t0 = spec.t0 ?? ts[0], t1 = spec.t1 ?? ts[ts.length - 1], span = Math.max(t1 - t0, 1);
  const x = (tt) => L + ((tt - t0) / span) * (W - L - R);
  const y = (v) => T + (1 - (v - lo) / (hi - lo)) * (H - T - B);
  // Lücken (fehlende Werte oder Aussetzer) unterbrechen die Linie
  const gap = spec.gap ?? 60;
  const path = (vals) => {
    let d = "", pen = false;
    vals.forEach((v, i) => {
      if (v == null || (i && ts[i] - ts[i - 1] > gap)) { pen = false; if (v == null) return; }
      d += `${pen ? "L" : "M"}${x(ts[i]).toFixed(1)},${y(v).toFixed(1)}`; pen = true;
    });
    return d;
  };
  const ticks = [lo, (lo + hi) / 2, hi];
  const xt = [t0, t0 + span / 2, t1];
  el.innerHTML = `<svg width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(spec.title)}">
    ${ticks.map((v) => `<line class="grid-line" x1="${L}" x2="${W - R}" y1="${y(v)}" y2="${y(v)}"/>
      <text class="axis" x="${L - 6}" y="${y(v) + 4}" text-anchor="end">${esc(fmt(v))}</text>`).join("")}
    ${xt.map((tt, i) => `<text class="axis" x="${x(tt)}" y="${H - 5}" text-anchor="${["start", "middle", "end"][i]}">${span > 129600 ? ddmm(tt) : hhmm(tt)}</text>`).join("")}
    ${series.map((s) => `<path d="${path(s.values)}" fill="none" stroke="${s.color}" stroke-width="2" stroke-linejoin="round" stroke-linecap="round"/>`).join("")}
    <line class="crosshair" x1="-10" x2="-10" y1="${T}" y2="${H - B}"/>
    ${series.map((s, i) => `<circle class="hover-dot" data-i="${i}" r="4" cx="-10" cy="-10" fill="${s.color}" stroke="var(--surface-1)" stroke-width="2"/>`).join("")}
    <rect class="hit" x="${L}" y="0" width="${W - L - R}" height="${H}" fill="transparent"/>
  </svg>`;
  charts.set(el.id, { spec, el, ok: true, x, y });
}

function chartHover(e) {
  const box = e.target.closest?.(".chart");
  if (!box) return false;
  const c = charts.get(box.id);
  if (!c?.ok) return false;
  const svg = box.querySelector("svg"), r = svg.getBoundingClientRect();
  const zoom = parseFloat(getComputedStyle(svg).getPropertyValue("--ui-zoom")) || 1;   // Schriftgröße vergrößert per CSS-zoom
  const px = (e.clientX - r.left) / zoom, { t: ts, series, fmt } = c.spec;
  let best = 0, bd = Infinity;
  ts.forEach((tt, i) => { const dd = Math.abs(c.x(tt) - px); if (dd < bd) { bd = dd; best = i; } });
  const cx = c.x(ts[best]), ch = svg.querySelector(".crosshair");
  ch.setAttribute("x1", cx); ch.setAttribute("x2", cx);
  svg.classList.add("hovering");
  svg.querySelectorAll(".hover-dot").forEach((dot) => {
    const v = series[dot.dataset.i].values[best];
    dot.setAttribute("cx", v == null ? -10 : cx); dot.setAttribute("cy", v == null ? -10 : c.y(v));
  });
  // Tooltip mit textContent (Werte zuerst, dann Name)
  tip.replaceChildren();
  const head = document.createElement("div"); head.className = "tip-head";
  head.textContent = (c.spec.t1 - c.spec.t0 > 86400 ? ddmmhh : hhmm)(ts[best]);
  tip.append(head);
  for (const s of series) {
    const row = document.createElement("div"); row.className = "tip-row";
    const key = document.createElement("i"); key.style.background = s.color;
    const val = document.createElement("b"); val.textContent = s.values[best] == null ? "–" : fmt(s.values[best]);
    const name = document.createElement("span"); name.textContent = s.name;
    row.append(key, val, name); tip.append(row);
  }
  placeTip(e);
  return true;
}

// ---------------------------------------------------------------- Detailansicht
const RANGES = ["15m", "1h", "6h", "24h", "7d", "30d"];
const RANGE_SEC = { "15m": 900, "1h": 3600, "6h": 21600, "24h": 86400, "7d": 604800, "30d": 2592000 };
let range = store.get("range", "1h");

function rangeSwitch() {
  return `<div class="seg" role="group" aria-label="${t("range")}">${RANGES.map((k) =>
    `<button type="button" data-range="${k}" aria-pressed="${k === range}">${t("r" + k)}</button>`).join("")}</div>`;
}
function chartCard(id, title, metric, legend) {
  const m = METRIC[metric];
  return `<div class="card chart-card" style="--c:${m.c}"><div class="chart-head"><h3>${icon(m.i)}${title}</h3>${legend || ""}</div><div class="chart" id="${id}"></div></div>`;
}
const legendHtml = (items) => `<span class="legend">${items.map(([c, n]) => `<span><i style="background:${c}"></i>${n}</span>`).join("")}</span>`;

function crumbs(m) {
  // Fester Zurück-Knopf: führt immer eine Ebene höher (VM -> Proxmox -> Übersicht), unabhängig vom Browserverlauf
  const up = m.parent ? href(m.parent) : "#/", upName = m.parent ? m.parent.name : t("overview");
  const parts = [`<a href="#/">${t("overview")}</a>`];
  if (m.parent) parts.push(`<a href="${href(m.parent)}">${esc(m.parent.name)}</a>`);
  parts.push(`<span>${esc(m.name)}</span>`);
  return `<a class="back-btn" href="${up}" aria-label="${esc(t("back"))}: ${esc(upName)}">‹ ${esc(upName)}</a>
    <nav class="crumbs" aria-label="${t("path")}">${parts.join(`<span class="sep">›</span>`)}</nav>`;
}
function detailHead(m, sub, st) {
  return `${crumbs(m)}<div class="detail-head"><div class="card-title">${typeChip(m)}<div><h2>${esc(m.name)}</h2>
    <p class="muted">${sub}</p></div></div><div class="head-actions">${termButton(m)}${st}</div></div>`;
}
const sectionTitle = (ic, text) => `<h2 class="section-title">${icon(ic)}${text}</h2>`;
const historyBar = () => `<div class="section-head"><h2>${icon("chart")}${t("history")}</h2>${rangeSwitch()}</div>`;

function servicesBlock(m) {
  const list = servicesOf(m);
  return list.length ? `${sectionTitle("globe", t("servicesOnMachine"))}<div class="services">${list.map(serviceTile).join("")}</div>` : "";
}

// Wo ein Port erreichbar ist: bevorzugt Tailscale (geht auch unterwegs), sonst LAN
function portChips(c, ip, web = [], all = []) {
  // läuft im Netz eines anderen Containers (z. B. hinter einem VPN): dessen Port gilt, wenn er eindeutig ist
  if (c.net_mode?.startsWith("container:")) {
    const ref = c.net_mode.slice(10), via = all.find((o) => ref.startsWith(o.id) || o.name === ref);
    const ports = [...new Set((via?.ports || []).filter((p) => p.public && p.proto === "tcp").map((p) => p.public))];
    const sharing = all.filter((o) => o.net_mode === c.net_mode && o.state === "running").length;
    if (ip && ports.length === 1 && sharing === 1) return webLink(ip, ports[0], web);
  }
  if (c.net_mode === "host") {
    return ip && c.web?.length ? c.web.map((p) => webLink(ip, p, web)).join("") : `<span class="chip muted-chip">${t("hostNet")}</span>`;
  }
  const pub = (c.ports || []).filter((p) => p.public);
  if (!pub.length) return (c.ports || []).length ? `<span class="muted">${t("internalOnly")}</span>` : `<span class="muted">${t("noPorts")}</span>`;
  return pub.map((p) => {
    const label = `${p.public}${p.private !== p.public ? `→${p.private}` : ""}${p.proto === "udp" ? "/udp" : ""}`;
    return ip && p.proto === "tcp" ? webLink(ip, p.public, web) : `<span class="chip port">${label}</span>`;
  }).join("");
}
// Adresse, unter der man den Host von diesem Gerät aus erreicht: über Tailscale geöffnet → Tailscale-IP, sonst LAN
function linkIp(stats) {
  const ips = stats?.ips || [], viaTs = /^100\.|\.ts\.net$/.test(location.hostname);
  const of = (k) => ips.find((i) => i.kind === k)?.ip;
  return (viaTs ? of("tailscale") || of("lan") : of("lan") || of("tailscale")) || null;
}
function webLink(ip, port, web) {
  const scheme = web.find((w) => w.port === port)?.scheme === "https" ? "https" : "http";
  return `<a class="chip port" href="${scheme}://${esc(ip)}:${Number(port)}" target="_blank" rel="noopener">${esc(ip)}:${Number(port)}</a>`;
}
const pendingActions = new Map(); // "host/container" -> Aktion, damit der Knopf über Aktualisierungen hinweg "läuft"
function ctButtons(c, host) {
  if (!host?.actions?.includes("containers")) return "";
  if (c.protected) return `<span class="ct-lock" title="${t("protectedCt")}">${icon("lock")}</span>`;
  const key = `${host.name}/${c.name}`, busy = pendingActions.get(key);
  const btn = (act, ic, label) => `<button type="button" class="ct-btn${busy === act ? " busy" : ""}" data-ct-act="${act}"
    data-ct="${esc(c.name)}" data-host="${esc(host.name)}" aria-label="${label}" title="${label}" ${busy ? "disabled" : ""}>${icon(ic)}</button>`;
  return c.state === "running"
    ? btn("restart", "restart", t("ctRestart")) + btn("stop", "stop", t("ctStop"))
    : btn("start", "play", t("ctStart"));
}
function containerTable(cts, host) {
  const sorted = [...cts].sort((a, b) => (a.state !== "running") - (b.state !== "running") || (b.cpu ?? -1) - (a.cpu ?? -1));
  const acts = host?.actions?.includes("containers"), ip = linkIp(host?.stats), web = host?.stats?.web || [];
  return `${sectionTitle("box", t("containers"))}<div class="card">
    <table class="ct-table"><thead><tr><th>${t("name")}</th><th>${t("image")}</th><th>${t("ports")}</th><th class="num">CPU</th><th class="num">RAM</th><th>${t("state")}</th>${acts ? `<th class="act"><span class="sr">${t("actions")}</span></th>` : ""}</tr></thead><tbody>
    ${sorted.map((c) => `<tr><td class="ct-name" title="${esc(c.name)}"><span class="m-dot dot s-${ctKind(c)}"></span>${esc(c.name)}</td><td class="img">${esc(c.image)}</td><td class="ports">${portChips(c, ip, web, sorted)}</td>
      <td class="num">${c.cpu == null ? "–" : `${num(c.cpu, c.cpu < 10 ? 1 : 0)} %`}</td>
      <td class="num">${c.mem == null ? "–" : bytes(c.mem)}</td><td>${containerState(c)}</td>${acts ? `<td class="act">${ctButtons(c, host)}</td>` : ""}</tr>`).join("")
      || `<tr><td colspan="7" class="muted">${t("noContainers")}</td></tr>`}
    </tbody></table></div>`;
}

// ---------------------------------------------------------------- Netzwerk: IPs + Ports
// Maschine ohne Agent: Adressen und, was darauf als Weboberfläche antwortet
function plainNetCard(m, kindLabel) {
  const src = m.kind === "node" ? m.node : m.kind === "device" ? m.device : m.guest;
  const ips = (src?.ips || []).filter((i) => i.kind !== "docker");
  const web = src?.web || [];
  const up = online(m);
  const ip = ips.find((i) => /^100\.|\.ts\.net$/.test(location.hostname) ? i.kind === "tailscale" : i.kind === "lan")?.ip || ips[0]?.ip;
  const link = (w) => `<a class="chip port" href="${w.scheme === "https" ? "https" : "http"}://${esc(ip)}:${Number(w.port)}" target="_blank" rel="noopener">${esc(ip)}:${Number(w.port)}${w.title ? ` · ${esc(w.title)}` : ""}</a>`;
  return `<section class="card net-card"><div class="card-head"><div class="card-title">${typeChip(m)}<div>
      <h3><a href="${href(m)}">${esc(m.name)} ›</a></h3>${m.parent ? `<p class="muted">${esc(t("typeOn", { type: typeLabel(m), parent: m.parent.name }))}</p>` : ""}</div></div>
      ${up ? "" : status("critical", m.kind === "guest" ? t("stateStopped") : t("unreachable"), true)}</div>
    <div class="ip-list">${ips.map((i) => `<span class="ip ip-${i.kind}"><b>${kindLabel[i.kind]}</b><span class="selectable">${esc(i.ip)}</span></span>`).join("")
      || `<span class="muted">${t(m.kind === "guest" ? "netGuestNoIp" : "netNoAddr")}</span>`}</div>
    ${ip && web.length ? `<div class="ports net-web">${web.map(link).join("")}</div>` : ""}</section>`;
}

// ---- Geschwindigkeitstests (Netzwerk-Tab)
let speedData = null, speedAt = 0;
const mbps = (v) => v == null ? "–" : v >= 1000 ? `${num(v / 1000, 2)} Gbit/s` : `${num(v, v < 10 ? 1 : 0)} Mbit/s`;
function speedLabel(h) { return h === 0 ? t("speedOff") : h === 24 ? t("speedDay") : h === 168 ? t("speedWeek") : t("speedHours", { n: h }); }
function speedRow(r, name) {
  if (!r) return `<tr><td>${esc(name)}</td><td colspan="3" class="muted">${t("speedNone")}</td></tr>`;
  if (r.error) return `<tr><td>${esc(name)}</td><td colspan="3" class="muted">${esc(r.error === "agent_old" ? t("speedAgentOld") : t("speedFail", { e: r.error }))}</td></tr>`;
  return `<tr><td>${esc(name)}</td><td>${mbps(r.down)}</td><td>${mbps(r.up)}</td><td class="muted">${r.ping != null ? `${num(r.ping, 1)} ms` : "–"}</td></tr>`;
}
function speedHtml() {
  const d = speedData;
  if (!d) return "";
  const last = (f) => [...d.results].reverse().find(f);
  const net = last((r) => r.kind === "internet");
  const run = !!d.running;
  const stamp = d.results.length ? new Date(Math.max(...d.results.map((r) => r.t)) * 1000).toLocaleString(lang) : null;
  const hist = d.results.filter((r) => r.kind === "internet" && !r.error).slice(-8);
  const mx = Math.max(1, ...hist.map((r) => r.down || 0));
  return `${sectionTitle("net", t("speedTitle"))}<section class="card speed-card">
    <p class="muted">${t("speedIntro")}</p>
    <table class="net-table speed-table"><thead><tr><th></th><th>${t("speedDown")}</th><th>${t("speedUp")}</th><th>${t("speedPing")}</th></tr></thead><tbody>
      ${speedRow(net, t("speedInternet"))}
      ${d.hosts.length ? `<tr class="speed-sub"><td colspan="4">${t("speedDevices")}</td></tr>` : ""}
      ${d.hosts.map((h) => speedRow(last((r) => r.kind === "device" && r.host === h), t("speedFrom", { name: h }))).join("")}
    </tbody></table>
    ${hist.length > 2 ? `<div class="speed-hist" title="${t("speedHist")}">${hist.map((r) => `<i style="height:${Math.max(6, Math.round(r.down / mx * 100))}%" title="${esc(new Date(r.t * 1000).toLocaleString(lang))}: ${esc(mbps(r.down))}"></i>`).join("")}</div>` : ""}
    <div class="speed-actions">
      <button type="button" class="btn small" id="speed-run" ${run ? "disabled" : ""}>${run ? t("speedRunning") : t("speedNow")}</button>
      <label class="speed-every">${t("speedEvery")}
        <span class="jump"><select id="speed-interval">${d.intervals.map((h) => `<option value="${h}" ${h === d.settings.interval_h ? "selected" : ""}>${esc(speedLabel(h))}</option>`).join("")}</select></span></label>
      ${stamp ? `<span class="muted">${t("speedLast", { t: stamp })}</span>` : ""}</div></section>`;
}
async function loadSpeed(force) {
  if (!force && speedData && Date.now() - speedAt < 20000) return;
  try { speedData = await api("/api/speedtest"); speedAt = Date.now(); } catch { return; }
  const box = $("speed-box"); if (box) box.innerHTML = speedHtml();
  if (speedData.running) setTimeout(() => loadSpeed(true), 3000);
}
document.addEventListener("click", async (e) => {
  const b = e.target.closest("#speed-run"); if (!b) return;
  b.disabled = true; b.textContent = t("speedRunning");
  try {
    const p = api("/api/speedtest/run", { scope: "all" });
    setTimeout(() => loadSpeed(true), 800);
    await p; toast(t("speedDone"));
  } catch (ex) { toast(ex.message, true); }
  loadSpeed(true);
});
document.addEventListener("change", async (e) => {
  if (e.target.id !== "speed-interval") return;
  try { speedData = await api("/api/speedtest/settings", { interval_h: +e.target.value, internet: true, devices: true }); speedAt = Date.now(); }
  catch (ex) { toast(ex.message, true); }
});

// ---- Updates (Container aller Hosts, Agents)
let updData = null, updTimer = null;
const resLabel = (r) => t("updRes_" + r);
function updHtml() {
  const d = updData;
  if (!d) return `<p class="muted">…</p>`;
  if (!d.enabled) return `<p class="muted net-intro">${t("updOff")}</p>`;
  const s = d.settings, run = d.job?.running;
  const prog = run ? `<div class="upd-progress">${icon("restart")}<span>${t("updProgress", { a: Math.min(d.job.done + 1, d.job.total), b: d.job.total, c: esc(d.job.current) })}</span></div>` : "";
  const host = (h) => {
    const ver = h.local ? "" : !h.version ? `<span class="chip warn">${t("updAgentUnknown")}</span>` : h.outdated
      ? `<span class="chip warn">${t("updAgentOld", { v: esc(h.version) })}</span>` : `<span class="chip ok">${t("updAgentNew")}</span>`;
    const agentBtn = h.outdated && h.allowed && h.online ? `<button type="button" class="btn small" data-upd="${esc(h.name)}|@agent" ${run ? "disabled" : ""}>${icon("download")}${t("updAgentRun")}</button>` : "";
    const rows = h.containers.map((c) => {
      const a = d.avail[c.key];
      const chip = a ? (a.update ? `<span class="chip warn">${t("updAvail")}</span>` : `<span class="chip ok">${t("updCurrent")}</span>`) : `<span class="chip">${t("updUnknown")}</span>`;
      return `<div class="upd-ct"><div class="upd-name"><b>${esc(c.name)}</b><span class="muted upd-img">${esc(c.image)}</span></div>
        <button type="button" class="btn small" data-upd="${esc(c.key)}" ${run || !h.allowed || !h.online ? "disabled" : ""}>${t("updRun")}</button>
        <div class="upd-meta">${chip}<label class="upd-auto"><input type="checkbox" data-upd-auto="${esc(c.key)}" ${s.containers[c.key] ? "checked" : ""} ${h.allowed ? "" : "disabled"}><span>${t("updAutoCt")}</span></label></div></div>`;
    }).join("");
    return `<section class="card upd-host"><div class="card-head"><div class="card-title"><div><h3>${esc(h.name)}</h3></div></div>${ver}${agentBtn}</div>
      ${h.allowed ? "" : `<p class="muted">${t("updNotAllowed")}</p>`}
      ${h.containers.length ? `<div class="upd-list">${rows}</div>` : `<p class="muted">${t("updNoCt")}</p>`}</section>`;
  };
  const log = d.log.slice().reverse().slice(0, 12).map((e) => `<div class="upd-log-row"><div><b>${esc(e.host)}: ${e.name === "@agent" ? t("updAgent") : esc(e.name)}</b>${e.auto ? ` <small class="muted">(${t("updAutoRun")})</small>` : ""}
      <div class="muted upd-img">${esc(new Date(e.t * 1000).toLocaleString(lang))}${e.detail ? ` · ${esc(e.detail)}` : ""}</div></div>
      <span class="${e.result === "failed" ? "upd-bad" : e.result === "updated" ? "upd-good" : "muted"}">${resLabel(e.result)}</span></div>`).join("");
  return `<p class="muted net-intro">${t("updIntro")}</p>
    <section class="card upd-top"><div class="upd-bar"><span class="chip">${t("updVersion", { v: esc(d.version) })}</span>
      <button type="button" class="btn small" id="upd-check-all" ${run ? "disabled" : ""}>${t("updCheckAll")}</button>
      <button type="button" class="btn small primary" id="upd-run-all" ${run ? "disabled" : ""}>${icon("download")}${t("updRunAll")}</button></div>${prog}</section>
    ${sectionTitle("clock", t("updAuto"))}<section class="card upd-sched">
      <label class="wz-toggle"><input type="checkbox" id="upd-en" ${s.enabled ? "checked" : ""}><span class="sw" aria-hidden="true"></span><span><b>${t("updAuto")}</b></span></label>
      <div class="upd-row"><label>${t("updAutoAt")} <input type="time" id="upd-time" value="${esc(s.time)}"></label>
        <label class="upd-auto"><input type="checkbox" id="upd-agents" ${s.agents ? "checked" : ""}><span>${t("updAutoAgents")}</span></label></div>
      <p class="muted">${t("updAutoHint")}</p></section>
    ${d.hosts.map(host).join("")}
    ${sectionTitle("clock", t("updLog"))}<section class="card">${log ? `<div class="upd-list">${log}</div>` : `<p class="muted">${t("updNoLog")}</p>`}</section>`;
}
async function loadUpdates(force) {
  try { updData = await api("/api/updates"); } catch { return; }
  const box = $("upd-box"); if (box && !(document.activeElement && box.contains(document.activeElement) && document.activeElement.type === "time")) box.innerHTML = updHtml();
  clearTimeout(updTimer);
  if (updData.job?.running) updTimer = setTimeout(() => loadUpdates(true), 3000);
}
function renderUpdatesPage() {
  const sp = $("services-page");
  if (!$("upd-box")) { sp.innerHTML = `<div id="upd-box">${updHtml()}</div>`; loadUpdates(true); }
}
async function updRun(items, check) {
  try {
    await elevated(() => api("/api/updates/run", { items, check }));
    toast(t("updStarted"));
  } catch (ex) { toast(ex.message, true); }
  loadUpdates(true);
}
async function updSave() {
  const g = (id) => $(id);
  const containers = {};
  document.querySelectorAll("[data-upd-auto]").forEach((i) => { if (i.checked) containers[i.dataset.updAuto] = true; });
  try {
    updData = await elevated(() => api("/api/updates/settings", { enabled: g("upd-en").checked, time: g("upd-time").value || "04:00", containers, agents: g("upd-agents").checked }));
    toast(t("updSaved"));
  } catch (ex) { toast(ex.message, true); }
  const box = $("upd-box"); if (box) box.innerHTML = updHtml();
}
document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-upd], #upd-check-all, #upd-run-all"); if (!b) return;
  if (b.id === "upd-check-all") return updRun([], true);
  if (b.id === "upd-run-all") { if (confirm(t("updConfirmAll"))) updRun([], false); return; }
  const [host, name] = b.dataset.upd.split("|");
  if (name === "@agent" || confirm(t("updConfirm"))) updRun([[host, name]], false);
});
document.addEventListener("change", (e) => {
  if (e.target.matches("[data-upd-auto], #upd-en, #upd-time, #upd-agents")) updSave();
});

function renderNetworkPage(d) {
  const kindLabel = { lan: t("ipLan"), tailscale: t("ipTailscale"), docker: t("ipDocker") };
  // Alles, was Hangar kennt: Hosts mit Agent (mit Containern und Ports) und dazu Proxmox, VMs und Geräte ohne Agent
  const cards = M.list.filter((m) => m.kind !== "group").map((m) => {
    if (!m.host) return plainNetCard(m, kindLabel);
    const s = m.host.stats, ip = linkIp(s), web = s?.web || [];
    const ips = (s?.ips || []).filter((i) => i.kind !== "docker");
    const cts = (s?.containers || []).filter((c) => c.state === "running").sort((a, b) => a.name.localeCompare(b.name));
    // Weboberflächen ohne passenden Container (z. B. direkt installierte Programme)
    const used = new Set(cts.flatMap((c) => [...(c.web || []), ...(c.ports || []).map((p) => p.public)]));
    const others = ip ? web.filter((w) => !used.has(w.port)) : [];
    return `<section class="card net-card"><div class="card-head"><div class="card-title">${typeChip(m)}<div>
        <h3><a href="${href(m)}">${esc(m.name)} ›</a></h3>${m.parent ? `<p class="muted">${esc(t("typeOn", { type: typeLabel(m), parent: m.parent.name }))}</p>` : ""}</div></div>
        ${m.host.online ? "" : status("critical", t("unreachable"), true)}</div>
      <div class="ip-list">${ips.map((i) => `<span class="ip ip-${i.kind}"><b>${kindLabel[i.kind]}</b><span class="selectable">${esc(i.ip)}</span></span>`).join("") || `<span class="muted">${t("netNoData")}</span>`}</div>
      ${cts.length ? `<table class="net-table"><thead><tr><th>${t("containers")}</th><th>${t("ports")}</th><th>${t("network")}</th></tr></thead><tbody>
        ${cts.map((c) => `<tr><td>${esc(c.name)}</td><td class="ports">${portChips(c, ip, web, cts)}</td>
          <td class="muted">${c.net_mode === "host" ? t("hostNet") : (c.networks || []).map((n) => `${esc(n.name)}${n.ip ? ` <span class="selectable">${esc(n.ip)}</span>` : ""}`).join("<br>")}</td></tr>`).join("")}
      </tbody></table>` : ""}
      ${others.length ? `<h4 class="net-sub">${t("netOther")}</h4><table class="net-table"><tbody>
        ${others.map((w) => `<tr><td>${esc(w.title || `Port ${w.port}`)}</td><td class="ports">${webLink(ip, w.port, web)}</td></tr>`).join("")}</tbody></table>` : ""}</section>`;
  }).join("");
  const svc = d.services.length ? `${sectionTitle("globe", t("servicesConfigured"))}<div class="card"><table class="net-table"><tbody>
    ${d.services.map((sv) => { let u; try { u = new URL(sv.url); } catch { u = null; }
      return `<tr><td>${esc(sv.name)}</td><td><a class="chip port" href="${esc(sv.url)}" target="_blank" rel="noopener">${esc(u ? `${u.hostname}:${u.port || (u.protocol === "https:" ? 443 : 80)}` : sv.url)}</a></td>
        <td class="muted">${esc(sv.host || "")}</td></tr>`; }).join("")}</tbody></table></div>` : "";
  loadSpeed();
  return `<p class="muted net-intro">${t("netIntro")}</p><div class="net-grid">${cards}</div><div id="speed-box">${speedHtml()}</div>${svc}`;
}

function hostDetail(m) {
  const h = m.host, g = m.guest;
  const where = m.parent ? t("typeOn", { type: `${typeLabel(m)}${g ? ` ${g.vmid}` : ""}`, parent: m.parent.name }) : null;
  if (!h.online) return detailHead(m, esc(where || t("host")), status("critical", t("unreachable"), true))
    + `<p class="muted">${t("agentDown")}</p>` + powerSection(m) + servicesBlock(m);
  const s = h.stats, memP = pct(s.mem_used, s.mem_total);
  const sub = [where, s.model, s.hostname, t("cores", { n: s.cores }), `${t("load")} ${s.load.map((l) => num(l, 2)).join(" / ")}`].filter(Boolean).map(esc).join(" · ");
  return detailHead(m, sub, status("good", t("online"), true)) + `
    <div class="stats">
      ${statTile("cpu", "CPU", pctTxt(s.cpu), t("cores", { n: s.cores }), lvl(s.cpu))}
      ${statTile("mem", "RAM", pctTxt(memP), t("ofTotal", { a: bytes(s.mem_used), b: bytes(s.mem_total) }), lvl(memP))}
      ${s.power != null ? statTile("power", t("power"), powerTxt(s), esc(psLabel(s.power_source))) : ""}
      ${s.temp != null ? statTile("temp", t("temp"), `${num(s.temp)} °C`, "CPU", lvl(s.temp, 70, 80)) : ""}
      ${disksOf(s).map((dk) => { const p = pct(dk.used, dk.total);
        return statTile("disk", dk.mount === "/" ? t("systemDisk") : `${t("disk")} ${esc(dk.mount)}`, pctTxt(p), t("ofTotal", { a: bytes(dk.used), b: bytes(dk.total) }), lvl(p)); }).join("")}
      ${statTile("uptime", t("uptime"), uptime(s.uptime), s.swap_total ? t("swap", { a: bytes(s.swap_used), b: bytes(s.swap_total) }) : t("noSwap"))}
    </div>
    ${powerSection(m)}
    ${historyBar()}
    <div class="charts">
      ${chartCard("c-cpu", t("cpuUsage"), "cpu")}
      ${chartCard("c-mem", t("ramUsage"), "mem")}
      ${s.power != null ? chartCard("c-power", psKey(s.power_source) === "estimated" ? t("powerEst") : t("power"), "power") : ""}
      ${s.temp != null ? chartCard("c-temp", t("temp"), "temp") : ""}
      ${chartCard("c-net", t("network"), "net", legendHtml([["var(--c-rx)", t("received")], ["var(--c-tx)", t("sent")]]))}
    </div>
    ${servicesBlock(m)}
    ${s.containers == null ? "" : containerTable(s.containers, h)}`;
}

function nodeDetail(m) {
  const n = m.node;
  if (!n.online) return detailHead(m, t("proxmox"), status("critical", t("offline"), true))
    + `<p class="muted">${t("wolOfflineHint")}</p>` + powerSection(m);
  const memP = pct(n.mem_used, n.mem_total), run = n.guests.filter((g) => g.status === "running").length;
  return detailHead(m, `Proxmox · ${t("threads", { n: n.cores })}`, status("good", t("online"), true)) + `
    <div class="stats">
      ${statTile("cpu", "CPU", pctTxt(n.cpu), t("threads", { n: n.cores }), lvl(n.cpu))}
      ${statTile("mem", "RAM", pctTxt(memP), t("ofTotal", { a: bytes(n.mem_used), b: bytes(n.mem_total) }), lvl(memP))}
      ${statTile("vm", t("vmsLxcs"), `${run}/${n.guests.length}`, t("running"), false, "var(--accent-ui)")}
      ${statTile("uptime", t("uptime"), uptime(n.uptime), "")}
      ${n.temp != null ? statTile("temp", t("temp"), `${num(n.temp)} °C`, "CPU") : ""}
    </div>
    ${powerSection(m)}
    ${sectionTitle("vm", t("vmsContainers"))}<div class="card guests flush">${m.children.map(guestRow).join("") || `<p class="muted">${t("noGuests")}</p>`}</div>
    ${historyBar()}
    <div class="charts">${chartCard("c-cpu", t("cpuUsage"), "cpu")}${chartCard("c-mem", t("ramUsage"), "mem")}${n.temp != null ? chartCard("c-temp", t("temp"), "temp") : ""}</div>
    ${typeof sensorsBlock === "function" ? sensorsBlock(m) : ""}
    ${sectionTitle("disk", t("storage"))}<div class="card">${n.storage.map((st) => meter(esc(st.name), pct(st.used, st.total), usage(st.used, st.total), "disk")).join("")}</div>
    ${servicesBlock(m)}`;
}

function groupDetail(m) {
  const on = m.children.filter(online).length;
  return detailHead(m, t("proxmox"), status(on ? "good" : "critical", t("nOnline", { a: on, b: m.children.length }), true)) + `
    ${sectionTitle("vm", t("vmsContainers"))}<div class="card guests flush">${m.children.map(guestRow).join("")}</div>
    <p class="hint">${t("groupHintLong")}</p>
    ${servicesBlock(m)}`;
}

function guestDetail(m) {
  const g = m.guest, run = g.status === "running", memP = pct(g.mem_used, g.mem_total);
  return detailHead(m, esc(`${t("typeOn", { type: `${typeLabel(m)} ${g.vmid}`, parent: m.parent.name })} · ${t("cores", { n: g.cpus ?? "?" })}`),
    run ? status("good", t("stateRunning"), true) : status("idle", guestState(g), true)) + `
    <div class="stats">
      ${statTile("cpu", "CPU", run ? pctTxt(g.cpu) : "–", t("ofCores", { n: g.cpus ?? "?" }), run && lvl(g.cpu))}
      ${statTile("mem", "RAM", run ? pctTxt(memP) : "–", run ? t("ofTotal", { a: bytes(g.mem_used), b: bytes(g.mem_total) }) : t("assigned", { v: bytes(g.mem_total) }), run && lvl(memP))}
      ${statTile("uptime", t("uptime"), uptime(g.uptime), "")}
    </div>
    ${powerSection(m)}
    <p class="hint">${t("guestHintLong", { id: g.vmid })}</p>
    ${run ? `${historyBar()}<div class="charts">${chartCard("c-cpu", t("cpuUsage"), "cpu")}${chartCard("c-mem", t("ramUsage"), "mem")}</div>` : ""}
    ${servicesBlock(m)}`;
}

let histData = null;

function drawDetailCharts() {
  if (!histData) return;
  const hd = histData, now = Date.now() / 1000;
  const base = { t: hd.t, t0: now - RANGE_SEC[range], t1: now, gap: hd.step ? hd.step * 3 : 40, empty: t("noData") };
  const pctFmt = (v) => `${num(v)} %`;
  const one = (id, title, key, color, extra) => {
    const el = $(id); if (!el) return;
    drawChart(el, { ...base, title, series: [{ name: title, color, values: hd[key] }], ...extra });
  };
  one("c-cpu", "CPU", "cpu", "var(--c-cpu)", { max: 100, fmt: pctFmt });
  one("c-mem", "RAM", "mem", "var(--c-mem)", { max: 100, fmt: pctFmt });
  one("c-power", t("power"), "power", "var(--c-power)", { fmt: (v) => `${num(v, v < 10 ? 1 : 0)} W` });
  one("c-temp", t("temp"), "temp", "var(--c-temp)", { min: "auto", fmt: (v) => `${num(v)} °C` });
  const net = $("c-net");
  if (net) drawChart(net, { ...base, title: t("network"), fmt: rate, series: [
    { name: t("rx"), color: "var(--c-rx)", values: hd.rx },
    { name: t("tx"), color: "var(--c-tx)", values: hd.tx }] });
}

async function loadHistory(key) {
  if (!key) return;
  try {
    const r = await fetch(`/api/history/${encodeURIComponent(key)}?range=${range}`);
    histData = r.ok ? await r.json() : { t: [], cpu: [], mem: [], temp: [], power: [], rx: [], tx: [] };
  } catch { /* nächster Versuch beim nächsten Tick */ }
  drawDetailCharts();
}

// ---------------------------------------------------------------- Routing + Rendern
// #/              Übersicht       #/dienste       Dienste nach Maschine
// #/m/<id>        eine Maschine (Host, Proxmox-Node, VM/LXC oder Platzhalter-Gruppe)
function currentRoute() {
  if (location.hash === "#/dienste") return { kind: "services" };
  if (location.hash === "#/netz") return { kind: "network" };
  if (location.hash === "#/updates") return { kind: "updates" };
  const tm = location.hash.match(/^#\/t\/(.+)$/);
  if (tm) return { kind: "term", id: decodeURIComponent(tm[1]) };
  const mm = location.hash.match(/^#\/m\/(.+)$/);
  return mm ? { kind: "m", id: decodeURIComponent(mm[1]) } : null;
}

let last = null;
let sparkHist = {};
// Abgeschaltete Funktionen (Einstellungen > Funktionen): Daten hier entfernen, dann zeigt sie keine Ansicht
const moduleOn = (k) => last?.modules?.[k] !== false;
function applyModules(d) {
  const off = (k) => d.modules?.[k] === false;
  if (off("services")) d.services = [];
  if (off("energy")) (d.hosts || []).forEach((h) => { if (h.stats) h.stats.power = null; });
  (d.proxmox || []).forEach((n) => {
    if (!n.sensors) return;
    if (off("sensors")) { n.sensors = { ...n.sensors, temps: [], fans: [], pcie: [] }; delete n.temp; }
    if (off("smart")) n.sensors = { ...n.sensors, disks: [] };
  });
  document.querySelectorAll("[data-tab]").forEach((a) => { a.hidden = off(a.dataset.tab); });
}
function render(d) {
  applyModules(d);
  if (isEditing() && currentRoute()?.kind === "m") { last = d; return; } // nicht mitten im Tippen neu zeichnen
  last = d;
  M = buildMachines(d);
  document.title = d.title || "Hangar";
  $("title").textContent = d.title || "Hangar";
  $("updated").textContent = d.updated ? t("asOf", { time: new Date(d.updated * 1000).toLocaleTimeString(locale()) }) : t("loading");
  renderErrors(d.errors || []);
  sparkHist = Object.fromEntries([...d.hosts.map((h) => [h.name, h.history]),
    ...(d.proxmox || []).map((n) => [`pve:${n.name}`, n.history])]);
  let route = currentRoute();
  if (route && ["services", "network", "updates"].includes(route.kind) && !moduleOn(route.kind)) {
    history.replaceState(null, "", "#/"); route = null;
  }
  if (route?.kind === "m" && !M.byId.has(route.id) && M.alias.has(route.id)) {
    history.replaceState(null, "", href(M.byId.get(M.alias.get(route.id)))); route = currentRoute();
  }
  renderSummary(d);
  renderJump(route);
  document.querySelectorAll("[data-tab]").forEach((a) => a.setAttribute("aria-current",
    String(route?.kind !== "m" && a.dataset.tab === (route?.kind || "overview"))));
  $("overview").hidden = !!route;
  $("term-page").hidden = route?.kind !== "term";
  document.body.classList.toggle("term-mode", route?.kind === "term");
  if (route?.kind === "term") { $("services-page").hidden = true; $("detail").hidden = true; renderTerminalPage(route.id); return; }
  closeTerminal();
  $("services-page").hidden = !["services", "network", "updates"].includes(route?.kind);
  $("detail").hidden = route?.kind !== "m";
  if (!route) { renderTotals(d); renderTop(); renderHosts(); return; }
  if (route.kind === "services") { $("services-page").innerHTML = renderServicesPage(d); return; }
  if (route.kind === "network") { $("services-page").innerHTML = renderNetworkPage(d); return; }
  if (route.kind === "updates") { renderUpdatesPage(); return; }
  const m = M.byId.get(route.id);
  if (!m) { $("detail").innerHTML = `<p class="muted">${t("notFound")} <a href="#/">${t("toOverview")}</a></p>`; return; }
  $("detail").innerHTML = m.kind === "device" ? deviceDetail(m) : m.host ? hostDetail(m) : m.kind === "node" ? nodeDetail(m)
    : m.kind === "group" ? groupDetail(m) : guestDetail(m);
  if (m.kind === "group" || m.kind === "device") return;
  drawDetailCharts();
  loadHistory(histKey(m));
}

// Container starten / stoppen / neu starten
function toast(text, bad) {
  let el = $("toast");
  if (!el) { el = document.createElement("div"); el.id = "toast"; el.className = "toast"; el.setAttribute("role", "status"); document.body.appendChild(el); }
  el.textContent = text; el.classList.toggle("bad", !!bad); el.classList.add("show");
  clearTimeout(toast.timer); toast.timer = setTimeout(() => el.classList.remove("show"), bad ? 6000 : 3000);
}
document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-ct-act]"); if (!b) return;
  const { ctAct: act, ct: name, host } = b.dataset, key = `${host}/${name}`;
  if (pendingActions.has(key)) return;
  if (act === "stop" && !confirm(t("confirmStop", { name, host }))) return;
  if (act === "restart" && !confirm(t("confirmRestart", { name, host }))) return;
  const label = { start: t("ctStart"), stop: t("ctStop"), restart: t("ctRestart") }[act];
  pendingActions.set(key, act); if (last) render(last);
  try {
    await elevated(() => api(`/api/hosts/${encodeURIComponent(host)}/containers/${encodeURIComponent(name)}/${act}`, {}));
    toast(t("actionDone", { name, action: label }));
  } catch (ex) {
    toast(t("actionFailed", { name, err: ex.message }), true);
  } finally {
    pendingActions.delete(key);
    setTimeout(tick, 600);
  }
});

// Aufklapp-Zustand der Containerlisten über Aktualisierungen hinweg merken
document.addEventListener("toggle", (e) => {
  const host = e.target.dataset?.host;
  if (host) e.target.open ? openDetails.add(host) : openDetails.delete(host);
}, true);

document.addEventListener("click", (e) => {
  const b = e.target.closest("[data-range], [data-hostview], [data-topby], [data-lang], [data-theme-opt], [data-accent-opt]");
  if (b) {
    const ds = b.dataset;
    if (ds.range) {
      range = ds.range; store.set("range", range);
      const r = currentRoute(), m = r?.kind === "m" && M.byId.get(r.id);
      if (m) loadHistory(histKey(m));
    }
    if (ds.hostview) { hostView = ds.hostview; store.set("hostView", hostView); renderHosts(); }
    if (ds.topby) { topBy = ds.topby; store.set("topBy", topBy); renderTop(); }
    if (ds.lang) {
      lang = ds.lang; store.set("lang", lang); renderChrome();
      if (!$("auth").hidden) { showAuth(authMode === "setup"); return; }
      renderSettings(); if (last) render(last);
    }
    if (ds.themeOpt) { store.set("theme", ds.themeOpt); applyTheme(); renderSettings(); }
    if (ds.accentOpt) { store.set("accent", ds.accentOpt); store.set("photoAccent", ""); applyTheme(); renderSettings(); }
    b.parentElement?.querySelectorAll("button").forEach((x) => x.setAttribute("aria-pressed", x === b));
    return;
  }
  if (e.target.closest("details, a, button, select, dialog")) return;
  const card = e.target.closest("[data-href]");
  // Nach dem Zurück-Wischen (iOS) kommt ein Fingertipp an der Stelle nach, wo gerade die neue Seite eine Karte zeichnet:
  // direkt nach einem Seitenwechsel zählt eine Karte nicht, sonst springt man sofort wieder hinein
  if (card && Date.now() - navAt > 600) location.hash = card.dataset.href;
});
let navAt = 0;
document.addEventListener("keydown", (e) => {
  const card = e.target.closest?.("[data-href]");
  if (card && e.target === card && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); location.hash = card.dataset.href; }
});
$("jump").addEventListener("change", (e) => {
  const v = e.target.value;
  location.hash = v === "" ? "#/" : href({ id: v });
});
// Gerät (aus dem Einrichtungsassistenten) direkt auf seiner Seite entfernen
document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-dev-del]"); if (!b) return;
  const name = b.dataset.devDel;
  if (!confirm(t("devRemoveAsk", { name }))) return;
  b.disabled = true;
  try {
    await api(`/api/setup/hosts/${encodeURIComponent(name)}`, undefined, "DELETE");
    toast(t("devRemoved", { name }));
    location.hash = "#/";
    setTimeout(tick, 300);
  } catch (ex) { toast(ex.message, true); b.disabled = false; }
});
$("open-settings").addEventListener("click", () => { renderSettings(); $("settings").showModal(); });

// Aktualisieren: Knopf oben und "herunterziehen" wie in Safari
async function refreshNow() {
  const b = $("refresh-btn"); b.classList.add("spinning");
  const t0 = Date.now();
  termInfo = null;
  await Promise.all([tick(), loadTermInfo()]);
  const r = currentRoute(), m = r?.kind === "m" && M.byId.get(r.id);
  if (m) loadHistory(histKey(m));
  setTimeout(() => b.classList.remove("spinning"), Math.max(0, 600 - (Date.now() - t0)));
}
$("refresh-btn").addEventListener("click", refreshNow);
(() => {
  const ptr = document.createElement("div");
  ptr.className = "ptr"; ptr.innerHTML = icon("restart"); document.body.appendChild(ptr);
  let y0 = null, dist = 0;
  const TRIGGER = 70;
  const blocked = (e) => document.body.classList.contains("term-mode") || document.body.classList.contains("locked")
    || e.target.closest("dialog, .term-box, textarea, input, select");
  window.addEventListener("touchstart", (e) => {
    y0 = window.scrollY <= 0 && e.touches.length === 1 && !blocked(e) ? e.touches[0].clientY : null; dist = 0;
  }, { passive: true });
  window.addEventListener("touchmove", (e) => {
    if (y0 == null) return;
    dist = Math.max(0, e.touches[0].clientY - y0);
    if (window.scrollY > 0) { y0 = null; dist = 0; }
    const d = Math.min(dist * 0.5, 90);
    ptr.style.transition = "none";
    ptr.style.transform = `translate(-50%, ${d - 50}px) rotate(${dist * 2}deg)`;
    ptr.style.opacity = String(Math.min(1, dist / TRIGGER));
    ptr.classList.toggle("ready", dist * 0.5 >= TRIGGER * 0.6);
  }, { passive: true });
  window.addEventListener("touchend", async () => {
    if (y0 == null) return;
    const go = dist * 0.5 >= TRIGGER * 0.6;
    y0 = null;
    if (go) {
      ptr.classList.add("loading"); ptr.style.transition = ""; ptr.style.transform = "translate(-50%, 20px)";
      await refreshNow();
      if (navigator.vibrate) navigator.vibrate(8);
    }
    ptr.classList.remove("loading", "ready");
    ptr.style.transition = ""; ptr.style.transform = ""; ptr.style.opacity = "0";
  });
})();
$("close-settings").addEventListener("click", () => $("settings").close());
$("settings").addEventListener("click", (e) => { if (e.target === $("settings")) $("settings").close(); }); // Klick auf Hintergrund
window.addEventListener("hashchange", () => {
  navAt = Date.now();
  histData = null; tip.hidden = true; window.scrollTo?.(0, 0);
  if (last) render(last);
  tick();
});
window.addEventListener("resize", () => drawDetailCharts());

// Hover/Touch: Fadenkreuz + Tooltip auf Verlauf und Diagrammen
const tip = $("tip");
function placeTip(e) {
  tip.hidden = false;
  const w = tip.offsetWidth, left = e.clientX + 14 + w > innerWidth ? e.clientX - 14 - w : e.clientX + 14;
  tip.style.left = `${Math.max(left, 4)}px`; tip.style.top = `${e.clientY + 16}px`;
}
function sparkHover(e) {
  const box = e.target.closest?.("[data-spark]");
  if (!box) return false;
  const svg = box.querySelector("svg"), r = svg.getBoundingClientRect();
  const h = sparkHist[box.dataset.spark]; if (!h?.cpu.length) return true;
  const n = Math.max(h.cpu.length, 2), i = Math.round(((e.clientX - r.left) / r.width) * (n - 1));
  if (i < 0 || i >= h.cpu.length) return true;
  const x = (i / (n - 1)) * 300, ch = svg.querySelector(".crosshair");
  ch.setAttribute("x1", x); ch.setAttribute("x2", x);
  tip.innerHTML = `${esc(t("agoN", { n: h.cpu.length - 1 - i }))}<br>CPU <b>${num(h.cpu[i])} %</b> · RAM <b>${num(h.mem[i])} %</b>`;
  placeTip(e);
  return true;
}
function onPointer(e) {
  if (chartHover(e) || (e.pointerType === "mouse" && sparkHover(e))) return;
  tip.hidden = true;
  document.querySelectorAll(".chart .crosshair").forEach((l) => { l.setAttribute("x1", -10); l.setAttribute("x2", -10); });
  document.querySelectorAll(".chart .hover-dot").forEach((d) => { d.setAttribute("cx", -10); });
  document.querySelectorAll(".chart svg.hovering").forEach((sv) => sv.classList.remove("hovering"));
}
document.addEventListener("pointermove", onPointer);
document.addEventListener("pointerdown", onPointer);

async function tick() {
  try {
    const r = await fetch("/api/overview", { credentials: "same-origin" });
    if (r.status === 423) { showLock(); return; }
    if (r.status === 401) { // nicht (mehr) angemeldet
      const d = await r.json().catch(() => ({}));
      await loadAuthState().catch(() => {});
      showAuth(!!d.setup_needed);
      return;
    }
    render(await r.json());
  } catch (err) {
    $("updated").textContent = t("unreachableRetry");
  }
}

// ---------------------------------------------------------------- Anmeldung (Passwort, TOTP, Passkey)
Object.assign(I18N.de, {
  signIn: "Anmelden", signInTitle: "Anmelden", setupTitle: "Konto anlegen",
  setupText: "Erster Start: Lege das Admin-Konto für dieses Dashboard an.", username: "Benutzername", password: "Passwort",
  certConfirm: "Zertifikat des Agents bestätigen?\n\nSHA-256: {fp}\n\nVergleiche den Wert mit der Ausgabe auf dem Agent (docker logs hangar-agent | grep SHA-256). Erst danach sendet Hangar das Token dorthin.",
  setupCode: "Setup-Code", setupCodeHint: "Steht im Log des Containers (docker logs hangar) und im Terminal von install.sh.",
  passwordRepeat: "Passwort wiederholen", pwMismatch: "Die Passwörter stimmen nicht überein.", pwRule: "Mindestens 10 Zeichen.",
  totpCode: "Code aus der Authenticator-App", totpPrompt: "Bitte den 6-stelligen Code aus deiner Authenticator-App eingeben.",
  withPasskey: "Mit Passkey anmelden", or: "oder", createAccount: "Konto anlegen", wait: "Bitte warten …",
  security: "Sicherheit", signedInAs: "Angemeldet als {user}", signOut: "Abmelden", signOutAll: "Überall abmelden",
  changePassword: "Passwort ändern", oldPassword: "Bisheriges Passwort", newPassword: "Neues Passwort", save: "Speichern", saved: "Gespeichert.",
  twoFactor: "Zwei-Faktor (Authenticator-App)", tfaOn: "Aktiv", tfaOff: "Nicht eingerichtet", tfaSetup: "Einrichten", tfaDisable: "Ausschalten",
  tfaScan: "QR-Code mit Google Authenticator, Authy, 1Password o. ä. scannen, dann den angezeigten Code eingeben.",
  tfaManual: "Oder Schlüssel von Hand eingeben:", tfaConfirm: "Bestätigen", tfaDisablePw: "Zum Ausschalten Passwort eingeben:",
  passkeysTitle: "Passkeys (Face ID / Touch ID)", passkeyAdd: "Passkey hinzufügen", passkeyName: "Name für dieses Gerät",
  passkeyNone: "Noch keine Passkeys.", passkeyHttps: "Passkeys gehen nur über HTTPS mit Hostnamen (z. B. https://hangar.….ts.net), nicht über eine IP-Adresse.",
  remove: "Entfernen", widgetToken: "iPhone-Widget", widgetScriptCopy: "Skript kopieren", widgetScriptOpen: "Skript anzeigen", widgetScriptFile: "Als Datei für Scriptable",
  widgetScriptSelectHint: "Alles ist markiert – lange drücken → Kopieren.",
  widgetScriptText: "In Scriptable ein neues Skript anlegen, alles einfügen, fertig – Adresse und Token sind schon eingetragen. Nichts von Hand ändern.",
  copyFailed: "Ging nicht – Text unten ist markiert", widgetTokenText: "Token allein (nur Lesezugriff auf die Kurzübersicht). Neu erzeugen sperrt alte Widgets aus.",
  copy: "Kopieren", copied: "Kopiert ✓", copyManual: "Markiert – bitte selbst kopieren", regenerate: "Neu erzeugen", show: "Anzeigen", authOff: "Anmeldung ist in config.yml ausgeschaltet.",
});
Object.assign(I18N.en, {
  signIn: "Sign in", signInTitle: "Sign in", setupTitle: "Create account",
  setupText: "First start: create the admin account for this dashboard.", username: "Username", password: "Password",
  certConfirm: "Confirm the agent's certificate?\n\nSHA-256: {fp}\n\nCompare it with the output on the agent (docker logs hangar-agent | grep SHA-256). Only then does Hangar send the token there.",
  setupCode: "Setup code", setupCodeHint: "Printed in the container log (docker logs hangar) and by install.sh.",
  passwordRepeat: "Repeat password", pwMismatch: "Passwords don't match.", pwRule: "At least 10 characters.",
  totpCode: "Code from your authenticator app", totpPrompt: "Enter the 6-digit code from your authenticator app.",
  withPasskey: "Sign in with passkey", or: "or", createAccount: "Create account", wait: "Please wait …",
  security: "Security", signedInAs: "Signed in as {user}", signOut: "Sign out", signOutAll: "Sign out everywhere",
  changePassword: "Change password", oldPassword: "Current password", newPassword: "New password", save: "Save", saved: "Saved.",
  twoFactor: "Two-factor (authenticator app)", tfaOn: "On", tfaOff: "Not set up", tfaSetup: "Set up", tfaDisable: "Turn off",
  tfaScan: "Scan the QR code with Google Authenticator, Authy, 1Password etc., then enter the code shown.",
  tfaManual: "Or enter the key manually:", tfaConfirm: "Confirm", tfaDisablePw: "Enter your password to turn it off:",
  passkeysTitle: "Passkeys (Face ID / Touch ID)", passkeyAdd: "Add passkey", passkeyName: "Name for this device",
  passkeyNone: "No passkeys yet.", passkeyHttps: "Passkeys only work over HTTPS with a hostname (e.g. https://hangar.….ts.net), not an IP address.",
  remove: "Remove", widgetToken: "iPhone widget", widgetScriptCopy: "Copy script", widgetScriptOpen: "Show script", widgetScriptFile: "As file for Scriptable",
  widgetScriptSelectHint: "Everything is selected – long-press → Copy.",
  widgetScriptText: "Create a new script in Scriptable, paste everything, done – address and token are already filled in. Don't edit by hand.",
  copyFailed: "Didn't work – text below is selected", widgetTokenText: "Token only (read-only access to the summary). Regenerating locks out old widgets.",
  copy: "Copy", copied: "Copied ✓", copyManual: "Selected – please copy manually", regenerate: "Regenerate", show: "Show", authOff: "Sign-in is turned off in config.yml.",
});

let authState = null, widgetScript = "";

// Kopieren: moderne API nur über HTTPS; sonst Ausweichweg über Markieren + execCommand (geht auch auf iOS)
async function copyText(text, input) {
  try {
    if (navigator.clipboard && window.isSecureContext) { await navigator.clipboard.writeText(text); return true; }
  } catch { /* weiter mit Ausweichweg */ }
  const ta = document.createElement("textarea");
  ta.value = text;
  ta.style.cssText = "position:fixed;top:0;left:0;opacity:0;font-size:16px";
  document.body.appendChild(ta);
  ta.contentEditable = "true";
  const range = document.createRange(); range.selectNodeContents(ta);
  const sel = window.getSelection(); sel.removeAllRanges(); sel.addRange(range);
  ta.setSelectionRange(0, text.length);
  let ok = false;
  try { ok = document.execCommand("copy"); } catch { ok = false; }
  ta.remove();
  if (!ok && input) { if (input.type === "password") input.type = "text"; input.hidden = false; input.focus(); input.select(); input.setSelectionRange(0, text.length); }
  return ok;
}
const passkeyPossible = () => !!window.PublicKeyCredential && location.protocol === "https:"
  && !/^[\d.]+$|^\[?[0-9a-f:]+\]?$/i.test(location.hostname);

async function api(path, body, method) {
  const r = await fetch(path, { method: method || (body === undefined ? "GET" : "POST"), credentials: "same-origin",
    headers: { "X-Lang": lang, ...(body === undefined ? {} : { "Content-Type": "application/json" }) }, body: body === undefined ? undefined : JSON.stringify(body) });
  let data = {};
  try { data = await r.json(); } catch { /* leer */ }
  if (!r.ok) {
    if (r.status === 423) showLock();
    const e = new Error((typeof data.detail === "object" ? data.detail?.message : data.detail) || `HTTP ${r.status}`); e.status = r.status; e.data = data; throw e;
  }
  return data;
}
async function loadAuthState() { authState = await api("/api/auth/state"); return authState; }

// WebAuthn: JSON-Optionen <-> ArrayBuffer
const b64u = {
  dec: (s) => Uint8Array.from(atob(s.replace(/-/g, "+").replace(/_/g, "/") + "===".slice((s.length + 3) % 4)), (c) => c.charCodeAt(0)).buffer,
  enc: (buf) => btoa(String.fromCharCode(...new Uint8Array(buf))).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/, ""),
};
function credToJSON(c) {
  const r = c.response, out = { id: c.id, rawId: b64u.enc(c.rawId), type: c.type, clientExtensionResults: {},
    authenticatorAttachment: c.authenticatorAttachment || undefined, response: { clientDataJSON: b64u.enc(r.clientDataJSON) } };
  if (r.attestationObject) { out.response.attestationObject = b64u.enc(r.attestationObject); out.response.transports = r.getTransports?.() || []; }
  if (r.authenticatorData) {
    out.response.authenticatorData = b64u.enc(r.authenticatorData); out.response.signature = b64u.enc(r.signature);
    out.response.userHandle = r.userHandle ? b64u.enc(r.userHandle) : undefined;
  }
  return out;
}
async function passkeyRegister(name) {
  const { flow, options: o } = await elevated(() => api("/api/auth/passkey/register/begin", {}));
  o.challenge = b64u.dec(o.challenge); o.user.id = b64u.dec(o.user.id);
  (o.excludeCredentials || []).forEach((c) => { c.id = b64u.dec(c.id); });
  const cred = await navigator.credentials.create({ publicKey: o });
  await api("/api/auth/passkey/register/finish", { flow, credential: credToJSON(cred), name });
}
async function passkeyLogin(purpose = "login") {
  const { flow, options: o } = await api("/api/auth/passkey/login/begin", {});
  o.challenge = b64u.dec(o.challenge);
  (o.allowCredentials || []).forEach((c) => { c.id = b64u.dec(c.id); });
  const cred = await navigator.credentials.get({ publicKey: o });
  await api("/api/auth/passkey/login/finish", { flow, credential: credToJSON(cred), purpose });
}

// Login- / Einrichtungs-Bildschirm
let authMode = null;
function showAuth(setup) {
  if (setup && typeof openWizard === "function") { openWizard({ first: true }); return; }
  stop();
  authMode = setup ? "setup" : "login";
  document.body.classList.add("locked");
  const box = $("auth"); box.hidden = false;
  const pk = !setup && passkeyPossible() && authState?.has_passkeys;
  box.innerHTML = `<form class="auth-card" id="auth-form" autocomplete="on">
    <span class="logo big">${icon("logo")}</span>
    <h1>${setup ? t("setupTitle") : t("signInTitle")}</h1>
    ${setup ? `<p class="muted">${t("setupText")}</p>` : ""}
    ${pk ? `<button type="button" class="btn primary wide" id="pk-login">${icon("key")}${t("withPasskey")}</button><div class="or"><span>${t("or")}</span></div>` : ""}
    <label>${t("username")}<input name="username" autocomplete="username" required autocapitalize="none" spellcheck="false"></label>
    <label>${t("password")}<input name="password" type="password" autocomplete="${setup ? "new-password" : "current-password"}" required ${setup ? 'minlength="10"' : ""}></label>
    ${setup && authState?.setup_token_required ? `<label>${t("setupCode")}<input name="setup_token" autocomplete="off" required autocapitalize="none" spellcheck="false"></label><p class="muted">${t("setupCodeHint")}</p>` : ""}
    ${setup ? `<label>${t("passwordRepeat")}<input name="password2" type="password" autocomplete="new-password" required minlength="10"></label><p class="muted">${t("pwRule")}</p>` : ""}
    ${setup ? "" : `<label><span>${t("totpCode")} <small class="muted">(${t("optional")})</small></span><input name="code" inputmode="numeric" autocomplete="one-time-code" pattern="[0-9 ]*" maxlength="7"></label>`}
    <p class="auth-error" id="auth-error" role="alert"></p>
    <button class="btn ${pk ? "" : "primary"} wide" type="submit">${setup ? t("createAccount") : t("signIn")}</button>
    <div class="seg small auth-lang">${[["de", "Deutsch"], ["en", "English"]].map(([k, l]) => `<button type="button" data-lang="${k}" aria-pressed="${k === lang}">${l}</button>`).join("")}</div>
  </form>`;
  const f = $("auth-form"), err = $("auth-error");
  setTimeout(() => f.elements.username.focus(), 50);
  $("pk-login")?.addEventListener("click", async () => {
    err.textContent = "";
    try { await passkeyLogin(); afterLogin(); } catch (e) { if (e.name !== "NotAllowedError") err.textContent = e.message; }
  });
  f.addEventListener("submit", async (e) => {
    e.preventDefault(); err.textContent = "";
    const btn = f.querySelector("[type=submit]"), label = btn.textContent;
    btn.disabled = true; btn.textContent = t("wait");
    try {
      if (setup) {
        if (f.elements.password.value !== f.elements.password2.value) throw new Error(t("pwMismatch"));
        await api("/api/auth/setup", { username: f.elements.username.value, password: f.elements.password.value, setup_token: f.elements.setup_token?.value || "" });
        return afterLogin();
      }
      const res = await api("/api/auth/login", { username: f.elements.username.value, password: f.elements.password.value, code: f.elements.code.value });
      if (res.need_totp) { err.textContent = t("totpPrompt"); f.elements.code.focus(); return; }
      afterLogin();
    } catch (ex) { err.textContent = ex.message; } finally { btn.disabled = false; btn.textContent = label; }
  });
}
async function afterLogin() {
  termInfo = null;
  lockShown = false;
  $("auth").hidden = true; $("auth").innerHTML = "";
  document.body.classList.remove("locked");
  await loadAuthState().catch(() => {});
  start();
}

// Einstellungen: Bereich Sicherheit
// Benachrichtigungen (ntfy / Webhook) – eingerichtet in config.yml, hier Status, Test und Verlauf
async function renderAlerts() {
  const el = $("alerts-set"); if (!el) return;
  const a = await api("/api/alerts").catch(() => null);
  if (!a) { el.innerHTML = ""; return; }
  const on = a.ntfy || a.webhook;
  const chans = [a.ntfy && "ntfy", a.webhook && "Webhook"].filter(Boolean).join(" + ");
  const tm = (ts) => new Date(ts * 1000).toLocaleString(locale(), { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  el.innerHTML = `<h3>${t("alerts")}</h3>
    ${on ? `<div class="set-row"><span>${icon("bell")} ${esc(t("alertsOn", { ch: chans }))}</span>
        <span class="btns"><button type="button" class="btn small" data-act="alert-test">${t("alertsTest")}</button></span></div>
      <p class="muted small">${esc(t("alertsRules", { disk: a.disk_percent, temp: a.temp_c, ram: a.ram_percent, ramMin: a.ram_minutes, cpu: a.cpu_percent, cpuMin: a.cpu_minutes, delay: a.delay_seconds }))}</p>
      ${a.log.length ? `<ul class="alert-log">${a.log.map((x) => `<li class="${x.kind}"><span class="a-dot" style="background:var(${x.kind === "problem" ? "--critical" : "--good"})"></span>
        <span>${esc(x.msg)}</span><time>${tm(x.t)}</time></li>`).join("")}</ul>` : `<p class="muted small">${t("alertsNone")}</p>`}`
    : `<p class="muted small">${t("alertsOff")}</p><pre class="snippet">alerts:\n  ntfy: https://ntfy.sh/${t("alertsTopic")}\n  lang: ${lang}</pre>`}`;
}

function policyForm(s) {
  const p = s.policy;
  const usable = (m) => !(m === "passkey" && !s.passkeys.length) && !(m === "totp" && !s.totp);
  const select = (name, values, current, label) => `<select name="${name}">${values.map((v) =>
    `<option value="${v}" ${v === current ? "selected" : ""} ${usable(v) || v === current ? "" : "disabled"}>${label(v)}</option>`).join("")}</select>`;
  const mode = (m) => t("pm_" + m);
  const row = (area, values) => `<div class="pol-row"><b>${t("pa_" + area)}</b>${select(area, values, p[area], mode)}
    ${area === "app" ? select("lock_after", [1, 5, 15, 60], p.lock_after, (n) => t("lockAfter", { n }))
      : select("every_" + area, ["", "1"], p.every.includes(area) ? "1" : "", (v) => t(v ? "everyTime" : "remember10"))}</div>`;
  return `<form id="pol-form" class="pol">
    ${row("app", ["auto", "off", "passkey", "totp", "password", "strong"])}
    ${row("terminal", ["strong", "passkey", "totp", "password"])}
    ${row("power", ["strong", "passkey", "totp", "password"])}
    ${row("containers", ["off", "strong", "passkey", "totp", "password"])}
    <p class="hint">${t("polHint")}</p>
    ${s.passkeys.length ? "" : `<p class="hint">${t("polNoPasskey")}</p>`}
    <span class="msg" id="pol-msg"></span></form>`;
}
async function savePolicy() {
  const f = $("pol-form").elements;
  const body = { app: f.app.value, terminal: f.terminal.value, power: f.power.value, containers: f.containers.value,
    lock_after: Number(f.lock_after.value), every: ["terminal", "power", "containers"].filter((a) => f["every_" + a].value) };
  try {
    await elevated(() => api("/api/auth/policy", body));
    await loadAuthState();
    const m = $("pol-msg"); if (m) { m.textContent = t("saved"); m.classList.remove("bad"); }
  } catch (ex) {
    await renderSecurity(); $("policy-block").open = true;      // alten Stand wieder anzeigen
    if (!ex.cancelled) toast(ex.message, true);
  }
}

async function renderSecurity() {
  const el = $("security"); if (!el) return;
  const s = await loadAuthState().catch(() => null);
  if (!s) { el.innerHTML = ""; return; }
  if (!s.enabled) { el.innerHTML = `<h3>${t("security")}</h3><p class="muted">${t("authOff")}</p>`; return; }
  const pkOk = passkeyPossible();
  el.innerHTML = `<h3>${t("security")}</h3>
    <div class="set-row"><span>${esc(t("signedInAs", { user: s.user }))}</span>
      <span class="btns"><button type="button" class="btn small" data-act="logout">${t("signOut")}</button>
      <button type="button" class="btn small" data-act="logout-all">${t("signOutAll")}</button></span></div>

    <details class="set-block"><summary>${icon("key")}${t("changePassword")}</summary>
      <form id="pw-form" class="set-form">
        <input name="old" type="password" autocomplete="current-password" placeholder="${t("oldPassword")}" required>
        <input name="new" type="password" autocomplete="new-password" placeholder="${t("newPassword")}" minlength="10" required>
        <button class="btn small primary">${t("save")}</button><span class="msg" id="pw-msg"></span></form></details>

    <details class="set-block" ${s.totp ? "" : ""}><summary>${icon("shield")}${t("twoFactor")}
      ${s.totp ? status("good", t("tfaOn"), true) : status("idle", t("tfaOff"), true)}</summary>
      <div id="tfa-body">${s.totp
        ? `<form id="tfa-off" class="set-form"><span class="muted">${t("tfaDisablePw")}</span>
            <input name="password" type="password" autocomplete="current-password" required>
            <button class="btn small">${t("tfaDisable")}</button><span class="msg" id="tfa-msg"></span></form>`
        : `<button type="button" class="btn small primary" data-act="tfa-begin">${t("tfaSetup")}</button>`}</div></details>

    <details class="set-block"><summary>${icon("key")}${t("passkeysTitle")} <span class="badge">${s.passkeys.length}</span></summary>
      ${s.passkeys.map((k) => `<div class="set-row"><span>${esc(k.name)} <small class="muted">${k.created ? new Date(k.created * 1000).toLocaleDateString(locale()) : ""}</small></span>
        <button type="button" class="btn small" data-act="pk-del" data-id="${esc(k.id)}">${t("remove")}</button></div>`).join("") || `<p class="muted">${t("passkeyNone")}</p>`}
      ${pkOk ? `<form id="pk-form" class="set-form"><input name="name" placeholder="${t("passkeyName")}" value="${esc(/iPhone|iPad/.test(navigator.userAgent) ? "iPhone" : /Mac/.test(navigator.userAgent) ? "Mac" : "")}">
        <button class="btn small primary">${t("passkeyAdd")}</button><span class="msg" id="pk-msg"></span></form>` : `<p class="hint">${t("passkeyHttps")}</p>`}
    </details>

    <details class="set-block" id="policy-block"><summary>${icon("shield")}${t("polTitle")}</summary>${policyForm(s)}</details>

    <details class="set-block"><summary>${icon("phone")}${t("widgetToken")}</summary>
      <p class="muted">${t("widgetScriptText")}</p>
      <div class="set-form"><button type="button" class="btn small primary" data-act="ws-copy" disabled>${t("widgetScriptCopy")}</button>
        <a class="btn small" href="/api/widget-script.scriptable" download="Hangar.scriptable">${t("widgetScriptFile")}</a>
        <button type="button" class="btn small" data-act="ws-show">${t("widgetScriptOpen")}</button></div>
      <textarea id="ws-text" class="ws-text" readonly hidden spellcheck="false"></textarea>
      <p class="hint" id="ws-hint" hidden>${t("widgetScriptSelectHint")}</p>
      <p class="muted">${t("widgetTokenText")}</p>
      <div class="set-form"><input id="wt" readonly value="${esc(s.widget_token)}" type="password">
        <button type="button" class="btn small" data-act="wt-show">${t("show")}</button>
        <button type="button" class="btn small" data-act="wt-copy">${t("copy")}</button>
        <button type="button" class="btn small" data-act="wt-new">${t("regenerate")}</button></div></details>`;

  // Skript vorab laden: Kopieren muss direkt im Antippen passieren (sonst blockiert Safari)
  fetch("/api/widget-script", { credentials: "same-origin", cache: "no-store" })
    .then((r) => (r.ok ? r.text() : Promise.reject(new Error(r.status))))
    .then((txt) => {
      widgetScript = txt; $("ws-text") && ($("ws-text").value = txt);
      const b = document.querySelector('[data-act="ws-copy"]'); if (b) b.disabled = false;
    }).catch(() => {});
  $("ws-text")?.addEventListener("focus", (e) => { e.target.select(); e.target.setSelectionRange(0, e.target.value.length); });
  const msg = (id, text, bad) => { const m = $(id); if (m) { m.textContent = text; m.classList.toggle("bad", !!bad); } };
  $("pw-form")?.addEventListener("submit", async (e) => {
    e.preventDefault(); const f = e.target;
    try { await api("/api/auth/password", { old: f.elements.old.value, new: f.elements.new.value }); f.reset(); msg("pw-msg", t("saved")); }
    catch (ex) { msg("pw-msg", ex.message, true); }
  });
  $("tfa-off")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    const password = e.target.elements.password.value;
    try { await elevated(() => api("/api/auth/totp/disable", { password })); renderSecurity(); }
    catch (ex) { msg("tfa-msg", ex.message, true); }
  });
  $("pol-form")?.addEventListener("change", savePolicy);
  $("pk-form")?.addEventListener("submit", async (e) => {
    e.preventDefault();
    try { await passkeyRegister(e.target.elements.name.value || "Passkey"); renderSecurity(); }
    catch (ex) { if (ex.name !== "NotAllowedError") msg("pk-msg", ex.message, true); }
  });
}

document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-act]"); if (!b) return;
  const act = b.dataset.act;
  try {
    if (act === "logout" || act === "logout-all") {
      await api(`/api/auth/${act}`, {}); $("settings").close(); last = null; await loadAuthState(); showAuth(false);
    }
    if (act === "alert-test") {
      b.classList.add("busy"); b.disabled = true;
      try { await api("/api/alerts/test", {}); toast(t("alertsSent")); } finally { b.classList.remove("busy"); b.disabled = false; }
    }
    if (act === "pk-del") { await elevated(() => api(`/api/auth/passkey/${encodeURIComponent(b.dataset.id)}`, undefined, "DELETE")); renderSecurity(); }
    if (act === "wt-show") { const i = $("wt"); i.type = i.type === "password" ? "text" : "password"; }
    if (act === "ws-show") {
      const ta = $("ws-text"); ta.hidden = false; $("ws-hint").hidden = false;
      ta.focus(); ta.select(); ta.setSelectionRange(0, ta.value.length);
    }
    if (act === "ws-copy") {
      if (!widgetScript) return;
      const ok = await copyText(widgetScript, $("ws-text"));
      if (!ok) { $("ws-text").hidden = false; $("ws-hint").hidden = false; }
      b.textContent = ok ? t("copied") : t("copyFailed");
      setTimeout(() => { b.textContent = t("widgetScriptCopy"); }, 2500);
    }
    if (act === "wt-copy") {
      const i = $("wt"), ok = await copyText(i.value, i);
      b.textContent = ok ? t("copied") : t("copyManual");
      setTimeout(() => { b.textContent = t("copy"); }, 2500);
    }
    if (act === "wt-new") { const r = await api("/api/auth/widget-token", {}); $("wt").value = r.widget_token; $("wt").type = "text"; }
    if (act === "tfa-begin") {
      const r = await elevated(() => api("/api/auth/totp/begin", {}));
      $("tfa-body").innerHTML = `<p class="muted">${t("tfaScan")}</p>
        ${r.qr_svg ? `<div class="qr">${r.qr_svg}</div>` : ""}
        <p class="muted">${t("tfaManual")} <code class="secret">${esc(r.secret.replace(/(.{4})/g, "$1 ").trim())}</code></p>
        <form id="tfa-on" class="set-form"><input name="code" inputmode="numeric" autocomplete="one-time-code" maxlength="7" placeholder="123456" required>
          <button class="btn small primary">${t("tfaConfirm")}</button><span class="msg" id="tfa-msg"></span></form>`;
      $("tfa-on").addEventListener("submit", async (ev) => {
        ev.preventDefault();
        const code = ev.target.elements.code.value;
        try { await elevated(() => api(`/api/auth/totp/enable?flow=${encodeURIComponent(r.flow)}`, { code })); renderSecurity(); }
        catch (ex) { const m = $("tfa-msg"); m.textContent = ex.message; m.classList.add("bad"); }
      });
    }
  } catch (ex) { alert(ex.message); }
});

// ---------------------------------------------------------------- Energie: Wake-on-LAN, Neustart, Herunterfahren
Object.assign(I18N.de, {
  power_: "Energie", wake: "Aufwecken", reboot: "Neu starten", shutdown: "Herunterfahren", vmStart: "Starten",
  vmShutdown: "Herunterfahren", vmReboot: "Neu starten",
  wolTitle: "Wake-on-LAN", wolNone: "Noch nicht eingerichtet.", wolDetect: "MAC automatisch ermitteln", wolRedetect: "Neu ermitteln",
  wolForget: "Entfernen", wolDetectHint: "Geht, solange die Maschine an ist. Im BIOS muss Wake-on-LAN eingeschaltet sein.",
  wolSaved: "MAC {mac} für {ip} gespeichert.", wolSent: "Weckruf an {name} gesendet. Der Start dauert meist 1–2 Minuten.",
  wolOfflineHint: "Ausgeschaltet oder nicht erreichbar.",
  pvePermsMissing: "Der Proxmox-Token darf bisher nur lesen. Für Neustart/Herunterfahren und VM-Start einmal Rechte einrichten:",
  pveSetup: "Rechte einrichten", pveSetupText: "Einmal mit einem Proxmox-Admin anmelden (z. B. root@pam). Das Dashboard legt die Rolle „DashboardPower“ an (nur Ein-/Ausschalten). Das Passwort wird nicht gespeichert.",
  pveUser: "Proxmox-Benutzer", pvePass: "Passwort", pveOtp: "2FA-Code (falls aktiv)", pveSetupDone: "Rechte eingerichtet.",
  confirmNodeReboot: "{name} neu starten? Alle VMs und Container darauf starten mit neu.",
  confirmNodeShutdown: "{name} herunterfahren? Alle VMs darauf gehen mit aus. Wieder an nur per Wake-on-LAN oder Knopf am Gerät.",
  confirmHostReboot: "{name} neu starten?", confirmHostShutdown: "{name} herunterfahren? Wieder an nur per Strom/Knopf am Gerät.",
  confirmSelf: " Achtung: Darauf läuft das Dashboard selbst – es ist dann kurz bzw. bis zum Einschalten weg.",
  confirmVmShutdown: "{name} herunterfahren?", confirmVmReboot: "{name} neu starten?",
  powerDone: "{name}: {action} ausgelöst.", reauthTitle: "Bitte bestätigen",
  reauthText: "Bitte kurz bestätigen, dass du es bist.",
  confirmBtn: "Bestätigen", cancel: "Abbrechen", confirmedFor: "Bestätigt für {min} min",
});
Object.assign(I18N.en, {
  power_: "Power", wake: "Wake up", reboot: "Restart", shutdown: "Shut down", vmStart: "Start",
  vmShutdown: "Shut down", vmReboot: "Restart",
  wolTitle: "Wake-on-LAN", wolNone: "Not set up yet.", wolDetect: "Detect MAC automatically", wolRedetect: "Detect again",
  wolForget: "Remove", wolDetectHint: "Works while the machine is on. Wake-on-LAN must be enabled in the BIOS.",
  wolSaved: "Saved MAC {mac} for {ip}.", wolSent: "Wake-up sent to {name}. Booting usually takes 1–2 minutes.",
  wolOfflineHint: "Switched off or unreachable.",
  pvePermsMissing: "The Proxmox token is read-only so far. Set up permissions once for restart/shutdown and VM start:",
  pveSetup: "Set up permissions", pveSetupText: "Sign in once with a Proxmox admin (e.g. root@pam). The dashboard creates the role “DashboardPower” (power only). The password is not stored.",
  pveUser: "Proxmox user", pvePass: "Password", pveOtp: "2FA code (if enabled)", pveSetupDone: "Permissions set up.",
  confirmNodeReboot: "Restart {name}? All VMs and containers on it restart too.",
  confirmNodeShutdown: "Shut down {name}? All VMs on it go off too. Turn back on only via Wake-on-LAN or the power button.",
  confirmHostReboot: "Restart {name}?", confirmHostShutdown: "Shut down {name}? Turn back on only via power/button.",
  confirmSelf: " Note: the dashboard itself runs on it – it will be gone briefly / until powered on.",
  confirmVmShutdown: "Shut down {name}?", confirmVmReboot: "Restart {name}?",
  powerDone: "{name}: {action} triggered.", reauthTitle: "Please confirm",
  reauthText: "Please confirm that it is you.",
  confirmBtn: "Confirm", cancel: "Cancel", confirmedFor: "Confirmed for {min} min",
});

const pw = () => last?.power || {};
const localHostName = () => last?.hosts?.find((h) => h.local)?.name;
function vmIdOf(m) { return m.guest && m.parent?.node ? `vm:${m.parent.node.name}:${m.guest.vmid}` : null; }
const isLocalHost = (m) => m.host && (m.host.local || m.host.stats?.ips?.some((i) => i.ip === location.hostname));

// Bestätigen: Passkey, nur Code oder Passwort (+Code), je nach Regel. purpose: "confirm" (Aktion) oder "unlock" (App)
function confirmForm(box, mode, purpose, done) {
  const pk = mode !== "totp" && mode !== "password" && passkeyPossible() && authState?.has_passkeys;
  // "nur Passkey": Passwort nur als Notweg beim Entsperren
  const form = mode === "totp" ? "code" : mode === "passkey" && purpose === "confirm" ? "" : "password";
  const folded = pk && mode === "passkey";
  box.innerHTML = `${pk ? `<button type="button" class="btn primary wide" data-pk>${icon("key")}${t("withPasskey")}</button>` : ""}
    ${!pk && mode === "passkey" && purpose === "confirm" ? `<p class="auth-error">${t("needPasskeyHere")}</p>` : ""}
    ${form ? `${folded ? `<button type="button" class="btn wide" data-more>${t("usePassword")}</button>` : pk ? `<div class="or"><span>${t("or")}</span></div>` : ""}
      <div class="confirm-fields" ${folded ? "hidden" : ""}>
        ${form === "password" ? `<input type="text" name="username" autocomplete="username" value="${esc(authState?.user || "")}" hidden>
          <label>${t("password")}<input name="password" type="password" autocomplete="current-password"></label>` : ""}
        ${form === "code" || authState?.totp ? `<label>${t("totpCode")}<input name="code" inputmode="numeric" autocomplete="one-time-code" maxlength="7"></label>` : ""}
        <button class="btn ${pk ? "" : "primary"} wide">${t("confirmBtn")}</button></div>` : ""}
    <p class="auth-error" data-err role="alert"></p>`;
  const err = box.querySelector("[data-err]"), formEl = box.closest("form");
  box.querySelector("[data-pk]")?.addEventListener("click", async () => {
    err.textContent = "";
    try { await passkeyLogin(purpose); done(); } catch (e) { if (e.name !== "NotAllowedError") err.textContent = e.message; }
  });
  box.querySelector("[data-more]")?.addEventListener("click", (e) => { e.target.hidden = true; box.querySelector(".confirm-fields").hidden = false; });
  formEl.onsubmit = async (e) => {
    e.preventDefault(); err.textContent = "";
    const f = formEl.elements;
    try {
      const r = await api("/api/auth/confirm", { password: f.password?.value || "", code: f.code?.value || "", purpose });
      if (r.need_totp) { err.textContent = t("totpPrompt"); f.code?.focus(); return; }
      done();
    } catch (ex) { err.textContent = ex.message; }
  };
}

let lockShown = false;
async function showLock() {
  if (lockShown) return;
  lockShown = true; stop();
  document.body.classList.add("locked");
  document.querySelectorAll("dialog[open]").forEach((d) => d.close());
  const box = $("auth"); box.hidden = false;
  box.innerHTML = `<form class="auth-card" id="lock-form"><span class="logo big">${icon("logo")}</span><h1>${t("lockedTitle")}</h1>
    <div id="lock-body" class="confirm-box"></div><button type="button" class="btn small" id="lock-out">${t("signOut")}</button></form>`;
  $("lock-out").onclick = async () => { await api("/api/auth/logout", {}); lockShown = false; last = null; await loadAuthState(); showAuth(false); };
  const s = await loadAuthState().catch(() => null);
  if (s && !s.logged_in) { lockShown = false; return showAuth(s.setup_needed); }
  confirmForm($("lock-body"), s?.app_lock || "strong", "unlock", afterLogin);
}

function reauth(mode = "strong") {
  return new Promise((resolve) => {
    // jedes Mal ein neues Fenster: das verspätete "close" eines früheren würde sonst das neue gleich schließen
    $("reauth")?.remove();
    const dlg = document.createElement("dialog"); dlg.id = "reauth"; dlg.className = "sheet"; document.body.appendChild(dlg);
    dlg.innerHTML = `<div class="sheet-head"><h2>${icon("shield")}${t("reauthTitle")}</h2>
        <button type="button" class="icon-btn" data-close aria-label="${t("close")}">${icon("x")}</button></div>
      <form class="sheet-body auth-card flat" id="reauth-form"><p class="muted">${t("reauthText")}</p><div class="confirm-box" data-box></div></form>`;
    let done = false;
    const finish = (ok) => { if (done) return; done = true; dlg.close(); resolve(ok); };
    dlg.querySelector("[data-close]").onclick = () => finish(false);
    dlg.onclose = () => finish(false);
    confirmForm(dlg.querySelector("[data-box]"), mode, "confirm", () => finish(true));
    dlg.showModal();
    setTimeout(() => dlg.querySelector("[data-pk], input:not([hidden])")?.focus(), 50);
  });
}
async function elevated(fn) {
  try { return await fn(); } catch (e) {
    if (e.status === 403 && e.data?.detail?.elevate) {
      if (!authState?.user) await loadAuthState().catch(() => {});
      if (await reauth(e.data.detail.mode)) return fn();
      const c = new Error(t("cancel")); c.cancelled = true; throw c;
    }
    throw e;
  }
}

// Knöpfe + Bereich "Energie" je nach Maschine
const pBtn = (act, machine, ic, label, cls = "") => `<button type="button" class="btn small ${cls}" data-power="${act}" data-machine="${esc(machine)}">${icon(ic)}${label}</button>`;
function wakeButton(m, cls = "") {
  return pw().wol_enabled && pw().wol?.[m.id] ? pBtn("wake", m.id, "power", t("wake"), cls) : "";
}
function powerSection(m) {
  const P = pw(), parts = [];
  // Wake-on-LAN: physische Maschinen (Proxmox-Node, Host ohne VM), nicht der Dashboard-Host selbst
  const wolable = P.wol_enabled && (m.kind === "node" || (m.kind === "device" && !m.device.wol_na) || (m.host && !m.parent && !m.host.stats?.virtual && !isLocalHost(m)));
  if (wolable) {
    const e = P.wol?.[m.id], on = online(m);
    parts.push(`<div class="pw-row"><div><b>${t("wolTitle")}</b><p class="muted">${e
      ? `MAC <code class="selectable">${esc(e.mac)}</code>${e.ip ? ` · ${esc(e.ip)}` : ""}` : t("wolNone")}</p>
      ${!e ? `<p class="hint">${t(m.device?.tailscale_only ? "wolTailscale" : "wolDetectHint")}</p>` : ""}</div>
      <div class="btns">${e ? pBtn("wake", m.id, "power", t("wake"), on ? "" : "primary") : ""}
        ${on && !m.device?.tailscale_only ? pBtn("wol-detect", m.id, "net", e ? t("wolRedetect") : t("wolDetect"), e ? "" : "primary") : ""}
        ${e ? pBtn("wol-forget", m.id, "x", t("wolForget")) : ""}</div></div>`);
  }
  if (P.actions_enabled) {
    if (m.kind === "node" && online(m)) {
      parts.push(P.pve?.node
        ? `<div class="pw-row"><div><b>${t("proxmox")}</b></div><div class="btns">${pBtn("reboot", m.id, "restart", t("reboot"))}${pBtn("shutdown", m.id, "stop", t("shutdown"), "danger")}</div></div>`
        : pveSetupBlock());
    }
    if (m.device?.actions?.includes("power") && online(m)) {
      parts.push(`<div class="pw-row"><div><b>${t("device")}</b><p class="muted">SSH</p></div><div class="btns">${pBtn("reboot", m.id, "restart", t("reboot"))}${pBtn("shutdown", m.id, "stop", t("shutdown"), "danger")}</div></div>`);
    }
    if (m.host?.actions?.includes("power") && online(m)) {
      parts.push(`<div class="pw-row"><div><b>${t("host")}</b></div><div class="btns">${pBtn("reboot", m.id, "restart", t("reboot"))}${pBtn("shutdown", m.id, "stop", t("shutdown"), "danger")}</div></div>`);
    }
    const vid = vmIdOf(m);
    if (vid && m.parent?.node?.online) {
      if (P.pve?.vm) {
        const run = m.guest.status === "running";
        parts.push(`<div class="pw-row"><div><b>${typeLabel(m)} ${m.guest.vmid}</b><p class="muted">Proxmox</p></div><div class="btns">${run
          ? pBtn("vm-reboot", vid, "restart", t("vmReboot")) + pBtn("vm-shutdown", vid, "stop", t("vmShutdown"), "danger")
          : pBtn("vm-start", vid, "play", t("vmStart"), "primary")}</div></div>`);
      } else if (P.pve && m.kind !== "node") parts.push(pveSetupBlock());
    }
  }
  return parts.length ? `${sectionTitle("power", t("power_"))}<div class="card pw-card">${parts.join("")}</div>` : "";
}
function pveSetupBlock() {
  return `<div class="pw-setup"><p class="muted">${t("pvePermsMissing")}</p>
    <details><summary class="btn small primary">${icon("key")}${t("pveSetup")}</summary>
      <form class="set-form pve-form" autocomplete="off"><p class="hint">${t("pveSetupText")}</p>
        <input name="username" value="root@pam" placeholder="${t("pveUser")}" autocapitalize="none" spellcheck="false">
        <input name="password" type="password" placeholder="${t("pvePass")}" required autocomplete="off">
        <input name="otp" inputmode="numeric" placeholder="${t("pveOtp")}" autocomplete="off">
        <button class="btn small primary">${t("pveSetup")}</button><span class="msg"></span></form></details></div>`;
}

function machineName(id) { return M.byId.get(id)?.name || id; }
document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-power]"); if (!b) return;
  const act = b.dataset.power, id = b.dataset.machine, m = M.byId.get(id) || [...M.byId.values()].find((x) => vmIdOf(x) === id);
  const name = m?.name || machineName(id), self = m && isLocalHost(m) ? t("confirmSelf") : "";
  const ask = {
    reboot: m?.kind === "node" ? t("confirmNodeReboot", { name }) : t("confirmHostReboot", { name }) + self,
    shutdown: m?.kind === "node" ? t("confirmNodeShutdown", { name }) : t("confirmHostShutdown", { name }) + self,
    "vm-shutdown": t("confirmVmShutdown", { name }), "vm-reboot": t("confirmVmReboot", { name }),
  }[act];
  if (ask && !confirm(ask)) return;
  const label = b.textContent.trim();
  b.disabled = true; b.classList.add("busy");
  try {
    if (act === "wol-detect") {
      const r = await api("/api/power/wol/detect", { machine: id }); toast(t("wolSaved", { mac: r.mac, ip: r.ip }));
    } else if (act === "wol-forget") {
      await api("/api/power/wol/forget", { machine: id });
    } else if (act === "wake") {
      await api("/api/power/wake", { machine: id }); toast(t("wolSent", { name }));
    } else {
      const action = act.replace(/^vm-/, "");
      await elevated(() => api("/api/power/action", { machine: id, action }));
      toast(t("powerDone", { name, action: label }));
    }
  } catch (ex) { if (!ex.cancelled) toast(ex.message, true); } finally { b.disabled = false; b.classList.remove("busy"); setTimeout(tick, 800); }
});
document.addEventListener("submit", async (e) => {
  const f = e.target.closest(".pve-form"); if (!f) return;
  e.preventDefault();
  const msg = f.querySelector(".msg"), body = { username: f.elements.username.value, password: f.elements.password.value, otp: f.elements.otp.value };
  msg.textContent = t("wait"); msg.classList.remove("bad");
  try {
    await elevated(() => api("/api/power/pve-setup", body));
    msg.textContent = t("pveSetupDone"); f.elements.password.value = ""; toast(t("pveSetupDone")); setTimeout(tick, 800);
  } catch (ex) { msg.textContent = ex.cancelled ? "" : ex.message; msg.classList.add("bad"); }
});
// Formulare/aufgeklappte Bereiche nicht bei jeder Aktualisierung zurücksetzen: Rendern pausieren, solange man tippt
function isEditing() { return (typeof fanBusy === "function" && fanBusy()) || !!(document.activeElement?.closest?.(".pve-form") || document.querySelector(".pw-setup details[open]")); }

// ---------------------------------------------------------------- Terminal (SSH über WebSocket, xterm.js)
Object.assign(I18N.de, {
  terminal: "Terminal", termConnecting: "Verbinde …", termConnected: "Verbunden", termClosed: "Getrennt",
  termReconnect: "Neu verbinden", termDisconnect: "Trennen", termBack: "Zurück", termSnippets: "Befehle",
  termSetupTitle: "SSH-Zugang einrichten", termSetupText: "Das Dashboard meldet sich mit einem eigenen Schlüssel an. Diesen Befehl einmal auf {target} ausführen (z. B. über die normale SSH-Verbindung vom Mac):",
  termTest: "Verbindung testen", termTestOk: "Verbindung klappt ({host}).", termForget: "Host-Schlüssel vergessen",
  termNewFp: "Neuer Host-Schlüssel gemerkt: {fp}", termNone: "Für diese Maschine ist kein SSH-Zugang eingetragen. In config.yml beim Host ergänzen: ssh: { user: <name> }",
  termCopyCmd: "Befehl kopieren", termKeys: "Sondertasten",
    alerts: "Benachrichtigungen", alertsOn: "Aktiv über {ch}", alertsTest: "Test senden", alertsSent: "Testnachricht verschickt.",
    alertsRules: "Meldet nach {delay} s: Host, Dienst, Container oder VM weg, Speicher ab {disk} %, Temperatur ab {temp} °C. RAM ab {ram} % über {ramMin} min, CPU ab {cpu} % über {cpuMin} min. Außerdem SMART-Fehler und fertige Selbsttests, Neustarts, Unterspannung, gesperrte Anmeldungen – und wenn alles wieder läuft.",
    alertsNone: "Bisher keine Meldungen.", alertsTopic: "geheimes-thema",
    alertsOff: "Aus. Für Push-Nachrichten aufs Handy die App ntfy installieren, ein geheimes Thema abonnieren und in config.yml eintragen:", termOff: "Terminal ist in config.yml aus (features.terminal).",
});
Object.assign(I18N.en, {
  terminal: "Terminal", termConnecting: "Connecting …", termConnected: "Connected", termClosed: "Disconnected",
  termReconnect: "Reconnect", termDisconnect: "Disconnect", termBack: "Back", termSnippets: "Commands",
  termSetupTitle: "Set up SSH access", termSetupText: "The dashboard signs in with its own key. Run this command once on {target} (e.g. via your normal SSH session):",
  termTest: "Test connection", termTestOk: "Connection works ({host}).", termForget: "Forget host key",
  termNewFp: "New host key remembered: {fp}", termNone: "No SSH access configured for this machine. Add to the host in config.yml: ssh: { user: <name> }",
  termCopyCmd: "Copy command", termKeys: "Special keys",
    alerts: "Notifications", alertsOn: "Active via {ch}", alertsTest: "Send test", alertsSent: "Test message sent.",
    alertsRules: "Reports after {delay} s: host, service, container or VM down, storage from {disk} %, temperature from {temp} °C. RAM from {ram} % for {ramMin} min, CPU from {cpu} % for {cpuMin} min. Also SMART errors and finished self-tests, restarts, undervoltage, locked sign-ins – and when everything is back.",
    alertsNone: "No alerts so far.", alertsTopic: "secret-topic",
    alertsOff: "Off. For push messages to your phone install the ntfy app, subscribe to a secret topic and add it to config.yml:", termOff: "Terminal is turned off in config.yml (features.terminal).",
});

let termInfo = null, term = null;
async function loadTermInfo(force) {
  if (termInfo && !force) return termInfo;
  try { termInfo = await api("/api/terminal/info"); } catch { termInfo = { enabled: false, targets: [] }; }
  return termInfo;
}
const termTarget = (id) => termInfo?.targets?.find((x) => x.machine === id);
const termButton = (m) => (termTarget(m.id) ? `<a class="btn small" href="#/t/${encodeURIComponent(m.id)}">${icon("terminal")}${t("terminal")}</a>` : "");

function loadAsset(tag, attrs) {
  return new Promise((res, rej) => {
    if (document.querySelector(`${tag}[${tag === "script" ? "src" : "href"}="${attrs.src || attrs.href}"]`)) return res();
    const el = Object.assign(document.createElement(tag), attrs);
    el.onload = res; el.onerror = rej; document.head.appendChild(el);
  });
}
async function loadXterm() {
  if (window.Terminal && window.FitAddon) return;
  await Promise.all([loadAsset("link", { rel: "stylesheet", href: "/static/vendor/xterm/xterm.css" }),
    loadAsset("script", { src: "/static/vendor/xterm/xterm.js" })]);
  await loadAsset("script", { src: "/static/vendor/xterm/addon-fit.js" });
}

function closeTerminal() {
  if (!term) return;
  term.closing = true;
  try { term.ws?.close(); } catch { /* egal */ }
  term.ro?.disconnect(); window.removeEventListener("resize", term.onWinResize);
  term.x?.dispose();
  term = null;
}

function termSetupBox(tg) {
  const cmd = `mkdir -p ~/.ssh && chmod 700 ~/.ssh && echo '${termInfo.pubkey}' >> ~/.ssh/authorized_keys && chmod 600 ~/.ssh/authorized_keys`;
  return `<div class="card term-setup"><h3>${icon("key")}${t("termSetupTitle")}</h3>
    <p class="muted">${esc(t("termSetupText", { target: `${tg.user}@${tg.host}` }))}</p>
    <textarea class="ws-text cmd-text" readonly rows="4">${esc(cmd)}</textarea>
    <div class="set-form"><button type="button" class="btn small" data-term="copy-cmd">${icon("copy")}${t("termCopyCmd")}</button>
      <button type="button" class="btn small primary" data-term="test">${t("termTest")}</button>
      ${tg.known ? `<button type="button" class="btn small danger" data-term="forget">${t("termForget")}</button>` : ""}
      <span class="msg" id="term-msg"></span></div></div>`;
}

async function renderTerminalPage(id) {
  const page = $("term-page");
  if (term && term.id === id) return; // läuft schon
  closeTerminal();
  await loadTermInfo(true);
  const m = M.byId.get(id), tg = termTarget(id);
  const back = m ? href(m) : "#/";
  if (!termInfo.enabled || !tg) {
    page.innerHTML = `<div class="term-head"><a class="btn small" href="${back}">‹ ${t("termBack")}</a></div>
      <p class="muted">${termInfo.enabled ? t("termNone") : t("termOff")}</p>`;
    return;
  }
  page.innerHTML = `<div class="term-head">
      <a class="btn small" href="${back}">‹ ${t("termBack")}</a>
      <div class="term-title"><b>${esc(tg.label)}</b><span class="muted">${esc(tg.user)}@${esc(tg.host)}</span></div>
      <span id="term-status">${status("idle", t("termConnecting"), true)}</span>
      <button type="button" class="btn small" data-term="reconnect">${icon("restart")}<span class="lbl">${t("termReconnect")}</span></button>
    </div>
    <div class="term-snippets" role="toolbar" aria-label="${t("termSnippets")}">${tg.commands.map((c, i) =>
      `<button type="button" class="chip snip" data-snip="${i}" title="${esc(c.cmd)}">${esc(c.name)}</button>`).join("")}</div>
    <div id="term-setup"></div>
    <div class="term-box"><div id="term-el"></div></div>
    <div class="term-keys" aria-label="${t("termKeys")}">${[["Esc", "\x1b"], ["Tab", "\t"], ["Ctrl", "ctrl"], ["↑", "\x1b[A"], ["↓", "\x1b[B"], ["←", "\x1b[D"], ["→", "\x1b[C"],
      ["|", "|"], ["~", "~"], ["/", "/"], ["-", "-"], ["^C", "\x03"]].map(([l, k]) => `<button type="button" data-key="${esc(k)}">${esc(l)}</button>`).join("")}</div>`;
  term = { id, tg };
  await connectTerminal();
}

function termStatus(kind, text) { const el = $("term-status"); if (el) el.innerHTML = status(kind, text, true); }

async function connectTerminal() {
  const cur = term; if (!cur) return;
  const { tg } = cur;
  termStatus("idle", t("termConnecting"));
  // 1) frische Anmeldung + Erreichbarkeit prüfen (beim ersten Mal wird der Host-Schlüssel gemerkt)
  try {
    const r = await elevated(() => api("/api/terminal/test", { machine: tg.machine }));
    if (r.new_fingerprint) toast(t("termNewFp", { fp: r.new_fingerprint }));
    $("term-setup").innerHTML = "";
  } catch (e) {
    if (term !== cur) return;
    termStatus("critical", t("termClosed"));
    if (!e.cancelled) { $("term-setup").innerHTML = termSetupBox(tg); const m = $("term-msg"); m.textContent = e.message; m.classList.add("bad"); }
    return;
  }
  if (term !== cur) return;
  await loadXterm();
  if (!cur.x) {
    const css = getComputedStyle(document.documentElement);
    cur.x = new window.Terminal({ cursorBlink: true, fontSize: window.innerWidth < 560 ? 12 : 13, scrollback: 5000,
      fontFamily: "ui-monospace, SFMono-Regular, Menlo, monospace", allowProposedApi: false,
      theme: { background: "#0b0d10", foreground: "#e6e6e6", cursor: css.getPropertyValue("--accent").trim() || "#5b8def", selectionBackground: "#3a4250" } });
    cur.fit = new window.FitAddon.FitAddon();
    cur.x.loadAddon(cur.fit);
    cur.x.open($("term-el"));
    cur.fit.fit();
    cur.ctrl = false;
    cur.x.onData((d) => {
      if (cur.ctrl && d.length === 1) { const c = d.toUpperCase().charCodeAt(0); if (c >= 64 && c <= 95) d = String.fromCharCode(c - 64); setCtrl(false); }
      cur.ws?.readyState === 1 && cur.ws.send(JSON.stringify({ t: "in", d }));
    });
    cur.x.onResize(({ cols, rows }) => cur.ws?.readyState === 1 && cur.ws.send(JSON.stringify({ t: "resize", c: cols, r: rows })));
    cur.onWinResize = () => {
      document.documentElement.style.setProperty("--appbar-h", `${document.querySelector(".appbar")?.offsetHeight || 0}px`);
      try { cur.fit.fit(); } catch { /* egal */ }
    };
    cur.onWinResize();
    window.addEventListener("resize", cur.onWinResize);
    cur.ro = new ResizeObserver(cur.onWinResize); cur.ro.observe($("term-el"));
  }
  const proto = location.protocol === "https:" ? "wss" : "ws";
  const ws = new WebSocket(`${proto}://${location.host}/api/terminal/ws?machine=${encodeURIComponent(tg.machine)}&c=${cur.x.cols}&r=${cur.x.rows}&lang=${lang}`);
  ws.binaryType = "arraybuffer";
  cur.ws = ws;
  ws.onmessage = (ev) => {
    if (typeof ev.data !== "string") { cur.x.write(new Uint8Array(ev.data)); return; }
    let m; try { m = JSON.parse(ev.data); } catch { return; }
    if (m.t === "ready") { termStatus("good", t("termConnected")); cur.x.focus(); }
    if (m.t === "info") cur.x.write(`\r\n\x1b[2m[${m.d}]\x1b[0m\r\n`);
    if (m.t === "error") { cur.x.write(`\r\n\x1b[31m${m.d}\x1b[0m\r\n`); termStatus("critical", t("termClosed")); }
  };
  ws.onclose = (ev) => {
    if (term !== cur || cur.closing) return;
    termStatus("critical", t("termClosed"));
    if (ev.code === 4401) cur.x.write(`\r\n\x1b[33m[${t("reauthText")}]\x1b[0m\r\n`);
    else cur.x.write(`\r\n\x1b[2m[${t("termClosed")}]\x1b[0m\r\n`);
  };
}
function setCtrl(on) {
  if (!term) return; term.ctrl = on;
  document.querySelector('.term-keys [data-key="ctrl"]')?.classList.toggle("on", on);
}

// Tastenleiste: Fokus im Terminal lassen (Tastatur bleibt offen)
document.addEventListener("pointerdown", (e) => { if (e.target.closest(".term-keys button, .term-snippets button")) e.preventDefault(); });
document.addEventListener("click", async (e) => {
  const k = e.target.closest(".term-keys [data-key]");
  if (k && term) {
    if (k.dataset.key === "ctrl") setCtrl(!term.ctrl);
    else term.ws?.readyState === 1 && term.ws.send(JSON.stringify({ t: "in", d: k.dataset.key }));
    term.x?.focus(); return;
  }
  const sn = e.target.closest("[data-snip]");
  if (sn && term) {
    const c = term.tg.commands[+sn.dataset.snip];
    if (c && term.ws?.readyState === 1) term.ws.send(JSON.stringify({ t: "in", d: `${c.cmd}\r` }));
    term.x?.focus(); return;
  }
  const b = e.target.closest("[data-term]"); if (!b || !term) return;
  const act = b.dataset.term, msg = $("term-msg");
  try {
    if (act === "reconnect") { try { term.ws?.close(); } catch { /* egal */ } connectTerminal(); }
    if (act === "copy-cmd") { const ta = document.querySelector(".cmd-text"); const ok = await copyText(ta.value, ta); b.textContent = ok ? t("copied") : t("copyManual"); }
    if (act === "test") {
      const r = await elevated(() => api("/api/terminal/test", { machine: term.tg.machine }));
      msg.textContent = t("termTestOk", { host: r.hostname || term.tg.host }); msg.classList.remove("bad");
      setTimeout(() => connectTerminal(), 600);
    }
    if (act === "forget") { await elevated(() => api("/api/terminal/forget", { machine: term.tg.machine })); msg.textContent = "OK"; }
  } catch (ex) { if (msg && !ex.cancelled) { msg.textContent = ex.message; msg.classList.add("bad"); } }
});

// Nur aktualisieren, solange die Seite sichtbar ist; beim Zurückkehren (z. B. App wieder geöffnet) sofort
let timer = null;
function start() {
  if (timer) return;
  if (typeof maybeResumeWizard === "function") maybeResumeWizard();
  tick(); timer = setInterval(tick, REFRESH_MS);
  if (!termInfo) loadTermInfo().then(() => { if (last && currentRoute()?.kind === "m") render(last); });
}
function stop() { clearInterval(timer); timer = null; }
let hiddenAt = 0;
document.addEventListener("visibilitychange", () => {
  if (document.hidden) { hiddenAt = Date.now(); stop(); return; }
  const away = hiddenAt && Date.now() - hiddenAt;
  // länger weg als erlaubt: sofort sperren, damit nicht erst alte Werte zu sehen sind
  if (authState?.app_lock && authState.app_lock !== "off" && away > authState.policy.lock_after * 60000) showLock();
  else if (!lockShown) start();
});
applyTheme();
renderChrome();
$("updated").textContent = t("loading");
loadAuthState()
  .then((s) => (!s.logged_in ? showAuth(s.setup_needed) : s.locked ? showLock() : start()))
  .catch(() => start());

if ("serviceWorker" in navigator && window.isSecureContext) navigator.serviceWorker.register("/sw.js");
