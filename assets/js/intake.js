/* ============================================================
   صفحة الاستقبال — الاسم ورقم التليفون واللوكيشن.

   مينا (٢٥ ديسمبر ٢٠٢٦): أول ما حد يفتح البرنامج يكتب اسمه ورقمه ولوكيشن المدرسة/البيت،
   والبيانات توصل عنده في مكان واحد (شيت «طلبات البرامج» + إيميل تنبيه).

   اللي بيتبعت: الاسم، التليفون، اللوكيشن، اسم البرنامج، نسخة البرنامج. بس.
   مفيش أي حاجة عن الطالب ولا عن اللي بيذاكره.

   القواعد:
   • أوفلاين: البيانات بتتحفظ على الجهاز، وبتتبعت أول ما النت يرجع.
   • مفيش مفتاح ولا سر في الكود: الفورم بيقبل POST عادي، والشيت مش مقروء غير لصاحبه.
   • أي فشل بيسكت: البرنامج بيفتح عادي، والمحاولة بتتعاد في الفتحة الجاية.
   ============================================================ */
(function () {
  'use strict';

  var DR = window.DR = window.DR || {};

  var FORM = 'https://docs.google.com/forms/d/e/1FAIpQLSdCaBVSwR5puGiOSv5ivpQtj9U56_kzRL9aSDPQ7UGywUJfLQ/formResponse';
  var E = {
    name: 'entry.1827037642',
    phone: 'entry.1991967268',
    location: 'entry.1365655439',
    program: 'entry.1930711157',
    version: 'entry.1711740672'
  };
  var PROGRAM = 'برنامج الطالب';
  var KEY = 'drosi:intake';

  function read() {
    try {
      var rec = JSON.parse(localStorage.getItem(KEY) || 'null');
      if (rec && typeof rec === 'object') return rec;
    } catch (e) { /* تخزين مقفول */ }
    return null;
  }

  function save(patch) {
    var next = read() || {};
    for (var k in patch) if (Object.prototype.hasOwnProperty.call(patch, k)) next[k] = patch[k];
    try { localStorage.setItem(KEY, JSON.stringify(next)); } catch (e) { /* مش حرج */ }
    return next;
  }

  // «بعدين» (قرار مينا، ٢٥ ديسمبر): مفيش قفل يمنع حد من استخدام البرنامج — بس الصفحة بترجع
  // تاني في الفتحة الجاية لحد ما البيانات تتكتب. التخطي بيتسجل للجلسة دي بس (sessionStorage)،
  // مش على الجهاز، عشان ما تختفيش خلاص.
  var SKIP = 'drosi:intakeSkip';
  function skippedNow() {
    try { return sessionStorage.getItem(SKIP) === '1'; } catch (e) { return false; }
  }
  function skip() {
    try { sessionStorage.setItem(SKIP, '1'); } catch (e) { /* مش حرج */ }
  }

  function done() {
    if (skippedNow()) return true;
    var r = read();
    return !!(r && String(r.name || '').trim().length >= 2 && String(r.phone || '').trim().length >= 8 &&
      (isFinite(Number(r.lat)) || String(r.address || '').trim().length >= 3));
  }

  function locationText(r) {
    r = r || read() || {};
    var bits = [];
    if (isFinite(Number(r.lat)) && isFinite(Number(r.lon))) {
      bits.push(Number(r.lat).toFixed(6) + ',' + Number(r.lon).toFixed(6) + (isFinite(Number(r.acc)) ? ' (±' + Math.round(Number(r.acc)) + 'م)' : ''));
    }
    var addr = String(r.address || '').trim();
    if (addr) bits.push(addr);
    return bits.join(' — ');
  }

  function version() {
    try {
      if (window.__APP_VERSION__) return String(window.__APP_VERSION__);
      var c = window.CURRICULUM || {};
      return String(c.version || c.build || '');
    } catch (e) { return ''; }
  }

  function send() {
    var r = read();
    if (!r || !String(r.phone || '').trim()) return Promise.resolve({ ok: false, reason: 'no-data' });
    if (navigator.onLine === false) return Promise.resolve({ ok: false, reason: 'offline' });
    var body = new URLSearchParams();
    body.set(E.name, String(r.name || '').trim().slice(0, 120));
    body.set(E.phone, String(r.phone || '').trim().slice(0, 30));
    body.set(E.location, locationText(r).slice(0, 400));
    body.set(E.program, PROGRAM);
    body.set(E.version, version().slice(0, 40));
    return fetch(FORM, {
      method: 'POST',
      mode: 'no-cors',
      headers: { 'content-type': 'application/x-www-form-urlencoded;charset=UTF-8' },
      body: body.toString(),
      keepalive: true
    }).then(function () {
      save({ sentAt: new Date().toISOString(), fails: 0 });
      return { ok: true };
    }).catch(function () {
      var cur = read() || {};
      save({ fails: (Number(cur.fails) || 0) + 1, lastFailAt: new Date().toISOString() });
      return { ok: false, reason: 'send-failed' };
    });
  }

  // في كل فتحة: لو البيانات اتسجلت ولسه ما اتبعتتش، بنجرّب في الخلفية
  function retry() {
    var r = read();
    if (!r || r.sentAt) return;
    if (navigator.onLine === false) return;
    setTimeout(function () { send(); }, 2500);
  }

  function esc(s) { return DR.esc ? DR.esc(s) : String(s == null ? '' : s); }

  /* الشاشة: أول حاجة الطالب بيشوفها جوه البرنامج. */
  function show(onDone) {
    var prev = read() || {};
    var coords = (isFinite(Number(prev.lat)) && isFinite(Number(prev.lon)))
      ? { lat: Number(prev.lat), lon: Number(prev.lon), acc: Number(prev.acc) } : null;
    DR.app.innerHTML =
      '<div class="screen intake">' +
      '<div class="card">' +
      '<h1 class="center">أهلاً بيك في ' + esc((window.BRAND || {}).name || 'الطالب الناجح') + '</h1>' +
      '<p class="muted center">اكتب اسمك ورقم تليفونك ومكانك مرة واحدة، وبعدها البرنامج يفتح على طول.</p>' +
      '<div class="field"><label>الاسم</label><input id="inName" autocomplete="name" maxlength="60" value="' + esc(prev.name || '') + '" placeholder="اسمك"></div>' +
      '<div class="field"><label>رقم التليفون</label><input id="inPhone" inputmode="tel" autocomplete="tel" maxlength="20" value="' + esc(prev.phone || '') + '" placeholder="01xxxxxxxxx"></div>' +
      '<div class="field"><label>اللوكيشن</label>' +
      '<button type="button" class="btn" id="inLoc">حدد مكانك</button>' +
      '<p class="tiny muted" id="inLocState" style="min-height:18px;margin:6px 2px 0"></p>' +
      '<input id="inAddr" autocomplete="street-address" maxlength="120" value="' + esc(prev.address || '') + '" placeholder="أو اكتب العنوان: الحي / المدينة"></div>' +
      '<p class="tiny muted" id="inHint" style="min-height:18px;color:#b45309;font-weight:600"></p>' +
      '<button type="button" class="btn btn-primary" id="inSave" disabled>يلا نبدأ</button>' +
      '<p class="tiny muted center" style="margin-top:10px">بياناتك بتوصل لصاحب البرنامج في مكان واحد بس، ومفيش أي حاجة عن اللي بتذاكره بتتبعت.</p>' +
      '<button type="button" class="btn" id="inLater" style="margin-top:8px">بعدين</button>' +
      '</div></div>';

    var nameEl = document.getElementById('inName');
    var phoneEl = document.getElementById('inPhone');
    var addrEl = document.getElementById('inAddr');
    var locBtn = document.getElementById('inLoc');
    var locState = document.getElementById('inLocState');
    var hint = document.getElementById('inHint');
    var saveBtn = document.getElementById('inSave');

    function phoneOk(v) {
      var d = String(v || '').replace(/[\s\-()]/g, '');
      if (d.indexOf('+20') === 0) d = '0' + d.slice(3);
      else if (d.indexOf('0020') === 0) d = '0' + d.slice(4);
      else if (d.indexOf('20') === 0 && d.length === 12) d = '0' + d.slice(2);
      return /^01[0125]\d{8}$/.test(d);
    }

    function refresh() {
      var okName = String(nameEl.value || '').trim().length >= 2;
      var okPhone = phoneOk(phoneEl.value);
      var okLoc = !!coords || String(addrEl.value || '').trim().length >= 3;
      saveBtn.disabled = !(okName && okPhone && okLoc);
      hint.textContent = !okName ? 'اكتب اسمك — حرفين على الأقل.'
        : (!okPhone ? 'رقم التليفون لازم يكون ١١ رقم ويبدأ بـ٠١.'
          : (!okLoc ? 'اكتب مكانك أو حدده من الزرار.' : ''));
    }

    function paintLoc() {
      locState.textContent = coords
        ? 'تم تحديد المكان (±' + Math.round(coords.acc || 0) + ' م)'
        : (String(addrEl.value || '').trim().length >= 3 ? 'هيتبعت العنوان اللي كتبته.' : 'دوس «حدد مكانك» أو اكتب العنوان.');
      refresh();
    }

    locBtn.onclick = function () {
      if (!navigator.geolocation) { locState.textContent = 'الجهاز مش بيدّي مكان. اكتب العنوان.'; return; }
      locState.textContent = 'بنجيب المكان…';
      navigator.geolocation.getCurrentPosition(function (pos) {
        coords = { lat: pos.coords.latitude, lon: pos.coords.longitude, acc: pos.coords.accuracy };
        paintLoc();
      }, function () {
        coords = null;
        locState.textContent = 'مقدرناش نجيب المكان. اكتب العنوان.';
        refresh();
      }, { enableHighAccuracy: true, timeout: 12000, maximumAge: 60000 });
    };

    nameEl.oninput = refresh;
    phoneEl.oninput = refresh;
    addrEl.oninput = paintLoc;

    saveBtn.onclick = function () {
      save({
        name: String(nameEl.value || '').trim(),
        phone: String(phoneEl.value || '').trim(),
        lat: coords ? coords.lat : null, lon: coords ? coords.lon : null, acc: coords ? coords.acc : null,
        address: String(addrEl.value || '').trim(),
        at: new Date().toISOString()
      });
      saveBtn.disabled = true;
      saveBtn.textContent = 'ثانية…';
      // بنستنى الإرسال شوية (٣ ثواني بالكتير) وبعدها ندخل البرنامج —
      // لو النت بطيء، البيانات محفوظة على الجهاز والـretry بيبعتها بعدين.
      var went = false;
      function go() { if (went) return; went = true; if (onDone) onDone(); }
      Promise.resolve(send()).then(go).catch(go);
      setTimeout(go, 3000);
    };

    // «بعدين»: بيدخل البرنامج على طول، والصفحة ترجع في الفتحة الجاية
    document.getElementById('inLater').onclick = function () {
      skip();
      if (onDone) onDone();
    };

    paintLoc();
    try { nameEl.focus({ preventScroll: true }); } catch (e) { /* مش حرج */ }
  }

  DR.intake = { read: read, save: save, done: done, send: send, retry: retry, show: show, skip: skip, locationText: locationText };
})();
