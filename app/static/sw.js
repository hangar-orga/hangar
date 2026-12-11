// Service Worker: hält die Oberfläche offline verfügbar (App startet auch ohne Verbindung),
// Daten unter /api/ kommen immer frisch aus dem Netz. Läuft nur über HTTPS (z. B. tailscale serve).
const CACHE = "hangar-v43";
const SHELL = ["/", "/static/style.css?v=0.2.21", "/static/app.js?v=0.2.21", "/static/sensors.js?v=0.2.21", "/static/notify.js?v=0.2.21", "/static/setup.js?v=0.2.21", "/static/manifest.webmanifest",
  "/static/icons/apple-touch-icon.png", "/static/icons/icon-192.png"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(CACHE).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys()
    .then((keys) => Promise.all(keys.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", (e) => {
  const url = new URL(e.request.url);
  if (e.request.method !== "GET" || url.origin !== location.origin || url.pathname.startsWith("/api/")) return;
  // Netz zuerst (immer aktuelle Version), Cache nur als Rückfall
  e.respondWith(fetch(e.request)
    .then((res) => { const copy = res.clone(); caches.open(CACHE).then((c) => c.put(e.request, copy)); return res; })
    .catch(() => caches.match(e.request)));
});
