/* ============================================================
   عدّاد الاستخدام — عدّ واحد لكل فتح، من غير أي حاجة تعرّف الطالب.

   القواعد:
   - fire-and-forget: مفيش انتظار ومفيش أي تأثير على فتح البرنامج.
   - أوفلاين: بيتخطى بهدوء، مفيش رسالة خطأ.
   - الطلب فيه: اسم البرنامج + معرّف جهاز عشوائي (١٢ بايت). مفيش رقم ولا إيميل ولا أي بيانات عن الطالب.
   - عدّ واحد لكل فتح (flag في الذاكرة، مش في التخزين).
   - مفيش أي بانر أو إشعار.

   الرابط: DR.COUNTER_API. لو فاضي (لسه ما اتنشرش السيرفر) العدّاد ساكت خالص.
   ============================================================ */
(function () {
  'use strict';

  var DR = window.DR = window.DR || {};
  // رابط عدّاد الطالب — Worker على Cloudflare. فاضي = العدّاد ساكت خالص.
  // (جروب المدرس ليه رابطه لوحده في GROUP_API، ومش بيتفعّل من هنا.)
  DR.COUNTER_API = DR.COUNTER_API || 'https://lessons-counter.mena-warsha.workers.dev/hit';

  // معرّف جهاز عشوائي — نفس اللي الورشة بتعمله: مفيش اسم ولا رقم ولا إيميل،
  // ومفيش أي حاجة عن المحتوى اللي الطالب بيذاكره. وظيفته الوحيدة: نعدّ الجهاز مرة واحدة.
  var ANON_KEY = 'drosi:anon';
  function anonId() {
    try {
      var saved = localStorage.getItem(ANON_KEY);
      if (saved && /^[A-Za-z0-9_-]{8,64}$/.test(saved)) return saved;
    } catch (e) { /* تخزين مقفول: بنولّد واحد للجلسة */ }
    var bytes = new Uint8Array(12);
    try { crypto.getRandomValues(bytes); } catch (e) { for (var i = 0; i < bytes.length; i++) bytes[i] = Math.floor(Math.random() * 256); }
    var id = 'a' + Array.prototype.map.call(bytes, function (b) { return ('0' + b.toString(16)).slice(-2); }).join('');
    try { localStorage.setItem(ANON_KEY, id); } catch (e) { /* مش حرج */ }
    return id;
  }

  var sent = false;

  function hit() {
    if (sent) return;
    sent = true;
    var url = String(DR.COUNTER_API || '');
    if (!url) return;                       // مفيش سيرفر: سكوت تام
    if (navigator.onLine === false) return; // أوفلاين: سكوت تام
    var body = JSON.stringify({ app: 'lessons', id: anonId() });
    try {
      if (navigator.sendBeacon) {
        var blob = new Blob([body], { type: 'application/json' });
        if (navigator.sendBeacon(url, blob)) return;
      }
    } catch (e) { /* بنكمل بـfetch */ }
    try {
      fetch(url, {
        method: 'POST',
        body: body,
        headers: { 'Content-Type': 'application/json' },
        mode: 'cors',
        keepalive: true,
        cache: 'no-store'
      }).catch(function () {});
    } catch (e) { /* أي فشل: مفيش أي أثر على الطالب */ }
  }

  DR.counterHit = hit;   // للاختبار ولأي نداء يدوي محتاج

  // بعد ما الصفحة تخلص تحميل وتستقر — مش قبلها ومش في مسار الفتح
  function later() {
    if (window.requestIdleCallback) {
      requestIdleCallback(function () { setTimeout(hit, 800); }, { timeout: 4000 });
    } else {
      setTimeout(hit, 1200);
    }
  }
  if (document.readyState === 'complete') later();
  else window.addEventListener('load', later, { once: true });
})();
