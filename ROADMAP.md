# Roadmap

Ideas for Hangar, roughly in order. Nothing here is a promise or has a date; feedback from testers decides.
German version: [ROADMAP.de.md](ROADMAP.de.md)

## Next (0.3)
- **Maintenance mode:** mute notifications for a host or service for a while ("1 hour quiet")
- **Events and maintenance hints** on one page: what needs doing on top, history of outages and warnings below

## Soon
- **Certificate monitor:** warn before TLS certificates expire
- **Storage health:** own page for SMART, disk temperatures, ZFS/RAID status and how storage fills up over time

## Later
- **Backup monitoring:** last successful Proxmox backup and failed jobs (monitoring only, not an own backup service)
- **Update centre, part 2:** container and agent updates exist (0.2.16); still missing: *showing* pending updates for
  Linux packages and Proxmox. Installing those needs broad root rights, so it only comes with a design that keeps the
  helper small
- **Energy dashboard:** consumption history and costs from your own price per kWh. No location lookup, no tracking.
  Real numbers need a metering plug (Raspberry Pi values are estimates)
- **Per-host agent tokens** (see [SECURITY.md](SECURITY.md))

## Ideas
- **Windows client** (planned for the coming days)
- **Device overview:** permanent view of the devices found in the LAN and tailnet (discovery already exists in the assistant)
- **Service dependencies,** entered by hand, so one outage sends one warning instead of five
- **GPU monitoring:** load, VRAM, temperature, power (needs someone with a GPU to test)
