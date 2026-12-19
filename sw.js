/* برنامج الدروس — ملف الأوفلاين: بيحفظ البرنامج على الجهاز أول مرة، وبيشغّله بعدها من غير نت */
const CACHE = 'drosi-v3';
const FILES = [
  './',
  'index.html',
  'manifest.webmanifest',
  'assets/css/app.css',
  'content/lessons-content.json',
  'assets/js/brand.js',
  'assets/js/data.js',
  'assets/js/model.js',
  'assets/js/store.js',
  'assets/js/quiz.js',
  'assets/js/core.js',
  'assets/js/screens.js',
  'assets/js/settings.js',
  'assets/js/quizview.js',
  'assets/js/boot.js',
  'assets/fonts/cairo-arabic.woff2',
  'assets/fonts/cairo-latin.woff2',
  'icons/icon.svg',
  'icons/icon-maskable.svg'
];

self.addEventListener('install', function (e) {
  e.waitUntil(caches.open(CACHE).then(function (c) { return c.addAll(FILES); }).then(function () { return self.skipWaiting(); }));
});

self.addEventListener('activate', function (e) {
  e.waitUntil(
    caches.keys().then(function (keys) {
      return Promise.all(keys.filter(function (k) { return k !== CACHE; }).map(function (k) { return caches.delete(k); }));
    }).then(function () { return self.clients.claim(); })
  );
});

self.addEventListener('fetch', function (e) {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;   // الفيديوهات والروابط الخارجية زي ما هي

  e.respondWith(
    caches.match(req).then(function (hit) {
      if (hit) return hit;
      return fetch(req).then(function (res) {
        const copy = res.clone();
        caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
        return res;
      }).catch(function () {
        return caches.match('index.html');
      });
    })
  );
});
