/* ============================================================
   تحميل المحتوى أوفلاين — نسخة الأندرويد
   البرنامج نفسه بينزّل الترم والدرس وقت ما الطالب يفتحهم.
   الزيادة هنا: شاشة واحدة الطالب يختار فيها المادة ويحمّلها كلها
   مرة واحدة (كل الدروس + الصور) وهي اللي بتشتغل من غير نت.
   الملفات بتتحفظ على الجهاز عن طريق السيرفر المحلي جوه التطبيق.
   ============================================================ */
(function () {
  'use strict';
  if (!window.__ANDROID_APP__) return;

  var state = { open: false, index: null, gradeIdx: 0, busy: false, cancel: false, grades: [] };

  var CSS = [
    '#dl-fab{position:fixed;left:12px;bottom:16px;width:46px;height:46px;border-radius:23px;',
    'background:#4f46e5;color:#fff;font-size:20px;line-height:46px;text-align:center;border:0;',
    'box-shadow:0 4px 14px rgba(15,23,42,.3);z-index:9990;opacity:.92;padding:0;cursor:pointer}',
    '#dl-fab:active{transform:scale(.95)}',
    '#dl-panel{position:fixed;inset:0;background:#f7f8fd;z-index:9995;display:flex;flex-direction:column;',
    'direction:rtl;font-family:inherit;color:#111827}',
    '#dl-panel .dl-head{background:#4f46e5;color:#fff;padding:14px 16px;display:flex;align-items:center;gap:10px;flex:0 0 auto}',
    '#dl-panel .dl-head b{font-size:17px;flex:1 1 auto}',
    '#dl-panel .dl-head button{background:rgba(255,255,255,.18);color:#fff;border:0;border-radius:10px;padding:7px 12px;font-size:14px;font-family:inherit}',
    '#dl-body{flex:1 1 auto;overflow:auto;padding:12px 14px 28px}',
    '.dl-note{background:#eef2ff;color:#3730a3;border-radius:12px;padding:10px 12px;font-size:13px;line-height:1.7;margin-bottom:12px}',
    '.dl-size{font-size:13px;color:#4b5563;margin-bottom:10px}',
    '.dl-chips{display:flex;flex-wrap:wrap;gap:8px;margin-bottom:14px}',
    '.dl-chip{background:#fff;border:1px solid #c7d2fe;color:#3730a3;border-radius:999px;padding:8px 13px;font-size:13px;font-family:inherit}',
    '.dl-chip.on{background:#4f46e5;border-color:#4f46e5;color:#fff}',
    '.dl-sub{background:#fff;border-radius:14px;padding:12px 14px;margin-bottom:10px;display:flex;align-items:center;gap:10px;box-shadow:0 1px 3px rgba(15,23,42,.07)}',
    '.dl-sub .nm{flex:1 1 auto;font-size:15px}',
    '.dl-sub .st{font-size:12px;color:#6b7280;margin-top:3px}',
    '.dl-sub button{background:#4f46e5;color:#fff;border:0;border-radius:10px;padding:9px 15px;font-size:14px;font-family:inherit}',
    '.dl-sub button[disabled]{background:#a5b4fc}',
    '.dl-bar{height:8px;border-radius:4px;background:#e5e7eb;overflow:hidden;margin-top:10px}',
    '.dl-bar i{display:block;height:100%;width:0;background:#4f46e5;transition:width .2s}',
    '.dl-progress{background:#fff;border-radius:14px;padding:12px 14px;margin-bottom:12px;font-size:14px;box-shadow:0 1px 3px rgba(15,23,42,.07)}',
    '.dl-err{color:#b91c1c}'
  ].join('');

  function el(tag, cls, html) {
    var n = document.createElement(tag);
    if (cls) n.className = cls;
    if (html != null) n.innerHTML = html;
    return n;
  }

  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function fmtBytes(n) {
    if (!n) return '0 ميجا';
    var mb = n / (1024 * 1024);
    if (mb < 1) return (n / 1024).toFixed(0) + ' كيلو';
    return mb.toFixed(mb < 10 ? 1 : 0) + ' ميجا';
  }

  function mount() {
    if (document.getElementById('dl-fab')) return;
    var st = document.createElement('style');
    st.textContent = CSS;
    document.head.appendChild(st);
    var fab = el('button', null, '⬇');
    fab.id = 'dl-fab';
    fab.type = 'button';
    fab.title = 'تحميل المحتوى أوفلاين';
    fab.addEventListener('click', openPanel);
    document.body.appendChild(fab);
  }

  function closePanel() {
    var p = document.getElementById('dl-panel');
    if (p && !state.busy) { p.remove(); state.open = false; }
  }

  function openPanel() {
    if (state.open) return;
    state.open = true;
    var panel = el('div');
    panel.id = 'dl-panel';
    var head = el('div', 'dl-head');
    var title = el('b', null, 'تحميل المحتوى أوفلاين');
    var close = el('button', null, 'رجوع');
    close.type = 'button';
    close.addEventListener('click', closePanel);
    head.appendChild(title);
    head.appendChild(close);
    var body = el('div');
    body.id = 'dl-body';
    body.innerHTML = '<div class="dl-progress">بجهّز القايمة…</div>';
    panel.appendChild(head);
    panel.appendChild(body);
    document.body.appendChild(panel);
    loadIndex(body);
  }

  function getJson(path) {
    return fetch('content/' + path, { cache: 'no-cache' }).then(function (r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
  }

  function cachedSize(prefix) {
    var url = '/__dl/size' + (prefix ? ('?p=' + encodeURIComponent(prefix)) : '');
    return fetch(url).then(function (r) { return r.json(); })
      .then(function (j) { return j && typeof j.bytes === 'number' ? j.bytes : 0; })
      .catch(function () { return 0; });
  }

  function loadIndex(body) {
    getJson('index.json').then(function (idx) {
      state.index = idx;
      var country = (idx.countries && idx.countries[0]) || null;
      state.grades = ((country && country.grades) || []).filter(function (g) {
        return (g.subjects || []).length > 0;
      });
      if (!state.grades.length) {
        body.innerHTML = '<div class="dl-progress dl-err">مفيش محتوى في الفهرس.</div>';
        return;
      }
      render(body);
    }).catch(function (e) {
      body.innerHTML = '<div class="dl-progress dl-err">مش قادر أقرا الفهرس — اتأكد من النت أول مرة.<br><span class="tiny">' + esc(e.message) + '</span></div>';
    });
  }

  function render(body) {
    var grade = state.grades[state.gradeIdx];
    body.innerHTML = '';

    var note = el('div', 'dl-note',
      'حمّل المادة اللي الطالب بيذاكرها مرة واحدة، وبعدها بتشتغل من غير نت خالص. ' +
      'المواد التانية بتتحمّل لوحدها أول ما تفتحها.');
    body.appendChild(note);

    var sizeLine = el('div', 'dl-size', 'الحجم المحمّل على الجهاز: …');
    body.appendChild(sizeLine);
    cachedSize('').then(function (n) { sizeLine.textContent = 'الحجم المحمّل على الجهاز: ' + fmtBytes(n); });

    var chips = el('div', 'dl-chips');
    state.grades.forEach(function (g, i) {
      var b = el('button', 'dl-chip' + (i === state.gradeIdx ? ' on' : ''), esc(g.name));
      b.type = 'button';
      b.addEventListener('click', function () {
        if (state.busy) return;
        state.gradeIdx = i;
        render(body);
      });
      chips.appendChild(b);
    });
    body.appendChild(chips);

    var list = el('div');
    body.appendChild(list);

    (grade.subjects || []).forEach(function (subj) {
      var row = el('div', 'dl-sub');
      var info = el('div');
      info.style.flex = '1 1 auto';
      var nm = el('div', 'nm', esc(subj.name));
      var st = el('div', 'st', 'بفحص…');
      info.appendChild(nm);
      info.appendChild(st);
      var btn = el('button', null, 'تحميل');
      btn.type = 'button';
      btn.disabled = true;
      row.appendChild(info);
      row.appendChild(btn);
      list.appendChild(row);

      var terms = (subj.terms || []).filter(function (t) { return t.file; });
      var dir = terms.length ? terms[0].file.replace(/\/[^\/]+$/, '') : '';

      var check = terms.length
        ? fetch('content/' + terms[0].file, { method: 'HEAD' }).then(function (r) { return r.ok; })
        : Promise.resolve(false);

      Promise.all([check, cachedSize(dir)]).then(function (res) {
        var hasTerm = res[0];
        var bytes = res[1];
        st.textContent = hasTerm
          ? ('محمّل ' + fmtBytes(bytes) + ' — تقدر تكمّل لو ناقص')
          : 'مش محمّل';
        btn.disabled = !terms.length;
        btn.textContent = hasTerm ? 'تحديث' : 'تحميل';
        btn.addEventListener('click', function () {
          if (state.busy) return;
          startDownload(subj, terms, st, btn, sizeLine);
        });
      });
    });
  }

  function collectImages(node, out) {
    if (!node) return;
    if (Array.isArray(node)) {
      node.forEach(function (v) { collectImages(v, out); });
      return;
    }
    if (typeof node !== 'object') return;
    Object.keys(node).forEach(function (k) {
      var v = node[k];
      if (k === 'image' && typeof v === 'string' && v) out[v] = 1;
      else collectImages(v, out);
    });
  }

  function getBuffer(path) {
    return fetch('content/' + path, { cache: 'no-cache' }).then(function (r) {
      if (r.status === 404) return null;
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.arrayBuffer();
    });
  }

  function startDownload(subj, terms, statusEl, btn, sizeLine) {
    state.busy = true;
    state.cancel = false;
    btn.disabled = true;

    var body = document.getElementById('dl-body');
    var box = el('div', 'dl-progress');
    var label = el('div', null, 'بجهّز قايمة الملفات…');
    var bar = el('div', 'dl-bar', '<i></i>');
    var cancelBtn = el('button', null, 'وقف التحميل');
    cancelBtn.type = 'button';
    cancelBtn.style.cssText = 'margin-top:10px;background:#eef2ff;color:#3730a3;border:0;border-radius:10px;padding:8px 14px;font-family:inherit;font-size:13px';
    cancelBtn.addEventListener('click', function () { state.cancel = true; });
    box.appendChild(label);
    box.appendChild(bar);
    box.appendChild(cancelBtn);
    body.insertBefore(box, body.firstChild);

    var fill = bar.querySelector('i');
    var done = 0, total = 0, bytes = 0;

    function tick(name) {
      var pct = total ? Math.round(done * 100 / total) : 0;
      fill.style.width = pct + '%';
      label.innerHTML = 'بنزّل ' + done + ' / ' + total + ' ملف — ' + fmtBytes(bytes) +
        '<div class="tiny muted">' + esc(name || '') + '</div>';
    }

    function finish(msg, isErr) {
      state.busy = false;
      cancelBtn.remove();
      label.innerHTML = msg;
      if (isErr) label.className = 'dl-err';
      statusEl.textContent = 'محمّل ' + fmtBytes(bytes) + ' — شغال أوفلاين';
      btn.disabled = false;
      btn.textContent = 'تحديث';
      cachedSize('').then(function (n) { if (sizeLine) sizeLine.textContent = 'الحجم المحمّل على الجهاز: ' + fmtBytes(n); });
    }

    var queue = [];
    var seen = {};
    function push(p, optional) {
      if (!p || seen[p]) return;
      seen[p] = 1;
      queue.push({ path: p, optional: !!optional });
    }

    var termJobs = terms.map(function (t) {
      push(t.file);
      push(t.file.replace(/\.json$/, '/past-exams.json'), true);
      return getJson(t.file).then(function (tj) {
        var term = tj.term || tj;
        (term.units || []).forEach(function (u) {
          (u.lessons || []).forEach(function (l) {
            if (!l || !l.file) return;
            if (l.content_ready === false) return;
            push(l.file);
            push(String(l.file).replace(/\.json$/, '-extra.json'), true);
          });
        });
      }).catch(function () { /* ترم مش موجود أو النت قطع — بنكمّل */ });
    });

    Promise.all(termJobs).then(function () {
      total = queue.length;
      tick('');
      var images = {};
      var i = 0;

      function downloadImages(list) {
        var j = 0;
        function one() {
          if (state.cancel) { finish('اتوقف التحميل — اللي اتحمّل فضل على الجهاز.', false); return; }
          if (j >= list.length) { finish('خلص التحميل — المادة شغالة أوفلاين ✓', false); return; }
          var img = list[j++];
          getBuffer(img).then(function (buf) {
            if (buf) bytes += buf.byteLength;
            label.innerHTML = 'بنزّل صور الأسئلة ' + j + ' / ' + list.length + ' — ' + fmtBytes(bytes);
            setTimeout(one, 0);
          }).catch(function () { setTimeout(one, 0); });
        }
        one();
      }

      function next() {
        if (state.cancel) { finish('اتوقف التحميل — اللي اتحمّل فضل على الجهاز.', false); return; }
        if (i >= queue.length) {
          var imgList = Object.keys(images);
          if (imgList.length) {
            label.innerHTML = 'بنزّل صور الأسئلة (' + imgList.length + ')…';
            return downloadImages(imgList);
          }
          return finish('خلص التحميل — المادة شغالة أوفلاين ✓', false);
        }
        var item = queue[i++];
        var path = item.path;
        getBuffer(path).then(function (buf) {
          if (buf) {
            bytes += buf.byteLength;
            done++;
            if (/\.json$/.test(path) && path.indexOf('-extra.json') < 0 && path.indexOf('past-exams.json') < 0) {
              try {
                var json = JSON.parse(new TextDecoder('utf-8').decode(buf));
                collectImages(json, images);
              } catch (e) { /* ملف مش JSON صالح — عادي */ }
            }
          }
          tick(path);
          setTimeout(next, 0);
        }).catch(function () {
          // ملفات مش أساسية (الامتحانات السابقة والتدريب الإضافي) لو مش موجودة أو النت قطع عليها بنكمّل
          if (item.optional) {
            done++;
            tick(path);
            setTimeout(next, 0);
            return;
          }
          finish('النت قطع عند «' + esc(path) + '». اللي اتحمّل محفوظ — دوس تحميل تاني وهيكمّل من مكانه.', true);
        });
      }

      next();
    }).catch(function (e) {
      finish('مش قادر أجهّز القايمة — اتأكد من النت. ' + (e && e.message ? e.message : ''), true);
    });
  }

  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', boot);
  else boot();

  function boot() {
    mount();
    // خطاف للتجربة على الكمبيوتر: #dl بيفتح شاشة التحميل على طول
    if (location.hash === '#dl') setTimeout(openPanel, 400);
  }
})();
