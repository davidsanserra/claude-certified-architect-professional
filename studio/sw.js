/* Study Studio service worker: makes the Studio work offline once it has been opened online.
   VERSION is rewritten by tools/build_studio.py from a hash of the app files, so a new build
   replaces the old cache. Strategy:
   - app shell + question data: precached, then stale-while-revalidate;
   - personal copies (data/profile.json, data/progress.json): network first, cache as fallback;
   - Google Fonts: cache first (they never change for a given URL). */
const VERSION = "a3016203dc";
const CACHE = "ccarp-studio-" + VERSION;
const FONTS = "ccarp-fonts";
const SHELL = ["./", "index.html", "manifest.webmanifest", "data/meta.json", "data/questions.json", "data/cards.json",
  "icons/icon-192.png", "icons/icon-512.png", "icons/apple-touch-icon.png"];
const PERSONAL = /\/data\/(profile|progress)\.json$/;

self.addEventListener("install", e => {
  e.waitUntil(caches.open(CACHE).then(c => c.addAll(SHELL)).then(() => self.skipWaiting()));
});

self.addEventListener("activate", e => {
  e.waitUntil(caches.keys()
    .then(keys => Promise.all(keys.filter(k => k.startsWith("ccarp-studio-") && k !== CACHE).map(k => caches.delete(k))))
    .then(() => self.clients.claim()));
});

self.addEventListener("fetch", e => {
  const req = e.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);

  if (url.hostname === "fonts.googleapis.com" || url.hostname === "fonts.gstatic.com") {
    e.respondWith(caches.open(FONTS).then(async c => {
      const hit = await c.match(req);
      if (hit) return hit;
      const res = await fetch(req);
      if (res.ok || res.type === "opaque") c.put(req, res.clone());
      return res;
    }));
    return;
  }
  if (url.origin !== self.location.origin) return;

  if (PERSONAL.test(url.pathname)) {
    e.respondWith(caches.open(CACHE).then(async c => {
      try {
        const res = await fetch(req, { cache: "no-store" });
        if (res.ok) c.put(req, res.clone());
        return res;
      } catch {
        return (await c.match(req)) || new Response("null", { status: 404, headers: { "Content-Type": "application/json" } });
      }
    }));
    return;
  }

  e.respondWith(caches.open(CACHE).then(async c => {
    const hit = await c.match(req, { ignoreSearch: true }) || (req.mode === "navigate" ? await c.match("index.html") : null);
    const net = fetch(req).then(res => { if (res.ok) c.put(req, res.clone()); return res; }).catch(() => null);
    if (hit) { e.waitUntil(net); return hit; }
    return (await net) || new Response("Offline and not cached yet.", { status: 503 });
  }));
});
