/* برنامج الدروس — ملف الأوفلاين.
   كاشين منفصلين: قشرة البرنامج (HTML/CSS/JS) وملفات المحتوى.
   كل ملف بيتخزّن لوحده، فتحديث ملف واحد ما بينزّلش الموقع كله تاني. */
const SHELL = 'drosi-shell-v41';
// كاش المحتوى بياخد اسمه من بصمة الفهرس (build) اللي بيكتبها tools/build-index.mjs.
// كده أي نشر جديد = اسم كاش جديد = المحتوى القديم بيتشال لوحده.
// لو ما عرفناش نجيب البصمة (أوفلاين)، بنكمل بالاسم المحفوظ عشان الأوفلاين يفضل شغال.
const CONTENT_BASE = 'drosi-content-';
let CONTENT = CONTENT_BASE + 'v2';
let CONTENT_FRESH = false;   // عرفنا اسم كاش المحتوى الجديد من الفهرس؟

const SHELL_FILES = [
  './',
  'index.html',
  'manifest.webmanifest',
  'assets/css/app.css',
  'assets/js/brand.js',
  'assets/js/data.js',
  'assets/js/model.js',
  'assets/js/store.js',
  'assets/js/quiz.js',
  'assets/js/core.js',
  'assets/js/screens.js',
  'assets/js/settings.js',
  'assets/js/group.js',
  'assets/js/quizview.js',
  'assets/js/boot.js',
  'assets/js/counter.js',
  'assets/fonts/cairo-arabic.woff2',
  'assets/fonts/cairo-latin.woff2',
  'icons/icon.svg',
  'icons/icon-maskable.svg'
];

self.addEventListener('install', function (e) {
  e.waitUntil(
    caches.open(SHELL).then(function (c) {
      // كل ملف لوحده: ملف واحد فشل ما يمنعش الباقي
      return Promise.all(SHELL_FILES.map(function (f) {
        // cache:'reload' عشان ما ناخدش نسخة قديمة من كاش المتصفح وقت التثبيت
        return c.add(new Request(f, { cache: 'reload' })).catch(function () {});
      }));
    }).then(function () { return self.skipWaiting(); })
  );
});

function refreshContentName() {
  return fetch('content/index.json', { cache: 'reload' })
    .then(function (r) { return r.ok ? r.json() : null; })
    .then(function (j) {
      if (j && j.build) { CONTENT = CONTENT_BASE + j.build; CONTENT_FRESH = true; }
      return CONTENT;
    })
    .catch(function () { return CONTENT; });
}

self.addEventListener('activate', function (e) {
  e.waitUntil(
    refreshContentName().then(function () {
      return caches.keys().then(function (keys) {
        return Promise.all(keys.filter(function (k) {
          if (k === SHELL || k === CONTENT) return false;
          // لو مقدرناش نقرا بصمة الفهرس (نت قطع وقت التفعيل)، منمسحش كاش محتوى —
          // مسحه كان بيفقد الطالب كل الدروس المحفوظة للأوفلاين.
          if (!CONTENT_FRESH && k.indexOf(CONTENT_BASE) === 0) return false;
          return true;
        }).map(function (k) { return caches.delete(k); }));
      });
    }).then(function () { return self.clients.claim(); })
      .then(function () {
        // الصفحات المفتوحة بالفعل بتشتغل بقشرة قديمة: بنعمل لها reload مرة واحدة
        // عشان تاخد النسخة الجديدة كلها (HTML + JS + CSS) من غير ما الطالب يدوس حاجة.
        return self.clients.matchAll({ type: 'window' }).then(function (list) {
          list.forEach(function (c) {
            try { c.navigate(c.url).catch(function () {}); } catch (err) {}
          });
        });
      })
  );
});

self.addEventListener('message', function (e) {
  if (e.data && e.data.type === 'skip-waiting') self.skipWaiting();
});

function put(cacheName, req, res) {
  const copy = res.clone();
  caches.open(cacheName).then(function (c) { c.put(req, copy); }).catch(function () {});
}

self.addEventListener('fetch', function (e) {
  const req = e.request;
  if (req.method !== 'GET') return;
  const url = new URL(req.url);
  if (url.origin !== location.origin) return;   // الفيديوهات والروابط الخارجية زي ما هي

  // المحتوى (ملفات الدروس والفهرس): من النت الأول، ولو مفيش نت من الكاش.
  // كل ملف بيتخزّن لوحده، فالملف اللي ما اتغيرش ما بيتنزّلش تاني.
  if (url.pathname.indexOf('/content/') >= 0) {
    e.respondWith(
      fetch(req).then(function (res) {
        if (res && res.ok) put(CONTENT, req, res);
        return res;
      }).catch(function () { return caches.match(req); })
    );
    return;
  }

  // صفحات التنقل: من النت، ولو مفيش نت من كاش القشرة
  if (req.mode === 'navigate' || url.pathname.endsWith('/') || url.pathname.endsWith('index.html')) {
    e.respondWith(
      fetch(req, { cache: 'no-store' }).then(function (res) {
        if (res && res.ok) put(SHELL, req, res);
        return res;
      }).catch(function () { return caches.match(req).then(function (h) { return h || caches.match('index.html'); }); })
    );
    return;
  }

  // باقي القشرة (JS/CSS): من النت الأول عشان الزائر ما يعلقش على نسخة قديمة،
  // ولو النت قطع بنخدمه من الكاش — الأوفلاين زي ما هو.
  e.respondWith(
    fetch(req, { cache: 'no-store' }).then(function (res) {
      if (res && res.ok) put(SHELL, req, res);
      return res;
    }).catch(function () {
      return caches.match(req).then(function (hit) { return hit || caches.match('index.html'); });
    })
  );
});
