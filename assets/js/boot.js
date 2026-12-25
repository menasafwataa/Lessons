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


  // ===== صفحة تنزيل البرنامج =====
  // مينا (٢٦ ديسمبر ٢٠٢٦): الواجهة رجعت للمتصفح زي الأول، وصفحة التنزيل بقت **صفحة فرعية**
  // على #/download + كارت في الرئيسية — مش بديل عن البرنامج.
  // الملف نفسه محطوط في الريبو (Pages) — لينك ثابت ومضمون، مش معتمد على releases
  const APK_URL = 'app-release.apk';

  function showDownloadOnly() {
    const B = window.BRAND || {};
    document.title = (B.name || 'الطالب الناجح') + ' — نزّل البرنامج';
    DR.app.innerHTML =
      '<div class="screen dl-only"><div class="dl-box">' +
      '<div class="dl-logo">' + DR.esc(B.logo || '📚') + '</div>' +
      '<h1>' + DR.esc(B.name || 'الطالب الناجح') + '</h1>' +
      '<p class="dl-line">البرنامج بيتنزّل على الموبايل — الدروس والامتحانات جواه، وشغالة من غير نت.</p>' +
      '<a class="btn btn-primary dl-btn" href="' + APK_URL + '" rel="noopener">نزّل البرنامج</a>' +
      '<p class="tiny muted dl-note">أندرويد · التثبيت من ملف واحد · بعد التثبيت افتح البرنامج من أيقونته.</p>' +
      '</div></div>';
  }

  // ===== وضع معاينة مخفي لفريق الفيديوهات =====
  // بيفتح الدروس في المتصفح **بس** لما اللينك فيه ?preview=<التوكن ده>.
  // من غير التوكن: شاشة التنزيل زي ما هي. التوكن مش بيتكتب في أي صفحة ولا أي لينك عام.
  // صلاحيته لحد PREVIEW_UNTIL (وبعده يتقفل لوحده حتى لو التوكن اتسرّب).
  const PREVIEW_TOKEN = 'gyDeZDesH6LByBcFGkmvv8m91SIeO9FL';
  const PREVIEW_UNTIL = '2027-01-25';
  const PREVIEW_KEY = 'drosi.preview';

  function previewOn() {
    try {
      if (sessionStorage.getItem(PREVIEW_KEY) === '1') return true;
    } catch (e) { /* مش حرج */ }
    let t = '';
    try { t = new URLSearchParams(location.search).get('preview') || ''; } catch (e) { t = ''; }
    if (!t || t !== PREVIEW_TOKEN) return false;
    if (new Date() > new Date(PREVIEW_UNTIL + 'T23:59:59')) return false;
    try { sessionStorage.setItem(PREVIEW_KEY, '1'); } catch (e) { /* مش حرج */ }
    return true;
  }

  // جوه التطبيق؟ العلم بيحطه build.sh قبل boot.js، وفيه كمان جسر AndroidApp وuser agent الـWebView
  // كشبكة أمان لو الترتيب اتغيّر يومًا — شاشة تنزيل تظهر للتطبيق المثبّت = البرنامج بايظ عند الناس.
  function inAndroidApp() {
    if (window.__ANDROID_APP__) return true;
    if (window.AndroidApp) return true;
    if (/; wv\)/.test(navigator.userAgent || '')) return true;
    if (location.protocol === 'file:') return true;
    return false;
  }

  function boot() {
    applyBrand();
    // من المتصفح: مفيش دروس — شاشة تنزيل بس (قرار مينا، ٢٥ ديسمبر ٢٦: «الموقع يبقى تنزيل بس»).
    // التطبيق المثبّت بس هو اللي بيفتح الدروس.
    if (!inAndroidApp() && !previewOn()) { showDownloadOnly(); return; }
    // صفحة الاستقبال أول حاجة (مينا، ٢٥ ديسمبر ٢٠٢٦): الاسم والتليفون واللوكيشن.
    // بعد ما تتكتب مرة، البرنامج بيفتح على طول في كل فتحة.
    if (inAndroidApp() && DR.intake && !DR.intake.done()) {
      DR.intake.show(function () { boot(); });
      return;
    }
    // بيانات استقبال اتسجلت ولسه ما وصلتش (النت كان قاطع) — بنحاول تاني في كل فتحة
    if (inAndroidApp() && DR.intake && DR.intake.retry) DR.intake.retry();
    DR.showBoot();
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
