/* ============================================================
   برنامج الطالب — طبقة الأندرويد
   - شاشة أول تشغيل: وجه البرنامج + الاسم + اختيار الصف
   - تحميل الصف كله أوتوماتيك في الخلفية (بيكمّل لو النت قطع)
   - سطر المساحة + مسح محتوى الصف + تغيير الصف في الإعدادات
   الملفات بتتحفظ على الجهاز عن طريق السيرفر المحلي جوه التطبيق.
   ============================================================ */
(function () {
  'use strict';
  if (!window.__ANDROID_APP__) return;

  var PROFILE_KEY = 'drosi.android.profile';
  var DL_KEY = 'drosi.android.dl';

  function readJson(k, d) { try { var v = localStorage.getItem(k); return v ? JSON.parse(v) : d; } catch (e) { return d; } }
  function writeJson(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch (e) { } }
  function el(tag, cls, html) { var n = document.createElement(tag); if (cls) n.className = cls; if (html != null) n.innerHTML = html; return n; }
  function esc(s) { return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; }); }
  function mb(n) { var m = (n || 0) / 1048576; return (m < 10 ? m.toFixed(1) : Math.round(m)) + ' ميجا'; }

  function bridge() { return window.AndroidApp || null; }
  function freeBytes() { try { return bridge() ? Number(bridge().freeBytes()) : 0; } catch (e) { return 0; } }
  function contentBytes() { try { return bridge() ? Number(bridge().contentBytes()) : 0; } catch (e) { return 0; } }

  var dlState = readJson(DL_KEY, {});
  var indexCache = null;
  var profile = readJson(PROFILE_KEY, null);

  var CSS = [
    '#dl-top{position:fixed;top:0;left:0;right:0;height:0;z-index:9990;pointer-events:none;direction:rtl}',
    '#dl-top .bar{height:4px;background:rgba(79,70,229,.15)}',
    '#dl-top .bar i{display:block;height:100%;width:0;background:#4f46e5;transition:width .3s}',
    '#dl-top .lbl{margin:4px 10px 0;display:inline-block;background:#4f46e5;color:#fff;font-size:11px;padding:4px 9px;border-radius:999px;box-shadow:0 2px 8px rgba(15,23,42,.2)}',
    '#dl-top.done .bar i{background:#16a34a}',
    '#dl-welcome{position:fixed;inset:0;background:#f5f6fc;z-index:9995;display:flex;flex-direction:column;direction:rtl;font-family:inherit;overflow:auto}',
    '#dl-welcome .hero{background:linear-gradient(160deg,#6366f1,#4338ca);padding:26px 20px 30px;text-align:center;color:#fff;border-radius:0 0 28px 28px}',
    '#dl-welcome .hero img{width:132px;height:132px;display:block;margin:0 auto 6px;animation:breathe 3.4s ease-in-out infinite}',
    '@keyframes breathe{0%,100%{transform:translateY(0) scale(1)}50%{transform:translateY(-5px) scale(1.03)}}',
    '#dl-welcome .hero h1{margin:6px 0 4px;font-size:21px}',
    '#dl-welcome .hero p{margin:0;font-size:13px;opacity:.9}',
    '#dl-welcome .body{padding:18px 18px 28px}',
    '#dl-welcome label{display:block;font-size:13px;color:#4b5563;margin:0 0 6px}',
    '#dl-welcome input{width:100%;box-sizing:border-box;padding:13px 14px;border-radius:14px;border:1px solid #d7dbf0;font-size:16px;font-family:inherit;background:#fff}',
    '#dl-welcome .grades{display:flex;flex-wrap:wrap;gap:8px;margin-top:8px}',
    '#dl-welcome .g{background:#fff;border:1px solid #d7dbf0;color:#374151;border-radius:999px;padding:9px 13px;font-size:13px;font-family:inherit}',
    '#dl-welcome .g.on{background:#4f46e5;border-color:#4f46e5;color:#fff}',
    '#dl-welcome .g.soon{opacity:.55}',
    '#dl-welcome .g i{font-style:normal;font-size:11px;background:#e5e7eb;color:#4b5563;border-radius:999px;padding:2px 7px;margin-inline-start:5px}',
    '#dl-welcome .msg{margin-top:10px;font-size:13px;color:#4338ca;background:#eef2ff;border-radius:10px;padding:9px 11px}',
    '#dl-welcome .start{width:100%;margin-top:18px;padding:15px;border:0;border-radius:16px;background:#4f46e5;color:#fff;font-size:17px;font-family:inherit;box-shadow:0 6px 18px rgba(79,70,229,.35)}',
    '#dl-welcome .start[disabled]{background:#a5b4fc;box-shadow:none}',
    '#dl-welcome .warn{margin-top:12px;font-size:13px;color:#b91c1c;line-height:1.6}',
    '.dl-offer{position:fixed;bottom:14px;left:12px;right:12px;background:#111827;color:#fff;border-radius:14px;padding:12px 14px;font-size:13px;z-index:9992;display:flex;gap:10px;align-items:center;direction:rtl;box-shadow:0 8px 24px rgba(0,0,0,.3)}',
    '.dl-offer span{flex:1 1 auto}',
    '.dl-offer button{border:0;border-radius:10px;padding:8px 12px;font-family:inherit;font-size:13px}',
    '.dl-offer .yes{background:#4f46e5;color:#fff}',
    '.dl-offer .no{background:rgba(255,255,255,.15);color:#fff}'
  ].join('');

  function addCss() { if (document.getElementById('dl-css')) return; var s = document.createElement('style'); s.id = 'dl-css'; s.textContent = CSS; document.head.appendChild(s); }

  /* ---------------- الفهرس ---------------- */
  function getIndex() {
    if (indexCache) return Promise.resolve(indexCache);
    return fetch('content/index.json', { cache: 'no-cache' }).then(function (r) { return r.json(); })
      .then(function (j) { indexCache = j; return j; });
  }

  function gradesOf(idx) {
    var c = (idx.countries || [])[0] || {};
    var out = [];
    (c.grades || []).forEach(function (g) {
      var file = null;
      (g.subjects || []).forEach(function (s) { (s.terms || []).forEach(function (t) { if (!file && t.file) file = t.file; }); });
      if (!file) return;
      out.push({ name: g.name, key: file.split('/').slice(0, 2).join('/'), subjects: g.subjects || [], appId: appGradeId(g.name) });
    });
    return out;
  }

  function appGradeId(name) {
    try { if (window.CURRICULUM && window.CURRICULUM.gradeIdFromName) return window.CURRICULUM.gradeIdFromName(name); } catch (e) { }
    return '';
  }

  /* ---------------- شريط التقدم ---------------- */
  function bar(text, pct, done) {
    addCss();
    var box = document.getElementById('dl-top');
    if (!box) {
      box = el('div'); box.id = 'dl-top';
      box.innerHTML = '<div class="bar"><i></i></div><div class="lbl"></div>';
      document.body.appendChild(box);
    }
    box.classList.toggle('done', !!done);
    box.querySelector('i').style.width = Math.max(0, Math.min(100, pct || 0)) + '%';
    box.querySelector('.lbl').textContent = text || '';
  }
  function hideBar() {
    var box = document.getElementById('dl-top');
    if (box) setTimeout(function () { box.remove(); }, 2500);
  }

  /* ---------------- تحميل الصف ---------------- */
  var working = false;

  function rec(key) {
    if (!dlState[key]) dlState[key] = { termFiles: null, ti: 0, pending: [], seen: {}, done: 0, total: 0, bytes: 0, finished: false };
    return dlState[key];
  }
  var lastSave = 0;
  function saveDl() {
    // بنحفظ من غير خريطة seen (بتكبر مع كل ملف) — بنعيد بناءها من pending عند الاستكمال
    var copy = {};
    Object.keys(dlState).forEach(function (k) {
      var r = dlState[k] || {};
      copy[k] = {
        termFiles: r.termFiles, ti: r.ti, pending: r.pending || [],
        done: r.done || 0, total: r.total || 0, bytes: r.bytes || 0, finished: !!r.finished
      };
    });
    writeJson(DL_KEY, copy);
  }
  function saveDlThrottled() {
    var now = Date.now();
    if (now - lastSave < 1500) return;
    lastSave = now;
    saveDl();
  }

  function push(r, path, optional) {
    if (!path || r.seen[path]) return;
    r.seen[path] = optional ? 2 : 1;
    r.pending.push({ p: path, o: !!optional });
  }

  function collectImages(node, out) {
    if (!node) return;
    if (Array.isArray(node)) { node.forEach(function (v) { collectImages(v, out); }); return; }
    if (typeof node !== 'object') return;
    Object.keys(node).forEach(function (k) {
      var v = node[k];
      if (k === 'image' && typeof v === 'string' && v) out[v] = 1;
      else collectImages(v, out);
    });
  }

  function termFilesOf(grade) {
    var out = [];
    (grade.subjects || []).forEach(function (s) { (s.terms || []).forEach(function (t) { if (t.file) out.push(t.file); }); });
    return out;
  }

  function fetchBuf(path) {
    return fetch('content/' + path, { cache: 'no-cache' }).then(function (r) {
      if (r.status === 404) return null;
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.arrayBuffer();
    });
  }

  function startDownload(grade, key) {
    if (working) return;
    working = true;
    var r = rec(key);
    // لو راجعين لتحميل ناقص، بنعيد بناء seen من الطابور عشان مفيش تكرار
    if (!r.seen) r.seen = {};
    (r.pending || []).forEach(function (it) { r.seen[it.p] = it.o ? 2 : 1; });
    if (!r.termFiles) r.termFiles = termFilesOf(grade);
    var retries = 0;

    function step() {
      if (r.finished) { working = false; return; }
      if (r.pending.length === 0) {
        if (r.ti >= r.termFiles.length) {
          r.finished = true; saveDl();
          bar('خلص تحميل ' + grade.name + ' ✓', 100, true);
          hideBar(); working = false;
          refreshAfterDownload();
          return;
        }
        var tf = r.termFiles[r.ti++];
        push(r, tf, false);
        push(r, tf.replace(/\.json$/, '/past-exams.json'), true);
        fetchBuf(tf).then(function (buf) {
          if (buf) {
            try {
              var j = JSON.parse(new TextDecoder('utf-8').decode(buf));
              var term = j.term || j;
              (term.units || []).forEach(function (u) {
                (u.lessons || []).forEach(function (l) {
                  if (!l || !l.file || l.content_ready === false) return;
                  push(r, l.file, false);
                  push(r, String(l.file).replace(/\.json$/, '-extra.json'), true);
                });
              });
            } catch (e) { }
          }
          r.total = Math.max(r.total, r.done + r.pending.length);
          saveDl();
          setTimeout(step, 0);
        }).catch(function () {
          r.ti--;
          retry();
        });
        return;
      }

      var item = r.pending[0];
      fetchBuf(item.p).then(function (buf) {
        r.pending.shift();
        retries = 0;
        if (buf) {
          r.bytes += buf.byteLength;
          r.done++;
          // مبنعملهوش parse لكل ملف هنا: الفتح بيجيب الملف من الكاش المحلي
          // وبيحمّل صوره وقت الحاجة، فالتنزيل ما بيقفلش الواجهة.
        }
        r.total = Math.max(r.total, r.done + r.pending.length);
        saveDlThrottled();
        var pct = r.total ? Math.round(r.done * 100 / r.total) : 0;
        bar('بنزّل منهجك — ' + pct + '% · ' + mb(r.bytes), pct, false);
        setTimeout(step, 0);
      }).catch(function () {
        if (item.o) { r.pending.shift(); setTimeout(step, 0); return; }
        retry();
      });
    }

    function retry() {
      retries++;
      saveDl();
      bar('مستني النت يرجعلنا نكمّل التحميل…', 0, false);
      setTimeout(step, Math.min(30000, 4000 * retries));
    }

    window.addEventListener('online', function () { if (working) setTimeout(step, 500); });
    bar('بنزّل منهجك…', 0, false);
    step();
  }

  // بعد التنزيل: بنقرا الفهرس من جديد ونرسم، عشان المنهج يبقى جاهز
  // من غير ما المستخدم يقفل البرنامج ويفتحه.
  function refreshAfterDownload() {
    try {
      if (window.CURRICULUM && window.CURRICULUM.load) {
        Promise.resolve(window.CURRICULUM.load()).then(function () {
          try { if (window.DR && window.DR.render) window.DR.render(); } catch (e) { }
        }).catch(function () { });
      }
    } catch (e) { }
  }

  /* ---------------- شاشة أول تشغيل ---------------- */
  function showWelcome() {
    if (document.getElementById('dl-welcome')) return;
    addCss();
    var box = el('div'); box.id = 'dl-welcome';
    box.innerHTML =
      '<div class="hero">' +
      '<img src="mascot.png" alt="">' +
      '<h1>أهلاً بيك في الطالب الناجح</h1>' +
      '<p>من كي جي ١ لتالتة إعدادي — ذاكر من غير نت</p>' +
      '</div>' +
      '<div class="body">' +
      '<label for="dl-name">اسمك</label>' +
      '<input id="dl-name" type="text" placeholder="اكتب اسمك" autocomplete="off">' +
      '<label style="margin-top:16px">صفّك</label>' +
      '<div class="grades" id="dl-grades"><span class="tiny muted">بنحمّل الصفوف…</span></div>' +
      '<button class="start" id="dl-start" type="button" disabled>يلا نبدأ</button>' +
      '<div class="msg" id="dl-msg" style="display:none"></div>' +
      '<div class="warn" id="dl-warn"></div>' +
      '</div>';
    document.body.appendChild(box);

    var chosen = null;

    function note(text) {
      var m = document.getElementById('dl-msg');
      m.style.display = 'block';
      m.textContent = text;
    }

    getIndex().then(function (idx) {
      var withContent = {};
      gradesOf(idx).forEach(function (g) { if (g.appId) withContent[g.appId] = g; });
      // كل الصفوف بتظهر — اللي لسه محتواه مش نازل عليه علامة «قريبًا»
      var list = (window.STRUCTURE && window.STRUCTURE.GRADES) || [];
      if (!list.length) list = gradesOf(idx).map(function (g) { return { id: g.appId, name: g.name }; });
      var wrap = document.getElementById('dl-grades');
      wrap.innerHTML = '';
      list.forEach(function (sg) {
        var g = withContent[sg.id];
        var b = el('button', 'g' + (g ? '' : ' soon'), esc(sg.name) + (g ? '' : ' <i>قريبًا</i>'));
        b.type = 'button';
        if (!g) {
          b.addEventListener('click', function () {
            note('منهج ' + sg.name + ' لسه بيتجهّز — هينزل قريب.');
          });
        } else {
          b.addEventListener('click', function () {
            chosen = g;
            [].forEach.call(wrap.children, function (c) { c.classList.remove('on'); });
            b.classList.add('on');
            document.getElementById('dl-start').disabled = false;
            document.getElementById('dl-msg').style.display = 'none';
            checkSpace(g);
          });
        }
        wrap.appendChild(b);
      });
    }).catch(function () {
      document.getElementById('dl-grades').textContent = 'مش قادر أقرا المحتوى — اتأكد من النت أول مرة';
    });

    function checkSpace(g) {
      var warn = document.getElementById('dl-warn');
      warn.textContent = '';
      if (!bridge()) return;
      fetch('content/sizes.json').then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; })
        .then(function (sizes) {
          var need = (sizes[g.key] && sizes[g.key].bytes) || 0;
          var free = freeBytes();
          if (need && free && free < need + 80 * 1048576) {
            warn.textContent = 'مساحة التليفون مش كفاية: محتاج ' + mb(need) + ' فاضلة ومفيش غير ' + mb(free) + '.';
            document.getElementById('dl-start').disabled = true;
          }
        });
    }

    document.getElementById('dl-start').addEventListener('click', function () {
      var name = (document.getElementById('dl-name').value || '').trim();
      profile = { name: name, gradeName: chosen.name, key: chosen.key, appId: chosen.appId };
      writeJson(PROFILE_KEY, profile);
      try { if (window.Store && window.Store.setName) window.Store.setName(name); } catch (e) { }
      box.remove();
      openGrade(chosen);
      startDownload(chosen, chosen.key);
    });
  }

  function openGrade(g) {
    try {
      if (window.Store && window.Store.setGrade && g.appId) window.Store.setGrade(g.appId);
      if (window.DR && window.DR.go) window.DR.go('/home');
    } catch (e) { }
  }

  /* ---------------- عرض تحميل صف تاني ---------------- */
  function offerDownload(grade) {
    if (!grade || document.querySelector('.dl-offer')) return;
    var key = grade.key;
    var r = dlState[key];
    if (r && r.finished) return;
    var box = el('div', 'dl-offer');
    box.innerHTML = '<span>صف ' + esc(grade.name) + ' مش محمّل — تحمّله؟</span>' +
      '<button class="no" type="button">بعدين</button><button class="yes" type="button">تحميل</button>';
    box.querySelector('.no').addEventListener('click', function () { box.remove(); });
    box.querySelector('.yes').addEventListener('click', function () { box.remove(); startDownload(grade, key); });
    document.body.appendChild(box);
    setTimeout(function () { if (box.parentNode) box.remove(); }, 15000);
  }

  /* ---------------- الإعدادات ---------------- */
  function gradeNameOf(key) {
    var names = { 'eg/kg1': 'كي جي ١', 'eg/kg2': 'كي جي ٢', 'eg/p1': 'أولى ابتدائي', 'eg/p2': 'تانية ابتدائي',
      'eg/p3': 'تالتة ابتدائي', 'eg/p4': 'رابعة ابتدائي', 'eg/p5': 'خامسة ابتدائي', 'eg/p6': 'سادسة ابتدائي',
      'eg/prep1': 'أولى إعدادي', 'eg/prep2': 'تانية إعدادي', 'eg/prep3': 'تالتة إعدادي' };
    return names[key] || key;
  }

  function injectSettings() {
    var app = document.getElementById('app');
    if (!app || document.getElementById('android-settings')) return;
    var card = el('div', 'card block');
    card.id = 'android-settings';
    var rows = '';
    Object.keys(dlState).forEach(function (k) {
      if (!dlState[k] || !dlState[k].bytes) return;
      rows += '<div style="display:flex;justify-content:space-between;font-size:13px;color:#4b5563;padding:3px 0">' +
        '<span>' + esc(gradeNameOf(k)) + '</span><span>' + mb(dlState[k].bytes) + '</span></div>';
    });
    card.innerHTML =
      '<div class="block-h"><span class="bh-ico">💾</span><b>المساحة على الجهاز</b></div>' +
      '<p class="block-p">المستخدم: ' + mb(contentBytes()) + '</p>' + rows +
      '<button class="btn btn-ghost wide" data-android="change-grade" type="button">تغيير الصف</button>' +
      '<button class="btn btn-ghost wide" data-android="clear-content" type="button">امسح محتوى الصف</button>';
    app.appendChild(card);
    card.querySelector('[data-android="change-grade"]').addEventListener('click', function () {
      if (window.DR && window.DR.go) window.DR.go('/grades');
    });
    card.querySelector('[data-android="clear-content"]').addEventListener('click', function () {
      if (!confirm('تمسح المحتوى اللي متحمّل على الجهاز؟')) return;
      try { if (bridge()) bridge().clearContent(''); } catch (e) { }
      dlState = {};
      saveDl();
      card.remove();
      if (window.DR && window.DR.render) window.DR.render();
      setTimeout(injectSettings, 300);
    });
  }

  /* ---------------- ربط الشاشات ---------------- */
  function afterRender() {
    if (document.body.getAttribute('data-screen') === 'settings') injectSettings();
  }

  function hookApp() {
    if (!window.DR) return;
    var oldAfter = window.DR.after || {};
    var wrapped = {};
    Object.keys(oldAfter).forEach(function (k) {
      wrapped[k] = function (arg) { try { oldAfter[k](arg); } catch (e) { } afterRender(); };
    });
    if (!wrapped.settings) wrapped.settings = function () { afterRender(); };
    window.DR.after = wrapped;
  }

  /* ---------------- فحص الفهرس الجديد في الخلفية ---------------- */
  // الشاشة بتفتح فورًا من النسخة المحلية، وبعدها بنسأل الموقع لو عنده نسخة أحدث.
  // لو فيه أحدث، بنحفظها ونعمل reload مرة واحدة — من غير أي شاشة تستنى النت.
  var INDEX_KEY = 'drosi.index.v5';
  function totalLessons(idx) {
    var n = 0;
    try {
      (idx.countries || []).forEach(function (c) {
        (c.grades || []).forEach(function (g) { n += (g.stats && g.stats.lessons) || 0; });
      });
    } catch (e) { }
    return n;
  }
  function checkFreshIndex() {
    fetch('content/index.json?fresh=1', { cache: 'no-store' }).then(function (r) {
      return r.ok ? r.json() : null;
    }).then(function (fresh) {
      if (!fresh) return;
      var cur = readJson(INDEX_KEY, null);
      var nFresh = totalLessons(fresh);
      var nCur = cur ? totalLessons(cur) : 0;
      if (cur && nFresh < nCur) return;                       // مفيش رجوع لنسخة أقدم
      if (cur && nFresh === nCur && String(fresh.generated_at || '') <= String(cur.generated_at || '')) return;
      writeJson(INDEX_KEY, fresh);
      var last = 0;
      try { last = Number(sessionStorage.getItem('drosi.index.reloadAt') || 0); } catch (e) { }
      if (last && Date.now() - last < 20000) return;          // حماية من دورات reload
      try { sessionStorage.setItem('drosi.index.reloadAt', String(Date.now())); } catch (e) { }
      location.reload();
    }).catch(function () { });
  }

  function boot() {
    addCss();
    var tries = 0;
    var t = setInterval(function () {
      tries++;
      if (tries > 200) { clearInterval(t); return; }
      if (!window.DR || !window.CURRICULUM || !window.CURRICULUM.loaded) return;
      clearInterval(t);
      hookApp();
      setTimeout(checkFreshIndex, 1200);
      if (!profile || !profile.key) {
        showWelcome();
      } else {
        getIndex().then(function (idx) {
          var g = gradesOf(idx).filter(function (x) { return x.key === profile.key; })[0];
          if (g && (!dlState[g.key] || !dlState[g.key].finished)) startDownload(g, g.key);
        }).catch(function () { });
      }
    }, 150);
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();
})();
