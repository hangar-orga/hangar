// Hangar widget for the iPhone app "Scriptable" (free in the App Store).
// Easiest: in Hangar open Settings (gear) > Security > iPhone widget > "Copy script" (address and token are filled in).
// Supports home screen (small/medium/large) and lock screen (rectangular, circular, inline).
//
// Widget parameter (optional, when editing the widget): another Hangar address, e.g.
//   http://192.168.1.10:8080
const DEFAULT_URL = "http://hangar.local:8080";
// Widget token from Hangar: Settings > Security > iPhone widget
const WIDGET_TOKEN = "HIER-EINFUEGEN";

const LANG = Device.language().startsWith("de") ? "de" : "en";
const TXT = {
  de: { services: "Dienste", allGood: "Alles l\u00e4uft", more: "weitere", ok: "ok", problems: (n) => `${n} Problem${n > 1 ? "e" : ""}`,
        unreachable: "Hangar nicht erreichbar. Ist Tailscale an?", locale: "de_DE" },
  en: { services: "services", allGood: "All good", more: "more", ok: "ok", problems: (n) => `${n} problem${n > 1 ? "s" : ""}`,
        unreachable: "Hangar unreachable. Is Tailscale on?", locale: "en_US" },
}[LANG];
const BASE = ((args.widgetParameter || "").trim() || DEFAULT_URL).replace(/\/$/, "");
const C = {
  bg: Color.dynamic(new Color("#ffffff"), new Color("#111214")),
  card: Color.dynamic(new Color("#f4f4f5"), new Color("#1d1e21")),
  text: Color.dynamic(new Color("#191919"), new Color("#efefef")),
  muted: Color.dynamic(new Color("#666666"), new Color("#9c9c9c")),
  track: Color.dynamic(new Color("#e3e3e6"), new Color("#2c2d31")),
  blue: new Color("#338ced"),
  // same colours as in Hangar: CPU blue, RAM orange, disk violet
  cpu: Color.dynamic(new Color("#257de0"), new Color("#338ced")),
  ram: Color.dynamic(new Color("#f47230"), new Color("#e76624")),
  disk: Color.dynamic(new Color("#6a4ce2"), new Color("#9887ef")),
  good: new Color("#0aac23"),
  warn: new Color("#fbb315"),
  bad: new Color("#dc3c3d"),
};
const level = (p, base = C.cpu) => (p >= 90 ? C.bad : p >= 80 ? C.warn : base);

async function load() {
  const req = new Request(`${BASE}/api/widget?token=${encodeURIComponent(WIDGET_TOKEN)}&lang=${LANG}`);
  req.timeoutInterval = 8;
  const data = await req.loadJSON();
  Keychain.set("homelab-widget-cache", JSON.stringify(data));
  return { data, stale: false };
}

async function loadWithFallback() {
  try {
    return await load();
  } catch (e) {
    // offline or Tailscale off: show the last known state
    if (Keychain.contains("homelab-widget-cache")) {
      return { data: JSON.parse(Keychain.get("homelab-widget-cache")), stale: true, error: String(e) };
    }
    return { data: null, stale: true, error: String(e) };
  }
}

function timeAgo(ts) {
  const df = new RelativeDateTimeFormatter();
  df.locale = TXT.locale;
  df.useNamedDateTimeStyle();
  return df.string(new Date(ts * 1000), new Date());
}

function txt(stack, s, size, color = C.text, weight = "regular") {
  const t = stack.addText(String(s));
  t.font = weight === "bold" ? Font.boldSystemFont(size) : weight === "semibold"
    ? Font.semiboldSystemFont(size) : Font.systemFont(size);
  t.textColor = color;
  t.lineLimit = 1;
  return t;
}

function dot(stack, color, size = 8) {
  const img = stack.addImage(SFSymbol.named("circle.fill").image);
  img.tintColor = color;
  img.imageSize = new Size(size, size);
}

// bars drawn as images (Scriptable has no progress bars)
function bar(stack, pct, width, base) {
  const h = 5, ctx = new DrawContext();
  ctx.size = new Size(width, h);
  ctx.opaque = false;
  ctx.respectScreenScale = true;
  const r = (w) => { const p = new Path(); p.addRoundedRect(new Rect(0, 0, w, h), h / 2, h / 2); return p; };
  ctx.addPath(r(width)); ctx.setFillColor(C.track); ctx.fillPath();
  const w = Math.max(Math.min(pct, 100) / 100 * width, h);
  ctx.addPath(r(w)); ctx.setFillColor(level(pct, base)); ctx.fillPath();
  const img = stack.addImage(ctx.getImage());
  img.imageSize = new Size(width, h);
}

function header(w, d, stale) {
  const row = w.addStack();
  row.centerAlignContent();
  dot(row, stale ? C.muted : d.ok ? C.good : C.bad, 9);
  row.addSpacer(5);
  txt(row, d.title, 13, C.text, "bold");
  row.addSpacer();
  txt(row, stale ? "offline" : timeAgo(d.updated), 10, C.muted);
}

function hostRow(w, h, barWidth, compact) {
  const s = w.addStack();
  s.layoutVertically();
  const top = s.addStack();
  top.centerAlignContent();
  dot(top, h.online ? C.good : C.bad, 6);
  top.addSpacer(4);
  txt(top, h.name, 11, C.text, "semibold");
  top.addSpacer();
  if (!h.online) { txt(top, "offline", 10, C.bad); return; }
  txt(top, `${h.cpu}%${h.temp != null && !compact ? ` \u00b7 ${Math.round(h.temp)}\u00b0` : ""}`, 10, C.muted);
  s.addSpacer(3);
  const bars = s.addStack();
  bars.centerAlignContent();
  if (compact) {
    bar(bars, h.cpu, barWidth);
  } else {
    for (const [label, v, color] of [["CPU", h.cpu, C.cpu], ["RAM", h.mem, C.ram], ["Disk", h.disk, C.disk]]) {
      const col = bars.addStack();
      col.layoutVertically();
      bar(col, v, barWidth, color);
      col.addSpacer(2);
      txt(col, `${label} ${v}%`, 9, C.muted);
      bars.addSpacer(8);
    }
  }
}

function counts(w, d) {
  const row = w.addStack();
  row.centerAlignContent();
  const item = (label, a, b) => {
    dot(row, a === b ? C.good : C.warn, 6);
    row.addSpacer(3);
    txt(row, `${label} ${a}/${b}`, 10, C.muted);
    row.addSpacer(8);
  };
  item(LANG === "de" ? "Dienste" : "Services", d.services.up, d.services.total);
  if (d.containers.total) item("Container", d.containers.running, d.containers.total);
  if (d.guests) item("VMs", d.guests.running, d.guests.total);
}

function problems(w, d, max) {
  if (d.ok) {
    const row = w.addStack();
    row.centerAlignContent();
    const i = row.addImage(SFSymbol.named("checkmark.circle.fill").image);
    i.tintColor = C.good; i.imageSize = new Size(11, 11);
    row.addSpacer(4);
    txt(row, TXT.allGood, 11, C.good, "semibold");
    return;
  }
  for (const p of d.problems.slice(0, max)) {
    const row = w.addStack();
    row.centerAlignContent();
    const i = row.addImage(SFSymbol.named("exclamationmark.triangle.fill").image);
    i.tintColor = C.bad; i.imageSize = new Size(10, 10);
    row.addSpacer(4);
    txt(row, p, 10, C.text);
  }
  if (d.problems.length > max) txt(w, `+ ${d.problems.length - max} ${TXT.more}`, 9, C.muted);
}

// ---------------------------------------------------------------- lock screen
function accessory(w, d, stale, family) {
  if (family === "accessoryInline") {
    const t = w.addText(d.ok ? `${d.title} ok \u00b7 ${d.services.up}/${d.services.total} ${TXT.services}`
      : `${d.title}: ${TXT.problems(d.problems.length)}`);
    return;
  }
  if (family === "accessoryCircular") {
    w.addSpacer();
    const sym = w.addImage(SFSymbol.named(d.ok ? "checkmark.circle" : "exclamationmark.triangle").image);
    sym.imageSize = new Size(20, 20);
    sym.centerAlignImage();
    const t = w.addText(`${d.services.up}/${d.services.total}`);
    t.font = Font.boldSystemFont(12); t.centerAlignText();
    w.addSpacer();
    return;
  }
  // accessoryRectangular
  const t = w.addText(d.ok ? `${d.title} \u2713` : `${d.title} \u26a0 ${d.problems.length}`);
  t.font = Font.boldSystemFont(13);
  for (const h of d.hosts.slice(0, 2)) {
    const l = w.addText(h.online ? `${h.name}: CPU ${h.cpu}% \u00b7 RAM ${h.mem}%` : `${h.name}: offline`);
    l.font = Font.systemFont(11); l.lineLimit = 1;
  }
  if (stale) { const s = w.addText("offline"); s.font = Font.systemFont(9); }
}

// ---------------------------------------------------------------- layout
async function build() {
  const family = config.widgetFamily || "medium";
  const { data: d, stale, error } = await loadWithFallback();
  const w = new ListWidget();
  w.url = BASE; // tapping opens Hangar
  w.refreshAfterDate = new Date(Date.now() + 5 * 60 * 1000);

  if (family.startsWith("accessory")) {
    if (!d) { w.addText("Hangar ?"); return w; }
    accessory(w, d, stale, family);
    return w;
  }

  w.backgroundColor = C.bg;
  w.setPadding(12, 12, 12, 12);
  if (!d) {
    txt(w, "Hangar", 13, C.text, "bold");
    w.addSpacer(6);
    const e = txt(w, TXT.unreachable, 11, C.muted);
    e.lineLimit = 3;
    w.addSpacer();
    txt(w, BASE, 9, C.muted);
    return w;
  }

  header(w, d, stale);
  w.addSpacer(8);

  if (family === "small") {
    for (const h of d.hosts.slice(0, 3)) { hostRow(w, h, 120, true); w.addSpacer(6); }
    w.addSpacer();
    problems(w, d, 1);
  } else if (family === "medium") {
    const body = w.addStack();
    const left = body.addStack(); left.layoutVertically();
    for (const h of d.hosts.slice(0, 3)) { hostRow(left, h, 130, true); left.addSpacer(6); }
    body.addSpacer(12);
    const right = body.addStack(); right.layoutVertically();
    problems(right, d, 3);
    w.addSpacer();
    counts(w, d);
  } else {
    for (const h of d.hosts.slice(0, 4)) { hostRow(w, h, 82, false); w.addSpacer(8); }
    w.addSpacer(2);
    const sv = w.addStack(); sv.layoutVertically();
    const grid = d.services.list.slice(0, 8);
    for (let i = 0; i < grid.length; i += 2) {
      const row = sv.addStack(); row.centerAlignContent();
      for (const s of grid.slice(i, i + 2)) {
        const cell = row.addStack(); cell.size = new Size(140, 16); cell.centerAlignContent();
        dot(cell, s.up ? C.good : C.bad, 6); cell.addSpacer(4);
        txt(cell, s.name, 10, C.text);
        cell.addSpacer();
        if (s.up) txt(cell, `${s.ms} ms`, 9, C.muted);
        row.addSpacer(8);
      }
      sv.addSpacer(2);
    }
    w.addSpacer();
    problems(w, d, 2);
    w.addSpacer(4);
    counts(w, d);
  }
  return w;
}

const widget = await build();
if (config.runsInWidget || config.runsInAccessoryWidget) {
  Script.setWidget(widget);
} else {
  // started inside the app: show a preview
  await widget.presentMedium();
}
Script.complete();
