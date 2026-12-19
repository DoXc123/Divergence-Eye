// Display only. No push subscription, network interception, storage or session credentials.
self.addEventListener("notificationclick", event => {
  event.notification.close();
  event.waitUntil(self.clients.matchAll({type:"window", includeUncontrolled:true}).then(windows =>
    windows.find(client => new URL(client.url).pathname === "/device")?.focus()));
});
