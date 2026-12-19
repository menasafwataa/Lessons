/* برنامج الدروس — ملف الأوفلاين: بيحفظ البرنامج على الجهاز أول مرة، وبيشغّله بعدها من غير نت */
const CACHE = 'drosi-past-note-221';
const FILES = [
  './',
  'index.html',
  'manifest.webmanifest',
  'assets/css/app.css',
  'content/index.json',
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

self.addEventListener('message', function (e) {
  if (e.data && e.data.type === 'skip-waiting') self.skipWaiting();
});

function cachePut(req, res) {
  const copy = res.clone();
  caches.open(CACHE).then(function (c) { c.put(req, copy); }).catch(function () {});
}

self.addEventListener('fetch', function (e) {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;   // الفيديوهات والروابط الخارجية زي ما هي

  // التنقل بين الصفحات والمحتوى: نجيب من النت الأول (عشان أي تحديث يبان فورًا)، ولو مفيش نت من الكاش
  const isContent = url.pathname.indexOf('/content/') >= 0;
  const isPage = req.mode === 'navigate' || url.pathname.endsWith('/') || url.pathname.endsWith('index.html');

  if (isContent || isPage) {
    e.respondWith(
      fetch(req).then(function (res) {
        if (res && res.ok) cachePut(req, res);
        return res;
      }).catch(function () {
        return caches.match(req).then(function (hit) {
          return hit || caches.match('index.html');
        });
      })
    );
    return;
  }

  e.respondWith(
    caches.match(req).then(function (hit) {
      if (hit) return hit;
      return fetch(req).then(function (res) {
        if (res && res.ok) cachePut(req, res);
        return res;
      }).catch(function () {
        return caches.match('index.html');
      });
    })
  );
});
