/* Rumbo offline: guarda la app en el navegador para abrirla sin internet.
   Las llamadas a /api/ nunca se guardan: siempre van al servidor. */
const CACHE = "rumbo-v38";
const BASE = ["/", "/manifest.json", "/icon.svg", "/icon-192.png", "/icon-512.png", "/nubi.svg", "/nubi-mascota.svg", "/format.js", "/course-cover.js?v=38", "/design.css?v=38", "/vendor/mathjax/tex-svg.js", "/covers/stats.webp", "/covers/computer.webp", "/covers/code.webp", "/covers/discrete.webp", "/covers/math.webp", "/covers/physics.webp", "/covers/chem.webp", "/covers/bio.webp", "/covers/business.webp", "/covers/language.webp", "/covers/design.webp", "/covers/humanities.webp", "/covers/general.webp", "/covers/engineering.webp", "/covers/law.webp", "/covers/geography.webp"];

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(BASE)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(ks => Promise.all(ks.filter(k => k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);
  if (url.origin === location.origin && url.pathname.startsWith("/api/")) return;

  // Fuentes de Google: primero la copia guardada.
  if (url.hostname.endsWith("fonts.googleapis.com") || url.hostname.endsWith("fonts.gstatic.com")) {
    e.respondWith(caches.open(CACHE).then(c => c.match(req).then(hit => hit ||
      fetch(req).then(r => { c.put(req, r.clone()); return r; }).catch(() => new Response("", {status: 504})))));
    return;
  }
  if (url.origin !== location.origin) return;

  // La app: primero la red (para tener siempre la última versión) y, sin conexión, la copia guardada.
  e.respondWith(fetch(req).then(r => {
    if (r.ok) caches.open(CACHE).then(c => c.put(req.mode === "navigate" ? "/" : req, r.clone()));
    return r;
  }).catch(() => caches.match(req.mode === "navigate" ? "/" : req, {ignoreSearch: true})
    .then(hit => hit || caches.match("/"))));
});
