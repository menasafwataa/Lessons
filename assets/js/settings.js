/* ============================================================
   برنامج الدروس — الإعدادات
   (شاشات الأدوار — مدرس وولي أمر — هتتضاف هنا لما نتفق عليها)
   ============================================================ */
(function () {
  'use strict';

  const DR = window.DR, C = DR.C, S = DR.S, esc = DR.esc;

  DR.screens.settings = function () {
    const st = S.state;
    const grade = C.gradeById[st.gradeId];

    let html = '<div class="screen">' +
      DR.topbar({ title: 'الإعدادات', back: false }) +
      '<div class="pad">' + DR.offlineChip() +

      '<div class="card block"><div class="block-h"><span class="bh-ico">✏️</span><b>اسم الطالب</b></div>' +
      '<div class="field"><input id="nameInput" type="text" maxlength="40" placeholder="اكتب اسمك (اختياري)" value="' + esc(st.name) + '">' +
      '<button class="btn btn-sm btn-primary" data-act="save-name">حفظ</button></div>' +
      '<p class="tiny muted">يظهر الاسم في شاشة تقدمك فقط. غير مطلوب للتسجيل.</p></div>' +

      '<div class="card block"><div class="block-h"><span class="bh-ico">📱</span><b>رقم واتساب ولي الأمر</b></div>' +
      '<div class="field"><input id="parentPhoneInput" type="tel" inputmode="tel" maxlength="20" placeholder="مثال: 01012345678" value="' + esc(st.parentPhone || '') + '">' +
      '<button class="btn btn-sm btn-primary" data-act="save-parent-phone">حفظ</button></div>' +
      '<p class="tiny muted">يُرسل التقرير الأسبوعي إلى هذا الرقم بزر واحد في شاشة التقرير — دون أي دفع أو سيرفر.</p></div>' +

      '<div class="card block"><div class="block-h"><span class="bh-ico">🌍</span><b>الدولة</b></div>' +
      '<div class="row-between"><span>' + (C.countryOf(st.gradeId) ? (C.countryOf(st.gradeId).icon + ' ' + esc(C.countryOf(st.gradeId).name)) : esc(((C.selectableCountries || [])[0] || {}).name || '—')) + '</span>' +
      '<button class="btn btn-sm btn-ghost" data-act="open-countries">تغيير</button></div></div>' +

      '<div class="card block"><div class="block-h"><span class="bh-ico">🎓</span><b>الصف</b></div>' +
      '<div class="row-between"><span>' + (grade ? grade.icon + ' ' + esc(grade.name) : 'لم تختر صفًا بعد') + '</span>' +
      '<button class="btn btn-sm btn-ghost" data-act="change-grade">تغيير</button></div></div>' +

      '<a class="card block" href="#/roles"><div class="block-h"><span class="bh-ico">🧑‍🏫</span><b>الأدوار</b></div>' +
      '<div class="row-between"><span>من يستخدم البرنامج</span><b>' + ({student:'طالب', teacher:'مدرس', parent:'ولي أمر'}[st.role || 'student'] || 'طالب') + '</b></div>' +
      '<p class="tiny muted">الطالب يحل، والمعلم وولي الأمر يشاهدان التقرير والتقدم — كل ذلك على الجهاز، دون أي حسابات.</p></a>' +

      (DR.GROUP_API ? '<a class="card block" href="#/group"><div class="block-h"><span class="bh-ico">👥</span><b>جروب المدرس</b></div>' +
      '<div class="row-between"><span>كود الجروب من مدرسك</span><b>' + (st.group && st.group.code ? st.group.code : 'لم يُحدَّد') + '</b></div>' +
      '<p class="tiny muted">أرقام تقدّمك بس — من غير إيميل ولا تليفون.</p></a>' : '') +

      '<a class="card block" href="#/report"><div class="block-h"><span class="bh-ico">📊</span><b>تقرير الأسبوع</b></div>' +
      '<p class="tiny muted">ملخص أسبوع الطالب في رسالة واحدة — أرسله إلى ولي الأمر أو المعلم.</p></a>' +

      '<div class="card block"><div class="block-h"><span class="bh-ico">📥</span><b>التحميل والأوفلاين</b></div>' +
      '<div class="row-between"><span>حالة النت</span><b>' + (navigator.onLine ? 'متصل' : 'أوفلاين') + '</b></div>' +
      '<div class="row-between"><span>فيديوهات محفوظة على الجهاز</span><b id="vidCount">…</b></div>' +
      '<p class="tiny muted">المنهج والأسئلة والامتحانات كلها على الهاتف. يُستخدم الإنترنت لتحميلفيديو بس.</p>' +
      (window.__ANDROID_APP__ ? '' : '<button class="btn btn-primary wide" data-act="apk-download" style="margin-top:4px">' + DR.icon('download') + ' حمّل تطبيق الأندرويد</button>') + '</div>' +

      '<div class="card block"><div class="block-h"><span class="bh-ico">📚</span><b>المحتوى</b></div>' +
      '<div class="row-between"><span>النسخة</span><b>' + C.version + '</b></div>' +
      '<div class="row-between"><span>ملف المحتوى</span><b>' + (C.contentVersion || '—') + '</b></div>' +
      '<div class="row-between"><span>المناهج المتاحة</span><b>' + C.grades.filter(g => g.hasContent).map(g => g.name).join(' · ') + '</b></div>' +
      (C.source && C.source.book_title ? '<div class="row-between"><span>المصدر</span><b>' + esc(C.source.book_title) + '</b></div>' : '') +
      '<p class="tiny muted">تُضاف بقية الصفوف بالطريقة نفسها، مادةً مادة.</p></div>' +

      '<div class="card block"><div class="block-h"><span class="bh-ico">⚠️</span><b>تصفير التقدم</b></div>' +
      '<p class="block-p">يمسح كل المستويات والإجابات والمراجعة. لا يمكن الرجوع.</p>' +
      '<button class="btn btn-danger wide" data-act="reset-progress">' + DR.icon('trash') + ' امسح التقدم</button></div>' +

      '<p class="tiny muted center" data-act="open-stats-taps">' + esc((window.BRAND || {}).name || '') + ' · نسخة الهيكل ' + C.version + ' · شغال أوفلاين بالكامل</p>' +
      '</div></div>';
    return html;
  };

  DR.after.settings = function () {
    const el = document.getElementById('vidCount');
    if (!el) return;
    VideoStore.keys().then(function (k) { el.textContent = k.length ? k.length + ' فيديو' : 'لا يوجد'; })
      .catch(function () { el.textContent = '—'; });
  };

  DR.actions['save-parent-phone'] = function () {
    const el = document.getElementById('parentPhoneInput');
    const num = S.setParentPhone(el ? el.value : '');
    if (!num) { DR.toast('اكتب رقم صحيح'); return; }
    DR.toast('اتحفظ: ' + S.whatsappNumber());
    DR.render();
  };

  DR.actions['save-name'] = function () {
    const input = document.getElementById('nameInput');
    if (!input) return;
    S.setName(input.value.trim());
    DR.toast(input.value.trim() ? 'الاسم اتحفظ' : 'الاسم اتشال');
    DR.render();
  };

  DR.actions['change-grade'] = function () { DR.go('/grades'); };

  DR.actions['reset-progress'] = function () {
    DR.ask({
      title: 'تمسح كل التقدم؟',
      text: 'ستُمسح كل المستويات والإجابات والمراجعة من الجهاز. لا يمكن الرجوع.',
      ok: 'امسح',
      danger: true
    }).then(function (ok) {
      if (!ok) return;
      S.reset();
      DR.toast('اتمسح — تقدر تبدأ من جديد');
      DR.go('/home');
    });
  };
})();
