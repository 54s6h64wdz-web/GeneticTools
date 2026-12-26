/* Réseau d'abord : la copie gardée ne sert que si le téléphone est hors connexion.
   Si l'outil est retiré de GitHub, la page « introuvable » s'affiche normalement. */
const C = 'vie-boutique', F = ['./', 'pdf.min.js', 'pdf.worker.min.js'];
self.addEventListener('install', e => { self.skipWaiting(); e.waitUntil(caches.open(C).then(c => c.addAll(F))); });
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', e => {
  const u = new URL(e.request.url);
  if (e.request.method !== 'GET' || u.origin !== location.origin) return;
  /* les lecteurs (PDF, captures) ne changent pas : on garde la copie du téléphone */
  if (/\/(ocr\/|pdf\.)/.test(u.pathname)) return e.respondWith(caches.open(C).then(async c => (await c.match(e.request)) || fetch(e.request).then(r => { if (r.ok) c.put(e.request, r.clone()); return r; })));
  const page = e.request.mode === 'navigate';
  e.respondWith((async () => {
    const c = await caches.open(C);
    try {
      const r = await fetch(page ? new Request(u.pathname, { cache: 'no-cache' }) : e.request);
      if (r.ok) c.put(page ? './' : e.request, r.clone()); else if (page) await c.delete('./');
      return r;
    } catch (x) { return (await c.match(page ? './' : e.request, { ignoreSearch: true })) || Response.error(); }
  })());
});
