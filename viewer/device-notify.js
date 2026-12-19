// The local rehearsal injects push events. No provider, payload, token or fetch handler.
self.addEventListener("push", event => {
  event.waitUntil(self.registration.showNotification("Divergence-Eye", {
    body:"Session needs attention", tag:"eye-private"
  }));
});

self.addEventListener("notificationclick", event => {
  event.notification.close();
  event.waitUntil(self.clients.matchAll({type:"window", includeUncontrolled:true}).then(windows => {
    const address = new URL("/device", self.location.origin).href;
    const existing = windows.find(client => client.url === address);
    return existing ? existing.focus() : self.clients.openWindow(address);
  }));
});
