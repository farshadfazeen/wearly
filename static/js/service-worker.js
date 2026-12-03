/* Network-only requests keep private wardrobe and account pages out of offline caches. */
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', event => event.waitUntil(self.clients.claim()));
self.addEventListener('fetch', event => {
    if (event.request.mode !== 'navigate') return;
    event.respondWith(fetch(event.request).catch(() => new Response('<!doctype html><meta name="viewport" content="width=device-width"><title>Wearly</title><main style="font:18px system-ui;padding:32px"><h1>Wearly.</h1><p>You are offline. Reconnect to access your wardrobe.</p></main>', {headers: {'Content-Type': 'text/html; charset=utf-8'}})));
});
