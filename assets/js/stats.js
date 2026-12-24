/* ============================================================
   برنامج الدروس — العدّادات
   بيبعت أرقام مجمّعة بس (فتحة · صف · مادة · تحميل) لعدّاد على Cloudflare،
   وبيعرض شاشة العدادات للمالك (#/stats) بمفتاح.

   قواعد ثابتة:
   - مفيش أي بيانات عن الطالب: مفيش اسم، مفيش رقم، مفيش معرّف جهاز، مفيش IP.
   - fire-and-forget: لو النت قطع أو العدّاد وقع، البرنامج بيكمّل عادي
     من غير رسالة ولا تعطيل. الأوفلاين زي ما هو.
   ============================================================ */
(function () {
  'use strict';

  const DR = window.DR;

  // عنوان العدّاد (يتغيّر مؤقتًا للاختبار المحلي بـ window.__STATS_API__)
  const API = window.__STATS_API__ || 'https://talib-stats.mena-warsha.workers.dev';
  const APK_URL = 'https://github.com/menasafwataa/Lessons/releases/latest/download/app-release.apk';
  const KEY_STORE = 'drosi.stats.key';
  const SESS_STORE = 'drosi.stats.sent';

  function isApp() { return !!window.__ANDROID_APP__; }
  function esc(s) { return DR.esc(s); }
  function num(v) { return DR.arNum(Number(v) || 0); }

  /* بند واحد في الجلسة: التنقل جوه البرنامج مش فتحة جديدة ولا صف جديد */
  function firstInSession(tag) {
    try {
      const s = JSON.parse(sessionStorage.getItem(SESS_STORE) || '[]');
      if (s.indexOf(tag) >= 0) return false;
      s.push(tag);
      sessionStorage.setItem(SESS_STORE, JSON.stringify(s));
    } catch (e) { /* من غير تخزين: بعدّ برضه */ }
    return true;
  }

  function send(payload) {
    try { if (!navigator.onLine) return; } catch (e) { }
    try {
      /* text/plain: طلب بسيط من غير preflight — مايعطّلش الصفحة لو العدّاد وقع */
      fetch(API + '/hit', {
        method: 'POST',
        mode: 'cors',
        keepalive: true,
        headers: { 'Content-Type': 'text/plain;charset=UTF-8' },
        body: JSON.stringify(payload)
      }).catch(function () { });
    } catch (e) { }
  }

  DR.Stats = {
    visit: function () { if (firstInSession('v')) send({ t: 'visit', p: isApp() ? 'apk' : 'web' }); },
    grade: function (id) { if (id && firstInSession('g:' + id)) send({ t: 'grade', g: id }); },
    subject: function (id) { if (id && firstInSession('s:' + id)) send({ t: 'subject', s: id }); },
    apk: function () { send({ t: 'apk' }); }
  };

  /* ---------------- زرار تحميل التطبيق (الموقع بس) ---------------- */
  DR.apkCard = function () {
    if (isApp()) return '';
    return '<a class="card apk-card" href="' + APK_URL + '" data-act="apk-download">' +
      '<span class="apk-ico">' + DR.icon('download') + '</span>' +
      '<span class="apk-t"><b>حمّل البرنامج على الموبايل</b>' +
      '<span>نسخة أندرويد — المنهج كله على الجهاز، وتفتح من غير نت.</span></span>' +
      '<span class="apk-go">' + DR.icon('back') + '</span></a>';
  };

  DR.actions['apk-download'] = function () {
    DR.Stats.apk();
    try { location.href = APK_URL; } catch (e) { }
  };

  /* ---------------- المفتاح ---------------- */
  function getKey() {
    try { return localStorage.getItem(KEY_STORE) || ''; } catch (e) { return ''; }
  }
  function setKey(v) {
    try { v ? localStorage.setItem(KEY_STORE, v) : localStorage.removeItem(KEY_STORE); } catch (e) { }
  }

  /* ---------------- الشاشة ---------------- */
  DR.screens.stats = function () {
    const key = getKey();
    let html = '<div class="screen">' + DR.topbar({ title: 'العدادات', sub: 'شاشة المالك' }) + '<div class="pad">';

    if (!key) {
      html += '<div class="card block">' +
        '<div class="block-h"><span class="bh-ico">🔒</span><b>شاشة المالك</b></div>' +
        '<p class="block-p">اكتب مفتاح العدادات مرة واحدة، ويتحفظ على الجهاز ده بس. الطالب مش بيشوف الشاشة دي ولا بيوصلها.</p>' +
        '<div class="field"><input id="statsKey" type="password" dir="ltr" autocomplete="off" placeholder="المفتاح">' +
        '<button class="btn btn-sm btn-primary" data-act="stats-save-key">دخول</button></div></div>';
    } else {
      html += '<div id="statsBody"><div class="card block"><div class="row-between"><span class="boot-spin"></span><span class="tiny muted">بجيب الأرقام…</span></div></div></div>' +
        '<div class="stats-foot"><button class="btn btn-sm btn-ghost" data-act="stats-reload">تحديث</button>' +
        '<button class="btn btn-sm btn-ghost" data-act="stats-forget">امسح المفتاح</button></div>';
    }

    html += '</div></div>';
    return html;
  };

  DR.after.stats = function () { if (getKey()) load(); };

  DR.actions['stats-save-key'] = function () {
    const el = document.getElementById('statsKey');
    const v = ((el && el.value) || '').trim();
    if (!v) { DR.toast('اكتب المفتاح'); return; }
    setKey(v);
    DR.render();
  };

  DR.actions['stats-forget'] = function () {
    setKey('');
    DR.toast('المفتاح اتمسح من الجهاز');
    DR.render();
  };

  DR.actions['stats-reload'] = function () { DR.render(); };

  /* فتح الشاشة من غير زرار ظاهر: ٧ دوسات على سطر النسخة في الإعدادات */
  let taps = 0, tapT = 0;
  DR.actions['open-stats-taps'] = function () {
    const now = Date.now();
    if (now - tapT > 2500) taps = 0;
    tapT = now;
    taps++;
    if (taps >= 7) { taps = 0; DR.go('/stats'); }
  };

  /* ---------------- الأرقام ---------------- */
  function load() {
    const box = document.getElementById('statsBody');
    if (!box) return;
    const key = getKey();
    if (!key) return;

    fetch(API + '/stats', { headers: { 'x-stats-key': key }, cache: 'no-store' })
      .then(function (r) {
        if (r.status === 401 || r.status === 403) { setKey(''); throw new Error('key'); }
        if (!r.ok) throw new Error('http');
        return r.json();
      })
      .then(function (d) {
        const b = document.getElementById('statsBody');
        if (b) b.innerHTML = bodyHTML(d);
      })
      .catch(function (e) {
        const b = document.getElementById('statsBody');
        if (!b) return;
        if (e && e.message === 'key') { DR.render(); DR.toast('المفتاح مش مظبوط'); return; }
        b.innerHTML = '<div class="card empty big"><span class="e-ico">📡</span>' +
          '<b>مش قادر أجيب الأرقام</b><span>اتأكد إن النت شغال، وبعدين دوس تحديث.</span>' +
          '<button class="btn btn-primary" data-act="stats-reload">أعد المحاولة</button></div>';
      });
  }

  function kpi(v, label) {
    return '<div class="st-kpi"><b>' + num(v) + '</b><span>' + label + '</span></div>';
  }

  function chart(series) {
    let max = 0;
    series.forEach(function (p) { if (p.n > max) max = p.n; });
    const H = 92;
    const bars = series.map(function (p) {
      const h = max ? Math.max(p.n > 0 ? 3 : 0, Math.round(p.n / max * H)) : 0;
      const dayNum = String(p.d || '').slice(-2);
      return '<div class="st-b"><i style="height:' + h + 'px"></i><span>' + num(dayNum) + '</span></div>';
    }).join('');
    return '<div class="st-chart">' + bars + '</div>' +
      '<p class="tiny muted center">آخر ١٤ يوم · أعلى يوم: ' + num(max) + '</p>';
  }

  /* جدول صغير بعمودين أرقام: آخر ٧ أيام والإجمالي */
  function table(list, labelFn, empty) {
    if (!list || !list.length) return '<p class="tiny muted">' + empty + '</p>';
    let html = '<div class="st-thead"><span></span><span>٧ أيام</span><span>الإجمالي</span></div>';
    list.forEach(function (x) {
      html += '<div class="st-row"><span>' + esc(labelFn(x.id)) + '</span>' +
        '<b>' + num(x.week) + '</b><b>' + num(x.total) + '</b></div>';
    });
    return html;
  }

  const AR_MONTHS = ['يناير', 'فبراير', 'مارس', 'أبريل', 'مايو', 'يونيو', 'يوليو', 'أغسطس', 'سبتمبر', 'أكتوبر', 'نوفمبر', 'ديسمبر'];
  function arDate(iso) {
    const p = String(iso || '').split('-');
    if (p.length !== 3) return iso || '';
    return num(Number(p[2])) + ' ' + (AR_MONTHS[Number(p[1]) - 1] || '') + ' ' + num(p[0]);
  }

  function gradeName(id) {
    const g = DR.C.gradeById[id];
    return g ? g.name : id;
  }
  function subjectName(id) {
    const s = DR.C.subjectsById[id];
    if (!s) return id;
    const g = DR.C.gradeById[s.gradeId];
    return s.name + (g ? ' · ' + g.name : '');
  }

  function bodyHTML(d) {
    const o = d.opens || {};
    const dl = d.downloads || {};
    const now = new Date();
    const hh = String(now.getHours()).padStart(2, '0');
    const mm = String(now.getMinutes()).padStart(2, '0');

    let html = '<div class="st-kpis">' +
      kpi(o.today, 'فتحة النهاردة') + kpi(o.week, 'آخر ٧ أيام') + kpi(o.total, 'الإجمالي') +
      '</div>';

    html += '<div class="card block" style="margin-top:10px">' +
      '<div class="block-h"><span class="bh-ico">👀</span><b>فتحات الموقع والتطبيق</b></div>' +
      '<div class="row-between"><span>ويب (الموقع)</span><b>' + num((o.web || {}).total) + '</b></div>' +
      '<div class="row-between"><span>تطبيق الأندرويد</span><b>' + num((o.apk || {}).total) + '</b></div>' +
      chart(d.series || []) +
      '</div>';

    html += '<div class="card block">' +
      '<div class="block-h"><span class="bh-ico">📥</span><b>تحميل التطبيق</b></div>' +
      '<div class="st-kpis">' + kpi(dl.today, 'النهاردة') + kpi(dl.week, 'آخر ٧ أيام') + kpi(dl.total, 'الإجمالي') + '</div>' +
      table((dl.versions || []).map(function (v) { return { id: v.v, week: v.week, total: v.total }; }),
        function (id) { return id; }, 'لسه مفيش تحميل من الموقع.') +
      '</div>';

    html += '<div class="card block">' +
      '<div class="block-h"><span class="bh-ico">🎓</span><b>الصفوف</b></div>' +
      table(d.grades, gradeName, 'لسه مفيش صفوف اتفتحت.') + '</div>';

    html += '<div class="card block">' +
      '<div class="block-h"><span class="bh-ico">📚</span><b>المواد</b></div>' +
      table((d.subjects || []).slice(0, 15), subjectName, 'لسه مفيش مواد اتفتحت.') + '</div>';

    html += '<p class="tiny muted center">النهاردة ' + arDate(d.today) + ' بتوقيت القاهرة · آخر تحديث ' +
      '<bdi dir="ltr">' + hh + ':' + mm + '</bdi></p>';

    return html;
  }

})();
