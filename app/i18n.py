"""Server messages in English: the backend writes German messages, this maps them to English when the UI
asks for it (header X-Lang: en). Patterns are matched in order; {0}, {1} … take the captured parts."""
import re

_RULES = [
    (r"Zu viele Fehlversuche\. Bitte in (\d+) s erneut versuchen\.", "Too many failed attempts. Try again in {0} s."),
    (r"Bitte zur Bestätigung erneut anmelden\.", "Please sign in again to confirm."),
    (r"nicht angemeldet", "not signed in"),
    (r"Die App ist gesperrt\.", "The app is locked."),
    (r"Damit lässt sich die App laut deinen Regeln nicht entsperren\.", "Your rules do not allow unlocking the app with this."),
    (r"Bitte Passwort oder Code eingeben\.", "Please enter password or code."),
    (r"Dafür zuerst einen Passkey anlegen\.", "Add a passkey first."),
    (r"Dafür zuerst Zwei-Faktor einrichten\.", "Set up two-factor first."),
    (r"Es gibt schon ein Konto\.", "An account already exists."),
    (r"Benutzername mind\. 2 Zeichen, Passwort mind\. 10 Zeichen\.", "Username at least 2 characters, password at least 10."),
    (r"Benutzername oder Passwort falsch\.", "Wrong username or password."),
    (r"Code falsch oder abgelaufen\.", "Code wrong or expired."),
    (r"Bisheriges Passwort falsch\.", "Current password is wrong."),
    (r"Neues Passwort: mind\. 10 Zeichen\.", "New password: at least 10 characters."),
    (r"Einrichtung abgelaufen, bitte neu starten\.", "Setup expired, please start again."),
    (r"Code stimmt nicht\. Uhrzeit am Handy prüfen und neuen Code eingeben\.",
     "Code doesn't match. Check the time on your phone and enter a new code."),
    (r"Passwort falsch\.", "Wrong password."),
    (r"Passkeys gehen nur über HTTPS mit Hostnamen \(z\. B\. (.+)\)\.", "Passkeys only work over HTTPS with a hostname (e.g. {0})."),
    (r"Abgelaufen, bitte nochmal\.", "Expired, please try again."),
    (r"Passkey nicht akzeptiert: (.*)", "Passkey not accepted: {0}"),
    (r"Noch kein Konto\.", "No account yet."),
    (r"Unbekannter Passkey\.", "Unknown passkey."),
    (r"Passkey abgelehnt: (.*)", "Passkey rejected: {0}"),
    (r"unbekannte Aktion ?(.*)", "unknown action {0}"),
    (r"ungültiger Containername", "invalid container name"),
    (r"Container (.+) nicht gefunden", "Container {0} not found"),
    (r"Dieser Container ist geschützt \(Dashboard/Agent selbst\)\.", "This container is protected (Hangar itself)."),
    (r"falsches oder fehlendes Token", "wrong or missing token"),
    (r"Container-Aktionen sind auf diesem Host aus \(AGENT_ACTIONS=containers setzen\)\.",
     "Container actions are off on this host (set AGENT_ACTIONS=containers)."),
    (r"Neustart/Herunterfahren ist auf diesem Host aus \(AGENT_ACTIONS=power setzen\)\.",
     "Restart/shutdown is off on this host (set AGENT_ACTIONS=power)."),
    (r"Docker: (.*)", "Docker: {0}"),
    (r"unbekannte Maschine", "unknown machine"),
    (r"Proxmox ist nicht eingerichtet\.", "Proxmox is not configured."),
    (r"VMs werden über Proxmox gestartet, nicht per Wake-on-LAN\.", "VMs are started via Proxmox, not Wake-on-LAN."),
    (r"Wake-on-LAN ist in config\.yml aus \(features\.wol\)\.", "Wake-on-LAN is off in config.yml (features.wol)."),
    (r"Für diese Maschine ist noch keine MAC-Adresse hinterlegt\.", "No MAC address stored for this machine yet."),
    (r"Senden fehlgeschlagen: kein Kanal hat die Nachricht angenommen\.", "Sending failed: no channel accepted the message."),
    (r"Senden fehlgeschlagen: (.*)", "Sending failed: {0}"),
    (r"Neustart/Herunterfahren ist in config\.yml aus \(features\.power_actions\)\.",
     "Restart/shutdown is off in config.yml (features.power_actions)."),
    (r"VM nicht gefunden\.", "VM not found."),
    (r"Für diesen Host nicht freigegeben \(actions: \[power\]\)\.", "Not enabled for this host (actions: [power])."),
    (r"Terminal ist in config\.yml aus \(features\.terminal\)\.", "Terminal is off in config.yml (features.terminal)."),
    (r"Für diese Maschine ist kein SSH-Zugang eingetragen \(ssh: \{user: …\}\)\.",
     "No SSH access configured for this machine (ssh: {{user: …}})."),
    (r"Host unbekannt", "unknown host"),
    (r"Container-Aktionen sind für diesen Host nicht freigegeben\.", "Container actions are not enabled for this host."),
    (r"kein Verlauf für diesen Host", "no history for this host"),
    (r"Keine IP-Adresse im Heimnetz bekannt\.", "No LAN IP address known."),
    (r"(.+) liegt nicht in einem Netz, an dem dieser Host hängt \(Wake-on-LAN geht nur im selben Netz\)\.",
     "{0} is not in a network this host is attached to (Wake-on-LAN only works within the same network)."),
    (r"Keine MAC-Adresse für (.+) gefunden\. Ist die Maschine gerade an\?", "No MAC address found for {0}. Is the machine on right now?"),
    (r"ungültige MAC-Adresse", "invalid MAC address"),
    (r"PID 1 ist '(.*)', nicht systemd\. Läuft der Container mit pid: host\?",
     "PID 1 is '{0}', not systemd. Is the container running with pid: host?"),
    (r"Proxmox-Anmeldung fehlgeschlagen \(Benutzer, Passwort oder Code falsch\)\.",
     "Proxmox sign-in failed (user, password or code wrong)."),
    (r"Dieses Proxmox-Konto nutzt Zwei-Faktor: bitte auch den Code eingeben\.",
     "This Proxmox account uses two-factor: please enter the code too."),
    (r"Keine Verbindung: (.*)", "No connection: {0}"),
    (r"Zeitüberschreitung", "timeout"),
    (r"Anmeldung abgelehnt: Der Dashboard-Schlüssel ist auf dem Ziel noch nicht hinterlegt \(authorized_keys\)\.",
     "Sign-in rejected: Hangar's key is not in authorized_keys on the target yet."),
    (r"Der Host-Schlüssel von (.+) hat sich geändert! .*",
     "The host key of {0} has changed! Possible attack or reinstalled system. Only if you are sure: “Forget host key”."),
    (r"Zu viele offene Terminals\.", "Too many open terminals."),
    (r"Neuer Host-Schlüssel gemerkt: (.*)", "New host key remembered: {0}"),
    (r"30 Minuten ohne Eingabe: Verbindung getrennt\.", "30 minutes without input: disconnected."),
    (r"Für (.+) ist noch keine Aktion möglich\.", "No action possible for {0} yet."),
    (r"Benachrichtigungen sind nicht eingerichtet \(alerts: in config\.yml\)\.", "Notifications are not set up (alerts: in config.yml)."),
    (r"Sensor-Dienst lehnt das Token ab \(SENSORS_TOKEN prüfen\)\.", "The sensor service rejects the token (check SENSORS_TOKEN)."),
    (r"SMART-Tests sind auf dem Host aus \(ALLOW_SMART_TESTS=1 setzen\)\.", "SMART tests are off on the host (set ALLOW_SMART_TESTS=1)."),
    (r"Lüftersteuerung ist auf dem Host aus \(ALLOW_FANS=1 setzen\)\.", "Fan control is off on the host (set ALLOW_FANS=1)."),
    (r"Datenträger nicht gefunden\.", "Disk not found."),
    (r"Lüfter nicht gefunden\.", "Fan not found."),
    (r"Dieser Lüfter lässt sich nicht steuern\.", "This fan cannot be controlled."),
    (r"Die Kurve ist unvollständig\.", "The curve is incomplete."),
    (r"Temperaturen müssen zwischen 20 und 90 °C liegen\.", "Temperatures have to be between 20 and 90 °C."),
    (r"Kein Punkt darf unter 20 % liegen\.", "No point may be below 20 %."),
    (r"Temperatur und Drehzahl dürfen von links nach rechts nicht sinken\.", "Temperature and speed must not decrease from left to right."),
    (r"Der letzte Punkt muss 100 % sein und bei höchstens 80 °C liegen\.", "The last point must be 100 % and at 80 °C at most."),
    (r"Der Datenträger hat den Test nicht angenommen\.", "The disk did not accept the test."),
    (r"Sensor-Dienst nicht erreichbar\.", "Sensor service unreachable."),
    (r"Sensor-Dienst: Fehler (\d+)\.", "Sensor service: error {0}."),
    (r"SMART-Tests sind in config\.yml aus \(features\.smart_tests\)\.", "SMART tests are off in config.yml (features.smart_tests)."),
    (r"Lüftersteuerung ist in config\.yml aus \(features\.fan_control\)\.", "Fan control is off in config.yml (features.fan_control)."),
    (r"Sensor-Dienst ist nicht eingerichtet \(proxmox\.sensors\)\.", "The sensor service is not set up (proxmox.sensors)."),
]
_RULES += [
    (r"Name: 1–40 Zeichen, nur Buchstaben, Ziffern, Leerzeichen, Punkt, Minus und Unterstrich\.",
     "Name: 1–40 characters, only letters, digits, space, dot, dash and underscore."),
    (r"Adresse fehlt\.", "Address missing."),
    (r"Diese IP-Adresse kann kein Gerät sein\.", "This IP address cannot be a device."),
    (r"Ungültige Adresse: IP-Adresse oder Hostname \(Buchstaben, Ziffern, Punkt, Minus\)\.",
     "Invalid address: IP address or hostname (letters, digits, dot, dash)."),
    (r"Ungültige MAC-Adresse \(Beispiel: (.+)\)\.", "Invalid MAC address (example: {0})."),
    (r"Ungültiger SSH-Benutzer \(Buchstaben, Ziffern, Punkt, Minus, Unterstrich\)\.",
     "Invalid SSH user (letters, digits, dot, dash, underscore)."),
    (r"Ungültiger Port \(1–65535\)\.", "Invalid port (1–65535)."),
    (r"Agent-Adresse: bitte eine Adresse mit http:// oder https:// angeben\.", "Agent address: please enter an address starting with http:// or https://."),
    (r"ntfy-Server: bitte eine Adresse mit http:// oder https:// angeben\.", "ntfy server: please enter an address starting with http:// or https://."),
    (r"(Agent-Adresse|ntfy-Server): ungültiger Port\.", "{0}: invalid port."),
    (r"Thema: 1–64 Zeichen, nur Buchstaben, Ziffern, Minus und Unterstrich\.",
     "Topic: 1–64 characters, only letters, digits, dash and underscore."),
    (r"Es läuft schon ein Scan\.", "A scan is already running."),
    (r"Unerwartetes Format des eigenen Schlüssels\.", "Unexpected format of Hangar's own key."),
    (r"Schlüssel konnte nicht eingetragen werden\.", "Could not add the key."),
    (r"Befehl fehlgeschlagen \((.+)\)\.", "Command failed ({0})."),
    (r"Diesen Namen gibt es schon\.", "This name already exists."),
    (r"Zu viele Geräte\.", "Too many devices."),
    (r"Gerät nicht gefunden\.", "Device not found."),
    (r"Benachrichtigungen sind in config\.yml eingerichtet und werden dort geändert\.",
     "Notifications are set up in config.yml and are changed there."),
    (r"Bitte zuerst ein Thema eingeben\.", "Please enter a topic first."),
    (r"Für dieses Gerät nicht freigegeben \(SSH-Rechte für Neustart fehlen\)\.",
     "Not enabled for this device (SSH rights for restart missing)."),
    (r"config\.yml: oberste Ebene muss aus Schlüsseln bestehen \(title:, hosts: …\)",
     "config.yml: the top level must consist of keys (title:, hosts: …)"),
]
_COMPILED = [(re.compile(f"^{p}$", re.S), t) for p, t in _RULES]


def to_en(text):
    if not isinstance(text, str):
        return text
    for rx, tmpl in _COMPILED:
        m = rx.match(text)
        if m:
            return tmpl.format(*m.groups())
    return text


def wants_en(headers):
    lang = (headers.get("x-lang") or "").lower()
    if lang:
        return lang.startswith("en")
    return (headers.get("accept-language") or "").lower().startswith("en")


def tr(text, en):
    return to_en(text) if en else text
