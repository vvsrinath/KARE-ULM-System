/* KARE ULM local PWA service worker (LAN only, no external calls). */
const CACHE_NAME = 'kare-ulm-v5';
const APP_SHELL = ['/', '/index.html', '/offline.html', '/manifest.webmanifest', '/kare-logo.png', '/icon-192.png', '/icon-512.png'];

self.addEventListener('install', (event) => {
  event.waitUntil(
    caches
      .open(CACHE_NAME)
      .then((cache) => cache.addAll(APP_SHELL))
      .catch(() => undefined)
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches
      .keys()
      .then((keys) => Promise.all(keys.filter((key) => key !== CACHE_NAME).map((key) => caches.delete(key))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (event) => {
  const url = new URL(event.request.url);

  // API / WebSocket traffic always goes to the live faculty server.
  if (url.pathname.startsWith('/api/') || url.pathname.startsWith('/ws')) {
    return;
  }

  // Everything else (pages + JS/CSS assets): network first so updates are
  // never stale/blank, cached copy only when the server is unreachable.
  // An HTTP 5xx (e.g. a proxy "can’t reach" page) counts as unreachable too.
  event.respondWith(
    fetch(event.request)
      .then((response) => {
        if (!response.ok) {
          throw new Error(`HTTP ${response.status}`);
        }
        if (event.request.method === 'GET') {
          const copy = response.clone();
          caches.open(CACHE_NAME).then((cache) => cache.put(event.request, copy));
        }
        return response;
      })
      .catch(async () => {
        const cached = await caches.match(event.request);
        if (cached) return cached;
        if (event.request.mode === 'navigate') {
          const shell = await caches.match('/index.html');
          if (shell) return shell;
          const offline = await caches.match('/offline.html');
          if (offline) return offline;
        }
        throw new Error('Offline and no cached copy available');
      })
  );
});
