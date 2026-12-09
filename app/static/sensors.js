// Temperaturen, Lüfter und SMART eines Proxmox-Hosts (Daten: sensors/hangar_sensors.py)
Object.assign(I18N.de, {
  sensTemps: "Temperaturen", fans: "Lüfter", disks: "Datenträger", fanCpu: "CPU-Lüfter", fanCase: "Gehäuselüfter", fanN: "Lüfter {n}",
  rpm: "U/min", fanAt: "bei {c} °C", fanBios: "BIOS-Kurve", fanCustom: "Eigene Kurve", fanUnsaved: "Nicht gespeichert",
  fanSave: "Speichern", fanDiscard: "Verwerfen", fanReset: "Auf BIOS zurück", fanIdentify: "Kurz aufdrehen", fanIdentifying: "Läuft auf 100 % …",
  fanOff: "Die Steuerung ist noch ausgeschaltet. Die Kurve wird nur angezeigt.",
  fanHint: "Punkte ziehen oder Werte eintippen. Die Kurve läuft im Chip des Mainboards, auch wenn Hangar aus ist. Der letzte Punkt ist immer 100 %. Die Zuordnung CPU/Gehäuse ist geschätzt: „Kurz aufdrehen“ zeigt, welcher Lüfter es ist.",
  fanSaved: "Lüfterkurve gespeichert.", fanResetDone: "BIOS-Kurve wieder aktiv.", fanPoint: "Punkt {n}", curveOf: "Lüfterkurve {name}",
  healthy2: "Gesund", failing: "Defekt!", checkDisk: "Prüfen", unknownHealth: "Unbekannt", sleeping: "Schläft",
  diskHours: "Betriebszeit", diskYears: "{y} Jahre", diskBad: "Defekte Sektoren", diskLife: "Restlebensdauer", diskCrc: "Kabelfehler (CRC)",
  smartShort: "Kurzer Test", smartLong: "Langer Test", smartAbort: "Test abbrechen", smartRunning: "Selbsttest läuft: {p} %",
  smartDur: "≈ {d}", smartStarted: "Selbsttest gestartet.", smartAborted: "Selbsttest abgebrochen.",
  smartConfirmLong: "Langen Selbsttest auf {disk} starten? Dauer etwa {d}. Die Platte bleibt nutzbar.",
  smartNoTests: "Noch nie getestet.", smartPassed: "bestanden", smartFailedT: "fehlgeschlagen", smartAtHours: "bei {h} h",
  smartDetails: "Alle SMART-Werte", attrName: "Wert", attrNow: "Normiert", attrThresh: "Grenze", attrRaw: "Rohwert",
  smartTestsOff: "Selbsttests sind ausgeschaltet.", tShort: "Kurz", tLong: "Lang",
  smartRunningNoP: "Selbsttest läuft …", smartRunningHint: "Diese Platte meldet keinen Fortschritt. Das Ergebnis erscheint hier, sobald der Test fertig ist.",
  pcie: "PCIe-Geräte", pcieMore: "Weitere Geräte ({n})", pcieLink: "Anbindung", pcieDriver: "Treiber", pcieSlow: "läuft langsamer als möglich ({max})",
});
Object.assign(I18N.en, {
  sensTemps: "Temperatures", fans: "Fans", disks: "Disks", fanCpu: "CPU fan", fanCase: "Case fan", fanN: "Fan {n}",
  rpm: "rpm", fanAt: "at {c} °C", fanBios: "BIOS curve", fanCustom: "Custom curve", fanUnsaved: "Not saved",
  fanSave: "Save", fanDiscard: "Discard", fanReset: "Back to BIOS", fanIdentify: "Spin up briefly", fanIdentifying: "Running at 100 % …",
  fanOff: "Control is still turned off. The curve is shown read-only.",
  fanHint: "Drag the points or type values. The curve runs inside the mainboard chip, even when Hangar is down. The last point is always 100 %. CPU/case is a guess: “Spin up briefly” shows which fan it is.",
  fanSaved: "Fan curve saved.", fanResetDone: "BIOS curve active again.", fanPoint: "Point {n}", curveOf: "Fan curve {name}",
  healthy2: "Healthy", failing: "Failing!", checkDisk: "Check", unknownHealth: "Unknown", sleeping: "Asleep",
  diskHours: "Powered on", diskYears: "{y} years", diskBad: "Bad sectors", diskLife: "Life left", diskCrc: "Cable errors (CRC)",
  smartShort: "Short test", smartLong: "Long test", smartAbort: "Abort test", smartRunning: "Self-test running: {p} %",
  smartDur: "≈ {d}", smartStarted: "Self-test started.", smartAborted: "Self-test aborted.",
  smartConfirmLong: "Start a long self-test on {disk}? Takes about {d}. The disk stays usable.",
  smartNoTests: "Never tested.", smartPassed: "passed", smartFailedT: "failed", smartAtHours: "at {h} h",
  smartDetails: "All SMART values", attrName: "Attribute", attrNow: "Normalised", attrThresh: "Threshold", attrRaw: "Raw",
  smartTestsOff: "Self-tests are turned off.", tShort: "Short", tLong: "Long",
  smartRunningNoP: "Self-test running …", smartRunningHint: "This disk does not report progress. The result appears here when the test is done.",
  pcie: "PCIe devices", pcieMore: "More devices ({n})", pcieLink: "Link", pcieDriver: "Driver", pcieSlow: "running slower than possible ({max})",
});

const fanDraft = {};   // ungespeicherte Kurven
let fanDragging = null;
const fanBusy = () => !!fanDragging || !!document.activeElement?.closest?.(".fan-points");
const fanName = (f) => f.role === "cpu" ? t("fanCpu") : f.role === "chassis" ? t("fanCase") : t("fanN", { n: f.id.replace("fan", "") });
const findSensorFan = (id) => (last?.proxmox || []).flatMap((n) => n.sensors?.fans || []).find((f) => f.id === id);
const fanEditable = (f, s) => !!(f.controllable && s.allow.fans && pw().fan_control);

// ---------------- Kurve
const CV = { w: 320, h: 176, l: 34, r: 12, top: 12, b: 24, tmin: 20, tmax: 90 };
const cx = (c) => CV.l + (Math.min(Math.max(c, CV.tmin), CV.tmax) - CV.tmin) / (CV.tmax - CV.tmin) * (CV.w - CV.l - CV.r);
const cy = (p) => CV.top + (1 - p / 100) * (CV.h - CV.top - CV.b);

function curveSvg(f, points, editable) {
  const path = [[CV.tmin, points[0][1]], ...points, [CV.tmax, points[points.length - 1][1]]]
    .map(([c, p], i) => `${i ? "L" : "M"}${cx(c).toFixed(1)} ${cy(p).toFixed(1)}`).join(" ");
  const grid = [0, 50, 100].map((p) => `<line class="grid" x1="${CV.l}" x2="${CV.w - CV.r}" y1="${cy(p)}" y2="${cy(p)}"/>
    <text x="${CV.l - 6}" y="${cy(p) + 3}" text-anchor="end">${p} %</text>`).join("");
  const xs = [20, 40, 60, 80].map((c) => `<text x="${cx(c)}" y="${CV.h - 6}" text-anchor="middle">${c}°</text>`).join("");
  const now = f.source_c != null && f.percent != null
    ? `<line class="now" x1="${cx(f.source_c)}" x2="${cx(f.source_c)}" y1="${CV.top}" y2="${CV.h - CV.b}"/><circle class="now-dot" cx="${cx(f.source_c)}" cy="${cy(f.percent)}" r="3.5"/>` : "";
  const dots = points.map(([c, p], i) => `<circle class="pt" cx="${cx(c)}" cy="${cy(p)}" r="5.5"/>${editable
    ? `<circle class="hit" data-fan-pt="${i}" data-fan="${esc(f.id)}" cx="${cx(c)}" cy="${cy(p)}" r="18"/>` : ""}`).join("");
  return `<svg viewBox="0 0 ${CV.w} ${CV.h}" role="img" aria-label="${esc(t("curveOf", { name: fanName(f) }))}">
    ${grid}${xs}${now}<path class="line" d="${path}"/>${dots}</svg>`;
}

// Punkt verschieben: Nachbarn werden mitgenommen, damit die Kurve nie fällt; letzter Punkt bleibt 100 %
function movePoint(points, i, c, p, limits) {
  const n = points.length, out = points.map((x) => [...x]);
  c = Math.round(Math.min(Math.max(c, CV.tmin), i === n - 1 ? limits.full_by : CV.tmax));
  p = Math.round(Math.min(Math.max(p, limits.min_percent), 100));
  out[i] = [c, i === n - 1 ? 100 : p];
  for (let j = 0; j < n; j++) {
    if (j < i) out[j] = [Math.min(out[j][0], out[i][0]), Math.min(out[j][1], out[i][1])];
    if (j > i) out[j] = [Math.max(out[j][0], out[i][0]), Math.max(out[j][1], out[i][1])];
  }
  out[n - 1] = [Math.min(out[n - 1][0], limits.full_by), 100];
  for (let j = n - 2; j >= 0; j--) out[j][0] = Math.min(out[j][0], out[j + 1][0]);
  return out;
}

function fanCard(f, s) {
  const editable = fanEditable(f, s), draft = fanDraft[f.id], points = draft || f.curve;
  const state = draft ? status("warning", t("fanUnsaved"), true) : status("idle", f.custom ? t("fanCustom") : t("fanBios"), true);
  return `<div class="card fan-card" data-fan-card="${esc(f.id)}">
    <div class="fan-head"><div><h3>${icon("fan")}${fanName(f)}</h3>
      <p class="fan-rpm"><b>${num(f.rpm)}</b> ${t("rpm")}${f.percent != null ? ` · ${f.percent} %` : ""}${f.source_c != null ? ` · ${t("fanAt", { c: num(f.source_c) })}` : ""}</p></div>${f.controllable ? state : ""}</div>
    ${f.controllable && points.length ? `<div class="fan-curve">${curveSvg(f, points, editable)}</div>
      <div class="fan-points">${points.map(([c, p], i) => `<fieldset><legend>${t("fanPoint", { n: i + 1 })}</legend>
        <label><input type="number" inputmode="numeric" data-fan="${esc(f.id)}" data-fan-in="${i}" data-axis="0" value="${c}" min="20" max="90" ${editable ? "" : "disabled"}>°C</label>
        <label><input type="number" inputmode="numeric" data-fan="${esc(f.id)}" data-fan-in="${i}" data-axis="1" value="${p}" min="${s.limits.min_percent}" max="100" ${editable && i < points.length - 1 ? "" : "disabled"}>%</label></fieldset>`).join("")}</div>
      ${editable ? `<div class="btns">${draft ? `<button type="button" class="btn small primary" data-fan-act="curve" data-fan="${esc(f.id)}">${t("fanSave")}</button>
          <button type="button" class="btn small" data-fan-act="discard" data-fan="${esc(f.id)}">${t("fanDiscard")}</button>` : ""}
        <button type="button" class="btn small" data-fan-act="identify" data-fan="${esc(f.id)}" ${f.identifying ? "disabled" : ""}>${f.identifying ? t("fanIdentifying") : t("fanIdentify")}</button>
        ${f.custom ? `<button type="button" class="btn small" data-fan-act="reset" data-fan="${esc(f.id)}">${t("fanReset")}</button>` : ""}</div>` : ""}` : ""}
  </div>`;
}

function redrawFan(id) {
  const card = document.querySelector(`[data-fan-card="${CSS.escape(id)}"]`), f = findSensorFan(id);
  const node = (last?.proxmox || []).find((n) => n.sensors?.fans.includes(f));
  if (card && node) card.outerHTML = fanCard(f, node.sensors);
}

// Während des Ziehens nur die Grafik und die Zahlen ändern (das Element unter dem Finger bleibt bestehen)
function paintDrag(id) {
  const card = document.querySelector(`[data-fan-card="${CSS.escape(id)}"]`); if (!card) return;
  const pts = fanDraft[id], svg = card.querySelector(".fan-curve svg");
  const path = [[CV.tmin, pts[0][1]], ...pts, [CV.tmax, pts[pts.length - 1][1]]];
  svg.querySelector(".line").setAttribute("d", path.map(([c, p], i) => `${i ? "L" : "M"}${cx(c).toFixed(1)} ${cy(p).toFixed(1)}`).join(" "));
  [".pt", ".hit"].forEach((sel) => svg.querySelectorAll(sel).forEach((el, i) => { el.setAttribute("cx", cx(pts[i][0])); el.setAttribute("cy", cy(pts[i][1])); }));
  card.querySelectorAll("[data-fan-in]").forEach((el) => { el.value = pts[+el.dataset.fanIn][+el.dataset.axis]; });
  // Status und Knöpfe erneuern, ohne die Eingabefelder auszutauschen (sonst schließt sich am iPhone die Tastatur)
  const f = findSensorFan(id), node = (last?.proxmox || []).find((n) => n.sensors?.fans.includes(f));
  if (!node) return;
  const fresh = document.createElement("div"); fresh.innerHTML = fanCard(f, node.sensors);
  for (const sel of [".fan-head", ".btns"]) card.querySelector(sel)?.replaceWith(fresh.querySelector(sel));
}

function fanLimits(id) {
  return (last?.proxmox || []).find((n) => n.sensors?.fans.some((f) => f.id === id))?.sensors.limits || { min_percent: 20, full_by: 80 };
}
document.addEventListener("pointerdown", (e) => {
  const hit = e.target.closest?.("[data-fan-pt]"); if (!hit) return;
  e.preventDefault();
  const id = hit.dataset.fan;
  const pts = fanDraft[id] || findSensorFan(id).curve, i = +hit.dataset.fanPt;
  // Liegen Punkte übereinander, entscheidet erst die Zugrichtung, welcher gemeint ist
  const stack = pts.map((x, j) => j).filter((j) => Math.abs(cx(pts[j][0]) - cx(pts[i][0])) < 6 && Math.abs(cy(pts[j][1]) - cy(pts[i][1])) < 6);
  fanDragging = { id, i, stack, x0: e.clientX, y0: e.clientY, svg: hit.ownerSVGElement };
  hit.setPointerCapture?.(e.pointerId);
});
document.addEventListener("pointermove", (e) => {
  if (!fanDragging) return;
  const d = fanDragging, { id, svg } = d, r = svg.getBoundingClientRect();
  if (d.stack) {
    const dx = e.clientX - d.x0, dy = e.clientY - d.y0;
    if (Math.hypot(dx, dy) < 4) return;
    d.i = (Math.abs(dx) > Math.abs(dy) ? dx < 0 : dy > 0) ? d.stack[0] : d.stack[d.stack.length - 1];
    d.stack = null;
    fanDraft[id] = fanDraft[id] || findSensorFan(id).curve.map((x) => [...x]);
  }
  const i = d.i;
  const x = (e.clientX - r.left) / r.width * CV.w, y = (e.clientY - r.top) / r.height * CV.h;
  const c = CV.tmin + (x - CV.l) / (CV.w - CV.l - CV.r) * (CV.tmax - CV.tmin);
  const p = (1 - (y - CV.top) / (CV.h - CV.top - CV.b)) * 100;
  fanDraft[id] = movePoint(fanDraft[id], i, c, p, fanLimits(id));
  paintDrag(id);
});
const endDrag = () => { if (!fanDragging) return; const { id, stack } = fanDragging; fanDragging = null; if (!stack) redrawFan(id); };
document.addEventListener("pointerup", endDrag);
document.addEventListener("pointercancel", endDrag);
document.addEventListener("change", (e) => {
  const el = e.target.closest?.("[data-fan-in]"); if (!el) return;
  const id = el.dataset.fan, i = +el.dataset.fanIn;
  const pts = fanDraft[id] || findSensorFan(id).curve.map((x) => [...x]);
  const next = [...pts[i]]; next[+el.dataset.axis] = Number(el.value) || next[+el.dataset.axis];
  fanDraft[id] = movePoint(pts, i, next[0], next[1], fanLimits(id));
  paintDrag(id);
});
document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-fan-act]"); if (!b) return;
  const act = b.dataset.fanAct, id = b.dataset.fan;
  if (act === "discard") { delete fanDraft[id]; redrawFan(id); return; }
  b.disabled = true; b.classList.add("busy");
  try {
    await elevated(() => api("/api/sensors/fans", { id, action: act, points: act === "curve" ? fanDraft[id] : [] }));
    if (act === "curve") { delete fanDraft[id]; toast(t("fanSaved")); }
    if (act === "reset") { delete fanDraft[id]; toast(t("fanResetDone")); }
    if (act === "identify") toast(t("fanIdentifying"));
  } catch (ex) { if (!ex.cancelled) toast(ex.message, true); } finally { b.disabled = false; b.classList.remove("busy"); setTimeout(tick, 900); }
});

// ---------------- Datenträger
const duration = (min) => !min ? "?" : min < 90 ? `${min} min` : `${num(min / 60, 1)} h`;
function diskHealth(d) {
  if (d.passed === false) return status("critical", t("failing"), true);
  if ((d.reallocated || 0) + (d.pending || 0) + (d.uncorrectable || 0) > 0 || d.tests?.[0]?.passed === false
    || (d.life_left != null && d.life_left <= 10)) return status("warning", t("checkDisk"), true);
  if (d.standby) return status("idle", t("sleeping"), true);
  return d.passed ? status("good", t("healthy2"), true) : status("idle", t("unknownHealth"), true);
}
function diskCard(d, s) {
  const bad = d.pending == null && d.reallocated == null && d.uncorrectable == null ? null : (d.reallocated || 0) + (d.pending || 0) + (d.uncorrectable || 0);
  const facts = [
    d.temp != null && [t("temp"), `${d.temp} °C`],
    d.hours != null && [t("diskHours"), `${num(d.hours)} h`, d.hours >= 8760 ? t("diskYears", { y: num(d.hours / 8760, 1) }) : ""],
    bad != null && [t("diskBad"), num(bad)],
    d.life_left != null && [t("diskLife"), `${d.life_left} %`],
    d.crc ? [t("diskCrc"), num(d.crc)] : null,
  ].filter(Boolean);
  const can = s.allow.smart_tests && pw().smart_tests && d.passed != null;
  const key = `smart:${d.disk}`;
  const tests = (d.tests || []).slice(0, 3).map((x) => `<li><span class="a-dot" style="background:var(${x.passed === false ? "--critical" : "--good"})"></span>
    <span>${/ext|long/i.test(x.type || "") ? t("tLong") : t("tShort")}: ${x.passed === true ? t("smartPassed") : x.passed === false ? t("smartFailedT") : esc(x.result || "?")}</span>
    <time>${x.hours != null ? t("smartAtHours", { h: num(x.hours) }) : ""}</time></li>`).join("");
  const btn = (type, label) => `<button type="button" class="btn small" data-smart="${type}" data-disk="${esc(d.disk)}">${label}${type === "abort" ? "" : ` <span class="muted">${t("smartDur", { d: duration(d.minutes?.[type]) })}</span>`}</button>`;
  return `<div class="card disk-card">
    <div class="fan-head"><div><h3>${icon("disk")}${esc(d.model)}</h3><p class="muted">/dev/${esc(d.disk)} · ${bytes(d.size)} · ${d.kind.toUpperCase()}</p></div>${diskHealth(d)}</div>
    <dl class="disk-facts">${facts.map(([k, v, sub]) => `<div><dt>${k}</dt><dd>${v}${sub ? `<small>${sub}</small>` : ""}</dd></div>`).join("")}</dl>
    ${d.running ? (d.running.percent == null
      ? `<div class="smart-run"><p>${t("smartRunningNoP")}</p><div class="smart-bar indeterminate"><i></i></div><p class="muted small">${t("smartRunningHint")}</p></div>`
      : `<div class="smart-run"><p>${t("smartRunning", { p: d.running.percent })}</p><div class="smart-bar"><i style="width:${d.running.percent}%"></i></div></div>`) : ""}
    ${d.passed == null ? "" : tests ? `<ul class="alert-log">${tests}</ul>` : `<p class="muted small">${t("smartNoTests")}</p>`}
    <div class="btns">${can ? (d.running ? btn("abort", t("smartAbort")) : btn("short", t("smartShort")) + btn("long", t("smartLong"))) : ""}</div>
    ${d.attributes?.length ? `<details class="smart-details" data-host="${key}" ${openDetails.has(key) ? "open" : ""}><summary>${t("smartDetails")}</summary>
      <table><thead><tr><th>${t("attrName")}</th><th>${t("attrNow")}</th><th>${t("attrThresh")}</th><th>${t("attrRaw")}</th></tr></thead>
      <tbody>${d.attributes.map((a) => `<tr><td>${esc(a.name)}</td><td>${a.value ?? "–"}</td><td>${a.thresh ?? "–"}</td><td>${esc(a.raw)}</td></tr>`).join("")}</tbody></table></details>` : ""}
  </div>`;
}
document.addEventListener("click", async (e) => {
  const b = e.target.closest("[data-smart]"); if (!b) return;
  const type = b.dataset.smart, disk = b.dataset.disk;
  const d = (last?.proxmox || []).flatMap((n) => n.sensors?.disks || []).find((x) => x.disk === disk);
  if (type === "long" && !confirm(t("smartConfirmLong", { disk: d?.model || disk, d: duration(d?.minutes?.long) }))) return;
  b.disabled = true; b.classList.add("busy");
  try {
    await api("/api/sensors/smart", { disk, type });
    toast(t(type === "abort" ? "smartAborted" : "smartStarted"));
  } catch (ex) { toast(ex.message, true); } finally { b.disabled = false; b.classList.remove("busy"); setTimeout(tick, 1200); }
});

// ---------------- PCIe-Geräte
function pcieCard(p) {
  const slow = p.speed && p.max_speed && (p.speed !== p.max_speed || p.width !== p.max_width);
  const link = p.speed ? `${esc(p.speed)} ×${p.width}` : "";
  return `<div class="card disk-card"><div class="fan-head"><div><h3>${icon("cpu")}${esc(p.name)}</h3>
    <p class="muted">${esc(p.class)} · ${esc(p.slot)}</p></div>${p.temp != null ? status(p.temp >= 85 ? "warning" : "good", `${num(p.temp)} °C`, true) : ""}</div>
    <dl class="disk-facts">${[link && [t("pcieLink"), link, slow ? t("pcieSlow", { max: `${p.max_speed} ×${p.max_width}` }) : ""],
      p.driver && [t("pcieDriver"), esc(p.driver)]].filter(Boolean).map(([k, v, sub]) => `<div><dt>${k}</dt><dd>${v}${sub ? `<small>${sub}</small>` : ""}</dd></div>`).join("")}</dl></div>`;
}
function pcieBlock(s) {
  const all = s.pcie || []; if (!all.length) return "";
  const main = all.filter((p) => p.speed || p.temp != null), rest = all.filter((p) => !main.includes(p));
  return `${sectionTitle("cpu", t("pcie"))}<div class="fan-grid">${main.map(pcieCard).join("")}</div>
    ${rest.length ? `<details class="smart-details" data-host="pcie-more" ${openDetails.has("pcie-more") ? "open" : ""}><summary>${t("pcieMore", { n: rest.length })}</summary>
      <table><tbody>${rest.map((p) => `<tr><td>${esc(p.name)}</td><td class="muted">${esc(p.class)}</td><td>${esc(p.driver || "–")}</td></tr>`).join("")}</tbody></table></details>` : ""}`;
}

// ---------------- Bereich auf der Node-Seite
function sensorsBlock(m) {
  const s = m.node.sensors; if (!s) return "";
  const temps = [...s.temps].sort((a, b) => (a.group !== "CPU") - (b.group !== "CPU")).map((x) => `<div class="temp-chip${x.c >= (x.crit || 100) - 15 ? " hot" : ""}"><span>${x.group === "CPU" ? esc(x.label.replace("Package id 0", "CPU")) : x.group === "PCIe" ? esc(x.label.replace(/^.*?(SAS\d+\w*).*$/, "$1 HBA").slice(0, 22)) : x.group}</span><b>${num(x.c)} °C</b></div>`).join("");
  return `${temps ? `${sectionTitle("temp", t("sensTemps"))}<div class="card temp-grid">${temps}</div>` : ""}
    ${s.fans.length ? `${sectionTitle("fan", t("fans"))}<div class="fan-grid">${s.fans.map((f) => fanCard(f, s)).join("")}</div>
      <p class="hint">${s.fans.some((f) => fanEditable(f, s)) ? t("fanHint") : t("fanOff")}</p>` : ""}
    ${s.disks.length ? `${sectionTitle("disk", t("disks"))}<div class="fan-grid">${s.disks.map((d) => diskCard(d, s)).join("")}</div>
      ${s.allow.smart_tests && pw().smart_tests ? "" : `<p class="hint">${t("smartTestsOff")}</p>`}` : ""}
    ${pcieBlock(s)}`;
}
if (typeof last !== "undefined" && last) render(last);
