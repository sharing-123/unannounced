// Keeps the whole page on the device, so the planner works with no connection.
const NAME = 'unannounced-4'
const FILES = ['./', 'index.html', 'style.css', 'page.js', 'world.js', 'math.js', 'data.json', 'vendor/three.module.min.js',
  ...['EffectComposer', 'RenderPass', 'UnrealBloomPass', 'OutputPass', 'Pass', 'ShaderPass', 'MaskPass'].map(f => `vendor/postprocessing/${f}.js`),
  ...['CopyShader', 'LuminosityHighPassShader', 'OutputShader'].map(f => `vendor/shaders/${f}.js`), 'vendor/environments/RoomEnvironment.js',
  ...['fraunces', 'fraunces-italic', 'hanken', 'mono'].map(f => `vendor/fonts/${f}.woff2`)]
self.addEventListener('install', e => e.waitUntil(caches.open(NAME).then(c => c.addAll(FILES)).then(() => self.skipWaiting())))
self.addEventListener('activate', e => e.waitUntil(caches.keys().then(k => Promise.all(k.filter(n => n !== NAME).map(n => caches.delete(n)))).then(() => self.clients.claim())))
self.addEventListener('fetch', e => {
  if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return
  e.respondWith(fetch(e.request).then(r => { if (r.ok) { const k = r.clone(); caches.open(NAME).then(c => c.put(e.request, k)) } return r }).catch(() => caches.match(e.request, { ignoreSearch: true })))
})
