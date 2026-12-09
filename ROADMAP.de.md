# Roadmap

Ideen für Hangar, grob in der Reihenfolge. Nichts davon ist versprochen oder hat einen Termin; die Rückmeldungen der
Tester entscheiden. English version: [ROADMAP.md](ROADMAP.md)

## Als Nächstes (0.3)
- **Wartungsmodus:** Benachrichtigungen für einen Host oder Dienst eine Weile stumm schalten („1 Stunde Ruhe“)
- **Ereignisse und Wartungshinweise** auf einer Seite: oben, was zu tun ist, darunter der Verlauf der Ausfälle und Warnungen

## Bald
- **Zertifikatsmonitor:** warnen, bevor TLS-Zertifikate ablaufen
- **Speicher-Gesundheit:** eigene Seite für SMART, Plattentemperaturen, ZFS-/RAID-Status und Speicherentwicklung

## Später
- **Backup-Überwachung:** letztes erfolgreiches Proxmox-Backup und fehlgeschlagene Läufe (nur überwachen, kein eigener
  Backup-Dienst)
- **Update-Zentrale, Teil 2:** Container- und Agent-Updates gibt es (0.2.16); es fehlt noch das *Anzeigen* ausstehender
  Updates für Linux-Pakete und Proxmox. Installieren braucht weitreichende root-Rechte und kommt erst mit einem Entwurf,
  bei dem der Helfer klein bleibt
- **Energie-Dashboard:** Verbrauchsverlauf und Kosten mit deinem eigenen Preis pro kWh. Keine Standortabfrage, kein
  Tracking. Echte Werte brauchen eine Messsteckdose (beim Raspberry Pi sind sie geschätzt)
- **Eigene Agent-Tokens pro Host** (siehe [SECURITY.de.md](SECURITY.de.md))

## Ideen
- **Windows-Client** (für die nächsten Tage geplant)
- **Geräteübersicht:** dauerhafte Ansicht der Geräte im LAN und Tailnet (die Erkennung gibt es schon im Assistenten)
- **Dienst-Abhängigkeiten,** von Hand eingetragen, damit ein Ausfall eine Warnung schickt statt fünf
- **GPU-Überwachung:** Auslastung, VRAM, Temperatur, Leistung (braucht jemanden mit GPU zum Testen)
