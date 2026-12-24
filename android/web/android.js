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
    '.dl-offer .no{background:rgba(255,255,255,.15);color:#fff}',
    '#dl-welcome .err{margin-top:6px;font-size:13px;color:#b91c1c}',
    '#dl-welcome .hint{margin-top:6px;font-size:12px;color:#6b7280}',
    '#upd-card{position:fixed;bottom:14px;left:12px;right:12px;background:#111827;color:#fff;border-radius:16px;padding:14px;font-size:14px;z-index:9999;direction:rtl;box-shadow:0 10px 30px rgba(0,0,0,.35)}',
    '#upd-card b{display:block;font-size:15px;margin-bottom:4px}',
    '#upd-card p{margin:0 0 10px;font-size:13px;opacity:.85;line-height:1.6}',
    '#upd-card .row{display:flex;gap:8px}',
    '#upd-card button{flex:1 1 0;border:0;border-radius:12px;padding:11px;font-family:inherit;font-size:14px}',
    '#upd-card .go{background:#4f46e5;color:#fff}',
    '#upd-card .later{background:rgba(255,255,255,.16);color:#fff}'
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

  /* ---------------- الاسم والرقم ---------------- */
  // بيقبل 01xxxxxxxxx و +20xxxxxxxxxx و +<كود الدولة><الرقم>
  function normPhone(raw) {
    var s = String(raw == null ? '' : raw).replace(/[\s\-()\u200e\u200f]/g, '');
    if (!s) return '';
    if (s.indexOf('00') === 0) s = '+' + s.slice(2);
    if (/^01\d{9}$/.test(s)) return s;
    if (/^\+?20\d{10}$/.test(s)) return '+' + s.replace(/^\+/, '');
    if (/^\+\d{7,15}$/.test(s)) return s;
    return '';
  }

  function showErr(msg) {
    var e = document.getElementById('dl-err');
    if (!e) return;
    e.style.display = 'block';
    e.textContent = msg;
  }

  var welcomeChoice = null;

  function updateStart() {
    var btn = document.getElementById('dl-start');
    if (!btn) return;
    var nameEl = document.getElementById('dl-name');
    var phoneEl = document.getElementById('dl-phone');
    var name = nameEl ? String(nameEl.value || '').trim() : '';
    var phoneOk = phoneEl ? !!normPhone(phoneEl.value) : false;
    var ok = !!welcomeChoice && name.length >= 2 && phoneOk && !spaceBlocked;
    btn.disabled = !ok;
    if (ok) {
      var e = document.getElementById('dl-err');
      if (e) e.style.display = 'none';
    }
    return ok;
  }

  /* ---------------- شاشة أول تشغيل ---------------- */
  function showWelcome(edit) {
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
      '<input id="dl-name" type="text" maxlength="40" placeholder="اكتب اسمك" autocomplete="off">' +
      '<label for="dl-phone" style="margin-top:14px">رقم التليفون</label>' +
      '<input id="dl-phone" type="tel" inputmode="tel" maxlength="20" placeholder="01xxxxxxxxx" autocomplete="off">' +
      '<div class="hint">مثال: 01012345678 أو ‎+201012345678 — بيتحفظ على تليفونك بس ومش بيتبعت لأي سيرفر.</div>' +
      '<div class="err" id="dl-err" style="display:none"></div>' +
      '<label style="margin-top:16px">صفّك</label>' +
      '<div class="grades" id="dl-grades"><span class="tiny muted">بنحمّل الصفوف…</span></div>' +
      '<button class="start" id="dl-start" type="button" disabled>يلا نبدأ</button>' +
      '<div class="msg" id="dl-msg" style="display:none"></div>' +
      '<div class="warn" id="dl-warn"></div>' +
      '</div>';
    document.body.appendChild(box);

    var editing = !!(edit && profile && profile.key);
    if (editing) {
      try {
        box.querySelector('.hero h1').textContent = 'بياناتك';
        box.querySelector('.hero p').textContent = 'تقدر تغيّرها في أي وقت';
        document.getElementById('dl-start').textContent = 'حفظ';
        document.getElementById('dl-name').value = profile.name || '';
        document.getElementById('dl-phone').value = profile.phone || '';
      } catch (e) { }
    }

    var chosen = null;
    var spaceBlocked = false;
    welcomeChoice = null;
    ['dl-name', 'dl-phone'].forEach(function (id) {
      var f = document.getElementById(id);
      if (f) f.addEventListener('input', function () { updateStart(); });
    });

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
        if (g && editing && profile && g.key === profile.key) {
          chosen = g;
          welcomeChoice = g;
          b.classList.add('on');
        }
        if (!g) {
          b.addEventListener('click', function () {
            note('منهج ' + sg.name + ' لسه بيتجهّز — هينزل قريب.');
          });
        } else {
          b.addEventListener('click', function () {
            chosen = g;
            welcomeChoice = g;
            [].forEach.call(wrap.children, function (c) { c.classList.remove('on'); });
            b.classList.add('on');
            document.getElementById('dl-msg').style.display = 'none';
            checkSpace(g);
            updateStart();
          });
        }
        wrap.appendChild(b);
      });
      updateStart();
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
            spaceBlocked = true;
            updateStart();
          }
        });
    }

    document.getElementById('dl-start').addEventListener('click', function () {
      var name = (document.getElementById('dl-name').value || '').trim();
      var phone = normPhone(document.getElementById('dl-phone').value);
      if (name.length < 2) { showErr('اكتب اسمك — حرفين على الأقل.'); return; }
      if (!phone) { showErr('الرقم مش صح. اكتبه زي 01012345678 أو +201012345678.'); return; }
      var sameGrade = !!(editing && profile && chosen && profile.key === chosen.key);
      profile = {
        name: name, phone: phone,
        gradeName: chosen ? chosen.name : (profile ? profile.gradeName : ''),
        key: chosen ? chosen.key : (profile ? profile.key : ''),
        appId: chosen ? chosen.appId : (profile ? profile.appId : '')
      };
      writeJson(PROFILE_KEY, profile);
      try { if (window.Store && window.Store.setName) window.Store.setName(name); } catch (e) { }
      try { if (window.Store && window.Store.setParentPhone) window.Store.setParentPhone(phone); } catch (e) { }
      box.remove();
      if (sameGrade) {
        try { if (window.DR && window.DR.render) window.DR.render(); } catch (e) { }
        return;
      }
      openGrade(chosen);
      startDownload(chosen, chosen.key);
      sendStats(true);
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
      '<button class="btn btn-ghost wide" data-android="edit-profile" type="button">تغيير الاسم والرقم</button>' +
      '<button class="btn btn-ghost wide" data-android="change-grade" type="button">تغيير الصف</button>' +
      '<button class="btn btn-ghost wide" data-android="clear-content" type="button">امسح محتوى الصف</button>';
    app.appendChild(card);
    card.querySelector('[data-android="edit-profile"]').addEventListener('click', function () {
      showWelcome(true);
    });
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

  /* ---------------- عدّاد الأجهزة ----------------
     أرقام الجهاز بس: تاريخ أول فتح وآخر فتح، النسخة، الموبايل وإصدار أندرويد،
     عدد الفتحات، مصدر التثبيت، وعدد الامتحانات. مفيش اسم ولا رقم ولا أي حاجة
     عن الطالب. البلد/المدينة بيتحسبوا من الشبكة على السيرفر (مش GPS).
     fire-and-forget: مفيش شاشة بتستنى، ومفيش رسالة خطأ لو فشل. */
  var STATS_URL = String(window.__STATS_URL__ || '');
  var APP_VERSION = String(window.__APP_VERSION__ || '');
  var STATS_KEY = 'drosi.android.stats';
  var DEVICE_KEY = 'drosi.android.device';

  function deviceId() {
    var id = '';
    try { id = localStorage.getItem(DEVICE_KEY) || ''; } catch (e) { }
    if (id) return id;
    var rnd = '';
    try {
      var b = new Uint8Array(16);
      (window.crypto || window.msCrypto).getRandomValues(b);
      for (var i = 0; i < b.length; i++) rnd += ('0' + b[i].toString(16)).slice(-2);
    } catch (e) {
      rnd = String(Date.now()) + Math.random().toString(16).slice(2, 10);
    }
    try { localStorage.setItem(DEVICE_KEY, rnd); } catch (e) { }
    return rnd;
  }

  function examsSolved() {
    var n = 0;
    try {
      var d = (window.Store && window.Store.state && window.Store.state.daily) || {};
      Object.keys(d).forEach(function (k) { n += (d[k] && d[k].exams) || 0; });
    } catch (e) { }
    return n;
  }

  function statsState() {
    var st = readJson(STATS_KEY, null);
    if (!st || typeof st !== 'object') st = { first: 0, last: 0, opens: 0, sent: 0 };
    return st;
  }

  function statField(fn) {
    try {
      var b = bridge();
      return b && b[fn] ? String(b[fn]() || '') : '';
    } catch (e) { return ''; }
  }

  var sending = false;

  function sendStats(force) {
    if (!STATS_URL || sending) return;
    try { if (!navigator.onLine) return; } catch (e) { }
    var st = statsState();
    if (!force && st.sent && Date.now() - st.sent < 2 * 3600 * 1000) return;
    sending = true;
    var exams = examsSolved();
    var payload = {
      device: deviceId(),
      version: APP_VERSION,
      model: statField('deviceModel').slice(0, 60),
      android: statField('androidVersion').slice(0, 40),
      installer: statField('installer').slice(0, 60) || 'direct',
      opens: st.opens || 1,
      first: st.first || Date.now(),
      last: st.last || Date.now(),
      exams: exams,
      tookExam: exams > 0,
      paid: false
    };
    fetch(STATS_URL, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
      keepalive: true
    }).then(function (r) {
      sending = false;
      if (!r || !r.ok) return;
      var st2 = statsState();
      st2.sent = Date.now();
      writeJson(STATS_KEY, st2);
    }).catch(function () { sending = false; });
  }

  function trackOpen() {
    var st = statsState();
    var now = Date.now();
    if (!st.first) st.first = now;
    st.last = now;
    st.opens = (st.opens || 0) + 1;
    writeJson(STATS_KEY, st);
    sendStats(false);
  }

  /* ---------------- رسالة التحديث ----------------
     بتظهر في كل فتح لحد ما يحدّث، وزرار «بعدين» بيقفلها للفتحة دي بس. */
  var UPDATE_API = 'https://api.github.com/repos/menasafwataa/Lessons/releases/latest';
  var UPDATE_URL = 'https://github.com/menasafwataa/Lessons/releases/latest/download/app-release.apk';
  var updateDismissed = false;

  function verParts(v) {
    return String(v || '').replace(/^v/i, '').split(/[.\-+]/).map(function (x) { return parseInt(x, 10) || 0; });
  }

  function newerVersion(candidate, current) {
    var a = verParts(candidate), b = verParts(current);
    var n = Math.max(a.length, b.length);
    for (var i = 0; i < n; i++) {
      var x = a[i] || 0, y = b[i] || 0;
      if (x > y) return true;
      if (x < y) return false;
    }
    return false;
  }

  function checkUpdate() {
    if (updateDismissed || document.getElementById('upd-card')) return;
    try { if (!navigator.onLine) return; } catch (e) { }
    fetch(UPDATE_API, { cache: 'no-store' }).then(function (r) {
      return r.ok ? r.json() : null;
    }).then(function (j) {
      if (!j || !j.tag_name) return;
      var latest = String(j.tag_name).replace(/^v/i, '');
      if (!newerVersion(latest, APP_VERSION)) return;
      var line = '';
      try {
        var lines = String(j.body || '').split('\n');
        for (var i = 0; i < lines.length; i++) {
          var t = lines[i].replace(/^[-*#\s]+/, '').trim();
          if (t && t.indexOf('**') !== 0) { line = t.slice(0, 120); break; }
        }
      } catch (e) { }
      showUpdate(latest, line);
    }).catch(function () { });
  }

  function showUpdate(latest, note) {
    if (document.getElementById('upd-card') || updateDismissed) return;
    addCss();
    var box = el('div');
    box.id = 'upd-card';
    box.innerHTML = '<b>فيه نسخة جديدة من البرنامج (' + esc(latest) + ')</b>' +
      '<p>' + esc(note || 'حدّث عشان تلاقي آخر التعديلات.') + '</p>' +
      '<div class="row"><button class="go" type="button">حدّث</button>' +
      '<button class="later" type="button">بعدين</button></div>';
    box.querySelector('.later').addEventListener('click', function () {
      updateDismissed = true;
      box.remove();
    });
    box.querySelector('.go').addEventListener('click', function () {
      var btn = box.querySelector('.go');
      btn.textContent = 'بنزّل…';
      var ok = false;
      try {
        var b = bridge();
        if (b && b.installUpdate) { b.installUpdate(UPDATE_URL); ok = true; }
      } catch (e) { ok = false; }
      if (!ok) { try { location.href = UPDATE_URL; } catch (e) { } }
      setTimeout(function () { if (box.parentNode) box.remove(); }, 1500);
    });
    document.body.appendChild(box);
  }

  window.addEventListener('online', function () {
    sendStats(false);
    checkUpdate();
  });

  function boot() {
    addCss();
    trackOpen();
    setTimeout(checkUpdate, 2500);
    var tries = 0;
    var t = setInterval(function () {
      tries++;
      if (tries > 200) { clearInterval(t); return; }
      if (!window.DR || !window.CURRICULUM || !window.CURRICULUM.loaded) return;
      clearInterval(t);
      hookApp();
      setTimeout(checkFreshIndex, 1200);
      if (!profile || !profile.key) {
        showWelcome(false);
      } else if (!profile.phone) {
        showWelcome(true);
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
