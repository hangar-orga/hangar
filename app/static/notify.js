// Benachrichtigungen einstellen: Kanäle (ntfy, Pushover, E-Mail, Webhook), Regeln mit Grenzwerten, Ping-Überwachung.
// Daten und Prüfung: app/notify.py (GET/POST /api/setup/notify, POST /api/setup/notify/test). Geheimnisse kommen nie zurück.
Object.assign(I18N.de, {
  nfLoadFail: "Die Einstellungen konnten nicht geladen werden.", nfIntro: "Hier stellst du ein, worüber und wie Hangar dich benachrichtigt. Mehrere Kanäle gleichzeitig sind möglich. Neu in 0.2.21 und noch nicht auf Sicherheit geprüft (die Prüfung folgt).",
  nfChannels: "Kanäle", nfRules: "Wobei benachrichtigen", nfPing: "Ping-Überwachung", nfIncoming: "Eingehende Pings", nfGeneral: "Allgemein",
  nfOn: "An", nfOff: "Aus", nfFromCfg: "aus config.yml", nfSave: "Speichern", nfSaved: "Gespeichert.", nfTest: "Test senden", nfTestOk: "Testnachricht an {ch} verschickt.",
  nfKeep: "gesetzt ({hint}) – leer lassen = behalten", nfLevel: "Welche Meldungen", nfLevelAll: "Alle", nfLevelHigh: "Nur wichtige (Ausfälle, Defekte)",
  nfNoChannel: "Noch kein Kanal an. Schalte mindestens einen ein, sonst kommt nichts an.", nfActive: "Aktiv über {ch}",
  nfCh_ntfy: "ntfy", nfCh_pushover: "Pushover", nfCh_email: "E-Mail", nfCh_webhook: "Webhook",
  nfHint_ntfy: "App ntfy installieren und dasselbe geheime Thema abonnieren. Die Adresse wirkt wie ein Passwort.",
  nfHint_pushover: "Auf pushover.net eine Anwendung anlegen: deren API-Token und dein User Key kommen hierher.",
  nfHint_email: "Beliebiger SMTP-Server, z. B. smtp.gmail.com mit Port 587 und einem App-Passwort. Mehrere Empfänger mit Komma trennen.",
  nfHint_webhook: "Sendet JSON per POST (Discord, Gotify, Home Assistant, n8n …).",
  nfF_url: "Adresse", nfF_token: "Token", nfF_user: "User Key", nfF_host: "Server", nfF_port: "Port", nfF_security: "Verschlüsselung",
  nfF_password: "Passwort", nfF_from: "Absender", nfF_to: "Empfänger",
  nfF_url_ntfy: "Adresse mit Thema", nfF_token_ntfy: "Zugriffstoken (optional)", nfF_token_pushover: "API-Token der Anwendung", nfF_user_email: "Benutzername",
  nfSec_starttls: "STARTTLS (Port 587)", nfSec_ssl: "SSL/TLS (Port 465)", nfSec_none: "Keine (nur im eigenen Netz)",
  nfGDown: "Ausfälle", nfGLoad: "Auslastung und Speicher", nfGTemp: "Temperaturen", nfGHealth: "Gesundheit", nfGEvents: "Ereignisse",
  nfr_host: "Gerät offline", nfr_node: "Proxmox nicht erreichbar", nfr_service: "Dienst nicht erreichbar", nfr_container: "Container gestoppt oder gestört", nfr_guest: "VM/LXC nicht mehr aktiv",
  nfr_disk: "Speicher fast voll", nfr_ram: "RAM dauerhaft hoch", nfr_cpu: "CPU dauerhaft hoch",
  nfr_temp: "Temperatur eines Geräts", nfr_node_temp: "Proxmox-CPU-Temperatur", nfr_disk_temp: "Festplatten-Temperatur (NVMe +15 °C)",
  nfr_smart: "SMART-Fehler und fast verschlissene SSD", nfr_undervoltage: "Unterspannung (Raspberry Pi)",
  nfr_reboot: "Neustart eines Geräts", nfr_locked: "Anmeldung gesperrt (zu viele Fehlversuche)", nfr_selftest: "SMART-Selbsttest beendet", nfr_resolved: "„Wieder in Ordnung“-Meldungen",
  nfp_limit: "ab", nfp_minutes: "seit", nfp_wear: "Rest ≤", nfp_count: "Pings pro Minute ab", nfp_cooldown: "Pause",
  nfu_min: "min", nfu_s: "s", nfu_ms: "ms",
  nfPingText: "Hangar pingt diese Ziele regelmäßig und meldet, wenn eines nicht mehr antwortet – und wenn es wieder da ist. Gut für Router, Switches, Internet (1.1.1.1) und zum Eingrenzen von Problemen.",
  nfPName: "Name", nfPAddr: "Adresse", nfPFails: "Fehlversuche", nfPInt: "Intervall (s)", nfPLat: "Latenz-Grenze (ms, 0 = aus)",
  nfPAdd: "Ziel hinzufügen", nfPDel: "Entfernen", nfPNone: "Noch keine Ziele.", nfPUp: "erreichbar", nfPDown: "antwortet nicht", nfPUnknown: "noch nicht geprüft",
  nfPIcmp: "ICMP-Ping", nfPTcp: "TCP-Prüfung (ICMP ist in diesem Container nicht erlaubt)",
  nfPRule: "Ping-Ausfälle melden",
  nfInText: "Meldet, wenn einer deiner Rechner mit Hangar-Agent angepingt wird (z. B. von einem Scan oder von dir beim Fehlersuchen). Gezählt wird, wie oft der Rechner in der letzten Minute angepingt wurde. Wer pingt, erfährt Hangar nicht. Hangars eigene Ping-Ziele zählen mit: bei kurzem Intervall die Grenze höher setzen.",
  nfInRule: "Eingehende Pings melden",
  nfDelay: "Ein Problem muss so lange bestehen, bevor gemeldet wird (s)", nfLang: "Sprache der Meldungen", nfIgnore: "Ausnahmen (Namen mit Komma trennen)",
  nfIgnoreHint: "Diese Geräte, Container, Dienste oder Ping-Ziele werden nie gemeldet.",
  nfLog: "Letzte Meldungen", nfNoLog: "Bisher keine Meldungen.",
});
Object.assign(I18N.en, {
  nfLoadFail: "Could not load the settings.", nfIntro: "Choose what Hangar notifies you about and how. Several channels at once are fine. New in 0.2.21 and not yet security-tested (review to follow).",
  nfChannels: "Channels", nfRules: "What to notify about", nfPing: "Ping monitoring", nfIncoming: "Incoming pings", nfGeneral: "General",
  nfOn: "On", nfOff: "Off", nfFromCfg: "from config.yml", nfSave: "Save", nfSaved: "Saved.", nfTest: "Send test", nfTestOk: "Test message sent to {ch}.",
  nfKeep: "set ({hint}) – leave empty to keep", nfLevel: "Which messages", nfLevelAll: "All", nfLevelHigh: "Important only (outages, failures)",
  nfNoChannel: "No channel is on. Turn at least one on, otherwise nothing gets through.", nfActive: "Active via {ch}",
  nfCh_ntfy: "ntfy", nfCh_pushover: "Pushover", nfCh_email: "Email", nfCh_webhook: "Webhook",
  nfHint_ntfy: "Install the ntfy app and subscribe to the same secret topic. The address works like a password.",
  nfHint_pushover: "Create an application on pushover.net: its API token and your user key go here.",
  nfHint_email: "Any SMTP server, e.g. smtp.gmail.com on port 587 with an app password. Separate several recipients with commas.",
  nfHint_webhook: "Sends JSON by POST (Discord, Gotify, Home Assistant, n8n …).",
  nfF_url: "Address", nfF_token: "Token", nfF_user: "User key", nfF_host: "Server", nfF_port: "Port", nfF_security: "Encryption",
  nfF_password: "Password", nfF_from: "Sender", nfF_to: "Recipients",
  nfF_url_ntfy: "Address with topic", nfF_token_ntfy: "Access token (optional)", nfF_token_pushover: "Application API token", nfF_user_email: "User name",
  nfSec_starttls: "STARTTLS (port 587)", nfSec_ssl: "SSL/TLS (port 465)", nfSec_none: "None (own network only)",
  nfGDown: "Outages", nfGLoad: "Load and storage", nfGTemp: "Temperatures", nfGHealth: "Health", nfGEvents: "Events",
  nfr_host: "Device offline", nfr_node: "Proxmox unreachable", nfr_service: "Service unreachable", nfr_container: "Container stopped or unhealthy", nfr_guest: "VM/LXC no longer running",
  nfr_disk: "Storage almost full", nfr_ram: "RAM high for a while", nfr_cpu: "CPU high for a while",
  nfr_temp: "Device temperature", nfr_node_temp: "Proxmox CPU temperature", nfr_disk_temp: "Disk temperature (NVMe +15 °C)",
  nfr_smart: "SMART errors and nearly worn-out SSD", nfr_undervoltage: "Undervoltage (Raspberry Pi)",
  nfr_reboot: "Device restarted", nfr_locked: "Sign-in locked (too many attempts)", nfr_selftest: "SMART self-test finished", nfr_resolved: "“Back to normal” messages",
  nfp_limit: "from", nfp_minutes: "for", nfp_wear: "left ≤", nfp_count: "pings per minute from", nfp_cooldown: "pause",
  nfu_min: "min", nfu_s: "s", nfu_ms: "ms",
  nfPingText: "Hangar pings these targets regularly and tells you when one stops answering – and when it is back. Good for routers, switches, the internet (1.1.1.1) and for narrowing down problems.",
  nfPName: "Name", nfPAddr: "Address", nfPFails: "Failed pings", nfPInt: "Interval (s)", nfPLat: "Latency limit (ms, 0 = off)",
  nfPAdd: "Add target", nfPDel: "Remove", nfPNone: "No targets yet.", nfPUp: "reachable", nfPDown: "not answering", nfPUnknown: "not checked yet",
  nfPIcmp: "ICMP ping", nfPTcp: "TCP check (ICMP is not allowed in this container)",
  nfPRule: "Report ping outages",
  nfInText: "Tells you when one of your machines running a Hangar agent gets pinged (e.g. by a scan, or by you while troubleshooting). It counts how often the machine was pinged during the last minute. Hangar cannot tell who pinged. Hangar's own ping targets count too: raise the limit if you use a short interval.",
  nfInRule: "Report incoming pings",
  nfDelay: "A problem has to last this long before it is reported (s)", nfLang: "Language of messages", nfIgnore: "Exceptions (separate names with commas)",
  nfIgnoreHint: "These devices, containers, services or ping targets are never reported.",
  nfLog: "Recent messages", nfNoLog: "No messages so far.",
});

const NF_FIELDS = {   // Kanal -> [Feld, Art]
  ntfy: [["url", "secret"], ["token", "secret"]],
  pushover: [["token", "secret"], ["user", "secret"]],
  email: [["host", "text"], ["port", "number"], ["security", "select"], ["user", "text"], ["password", "secret"], ["from", "text"], ["to", "text"]],
  webhook: [["url", "secret"]],
};
const NF_PLACEHOLDER = { ntfy: { url: "https://ntfy.sh/dein-geheimes-thema" }, email: { host: "smtp.gmail.com", to: "name@example.org" }, webhook: { url: "https://…" } };
const NF_GROUPS = [   // Regeln mit ihren Zahlenfeldern: [Regel, [[Feld, Einheit]]]
  ["nfGDown", [["host"], ["node"], ["service"], ["container"], ["guest"]]],
  ["nfGLoad", [["disk", [["limit", "%"]]], ["ram", [["limit", "%"], ["minutes", "nfu_min"]]], ["cpu", [["limit", "%"], ["minutes", "nfu_min"]]]]],
  ["nfGTemp", [["temp", [["limit", "°C"]]], ["node_temp", [["limit", "°C"]]], ["disk_temp", [["limit", "°C"]]]]],
  ["nfGHealth", [["smart", [["wear", "%"]]], ["undervoltage"]]],
  ["nfGEvents", [["reboot"], ["locked"], ["selftest"], ["resolved"]]],
];
let NF = null;                    // letzter Stand vom Server
const nfOpen = new Set();         // aufgeklappte Kanäle bleiben nach dem Speichern offen

const nfUnit = (u) => (u.startsWith("nf") ? t(u) : u);
const nfSwitch = (path, on, label, desc = "") => `<label class="wz-toggle nf-sw"><input type="checkbox" data-nf="${path}" ${on ? "checked" : ""}>
  <span class="sw" aria-hidden="true"></span><span><b>${label}</b>${desc ? `<small class="d muted">${desc}</small>` : ""}</span></label>`;
const nfNum = (path, v, label, unit, min = 0, max = 100000) => `<label class="nf-num"><span>${label}</span><span class="nf-unit">
  <input type="number" inputmode="numeric" min="${min}" max="${max}" data-nf="${path}" value="${esc(v)}"><i>${nfUnit(unit)}</i></span></label>`;

function nfChannel(name, c) {
  const rows = NF_FIELDS[name].map(([k, kind]) => {
    const label = t(`nfF_${k}_${name}`) !== `nfF_${k}_${name}` ? t(`nfF_${k}_${name}`) : t(`nfF_${k}`);
    const path = `channels.${name}.${k}`;
    if (kind === "select") return `<label>${label}<select data-nf="${path}">${["starttls", "ssl", "none"].map((o) =>
      `<option value="${o}" ${c[k] === o ? "selected" : ""}>${t("nfSec_" + o)}</option>`).join("")}</select></label>`;
    if (kind === "secret") return `<label>${label}<input type="password" autocomplete="off" autocapitalize="off" spellcheck="false" data-nf="${path}"
      placeholder="${esc(c[k + "_set"] ? t("nfKeep", { hint: c[k + "_hint"] }) : (NF_PLACEHOLDER[name]?.[k] || ""))}"></label>`;
    return `<label>${label}<input ${kind === "number" ? 'type="number" inputmode="numeric" min="1" max="65535"' : 'type="text"'} autocomplete="off" autocapitalize="off" spellcheck="false"
      data-nf="${path}" value="${esc(c[k] ?? "")}" placeholder="${esc(NF_PLACEHOLDER[name]?.[k] || "")}"></label>`;
  });
  const half = name === "email" ? `<div class="wz-row2">${rows[0]}${rows[1]}</div>${rows[2]}<div class="wz-row2">${rows[3]}${rows[4]}</div><div class="wz-row2">${rows[5]}${rows[6]}</div>` : rows.join("");
  return `<details class="nf-card" data-ch="${name}" ${nfOpen.has(name) ? "open" : ""}>
    <summary><span class="nf-dot ${c.on ? "on" : ""}" aria-hidden="true"></span><b>${t("nfCh_" + name)}</b>
      <span class="muted">${c.on ? t("nfOn") : t("nfOff")}${c.from_config ? " · " + t("nfFromCfg") : ""}</span><span class="chev" aria-hidden="true">›</span></summary>
    <div class="nf-body">
      ${nfSwitch(`channels.${name}.on`, c.on, t("nfOn"))}
      <p class="muted small">${t("nfHint_" + name)}</p>
      ${half}
      <label>${t("nfLevel")}<select data-nf="channels.${name}.level">
        <option value="all" ${c.level !== "high" ? "selected" : ""}>${t("nfLevelAll")}</option>
        <option value="high" ${c.level === "high" ? "selected" : ""}>${t("nfLevelHigh")}</option></select></label>
      <div class="btns"><button type="button" class="btn small" data-nf-act="test" data-ch="${name}">${icon("bell")}${t("nfTest")}</button></div>
    </div></details>`;
}

function nfPingRow(p = {}, live) {
  const st = live?.up === true ? "up" : live?.up === false ? "down" : "";
  const txt = live?.up === true ? `${t("nfPUp")}${live.ms != null ? ` · ${Math.round(live.ms * 10) / 10} ms` : ""} · ${live.method === "tcp" ? t("nfPTcp") : t("nfPIcmp")}`
    : live?.up === false ? t("nfPDown") : t("nfPUnknown");
  const f = (k, label, type, val, extra = "") => `<label>${label}<input data-f="${k}" type="${type}" ${type === "number" ? 'inputmode="numeric"' : 'autocapitalize="off" spellcheck="false"'} value="${esc(val)}" ${extra}></label>`;
  return `<div class="nf-ping" data-nf-target>
    <div class="wz-row2">${f("name", t("nfPName"), "text", p.name ?? "", 'maxlength="40"')}${f("address", t("nfPAddr"), "text", p.address ?? "", 'placeholder="192.168.2.1"')}</div>
    <div class="nf-ping3">${f("fails", t("nfPFails"), "number", p.fails ?? 3, 'min="1" max="100"')}${f("interval", t("nfPInt"), "number", p.interval ?? 30, 'min="5" max="3600"')}${f("latency_ms", t("nfPLat"), "number", p.latency_ms ?? 0, 'min="0" max="60000"')}</div>
    <div class="nf-ping-foot"><span class="nf-live ${st}"><span class="nf-dot ${st}" aria-hidden="true"></span>${p.name ? txt : ""}</span>
      <button type="button" class="btn small ghost danger" data-nf-act="ping-del">${t("nfPDel")}</button></div></div>`;
}

async function renderAlerts() {
  const el = $("alerts-set"); if (!el) return;
  const [d, a] = await Promise.all([api("/api/setup/notify").catch(() => null), api("/api/alerts").catch(() => null)]);
  if (!d) { el.innerHTML = `<p class="muted small">${t("nfLoadFail")}</p>`; return; }
  NF = d;
  const tm = (ts) => new Date(ts * 1000).toLocaleString(locale(), { day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit" });
  const active = Object.keys(d.channels).filter((k) => d.channels[k].on).map((k) => t("nfCh_" + k));
  const rule = (id, params) => {
    const r = d.rules[id];
    const nums = (params || []).map(([p, u]) => nfNum(`rules.${id}.${p}`, r[p], t("nfp_" + p), u, 0, p === "limit" ? 120 : 1440)).join("");
    return `<div class="nf-rule">${nfSwitch(`rules.${id}.on`, r.on, t("nfr_" + id))}${nums ? `<div class="nf-nums">${nums}</div>` : ""}</div>`;
  };
  el.innerHTML = `<div class="wz-form nf">
    <p class="muted small">${t("nfIntro")}</p>
    <p class="nf-status ${active.length ? "" : "bad"}">${icon("bell")} ${active.length ? t("nfActive", { ch: active.join(", ") }) : t("nfNoChannel")}</p>

    <h4>${t("nfChannels")}</h4>
    ${Object.keys(NF_FIELDS).map((n) => nfChannel(n, d.channels[n])).join("")}

    <h4>${t("nfRules")}</h4>
    ${NF_GROUPS.map(([g, rules]) => `<div class="nf-group"><h5>${t(g)}</h5>${rules.map(([id, params]) => rule(id, params)).join("")}</div>`).join("")}

    <h4>${t("nfPing")}</h4>
    <p class="muted small">${t("nfPingText")}</p>
    ${nfSwitch("rules.ping.on", d.rules.ping.on, t("nfPRule"))}
    <div id="nf-pings">${d.ping.targets.map((p) => nfPingRow(p, d.live?.[p.name])).join("") || `<p class="muted small" id="nf-pnone">${t("nfPNone")}</p>`}</div>
    <div class="btns"><button type="button" class="btn small" data-nf-act="ping-add">${t("nfPAdd")}</button></div>

    <h4>${t("nfIncoming")}</h4>
    <p class="muted small">${t("nfInText")}</p>
    <div class="nf-rule">${nfSwitch("rules.incoming_ping.on", d.rules.incoming_ping.on, t("nfInRule"))}
      <div class="nf-nums">${nfNum("rules.incoming_ping.count", d.rules.incoming_ping.count, t("nfp_count"), "", 1, 100000)}${nfNum("rules.incoming_ping.cooldown", d.rules.incoming_ping.cooldown, t("nfp_cooldown"), "nfu_min", 1, 1440)}</div></div>

    <h4>${t("nfGeneral")}</h4>
    ${nfNum("delay_seconds", d.delay_seconds, t("nfDelay"), "nfu_s", 0, 3600)}
    <label>${t("nfLang")}<select data-nf="lang">${[["de", "Deutsch"], ["en", "English"]].map(([k, l]) => `<option value="${k}" ${d.lang === k ? "selected" : ""}>${l}</option>`).join("")}</select></label>
    <label>${t("nfIgnore")}<input type="text" data-nf-ignore value="${esc((d.ignore || []).join(", "))}" autocapitalize="off" spellcheck="false"></label>
    <p class="hint">${t("nfIgnoreHint")}</p>

    <p class="auth-error" id="nf-err" role="alert"></p>
    <div class="btns"><button type="button" class="btn primary" data-nf-act="save">${t("nfSave")}</button></div>

    <h4>${t("nfLog")}</h4>
    ${a?.log?.length ? `<ul class="alert-log">${a.log.map((x) => `<li class="${x.kind}"><span class="a-dot" style="background:var(${x.kind === "problem" ? "--critical" : "--good"})"></span>
      <span>${esc(x.msg)}</span><time>${tm(x.t)}</time></li>`).join("")}</ul>` : `<p class="muted small">${t("nfNoLog")}</p>`}
  </div>`;
}

function nfCollect(root) {
  const out = { channels: {}, rules: {}, ping: { targets: [] } };
  root.querySelectorAll("[data-nf]").forEach((inp) => {
    const path = inp.dataset.nf.split("."); let o = out;
    for (const k of path.slice(0, -1)) o = o[k] ??= {};
    o[path[path.length - 1]] = inp.type === "checkbox" ? inp.checked : inp.value;
  });
  out.ping.targets = [...root.querySelectorAll("[data-nf-target]")].map((row) =>
    Object.fromEntries([...row.querySelectorAll("[data-f]")].map((i) => [i.dataset.f, i.value.trim()])));
  out.ignore = (root.querySelector("[data-nf-ignore]")?.value || "").split(",").map((s) => s.trim()).filter(Boolean);
  return out;
}

async function nfSave(root) {
  const body = nfCollect(root);
  const r = await elevated(() => api("/api/setup/notify", body));
  document.querySelectorAll("#alerts-set .nf-card[open]").forEach((c) => nfOpen.add(c.dataset.ch));
  return r;
}

document.addEventListener("click", async (e) => {
  const b = e.target.closest?.("[data-nf-act]"); if (!b) return;
  const root = $("alerts-set"), err = $("nf-err"); if (err) err.textContent = "";
  const act = b.dataset.nfAct;
  if (act === "ping-add") {
    $("nf-pnone")?.remove();
    $("nf-pings").insertAdjacentHTML("beforeend", nfPingRow({}));
    $("nf-pings").lastElementChild.querySelector("input")?.focus();
    return;
  }
  if (act === "ping-del") { b.closest("[data-nf-target]").remove(); return; }
  b.classList.add("busy"); b.disabled = true;
  try {
    document.querySelectorAll("#alerts-set .nf-card").forEach((c) => (c.open ? nfOpen.add(c.dataset.ch) : nfOpen.delete(c.dataset.ch)));
    await nfSave(root);
    if (act === "test") {
      await api("/api/setup/notify/test", { channel: b.dataset.ch });
      toast(t("nfTestOk", { ch: t("nfCh_" + b.dataset.ch) }));
    } else toast(t("nfSaved"));
    await renderAlerts();
  } catch (ex) {
    if (!ex.cancelled) { const m = $("nf-err"); if (m) m.textContent = ex.message; else toast(ex.message, true); }
    b.classList.remove("busy"); b.disabled = false;
  }
});
