/* ============================================================
   شاشة «التقييمات» — كتب الأداءات والتقييمات الرسمية + التقييمات الأسبوعية.
   الملفات نفسها مش في الريبو: مرفوعة كـassets على GitHub Releases.
   الشاشة دي بتظهر جوه التطبيق بس (boot.js بيقفل المحتوى على الويب).
   ============================================================ */
(function () {
  'use strict';
  const DR = window.DR;
  const esc = DR.esc;

  const A = { data: null, err: null, loading: false };
  DR.assess = A;

  function src() {
    const b = (window.CURRICULUM && window.CURRICULUM.contentBase) || 'content/';
    return b.replace(/\/?$/, '/') + 'assessments/index.json';
  }

  A.load = function () {
    if (A.data) return Promise.resolve(A.data);
    if (A.loading) return A.pending;
    A.loading = true;
    A.pending = fetch(src(), { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (j) { A.data = j; A.loading = false; A.err = null; return j; })
      .catch(function (e) { A.loading = false; A.err = e; throw e; });
    return A.pending;
  };

  const online = function () { return navigator.onLine !== false; };

  const GRADES = [
    { id: 'sec2bac', name: 'الثاني الثانوي — بكالوريا' },
    { id: 'sec2', name: 'الثاني الثانوي' },
    { id: 'sec1', name: 'الأول الثانوي' }
  ];

  function kb(n) {
    if (!n) return '';
    return n > 1048576 ? (n / 1048576).toFixed(1) + ' ميجا' : Math.round(n / 1024) + ' ك.ب';
  }

  function offlineBox() {
    return '<div class="card empty big" style="margin:0 0 12px">' +
      '<span class="e-ico">📡</span><b>مفيش نت دلوقتي</b>' +
      '<span>الملفات بتتحمّل من النت. وصّل النت وجرّب تاني — الشاشة دي محفوظة على الجهاز.</span>' +
      '</div>';
  }

  function head(title, sub, back) {
    return DR.topbar({ title: title, sub: sub || '', back: back !== false });
  }

  DR.screens.assessments = function (arg) {
    const parts = String(arg || '').split('/').filter(Boolean);
    const gid = parts[0] || '';
    let sKey = parts.slice(1).join('/');
    try { sKey = decodeURIComponent(sKey); } catch (e) { /* سيبه زي ما هو */ }

    if (A.err) {
      return '<div class="screen">' + head('التقييمات', 'كتب وزارة التربية والتعليم') +
        '<div class="pad"><div class="card empty big"><span class="e-ico">⚠️</span><b>مش قادر أفتح قائمة الملفات</b>' +
        '<span>الملف اللي فيه القائمة مش موجود على الجهاز. اتأكد إن البرنامج محدّث.</span></div></div></div>';
    }
    if (!A.data) {
      A.load().then(function () { DR.render(); }).catch(function () { DR.render(); });
      return '<div class="screen">' + head('التقييمات', 'كتب وزارة التربية والتعليم') +
        '<div class="pad"><div class="boot" style="min-height:40vh"><div class="boot-spin"></div><p>بجيب القائمة…</p></div></div></div>';
    }

    const items = A.data.items || [];

    /* ---------- قائمة الصفوف ---------- */
    if (!gid) {
      let html = '<div class="screen">' + head('التقييمات', 'كتب الأداءات والتقييمات الرسمية — وزارة التربية والتعليم') +
        '<div class="pad">' + (online() ? '' : offlineBox()) +
        '<p class="lead">الكتب والتقييمات الأسبوعية اللي نزّلتها الوزارة للترم الأول. التحميل محتاج نت، وبعد ما ينزل الملف بيفتح من غير نت.</p>';
      GRADES.forEach(function (g) {
        const n = items.filter(function (i) { return i.grade === g.id; }).length;
        if (!n) return;
        const books = items.filter(function (i) { return i.grade === g.id && i.kind === 'book'; }).length;
        const wk = n - books;
        html += '<a class="card" href="#/assessments/' + g.id + '" style="display:flex;align-items:center;gap:14px;padding:16px 18px;margin-bottom:12px;text-decoration:none">' +
          '<span class="lr-ico" style="flex:0 0 42px;width:42px;height:42px;display:flex;align-items:center;justify-content:center;border-radius:50%;background:linear-gradient(160deg,#57A9EE,#2E86DE);color:#fff;font-size:19px">📘</span>' +
          '<span style="flex:1 1 auto"><b style="display:block;font-size:17px;color:var(--ink)">' + esc(g.name) + '</b>' +
          '<span class="tiny muted">' + DR.arNum(n) + ' ملف' +
          (books ? ' · ' + DR.arNum(books) + ' كتاب' : '') + (wk ? ' · ' + DR.arNum(wk) + ' تقييم أسبوعي' : '') + '</span></span>' +
          '<span style="color:#9aa6b8">‹</span></a>';
      });
      return html + '</div></div>';
    }

    const gName = (GRADES.filter(function (g) { return g.id === gid; })[0] || {}).name || '';
    const gItems = items.filter(function (i) { return i.grade === gid; });

    /* ---------- مواد الصف ---------- */
    if (!sKey) {
      const subs = [];
      gItems.forEach(function (i) {
        const k = i.kind + '|' + i.subject;
        let s = subs.filter(function (x) { return x.key === k; })[0];
        if (!s) { s = { key: k, subject: i.subject, kind: i.kind, n: 0 }; subs.push(s); }
        s.n++;
      });
      subs.sort(function (a, b) { return a.kind === b.kind ? a.subject.localeCompare(b.subject, 'ar') : (a.kind === 'book' ? -1 : 1); });
      let html = '<div class="screen">' + head(gName, 'اختار المادة') + '<div class="pad">' + (online() ? '' : offlineBox());
      subs.forEach(function (s) {
        html += '<a class="card lesson-row" href="#/assessments/' + gid + '/' + encodeURIComponent(s.key) + '" style="text-decoration:none;margin-bottom:10px">' +
          '<span class="lr-ico" style="background:' + (s.kind === 'book' ? 'linear-gradient(160deg,#FF9A6B,#FF7A45)' : 'linear-gradient(160deg,#57A9EE,#2E86DE)') + ';color:#fff">' +
          (s.kind === 'book' ? '📕' : '📝') + '</span>' +
          '<span class="lr-t"><b class="lr-title">' + esc(s.subject) + '</b>' +
          '<span class="tiny muted">' + (s.kind === 'book' ? 'كتاب التقييمات' : 'تقييمات أسبوعية') + ' · ' + DR.arNum(s.n) + ' ملف</span></span></a>';
      });
      return html + '</div></div>';
    }

    /* ---------- ملفات المادة ---------- */
    const list = gItems.filter(function (i) { return (i.kind + '|' + i.subject) === sKey; });
    const subj = (list[0] || {}).subject || '';
    const can = online();
    let html = '<div class="screen">' + head(subj, gName + ' · الترم ' + DR.arNum(1)) + '<div class="pad">' + (can ? '' : offlineBox());
    if (list[0] && list[0].kind === 'book') {
      html += '<p class="lead">الكتاب الرسمي كامل — اضغط «حمّل» وينزل على الجهاز.</p>';
    } else {
      html += '<p class="lead">كل أسبوع في ملفه. نزّل اللي محتاجه.</p>';
    }
    list.sort(function (a, b) { return (a.week || 0) - (b.week || 0); });
    list.forEach(function (i) {
      const meta = [];
      if (i.week) meta.push('الأسبوع ' + DR.arNum(i.week));
      if (i.pages) meta.push(DR.arNum(i.pages) + ' صفحة');
      if (i.size) meta.push(kb(i.size));
      html += '<div class="card" style="padding:14px 16px;margin-bottom:10px">' +
        '<b style="display:block;font-size:15px;color:var(--ink);margin-bottom:4px">' + esc(i.title) + '</b>' +
        '<span class="tiny muted">' + esc(meta.join(' · ')) + '</span>' +
        (can
          ? '<a class="btn btn-primary" style="display:block;text-align:center;margin-top:12px;text-decoration:none" href="' + esc(i.url) + '" download rel="noopener noreferrer">حمّل الملف</a>'
          : '<button class="btn btn-ghost" style="display:block;width:100%;margin-top:12px" disabled>محتاج نت للتحميل</button>') +
        '</div>';
    });
    return html + '</div></div>';
  };

  /* كارت دخول للشاشة في صفحة الصفوف */
  DR.after.grades = function () {
    const app = DR.app;
    if (!app || app.querySelector('[data-assess-entry]')) return;
    const pad = app.querySelector('.pad');
    if (!pad) return;
    const a = document.createElement('a');
    a.setAttribute('data-assess-entry', '1');
    a.className = 'dl-strip';
    a.href = '#/assessments';
    a.style.marginTop = '14px';
    a.textContent = '📘 كتب التقييمات الرسمية — حمّلها من هنا';
    const lead = pad.querySelector('.lead');
    if (lead && lead.parentNode) lead.parentNode.insertBefore(a, lead);
    else pad.appendChild(a);
  };
})();
