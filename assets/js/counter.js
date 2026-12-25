/* ============================================================
   عدّاد الاستخدام — عدّ واحد لكل فتح، من غير أي حاجة تعرّف الطالب.

   القواعد:
   - fire-and-forget: مفيش انتظار ومفيش أي تأثير على فتح البرنامج.
   - أوفلاين: بيتخطى بهدوء، مفيش رسالة خطأ.
   - مفيش device id ولا رقم ولا إيميل ولا تخزين دائم — الطلب فيه اسم البرنامج بس.
   - عدّ واحد لكل فتح (flag في الذاكرة، مش في التخزين).
   - مفيش أي بانر أو إشعار.

   الرابط: DR.COUNTER_API. لو فاضي (لسه ما اتنشرش السيرفر) العدّاد ساكت خالص.
   ============================================================ */
(function () {
  'use strict';

  var DR = window.DR = window.DR || {};
  // نفس سيرفر جروب المدرس لو موجود، وإلا رابط مستقل، وإلا مفيش عدّاد
  if (!DR.COUNTER_API) {
    DR.COUNTER_API = DR.GROUP_API ? String(DR.GROUP_API).replace(/\/+$/, '') + '/hit' : '';
  }

  var sent = false;

  function hit() {
    if (sent) return;
    sent = true;
    var url = String(DR.COUNTER_API || '');
    if (!url) return;                       // مفيش سيرفر: سكوت تام
    if (navigator.onLine === false) return; // أوفلاين: سكوت تام
    var body = JSON.stringify({ app: 'lessons' });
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
