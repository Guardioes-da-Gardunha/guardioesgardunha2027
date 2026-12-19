// Service worker: permite instalar a app no ecrã inicial e receber avisos. Não guarda nada em cache
// (os dados vêm sempre frescos da rede), por isso nunca mostra uma versão antiga.
self.addEventListener('install', () => self.skipWaiting());
self.addEventListener('activate', e => e.waitUntil(self.clients.claim()));
self.addEventListener('fetch', () => {});

// aviso recebido do servidor (bordão roubado, liderança do mês, pódio, organização)
self.addEventListener('push', e => {
  let d = {}; try { d = e.data ? e.data.json() : {}; } catch (x) { d = { body: e.data ? e.data.text() : '' }; }
  e.waitUntil(self.registration.showNotification(d.title || 'Guardiões da Gardunha', {
    body: d.body || '', tag: d.tag || undefined, renotify: !!d.tag,
    icon: 'icon-192.png', badge: 'icon-192.png', data: { url: d.url || './' }
  }).then(() => self.registration.getNotifications()).then(l => {
    // distintivo no ícone da app: tantos quantos os avisos por ler (a app acerta o número quando abre)
    if (self.navigator && self.navigator.setAppBadge) return self.navigator.setAppBadge(l.length || 1).catch(() => {});
  }).catch(() => {}));
});
// tocar no aviso abre (ou traz para a frente) a app
self.addEventListener('notificationclick', e => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || './';
  e.waitUntil(self.clients.matchAll({ type: 'window', includeUncontrolled: true }).then(l => {
    for (const c of l) if ('focus' in c) return c.focus();
    return self.clients.openWindow(url);
  }));
});
