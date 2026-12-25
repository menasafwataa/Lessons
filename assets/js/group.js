/* ============================================================
   جروب المدرس — شاشة الطالب والمدرس
   قاعدة أساسية: لو DR.GROUP_API فاضي، الشاشة **مش موجودة خالص**
   (مفيش زرار، مفيش لينك، مفيش أي طلب شبكة). والأرقام بتتجمّع
   على الجهاز وبتتبعت لما النت يرجع — الأوفلاين ما بيتأثرش أبدًا.
   ============================================================ */
(function () {
  'use strict';

  const DR = window.DR, C = DR.C, S = DR.S, esc = DR.esc;

  // الرابط بيتحط هنا بعد النشر. فاضي = الميزة مخفية تمامًا.
  DR.GROUP_API = DR.GROUP_API || '';

  const api = () => String(DR.GROUP_API || '').replace(/\/+$/, '');
  const on = () => !!api();

  /* ---------- ملخص الأرقام (أرقام بس — مفيش أي بيانات شخصية) ---------- */
  function summary() {
    const st = S.state;
    const g = C.gradeById[st.gradeId];
    const t = S.stats(g);
    const accuracy = t.answered ? Math.round(t.correct / t.answered * 100) : 0;

    // أضعف مادة: أقل نسبة صح بين المواد اللي فيها إجابات
    const bySub = {};
    Object.keys(st.progress || {}).forEach(function (lid) {
      const rec = st.progress[lid];
      if (!rec || !rec.answered) return;
      const sub = S.subjectOf(lid);
      if (!sub) return;
      if (!bySub[sub.id]) bySub[sub.id] = { name: sub.name, a: 0, c: 0 };
      bySub[sub.id].a += rec.answered || 0;
      bySub[sub.id].c += rec.correct || 0;
    });
    let weak = '';
    let worst = 101;
    Object.keys(bySub).forEach(function (k) {
      const s = bySub[k];
      const pct = s.a ? Math.round(s.c / s.a * 100) : 100;
      if (pct < worst) { worst = pct; weak = s.name; }
    });

    return {
      lessons: t.lessons,
      answers: t.answered,
      accuracy: accuracy,
      passed: t.passed,
      mastered: S.masteredCount ? S.masteredCount() : (st.mastered || 0),
      weak: weak
    };
  }

  /* ---------- الطابور: بيتخزّن على الجهاز وبيتبعت لما النت يرجع ---------- */
  function enqueue() {
    const st = S.state;
    if (!st.group || !st.group.code || !st.group.writeKey) return null;
    const payload = Object.assign({ student: st.group.alias || 'طالب' }, summary());
    payload.at = Date.now();
    st.group.queue = (st.group.queue || []).slice(-50);
    st.group.queue.push(payload);
    S.saveGroup();
    return payload;
  }

  function postOne(code, writeKey, payload) {
    return fetch(api() + '/group/' + encodeURIComponent(code) + '/progress', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(Object.assign({ writeKey: writeKey }, payload))
    }).then(function (r) {
      if (r.status === 200) return true;
      // 403/404 معناها الكود أو المفتاح غلط — مفيش فايدة من إعادة المحاولة
      if (r.status === 403 || r.status === 404) return 'stop';
      return false;
    }).catch(function () { return false; });
  }

  // بيبعت اللي في الطابور. بيرجّع {sent, left, stopped}
  function flush() {
    const st = S.state;
    const g = st.group || {};
    const queue = (g.queue || []).slice();
    if (!on() || !g.code || !g.writeKey || !queue.length) return Promise.resolve({ sent: 0, left: queue.length, stopped: false });
    if (navigator.onLine === false) return Promise.resolve({ sent: 0, left: queue.length, stopped: false, offline: true });

    let sent = 0;
    let stopped = false;
    const rest = queue.slice();

    function step() {
      if (!rest.length || stopped) {
        st.group.queue = rest;
        S.saveGroup();
        return { sent: sent, left: rest.length, stopped: stopped };
      }
      const p = rest[0];
      return postOne(g.code, g.writeKey, p).then(function (res) {
        if (res === true) { sent++; rest.shift(); return step(); }
        if (res === 'stop') { stopped = true; rest.length = 0; return { sent: sent, left: 0, stopped: true }; }
        return { sent: sent, left: rest.length, stopped: false, failed: true };
      });
    }
    return step();
  }

  // المحاولة التلقائية: أول ما البرنامج يفتح، وأول ما النت يرجع
  DR.groupFlush = function () {
    if (!on()) return;
    flush();
  };
  window.addEventListener('online', function () { DR.groupFlush(); });
  // محاولة واحدة عند فتح البرنامج (بعد ما الشاشة تظهر)
  setTimeout(function () { DR.groupFlush(); }, 2000);
  document.addEventListener('visibilitychange', function () {
    if (document.visibilityState === 'visible') DR.groupFlush();
  });

  /* ---------- الشاشة ---------- */
  DR.screens.group = function () {
    if (!on()) return DR.screens.settings();

    const st = S.state;
    const g = st.group || {};
    const linked = !!(g.code && g.writeKey);
    const queued = (g.queue || []).length;

    let html = '<div class="screen">' +
      DR.topbar({ title: 'جروب المدرس', back: true }) +
      '<div class="pad">' + DR.offlineChip() +

      '<div class="card block"><div class="block-h"><span class="bh-ico">👥</span><b>الطالب</b></div>' +
      '<p class="tiny muted">خُذ الكود والمفتاح من معلمك، واكتب اسمك المستعار. لا حاجة إلى بريد إلكتروني أو رقم هاتف — أرقام تقدمك فقط.</p>' +
      '<div class="field"><input id="grpCode" type="text" maxlength="8" placeholder="كود الجروب (٦ حروف)" value="' + esc(g.code || '') + '" style="text-transform:uppercase"></div>' +
      '<div class="field"><input id="grpKey" type="text" maxlength="40" placeholder="مفتاح الكتابة" value="' + esc(g.writeKey || '') + '"></div>' +
      '<div class="field"><input id="grpAlias" type="text" maxlength="30" placeholder="اسمك المستعار (مثال: سارة م.)" value="' + esc(g.alias || '') + '">' +
      '<button class="btn btn-sm btn-primary" data-act="grp-save">حفظ</button></div>' +
      (linked
        ? '<div class="row-between"><span>مرتبط بكود <b>' + esc(g.code) + '</b></span>' +
          '<button class="btn btn-sm btn-ghost" data-act="grp-unlink">فصل</button></div>'
        : '') +
      '<button class="btn btn-primary wide" data-act="grp-send"' + (linked ? '' : ' disabled') + '>أرسل تقدّمي الآن</button>' +
      (queued ? '<p class="tiny muted">في انتظار الإرسال: ' + queued + ' — يُرسل تلقائيًا بمجرد عودة الاتصال.</p>' : '') +
      '</div>' +

      '<div class="card block"><div class="block-h"><span class="bh-ico">🧑‍🏫</span><b>المدرس</b></div>' +
      '<p class="tiny muted">اعمل جروب، وادّي الكود والمفتاح لطلابك. المفتاح بيظهر مرة واحدة — احفظه.</p>' +
      '<button class="btn btn-primary wide" data-act="grp-create">اعمل جروب جديد</button>' +
      '<div class="field" style="margin-top:8px"><input id="grpLook" type="text" maxlength="8" placeholder="كود المجموعة للعرض" style="text-transform:uppercase">' +
      '<button class="btn btn-sm btn-ghost" data-act="grp-look">اعرض</button></div>' +
      '<div id="grpOut"></div></div>' +

      '</div></div>';
    return html;
  };

  DR.actions['grp-save'] = function () {
    const code = (document.getElementById('grpCode').value || '').trim().toUpperCase();
    const key = (document.getElementById('grpKey').value || '').trim();
    const alias = (document.getElementById('grpAlias').value || '').trim();
    S.setGroup({ code: code, writeKey: key, alias: alias });
    DR.toast(code && key ? 'تم الربط' : 'اتحفظ');
    DR.render();
  };

  DR.actions['grp-unlink'] = function () {
    S.setGroup({ code: '', writeKey: '' });
    DR.toast('اتفصل');
    DR.render();
  };

  DR.actions['grp-send'] = function () {
    enqueue();
    flush().then(function (res) {
      if (res.offline || res.left) DR.toast('لا يوجد اتصال بالإنترنت — حُفظت الأرقام وسيتم إرسالها تلقائيًا');
      else if (res.stopped) DR.toast('الكود أو المفتاح غير صحيح');
      else DR.toast('اتبعت ✓');
      DR.render();
    });
  };

  DR.actions['grp-create'] = function () {
    const out = document.getElementById('grpOut');
    if (!on()) return;
    if (navigator.onLine === false) { DR.toast('تحتاج اتصالًا بالإنترنت مرة واحدة فقط لإنشاء المجموعة'); return; }
    out.innerHTML = '<p class="tiny muted">بنعمل الجروب…</p>';
    fetch(api() + '/group', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ teacher: (S.state.name || '').slice(0, 40) })
    }).then(function (r) { return r.json(); }).then(function (j) {
      if (!j || !j.code) throw new Error('bad');
      S.setGroup({ code: j.code, writeKey: j.writeKey, alias: S.state.group.alias || '' });
      out.innerHTML = '<div class="row-between"><span>الكود</span><b style="font-size:20px;letter-spacing:2px">' + esc(j.code) + '</b></div>' +
        '<div class="row-between"><span>المفتاح</span><b style="word-break:break-all">' + esc(j.writeKey) + '</b></div>' +
        '<p class="tiny muted">يظهر هذا المفتاح مرة واحدة. أرسل الكود والمفتاح إلى طلابك.</p>';
    }).catch(function () {
      out.innerHTML = '<p class="tiny muted">لم أتمكن من إنشاء المجموعة الآن — أعد المحاولة عند عودة الاتصال.</p>';
    });
  };

  DR.actions['grp-look'] = function () {
    const out = document.getElementById('grpOut');
    const code = (document.getElementById('grpLook').value || '').trim().toUpperCase();
    if (!code) return;
    if (navigator.onLine === false) { DR.toast('تحتاج اتصالًا بالإنترنت لعرض المجموعة'); return; }
    out.innerHTML = '<p class="tiny muted">بنجيب…</p>';
    fetch(api() + '/group/' + encodeURIComponent(code)).then(function (r) { return r.json(); }).then(function (j) {
      if (!j || !j.students) throw new Error('bad');
      if (!j.students.length) { out.innerHTML = '<p class="tiny muted">المجموعة فارغة حتى الآن.</p>'; return; }
      out.innerHTML = j.students.map(function (s, i) {
        return '<div class="row-between"><span>' + (i + 1) + '. ' + esc(s.student) + '</span>' +
          '<span>' + DR.plural(s.answers,'سؤال واحد','سؤالان','أسئلة','سؤالًا') + ' · ' + s.accuracy + '% · ' + DR.plural(s.passed,'مستوى واحد','مستويان','مستويات','مستوى') + '</span></div>';
      }).join('') + '<p class="tiny muted">آخر تحديث: ' + new Date(j.updatedAt).toLocaleString('ar-EG') + '</p>';
    }).catch(function () {
      out.innerHTML = '<p class="tiny muted">لم يتم العثور على هذه المجموعة.</p>';
    });
  };
})();
