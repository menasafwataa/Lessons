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
      '<b>لم أتمكن من فتح المحتوى</b>' +
      '<p class="tiny muted">اتأكد إن النت شغال أول مرة، وبعدها البرنامج هيشتغل أوفلاين.</p>' +
      '<button class="btn btn-primary" data-act="reload-app">أعد المحاولة</button>' +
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
    // عدّاد الفتحات: مرة واحدة في الجلسة، وما بيعطّلش حاجة لو النت قطع
    if (DR.Stats) DR.Stats.visit();
    // بنحفظ اللينك اللي اتفتح بيه الصفحة (deep link) عشان منضيّعوش لو التنقل اتغيّر قبل تحميل المحتوى
    const startHash = location.hash;
    C.load()
      .then(function () {
        if (startHash && location.hash !== startHash) location.hash = startHash;
        DR.render();
      })
      .catch(function (err) { DR.showError(err); });

    if (!window.__ANDROID_APP__ && 'serviceWorker' in navigator && location.protocol.indexOf('http') === 0) {
      // التحديث بيوصل لوحده: أول ما نسخة جديدة من الـservice worker تاخد مكان القديمة،
      // الصفحة بتعمل reload مرة واحدة تلقائيًا. من غير كده كانت الصفحة بتفضل شغالة
      // بقشرة قديمة (JS/CSS) مع محتوى جديد، وشاشة المادة كانت تطلع فاضية لحد ما الطالب يدوس «تحديث».
      const hadController = !!navigator.serviceWorker.controller;
      let reloading = false;
      navigator.serviceWorker.addEventListener('controllerchange', function () {
        if (reloading) return;
        reloading = true;
        if (!hadController) return;            // أول تثبيت: الصفحة اللي مفتوحة جديدة أصلاً
        let last = 0;
        try { last = Number(sessionStorage.getItem('drosi.sw.reloadAt') || 0); } catch (e) {}
        if (last && Date.now() - last < 15000) return;   // حماية من دورات reload
        try { sessionStorage.setItem('drosi.sw.reloadAt', String(Date.now())); } catch (e) {}
        location.reload();
      });
      navigator.serviceWorker.register('sw.js', { updateViaCache: 'none' }).then(function (reg) {
        reg.update().catch(function () {});
        if (reg.waiting) reg.waiting.postMessage({ type: 'skip-waiting' });
      }).catch(function () { /* مش مشكلة */ });
      // لو الصفحة فاضلة مفتوحة فترة وبعدين رجعها الطالب: نشوف لو فيه نسخة جديدة
      document.addEventListener('visibilitychange', function () {
        if (document.visibilityState !== 'visible') return;
        navigator.serviceWorker.getRegistration().then(function (reg) {
          if (reg) reg.update().catch(function () {});
        }).catch(function () {});
      });
    }
  }

  /* dir="auto" بيفشل لما كل النص ملفوف في <bdi>: العزل بيخفي الحروف القوية من المتصفح،
     فالفقرات العربية كانت بتتعرض من الشمال (الجملة مقلوبة). بنحسب الاتجاه من النص نفسه. */
  const AR_TEXT = /[\u0600-\u06FF]/;
  function fixAutoDir(root) {
    const els = (root || document).querySelectorAll('[dir="auto"]');
    for (let i = 0; i < els.length; i++) {
      const t = els[i].textContent || '';
      els[i].setAttribute('dir', AR_TEXT.test(t) ? 'rtl' : 'ltr');
    }
  }
  DR.fixAutoDir = fixAutoDir;
  let dirPending = false;
  function scheduleDirFix() {
    if (dirPending) return;
    dirPending = true;
    requestAnimationFrame(function () { dirPending = false; fixAutoDir(document); });
  }
  document.addEventListener('DOMContentLoaded', function () {
    fixAutoDir(document);
    new MutationObserver(scheduleDirFix).observe(document.body, { childList: true, subtree: true });
  });

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
