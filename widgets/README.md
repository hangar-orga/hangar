# iPhone: web app and widgets · Web-App und Widgets

*(Deutsch weiter unten)*

## Web app

1. Open Hangar in **Safari**, e.g. `http://192.168.1.10:8080` (if you're away from home, use Tailscale).
2. Tap Share → **Add to Home Screen**.

Hangar then starts full screen with its own icon.

**Recommended: HTTPS via Tailscale.** Run `sudo tailscale serve --bg 8080` on the Hangar host.
Hangar is then reachable at `https://<host>.<tailnet>.ts.net`. This turns on passkeys and an instant offline start.
In the Tailscale admin console, *MagicDNS* and *HTTPS certificates* must be enabled.

## Widgets (home and lock screen)

iOS only allows widgets for native apps. The free app **Scriptable** fills that gap.

1. Install **Scriptable** from the App Store.
2. In Hangar, tap **Settings → Security → iPhone widget → Copy script**.
   The address and token are already filled in. Don't edit them by hand: iOS turns quotes into "smart quotes".
   You can also use **Download** to get a `.scriptable` file.
3. In Scriptable, tap **+**, paste the script, name it "Hangar" and tap ▶ once to see a preview.
4. Long-press the home screen → **+** → Scriptable → pick a size → tap the widget →
   **Script: Hangar**, **When Interacting: Open URL**.

For the lock screen: long-press it → Customize → Widgets → Scriptable → "Hangar".

**Widget editor:** in Hangar under **Settings → Widget** you choose theme, accent colour, content blocks and their order,
values, hosts and heading, with a preview. The widget picks changes up by itself (copy the script once after updating
from 0.2.4 or older). All widgets share these settings. By default they show:

| Size | Shows |
|---|---|
| small | overall status, CPU bar per host, first problem |
| medium | adds up to 3 problems and counters (services, containers, VMs) |
| large | CPU/RAM/disk per host, services with response time, problems |
| lock screen | ✓ or ⚠ with a count, CPU/RAM of the first hosts |

The widget follows the iPhone's language (German or English). iOS decides how often widgets refresh, usually every 5–15 minutes.
When Hangar is unreachable, the widget keeps showing the last known state, marked "offline".
The data comes from `GET /api/widget?token=…` (compact JSON). You can use it for Shortcuts or Home Assistant too.

---

## Deutsch

**Web-App:** Hangar in **Safari** öffnen und Teilen → **Zum Home-Bildschirm** tippen.
Mit `sudo tailscale serve --bg 8080` auf dem Hangar-Host bekommst du HTTPS. Damit funktionieren Passkeys und der Offline-Start.

**Widget-Editor:** In Hangar unter **Einstellungen → Widget** wählst du Theme, Akzentfarbe, Inhalte und Reihenfolge,
Werte, Hosts und Überschrift, mit Vorschau. Das Widget übernimmt Änderungen selbst (nach dem Update von 0.2.4 oder älter
das Skript einmal neu kopieren). Alle Widgets teilen sich diese Einstellungen.

**Widgets:**

1. **Scriptable** aus dem App Store installieren.
2. In Hangar **Einstellungen → Sicherheit → iPhone-Widget → Skript kopieren** tippen.
3. In Scriptable **+** tippen, das Skript einfügen, es „Hangar“ nennen und einmal ▶ tippen.
4. Homebildschirm lange drücken → **+** → Scriptable → Größe wählen → Widget antippen →
   **Script: Hangar**, **When Interacting: Open URL**.

Für den Sperrbildschirm: lange drücken → Anpassen → Widgets → Scriptable.
Adresse und Token stehen schon im Skript. Bitte nicht von Hand ändern, sonst macht iOS aus " typografische Anführungszeichen.
