/* ============================================================
   برنامج الدروس — التشغيل
   بيحمّل ملف المحتوى الأول، وبعدها بيفتح البرنامج.
   ============================================================ */
(function () {
  'use strict';
  const DR = window.DR;
  const C = window.CURRICULUM;

  DR.showBoot = function () {
    DR.app.innerHTML = '<div class="boot">' +
      '<div class="boot-logo">📚</div>' +
      '<div class="boot-spin"></div>' +
      '<p>بجهّز المنهج…</p></div>';
  };

  DR.showError = function (err) {
    DR.app.innerHTML = '<div class="boot">' +
      '<div class="boot-logo">📚</div>' +
      '<b>مش قادر أفتح المحتوى</b>' +
      '<p class="tiny muted">اتأكد إن النت شغال أول مرة، وبعدها البرنامج هيشتغل أوفلاين.</p>' +
      '<button class="btn btn-primary" data-act="reload-app">جرّب تاني</button>' +
      (err && err.message ? '<p class="tiny muted">' + DR.esc(err.message) + '</p>' : '') +
      '</div>';
  };

  DR.actions['reload-app'] = function () { boot(); };

  function applyBrand() {
    const B = window.BRAND || { name: '', description: '' };
    document.title = B.name ? (B.tagline ? B.name + ' — ' + B.tagline : B.name) : document.title;
    const desc = document.querySelector('meta[name="description"]');
    if (desc && B.description) desc.setAttribute('content', B.description);
    const apple = document.querySelector('meta[name="apple-mobile-web-app-title"]');
    if (apple && (B.short || B.name)) apple.setAttribute('content', B.short || B.name);
  }

  function boot() {
    applyBrand();
    DR.showBoot();
    // بنحفظ اللينك اللي اتفتح بيه الصفحة (deep link) عشان منضيّعوش لو التنقل اتغيّر قبل تحميل المحتوى
    const startHash = location.hash;
    C.load()
      .then(function () {
        if (startHash && location.hash !== startHash) location.hash = startHash;
        DR.render();
      })
      .catch(function (err) { DR.showError(err); });

    if ('serviceWorker' in navigator && location.protocol.indexOf('http') === 0) {
      // لو النسخة اللي شغالة قديمة، بنستبدلها ونعمل reload مرة واحدة بس
      navigator.serviceWorker.addEventListener('controllerchange', function () {
        if (sessionStorage.getItem('drosi.reloaded') === '1') return;
        sessionStorage.setItem('drosi.reloaded', '1');
        location.reload();
      });
      navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).then(function (reg) {
        reg.update().catch(function () {});
        if (reg.waiting) reg.waiting.postMessage({ type: 'skip-waiting' });
      }).catch(function () { /* مش مشكلة */ });
      sessionStorage.removeItem('drosi.reloaded');
    }
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
