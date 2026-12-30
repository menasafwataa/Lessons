/* ============================================================
   برنامج الدروس — شاشات الطالب: الصفوف، الرئيسية، المادة، الدرس، التقدم، المراجعة
   ============================================================ */
(function () {
  'use strict';


  const DR = window.DR, C = DR.C, S = DR.S, esc = DR.esc;

  const termPick = {};   // subjectId -> termId المختار
  let gradeMoreOpen = false;   // «باقي الصفوف» في شاشة اختيار الصف
  let trackSel = 'general';    // المسار المختار: عام / أزهر
  DR._preloading = DR._preloading || {};
  DR._lessonMiss = DR._lessonMiss || {};

  function statsOf(subject) { return subject.stats || { units: 0, lessons: 0, ready: 0, questions: 0, exams: 0 }; }

  // كل درس جاهز بيفتح على شاشة الشرح الأول. لو الدرس مفيهوش شرح، الشاشة بتتخطى لوحدها
  // على صفحة الدرس من غير ما الطالب يحس بحاجة — فمش محتاجين أي علامة في ملف الترم.
  function lessonHref(l) {
    return '#/explain/' + l.id;
  }

  /* ---------------- اختيار الصف ---------------- */
  function currentCountry() {
    const st = S.state;
    return C.countryById[st.countryId] || (C.selectableCountries || [])[0] || (C.countries || [])[0] || null;
  }

  // سطر المنهج/الجهة — بيقرا من بيانات الدولة نفسها، مش مكتوب ثابت في الكود
  function curriculumLabel() {
    const c = currentCountry();
    if (!c) return '';
    const name = c.curriculum || ('منهج ' + (c.name || ''));
    return c.authority ? (name + ' — ' + c.authority) : name;
  }

  /* ---------------- صفحة تنزيل البرنامج (#/download) ---------------- */
  DR.screens.download = function () {
    const B = window.BRAND || {};
    return '<div class="screen dl-only">' +
      DR.topbar({ title: 'نزّل البرنامج', back: true }) +
      '<div class="dl-box">' +
      '<div class="dl-logo">' + esc(B.logo || '📚') + '</div>' +
      '<h1>' + esc(B.name || 'الطالب الناجح') + '</h1>' +
      '<p class="dl-line">البرنامج بيتنزّل على الموبايل — الدروس والامتحانات جواه، وشغالة من غير نت.</p>' +
      '<a class="btn btn-primary dl-btn" href="app-release.apk" rel="noopener">نزّل البرنامج</a>' +
      '<p class="tiny muted dl-note">أندرويد · التثبيت من ملف واحد · بعد التثبيت افتح البرنامج من أيقونته.</p>' +
      '<p class="tiny muted dl-note"><a href="#/grades">أو كمّل من المتصفح</a></p>' +
      '</div></div>';
  };

  /* ---------------- اختيار الدولة (بتظهر لما يبقى فيه أكتر من دولة بمحتوى) ---------------- */
  DR.screens.countries = function () {
    const list = C.selectableCountries || [];
    let html = '<div class="screen">' +
      DR.topbar({ title: 'اختار الدولة', back: false, action: '<button class="icon-btn" data-act="go-settings" aria-label="الإعدادات">' + DR.icon('gear') + '</button>' }) +
      '<div class="pad">' + DR.offlineChip();

    if (!list.length) {
      html += '<div class="card empty big"><span class="e-ico">🌍</span><b>لا توجد دولة بها محتوى بعد</b>' +
        '<span>تُضاف الدول بمجرد أن يصبح لها منهج فعلي.</span></div>';
    } else {
      html += '<p class="lead">اختار الدولة، وبعدها الصف والمادة.</p>';
      list.forEach(function (c) {
        const ready = c.grades.filter(function (g) { return g.hasContent; });
        html += '<button class="card country-card" data-act="pick-country" data-id="' + c.id + '">' +
          '<span class="cc-flag">' + (c.icon || '🌍') + '</span>' +
          '<span class="gc-t"><b>' + esc(c.name) + '</b><span>' + DR.plural(ready.length,'صف واحد فيه محتوى','صفان فيهما محتوى','صفوف فيها محتوى','صفًا فيه محتوى') + ' · ' +
          ready.reduce(function (n, g) { return n + g.subjects.filter(function (s) { return s.ready; }).length; }, 0) + ' مادة</span></span>' +
          '<span class="gc-go">' + DR.icon('back') + '</span></button>';
      });
    }

    html += '<p class="tiny muted center">تُضاف بقية الدول في الملف نفسه، ولا تظهر هنا إلا عندما يصبح لها محتوى فعلي.</p>' +
      '</div></div>';
    return html;
  };

  DR.actions['pick-country'] = function (el) {
    const id = el.getAttribute('data-id');
    if (!C.countryById[id]) return;
    S.setCountry(id);
    const g = C.gradeById[S.state.gradeId];
    if (g && g.countryId !== id) S.setGrade('');
    DR.go('/grades');
  };

  DR.actions['open-countries'] = function () { DR.go('/countries'); };

  /* ---------------- اختيار الصف ---------------- */
  DR.screens.grades = function () {
    const st = S.state;
    const country = currentCountry();
    const tracks = (window.STRUCTURE && STRUCTURE.TRACKS) || [];
    const allGradesOfCountry = country ? country.grades : [];
    const grades = allGradesOfCountry.filter(function (g) { return (g.track || 'general') === trackSel; });
    const multi = (C.selectableCountries || []).length > 1;

    let html = '<div class="screen">' +
      DR.topbar({ title: 'اختار صفك', sub: country ? (country.name + ' · من كي جي ١ لتالتة ثانوي') : '', back: false, action: '<button class="icon-btn" data-act="go-settings" aria-label="الإعدادات">' + DR.icon('gear') + '</button>' }) +
      '<div class="pad">' +
      '<div class="brand-row"><span class="br-logo">' + esc((window.BRAND || {}).logo || '📚') + '</span>' +
      '<div><b>' + esc((window.BRAND || {}).name || '') + '</b>' +
      '<span>' + esc((window.BRAND || {}).tagline || '') + '</span></div></div>' +
      (curriculumLabel() ? '<p class="curriculum-line">' + esc(curriculumLabel()) + '</p>' : '') +
      (multi && country
        ? '<button class="country-chip" data-act="open-countries">' + (country.icon || '🌍') + ' ' + esc(country.name) + ' <i>تغيير الدولة</i></button>'
        : '') +
      DR.offlineChip() +
      (tracks.length > 1
        ? '<div class="track-row">' + tracks.map(function (t) {
            return '<button class="track-chip' + (t.id === trackSel ? ' cur' : '') + '" data-act="pick-track" data-track="' + t.id + '">' +
              (t.icon || '') + ' ' + esc(t.name) + '</button>';
          }).join('') + '</div>' +
          '<p class="track-note">' + esc(((tracks.filter(function (t) { return t.id === trackSel; })[0]) || {}).note || '') + '</p>'
        : '') +
      '<p class="lead">اختر الصف الذي أنت فيه، ثم المادة.</p>' +
      '<a class="dl-strip" href="#/download">' + DR.icon('download') + ' نزّل البرنامج على الموبايل — يشتغل أوفلاين</a>';

    function tile(g) {
      const cur = st.gradeId === g.id;
      const ready = g.subjects.filter(s => s.ready);
      const azhar = g.track === 'azhar';
      const openable = ready.length > 0 || azhar;
      return '<button class="grade-tile' + (cur ? ' cur' : '') + (openable ? '' : ' soon') + '" ' +
        'data-act="pick-grade" data-id="' + g.id + '" data-ready="' + (openable ? '1' : '0') + '" style="--c:' + g.color + '">' +
        '<span class="g-ico">' + g.icon + '</span>' +
        '<span class="g-name">' + esc(g.name) + '</span>' +
        (ready.length
          ? '<span class="g-meta">' + DR.plural(ready.length, 'مادة واحدة جاهزة', 'مادتان جاهزتان', 'مواد جاهزة', 'مادة جاهزة') + '</span>'
          : '<span class="g-meta ' + (azhar ? 'g-meta-az' : '') + '">' + (azhar ? 'مش منشور' : 'قريبًا') + '</span>') +
        (cur ? '<span class="g-cur">' + DR.icon('check') + '</span>' : '') +
        '</button>';
    }

    const readyGrades = grades.filter(g => g.hasContent);
    const restGrades = grades.filter(g => !g.hasContent);

    if (readyGrades.length) {
      html += '<h2 class="stage-h">متاح الآن</h2><div class="grades-ready' + (readyGrades.length === 1 ? ' one' : '') + '">' +
        readyGrades.map(tile).join('') + '</div>';
    }

    if (restGrades.length) {
      const open = !!gradeMoreOpen;
      html += '<button class="grade-more' + (open ? ' open' : '') + '" data-act="toggle-grade-more">' +
        '<span>' + (open ? 'اقفل باقي الصفوف' : 'باقي الصفوف (' + restGrades.length + ') — قيد التجهيز') + '</span>' +
        DR.icon('back') + '</button>';
      if (open) {
        C.stages.forEach(function (stage) {
          const list = restGrades.filter(g => g.stage === stage);
          if (!list.length) return;
          html += '<h2 class="stage-h">' + esc(stage) + '</h2><div class="grade-grid">' + list.map(tile).join('') + '</div>';
        });
      }
    }

    if (!grades.length) {
      html += '<div class="card empty big"><span class="e-ico">📘</span><b>صفوف هذه الدولة قيد الإضافة</b>' +
        '<span>اختر دولة أخرى، أو انتظر نزول المحتوى.</span></div>';
    }

    html += '</div></div>';
    return html;
  };

  DR.actions['pick-grade'] = function (el) {
    const id = el.getAttribute('data-id');
    const g = C.gradeById[id];
    if (!g) return;
    if (el.getAttribute('data-ready') === '0') {
      DR.toast('منهج ' + g.name + ' قيد التجهيز — ستجد المواد التي نزلت أعلاه');
      return;
    }
    S.setGrade(id);
    if (g.track === 'azhar') { DR.go('/azhar/' + id); return; }
    const readyTerms = DR.gradeTerms(g).filter(function (t) { return t.ready; });
    if (readyTerms.length > 1) { S.setTerm(''); DR.go('/terms'); }
    else { S.setTerm(readyTerms.length ? readyTerms[0].id : ''); DR.go('/home'); }
  };

  DR.actions['toggle-grade-more'] = function () {
    gradeMoreOpen = !gradeMoreOpen;
    DR.render();
  };

  DR.actions['pick-track'] = function (el) {
    const id = el.getAttribute('data-track');
    if (!id || id === trackSel) return;
    trackSel = id;
    const g = C.gradeById[S.state.gradeId];
    if (g && (g.track || 'general') !== id) S.setGrade('');
    DR.render();
  };

  /* ---------------- منهج الأزهر: مواد الصف وخططها ---------------- */
  function planUnits(plan) {
    const units = (plan && plan.units) || [];
    if (!units.length) return '';
    let out = '<div class="plan-units">';
    units.forEach(function (u, i) {
      const lessons = u.lessons || [];
      out += '<div class="plan-unit">' +
        '<div class="pu-h"><b>' + esc(u.title || ('الوحدة ' + (i + 1))) + '</b>' +
        (lessons.length ? '<span>' + DR.plural(lessons.length, 'درس واحد', 'درسان', 'دروس', 'درس') + '</span>' : '') + '</div>' +
        (lessons.length ? '<ul class="pu-l">' + lessons.map(function (l) { return '<li>' + esc(l) + '</li>'; }).join('') + '</ul>' : '') +
        (u.note ? '<p class="pu-n">' + esc(u.note) + '</p>' : '') +
        '</div>';
    });
    return out + '</div>';
  }

  function planBlock(sub, plan) {
    const units = (plan && plan.units) || [];
    let html = '<section class="card plan-card">' +
      '<div class="pc-h"><span class="soon-chip big">مش منشور من الأزهر</span>' +
      '<b>' + esc(sub.name) + '</b></div>' +
      '<p class="pc-r">' + esc(plan.reason || 'المحتوى مش منشور من الأزهر لحد الآن.') + '</p>' +
      (units.length
        ? '<p class="pc-m">الخطة فيها ' + DR.plural(units.length, 'وحدة واحدة', 'وحدتان', 'وحدات', 'وحدة') + ' — دي وحدات الخطة زي ما هي، من غير دروس منشورة.</p>'
        : '') +
      (plan.source ? '<p class="pc-s">المصدر: خطة توزيع مقررات الأزهر ١٤٤٨هـ / ٢٠٢٦-٢٠٢٧م — ' + esc(plan.source) + '</p>' : '') +
      (plan.note ? '<p class="pc-s">' + esc(plan.note) + '</p>' : '') +
      '</section>' + planUnits(plan);
    return html;
  }

  DR.screens.azhar = function (gradeId) {
    const g = C.gradeById[gradeId];
    if (!g) return '';
    const subs = g.subjects || [];
    const withUnits = subs.filter(function (s) { return s.plan && (s.plan.units || []).length; }).length;
    let html = '<div class="screen">' +
      DR.topbar({ title: g.name, sub: 'منهج الأزهر — الترم الأول' }) +
      '<div class="pad">' +
      '<section class="card hero"><div class="hero-t"><b>' + esc(g.name) + '</b>' +
      '<span>' + DR.plural(subs.length, 'مادة واحدة', 'مادتان', 'مواد', 'مادة') + ' في الخطة · ' +
      DR.plural(withUnits, 'مادة واحدة اتقرأت وحداتها', 'مادتان اتقرأت وحداتهما', 'مواد اتقرأت وحداتها', 'مادة اتقرأت وحداتها') + '</span>' +
      '<span class="hero-hint">مبني على خطط توزيع مقررات الأزهر ١٤٤٨هـ / ٢٠٢٦-٢٠٢٧م. اللي مش منشور من الأزهر مكتوب جنبه السبب — مفيش دروس فاضية.</span>' +
      '</div></section>';

    subs.forEach(function (sub) {
      const units = (sub.plan && sub.plan.units) || [];
      html += '<a class="card subj" href="#/subject/' + sub.id + '" style="--c:' + sub.color + '">' +
        '<span class="s-ico" style="color:' + (sub.color || 'var(--primary)') + '">' + DR.subjectIcon(sub) + '</span>' +
        '<span class="s-body"><b>' + esc(sub.name) + '</b>' +
        '<span>' + (units.length ? DR.plural(units.length, 'وحدة واحدة', 'وحدتان', 'وحدات', 'وحدة') : 'الخطة بدون وحدات') + '</span></span>' +
        '<span class="soon-chip">مش منشور</span></a>';
    });

    html += '</div></div>';
    return html;
  };

  DR.actions['go-settings'] = function () { DR.go('/settings'); };


  /* ---------------- الترم ---------------- */
  DR.screens.terms = function () {
    const st = S.state;
    const grade = C.gradeById[st.gradeId];
    // من غير صف مختار كانت الشاشة بتطلع فاضية تمامًا (بيضاء) — بنعرض اختيار الصف بدلها
    if (!grade) return DR.screens.grades();
    const terms = DR.gradeTerms(grade).filter(function (t) { return t.ready; });
    let html = '<div class="screen">' +
      DR.topbar({ title: 'اختار الترم', sub: grade.name }) +
      '<div class="pad">' +
      '<section class="card hero"><div class="hero-t"><b>' + esc(grade.name) + '</b>' +
      '<span>اختر الفصل الدراسي، ثم ستجد مواد هذا الترم.</span></div></section>';

    terms.forEach(function (t) {
      html += '<button class="card term-row" data-act="pick-term-grade" data-term="' + t.id + '">' +
        '<span class="tr-ico">' + DR.icon('book') + '</span>' +
        '<span class="tr-t"><b>' + esc(t.name) + '</b>' +
        '<span>' + DR.plural(t.subjectsReady, 'مادة واحدة', 'مادتان', 'مواد', 'مادة') + ' · ' + DR.plural(t.lessons, 'درس واحد', 'درسان', 'دروس', 'درس') + ' · ' + DR.plural(t.questions, 'سؤال واحد', 'سؤالان', 'أسئلة', 'سؤال') + '</span></span>' +
        '<span class="gc-go">' + DR.icon('back') + '</span></button>';
    });

    if (!terms.length) {
      html += '<div class="card empty big"><span class="e-ico">🚧</span><b>منهج ' + esc(grade.name) + ' قيد التجهيز</b>' +
        '<span>الترامات هتظهر هنا أول ما المحتوى ينزل.</span></div>';
    }
    html += '</div></div>';
    return html;
  };

  DR.actions['pick-term-grade'] = function (el) {
    const id = el.getAttribute('data-term');
    if (!id) return;
    S.setTerm(id);
    DR.go('/home');
  };

  /* ---------------- الرئيسية ---------------- */
  DR.screens.home = function () {
    const st = S.state;
    const grade = C.gradeById[st.gradeId];
    if (!grade) return '';
    const termId = st.termId || (DR.gradeTerms(grade).filter(t => t.ready)[0] || {}).id || '';
    const termOf = function (sub) { return (sub.terms || []).filter(function (t) { return t.id === termId; })[0] || null; };
    const termTotals = grade.subjects.reduce(function (acc, sub) {
      const t = termOf(sub), stt = (t && t.stats) || {};
      acc.ready += (stt.ready || 0); acc.exams += (stt.exams || 0);
      return acc;
    }, { ready: 0, exams: 0 });
    const totalLessons = termTotals.ready;
    const totalExams = termTotals.exams;
    const pct = S.gradePct(grade);
    const doneLessons = S.completedLessons(grade);
    const reviewN = S.reviewCount();
    const isWatcher = !!(st.role && st.role !== 'student');
    const lastMeta = (st.lastMeta && st.lastMeta.id === st.lastLesson) ? st.lastMeta : null;
    const last = st.lastLesson
      ? (C.lessonsById[st.lastLesson] || (lastMeta ? {
          id: lastMeta.id, title: lastMeta.title, subjectName: lastMeta.subjectName,
          subjectColor: lastMeta.subjectColor, subjectIcon: lastMeta.subjectIcon,
          examCount: lastMeta.examCount, exams: [], ready: true
        } : null))
      : null;

    let html = '<div class="screen">' +
      '<header class="home-top">' +
      '<div class="ht-r">' +
      ((DR.gradeTerms(grade).filter(t => t.ready).length > 1)
        ? '<button class="icon-btn" data-act="open-terms" aria-label="رجوع للترم">' + DR.icon('back') + '</button>'
        : '') +
      '<span class="hi">' + DR.hello() + (st.name ? '، ' + esc(st.name) : '') + '</span>' +
      '<button class="grade-chip" data-act="open-grades" style="--c:' + grade.color + '">' + DR.gradeIcon(16) + ' ' + esc(grade.name) + ' <i>تغيير</i></button>' +
      (function () {
        const readyTerms = DR.gradeTerms(grade).filter(function (t) { return t.ready; });
        if (readyTerms.length < 2) return '';
        const cur = readyTerms.filter(function (t) { return t.id === (st.termId || readyTerms[0].id); })[0] || readyTerms[0];
        return '<button class="grade-chip" data-act="open-terms" style="--c:' + grade.color + '">' + DR.icon('book') + ' ' + esc(cur.name) + ' <i>تغيير</i></button>';
      })() + '</div>' +
      '<button class="icon-btn" data-act="open-search" aria-label="بحث">' + DR.icon('zoom') + '</button>' +
      '<div class="avatar">' + DR.gradeIcon(20) + '</div>' +
      '</header>' +
      ((st.role && st.role !== 'student')
        ? '<div class="pad role-bar"><button class="role-chip" data-act="open-roles">وضع ' + roleName(st.role) + ' · تغيير</button></div>'
        : '') +
      '<div class="pad">' + DR.offlineChip();

    if (totalLessons) {
      html += '<section class="card hero">' +
        DR.ring(pct, 92) +
        '<div class="hero-t"><b>مشوارك في ' + esc(grade.name) + '</b>' +
        '<span>' + doneLessons + ' من ' + DR.plural(totalLessons,'درس واحد مكتمل','درسين مكتملين','دروس مكتملة','درسًا مكتملًا') + '</span>' +
        '<span class="hero-hint">' + DR.plural(totalExams,'امتحان واحد على مستويات','امتحانان على مستويات','امتحانات على مستويات','امتحانًا على مستويات') + ' — النجاح في مستوى يفتح الذي يليه</span>' +
        '</div></section>';
    } else {
      html += '<section class="card empty"><span class="e-ico">' + grade.icon + '</span>' +
        '<b>منهج ' + esc(grade.name) + ' قيد التجهيز</b>' +
        '<span>قائمة المواد جاهزة أدناه، وينزل المحتوى مادةً مادة.</span>' +
        '<a class="btn btn-primary" href="#/grades">اعرض الصفوف التي بها محتوى</a></section>';
    }

    const lastLvTotal = last ? (last.examCount || last.exams.length || 5) : 5;
    if (isWatcher && (st.activity || []).length) {
      html += '<a class="card review-card" href="#/report"><span class="rc-ico">📊</span>' +
        '<span class="gc-t"><b>تقرير الأسبوع</b><span>ملخص أسبوع الطالب — أرسله على واتساب بزر واحد</span></span>' +
        '<span class="gc-go">' + DR.icon('back') + '</span></a>';
    }
    if (!isWatcher && last && last.ready && !S.isComplete(last.id, lastLvTotal)) {
      const lv = S.currentLevel(last.id, lastLvTotal);
      html += '<a class="card go-card" href="#/lesson/' + last.id + '">' +
        '<span class="gc-ico" style="--c:' + last.subjectColor + '">' + DR.subjectIcon(last) + '</span>' +
        '<span class="gc-t"><small>كمّل من حيث وقفت</small><b>' + esc(last.title) + '</b>' +
        '<span>' + esc(last.subjectName) + ' · المستوى ' + lv + ' من ' + lastLvTotal + '</span></span>' +
        '<span class="gc-go">' + DR.icon('play') + '</span></a>';
    }

    if (reviewN) {
      html += '<a class="card review-card" href="#/review">' +
        '<span class="rc-ico">🔁</span>' +
        '<span class="gc-t"><b>' + reviewN + ' سؤال يحتاج مراجعة</b><span>الأسئلة التي أخطأت فيها تعود إليك حتى تتقنها</span></span>' +
        '<span class="gc-go">' + DR.icon('back') + '</span></a>';
    }

    // تقرير الأسبوع: بيظهر لما يكون فيه نشاط، وبيتبعت لولي الأمر برسالة واحدة
    if (!isWatcher && (st.activity || []).length) {
      html += '<a class="card review-card" href="#/report">' +
        '<span class="rc-ico">📊</span>' +
        '<span class="gc-t"><b>تقرير الأسبوع</b><span>ملخص أسبوع الطالب في رسالة واحدة — أرسله إلى ولي الأمر أو المعلم</span></span>' +
        '<span class="gc-go">' + DR.icon('back') + '</span></a>';
    }

    // المواد بتاعت الترم المختار بس
    const readySubs = grade.subjects.filter(s => { const t = termOf(s); return !!(t && t.ready); });

    const secName = (DR.gradeTerms(grade).filter(function (t) { return t.id === termId; })[0] || {}).name || '';
    html += '<h2 class="sec-h">' + (secName ? 'مواد ' + esc(secName) : 'المواد') + '</h2>';
    readySubs.forEach(function (sub) {
      const p = S.subjectPct(sub);
      html += '<a class="card subj" href="#/subject/' + sub.id + '" style="--c:' + sub.color + '">' +
        '<span class="s-ico" style="color:' + (sub.color || 'var(--primary)') + '">' + DR.subjectIcon(sub) + '</span>' +
        '<span class="s-body"><b>' + esc(sub.name) + '</b>' +
        '<span>' + (function () {
          const t = termOf(sub), stt = (t && t.stats) || {};
          return DR.plural(stt.units || 0, 'وحدة واحدة', 'وحدتان', 'وحدات', 'وحدة') + ' · ' + DR.plural(stt.ready || 0, 'درس جاهز واحد', 'درسان جاهزان', 'دروس جاهزة', 'درس جاهز') + ' · ' + DR.plural(stt.questions || 0, 'سؤال واحد', 'سؤالان', 'أسئلة', 'سؤال');
        })() + '</span>' +
        '<span class="bar"><i style="width:' + p + '%"></i></span>' +
        '</span>' +
        '<span class="s-pct">' + p + '<small>%</small></span></a>';
    });

    if (!readySubs.length) {
      html += '<div class="card empty big"><span class="e-ico">📚</span>' +
        '<b>مفيش مواد جاهزة في ' + esc(secName || 'الترم ده') + ' لسه</b>' +
        '<span>المواد بتتنزل مادة مادة، وهتظهر هنا أول ما تنزل.</span></div>';
    }

    html += '</div></div>';
    return html;
  };

  DR.actions['open-search'] = function () { DR.go('/search'); };
  DR.actions['open-grades'] = function () { DR.go('/grades'); };
  DR.actions['open-terms'] = function () { DR.go('/terms'); };

  /* ---------------- البحث ---------------- */
  let searchQ = '';
  let searchKick = false;

  // تطبيع عربي: تشكيل وتطويل، وأ/إ/آ → ا، ى → ي، ة → ه، وأي علامة → مسافة
  function normAr(s) {
    return String(s == null ? '' : s).toLowerCase()
      .replace(/[\u064B-\u0652\u0670\u0640]/g, '')
      .replace(/[أإآٱ]/g, 'ا')
      .replace(/ى/g, 'ي').replace(/ؤ/g, 'و').replace(/ئ/g, 'ي').replace(/ة/g, 'ه')
      .replace(/[^\u0600-\u06FFa-z0-9]+/g, ' ')
      .trim();
  }

  function searchResults(q) {
    const C = DR.C;
    const out = { grades: [], subjects: [], lessons: [] };
    const nq = normAr(q);
    if (nq.length < 2) return out;
    const words = nq.split(' ').filter(Boolean);
    function hit(t) {
      const n = normAr(t);
      return words.every(function (w) { return n.indexOf(w) >= 0; });
    }
    (C.selectableCountries || []).forEach(function (co) {
      (co.grades || []).forEach(function (g) {
        if (g.hasContent && hit(g.name)) out.grades.push({ name: g.name, stage: g.stage || '' });
      });
    });
    Object.keys(C.subjectsById).forEach(function (k) {
      const s = C.subjectsById[k];
      if (!s.ready || !hit(s.name)) return;
      out.subjects.push({ id: s.id, name: s.name, grade: (C.gradeById[s.gradeId] || {}).name || '' });
    });
    Object.keys(C.lessonsById).forEach(function (k) {
      const l = C.lessonsById[k];
      if (!l.ready || !l.title || !hit(l.title)) return;
      out.lessons.push({ id: l.id, title: l.title, subject: l.subjectName || '', grade: (C.gradeById[l.gradeId] || {}).name || '' });
    });
    out.lessons.sort(function (a, b) { return a.title.length - b.title.length; });
    return out;
  }

  function searchRow(href, icon, title, sub) {
    return '<a class="lesson-row" href="' + href + '"><span class="lr-ico">' + DR.icon(icon) + '</span>' +
      '<span class="lr-t">' + esc(title) + (sub ? '<span>' + esc(sub) + '</span>' : '') + '</span></a>';
  }

  function searchHTML() {
    const q = searchQ.trim();
    if (normAr(q).length < 2) {
      return '<p class="tiny muted">اكتب حرفين على الأقل. البحث بيشتغل أوفلاين على اللي اتحمّل على جهازك.</p>';
    }
    const r = searchResults(q);
    const total = r.lessons.length + r.subjects.length + r.grades.length;
    let html = '<p class="tiny muted">' +
      (total ? DR.plural(total, 'نتيجة واحدة', 'نتيجتان', 'نتائج', 'نتيجة') : 'مفيش نتائج — جرّب كلمة أقصر') + '</p>';
    if (r.lessons.length) {
      html += '<h2 class="sec-h">دروس</h2>';
      r.lessons.slice(0, 40).forEach(function (l) {
        html += searchRow('#/explain/' + l.id, 'book', l.title, l.subject + (l.grade ? ' · ' + l.grade : ''));
      });
    }
    if (r.subjects.length) {
      html += '<h2 class="sec-h">مواد</h2>';
      r.subjects.slice(0, 20).forEach(function (s) {
        html += searchRow('#/subject/' + s.id, 'book', s.name, s.grade);
      });
    }
    if (r.grades.length) {
      html += '<h2 class="sec-h">صفوف</h2>';
      r.grades.forEach(function (g) {
        html += searchRow('#/grades', 'home', g.name, g.stage);
      });
    }
    return html;
  }

  DR.refreshSearch = function () {
    const box = document.getElementById('sres');
    if (box) box.innerHTML = searchHTML();
  };

  DR.actions['search-type'] = function (el) {
    searchQ = el.value || '';
    DR.refreshSearch();
  };

  DR.screens.search = function () {
    // بنوسّع البحث على دروس صفك: بنحمّل ملفات الترم مرة واحدة، وبعدها بتفضل أوفلاين
    if (!searchKick) {
      searchKick = true;
      const g = DR.C.gradeById[DR.S.state.gradeId];
      (g ? g.subjects || [] : []).forEach(function (s) {
        (s.terms || []).forEach(function (t) {
          if (!t.ready || !t.file || t.loaded || t.loading) return;
          DR.C.loadTerm(s.id, t.id).then(function () {
            if (DR.route().name === 'search') DR.refreshSearch();
          }).catch(function () {});
        });
      });
    }
    setTimeout(function () {
      const i = document.getElementById('searchInput');
      if (i && DR.route().name === 'search') i.focus();
    }, 40);
    return '<div class="screen">' +
      DR.topbar({ title: 'بحث', sub: 'في دروس ومواد صفك' }) +
      '<div class="pad">' +
      '<div class="field"><input id="searchInput" type="search" data-input="search-type" placeholder="اكتب اسم درس أو مادة" value="' + esc(searchQ) + '" autocomplete="off"></div>' +
      '<div id="sres">' + searchHTML() + '</div>' +
      '</div></div>';
  };

  /* ---------------- المادة ---------------- */
  DR.screens.subject = function (id) {
    const sub = C.subjectsById[id];
    if (!sub) return '';
    const grade = C.gradeById[sub.gradeId];
    const pct = S.subjectPct(sub);

    let html = '<div class="screen">' +
      DR.topbar({ title: sub.name, sub: grade.name }) +
      '<div class="pad">' +
      '<section class="subj-hero" style="--c:' + sub.color + '">' +
      '<span class="sh-ico" style="color:' + (sub.color || 'var(--primary)') + '">' + DR.subjectIcon(sub, 30) + '</span>' +
      '<div class="sh-t"><b>' + esc(sub.name) + '</b></div>' +
      (sub.ready ? DR.ring(pct, 64) : '') +
      '<div class="subj-stats">' + (sub.ready
        ? DR.plural(statsOf(sub).units, 'وحدة واحدة', 'وحدتان', 'وحدات', 'وحدة') + ' · ' + DR.plural(statsOf(sub).ready, 'درس واحد', 'درسان', 'دروس', 'درس') + ' · ' + DR.plural(statsOf(sub).questions, 'سؤال واحد', 'سؤالان', 'أسئلة', 'سؤال') + ((statsOf(sub).exams || 0) ? ' · ' + DR.plural(statsOf(sub).exams, 'امتحان واحد', 'امتحانان', 'امتحانات', 'امتحانًا') : '')
        : (sub.plan
            ? 'مش منشور من الأزهر · ' + (((sub.plan.units || []).length) ? DR.plural((sub.plan.units || []).length, 'وحدة واحدة في الخطة', 'وحدتان في الخطة', 'وحدات في الخطة', 'وحدة في الخطة') : 'الخطة بدون وحدات')
            : 'المنهج قيد التجهيز')) + '</div>' +
      '</section>';

    if (sub.plan && !sub.ready) {
      html += planBlock(sub, sub.plan);
    } else if (!sub.ready) {
      const readyInGrade = grade.subjects.filter(s => s.ready);
      html += '<div class="card empty big"><span class="e-ico">🚧</span>' +
        '<b>منهج ' + esc(sub.name) + ' قيد التجهيز</b>' +
        '<span>البرنامج جاهز لاستقبال المنهج كاملًا بالوحدات والدروس والأسئلة والامتحانات. يُكتب المحتوى مادة مادة، وأول مادة نزلت كاملة: ' +
        (readyInGrade.length ? readyInGrade.map(s => esc(s.name)).join(' · ') : 'لا يوجد بعد') + '.</span>' +
        (readyInGrade.length
          ? '<a class="btn btn-primary" href="#/subject/' + readyInGrade[0].id + '">افتح ' + esc(readyInGrade[0].name) + '</a>'
          : '<a class="btn btn-primary" href="#/grades">اختر صفًا آخر</a>') +
        '</div>';
    } else {
      const terms = sub.terms.slice().sort(function (a, b) {
        const sel = S.state.termId;
        return (b.id === sel ? 1 : 0) - (a.id === sel ? 1 : 0);
      });

      // كل ترم جاهز بيتحمّل، وكل ترم بيظهر قسم لوحده بعنوانه
      terms.forEach(function (t) {
        if (t.ready && t.file && !t.loaded && !t.loading && !t.error) {
          C.loadTerm(sub.id, t.id).then(function () { DR.render(); }).catch(function () { DR.render(); });
        }
      });

      terms.forEach(function (term) {
        const lessonsN = term.units.reduce(function (n, u) { return n + u.lessons.length; }, 0);
        html += '<section class="term-block">' +
          '<div class="term-title"><b>' + esc(term.name) + '</b>' +
          (term.ready ? '<span>' + DR.plural(term.units.length, 'وحدة واحدة', 'وحدتان', 'وحدات', 'وحدة') + ' · ' + DR.plural(lessonsN, 'درس واحد', 'درسان', 'دروس', 'درس') + '</span>'
                      : '<span>المنهج بيتجهّز</span>') + '</div>' +
          (term.partial_note ? '<p class="term-note">' + esc(term.partial_note) + '</p>' : '');
        if (!term.ready) { html += '</section>'; return; }
        if (term.file && !term.loaded) {
          html += term.error
            ? '<div class="card empty big"><span class="e-ico">📡</span><b>لم أتمكن من تنزيل منهج ' + esc(term.name) + '</b>' +
              '<span>' + esc(term.error) + '</span>' +
              '<button class="btn btn-primary" data-act="retry-term" data-sub="' + sub.id + '" data-term="' + term.id + '">أعد المحاولة</button></div>'
            : '<div class="card empty big"><span class="boot-spin"></span><b>جارٍ تنزيل منهج ' + esc(term.name) + '…</b>' +
              '<span>مرة واحدة بس، وبعدها بيفتح أوفلاين.</span></div>';
          html += '</section>';
          return;
        }
      const videoLessons = [];
      (term && term.loaded ? term.units : []).forEach(function (unit, ui) {
        const readyCount = unit.lessons.filter(l => l.ready).length;
        html += '<section class="unit">' +
          '<div class="unit-h"><span class="u-n">' + DR.arNum(unit.order || ui + 1) + '</span><b dir="auto">' + esc(unit.name) + '</b>' +
          '<span class="u-c">جاهز ' + readyCount + ' من ' + unit.lessons.length + '</span></div>';

        unit.lessons.forEach(function (l, li) {
          const typeTag = (l.type && l.type !== 'درس' && l.title.indexOf(l.type) === -1)
            ? '<span class="type-tag">' + esc(l.type) + '</span>' : '';
          // فيديوهات المادة: بنجمع بس الدروس اللي ليها فيديو فعلاً
          if (l.video || l.download) videoLessons.push({ id: l.id, title: l.title, unit: unit.name, video: l.video || '', download: !!l.download });
          if (!l.ready) {
            html += '<div class="lesson-row locked">' +
              '<span class="lr-ico"><span class="lr-lock">' + DR.icon('lock') + '</span></span>' +
              '<span class="lr-t">' + titleHtml(l.title) + ' ' + typeTag +
              '<span>' + (l.page ? 'صفحة ' + DR.arNum(l.page) + ' · ' : '') + 'المنهج قيد التجهيز</span></span>' +
              '<span class="soon-chip">قريبًا</span></div>';
            return;
          }
          const lvls = l.examCount || l.levels.length || l.exams.length || 5;
          const done = S.isComplete(l.id, lvls);
          const passed = S.passedCount(l.id);
          html += '<a class="lesson-row" href="' + lessonHref(l) + '">' +
            '<span class="lr-ico ' + (done ? 'done' : '') + '" style="--c:' + sub.color + '">' +
            (done ? DR.icon('check') : DR.arNum(li + 1)) + '</span>' +
            '<span class="lr-t">' + titleHtml(l.title) + ' ' + typeTag +
            '<span>' + DR.num(l.questionCount || l.questions.length) + ' سؤال · ' + DR.num(lvls) + ' امتحانات' +
            (done ? ' · أتممته ✓' : (passed ? ' · ' + DR.plural(passed,'مستوى واحد','مستويان','مستويات','مستوى') : '')) + '</span></span>' +
            '<span class="lr-dots">' + DR.dots(l.id, lvls, 10) + '</span></a>';
        });
        (unit.extraLessons || []).forEach(function (l) {
          if (!l.ready) return;
          const lvls = l.examCount || l.levels.length || l.exams.length || 5;
          html += '<a class="lesson-row extra-lesson" href="' + lessonHref(l) + '">' +
            '<span class="lr-ico extra" style="--c:' + sub.color + '">➕</span>' +
            '<span class="lr-t">' + titleHtml(l.title) + ' <span class="type-tag">إضافي</span>' +
            '<span>' + DR.num(l.questionCount || l.questions.length) + ' سؤال · ' + DR.num(lvls) + ' امتحانات · ليست جزءًا من المنهج</span></span>' +
            '<span class="lr-dots">' + DR.dots(l.id, lvls, 10) + '</span></a>';
        });
        html += '</section>';
      });

      // امتحانات سابقة: قسمين منفصلين — الأوراق الحقيقية في «امتحانات سابقة»،
      // والتدريب المولَّد من شرح الدرس في قسم لوحده، عشان محدش يحسب المولَّد أرشيف وزارة.
      const past = (term && term.pastExams) || [];
      const pastReal = past.filter(function (e) {
        return e.paperClass !== 'generated_practice' && e.paperClass !== 'ministry_weekly';
      });
      // الورقة المولَّدة ما تت عرضش غير لما تتبني كاملة: وقت التحميل بتبان بسؤال واحد
      // فبتطلع «١ أسئلة» والطالب يحسب البرنامج بايظ. أقل من ٥ أسئلة = مش ورقة.
      const pastGen = past.filter(function (e) {
        return e.paperClass === 'generated_practice' && (e.count || 0) >= 5;
      });
      const pastWeekly = past.filter(function (e) { return e.paperClass === 'ministry_weekly'; });
      function pastSection(list, title, icon, note) {
        if (!list.length) return '';
        const order = ['official_administered', 'ministry_assessment', 'official_model_paper', 'published_monthly_model', 'training'];
        const groups = {};
        list.forEach(function (e) { (groups[e.paperClass] = groups[e.paperClass] || []).push(e); });
        let out = '<section class="unit past-exams">' +
          '<div class="unit-h"><span class="u-n">' + icon + '</span><b' + (/[A-Za-z]/.test(title || '') && !/[\u0600-\u06FF]/.test(title || '') ? ' dir="ltr"' : '') + '>' + title + '</b>' +
          '<span class="u-c">' + DR.plural(list.length,'ورقة واحدة','ورقتان','أوراق','ورقة') + '</span></div>' +
          (note ? '<div class="past-note" style="padding:0 14px 8px">' + note + '</div>' : '');
        // أي نوع ورقة مش في الترتيب المعروف (زي ministry_weekly وgenerated_practice)
        // كان بيتعرض عنوانه من غير ولا ورقة — بنكمّل بكل الأنواع الباقية.
        const classes = order.filter(function (c) { return groups[c] && groups[c].length; })
          .concat(Object.keys(groups).filter(function (c) { return order.indexOf(c) < 0; }));
        classes.forEach(function (cls) {
          const group = groups[cls];
          if (!group || !group.length) return;
          out += '<div class="past-group"><div class="past-gh">' + esc(C.pastClassLabel(cls)) +
            ' <span>' + group.length + '</span></div>';
          group.forEach(function (e) { out += pastRow(e); });
          out += '</div>';
        });
        return out + '</section>';
      }
      function pastRow(e) {
        const openable = !!((e.items && e.items.length) || (e.essayCount || 0) > 0);
        const href = '#/pastexam/' + sub.id + '/' + term.id + '/' + e.id;
        // المولَّد بيتسمّى «تدريب» في الواجهة، مش «امتحان» — عشان الطالب ما يحسبهوش ورقة وزارة.
        const isGen = e.paperClass === 'generated_practice';
        const shownTitle = isGen ? String(e.title || '').replace(/امتحان/g, 'تدريب') : e.title;
        const genChip = isGen ? '<span class="past-essay-chip">تدريب وليس امتحانًا</span>' : '';
        const meta = '<span>' + (e.year ? esc(e.year) + ' · ' : '') +
          ((e.count || e.essayCount) ? DR.plural((e.count || e.essayCount),'سؤال واحد','سؤالان','أسئلة','سؤالًا') : '') + genChip +
          (e.essayCount ? '<span class="past-essay-chip">+ ' + DR.plural(e.essayCount,'سؤال مقالي داخل الورقة','سؤالان مقاليان داخل الورقة','أسئلة مقالية داخل الورقة','سؤالًا مقاليًا داخل الورقة') + '</span>' : '') +
          (e.source ? ' · ' + esc(e.source) : '') + '</span>' +
          (e.paperClass === 'published_monthly_model'
            // نموذج شهري منشور من سلسلة تجارية: المفتاح منشور مع الورقة نفسها، ومش مفتاح وزارة
            ? '<span class="past-note">الإجابات من المفتاح المنشور مع الورقة — مش مفتاح وزارة</span>'
            : (e.officialAnswerKey === false
              // بنقرأ تنويه الورقة نفسها؛ والجملة الثابتة احتياطي لو مفيش تنويه مسجّل
              ? '<span class="past-note">' + esc(e.answerNote || 'الإجابات من إعداد البرنامج — مش من الوزارة') + '</span>'
              : (e.answerNote ? '<span class="past-note">الإجابات مراجَعة وغير منشورة من الوزارة</span>' : '')));
        return openable
          ? '<a class="lesson-row past-row" href="' + href + '">' +
            '<span class="lr-t"><b dir="' + (DR.isLatinText(shownTitle) ? 'ltr' : 'auto') + '"' + (DR.isLatinText(shownTitle) ? ' class="lat-num"' : '') + '>' + esc(shownTitle) + '</b>' + meta + '</span>' +
            '<span class="lr-dots">' + DR.icon('play') + '</span></a>'
          : '<div class="lesson-row past-row">' +
            '<span class="lr-t"><b dir="' + (DR.isLatinText(shownTitle) ? 'ltr' : 'auto') + '"' + (DR.isLatinText(shownTitle) ? ' class="lat-num"' : '') + '>' + esc(shownTitle) + '</b>' + meta + '</span>' +
            '<span class="soon-chip">قريبًا</span></div>';
      }
      html += pastSection(pastReal, 'امتحانات سابقة', '📄', '');
      html += pastSection(pastWeekly, 'تدريبات الوزارة الأسبوعية', '📝',
        'هذه أوراق الأداءات والتقييمات الأسبوعية من كتاب الوزارة — تدريب، وليست امتحانات سابقة.');
      html += pastSection(pastGen, 'تدريب مولَّد من شرح الدرس — ليس من الوزارة', '🧠',
        'هذه أسئلة مولَّدة من شرح الدرس نفسه، وليست أوراق امتحانات رسمية، ولا علاقة لها بالوزارة.');
      // قسم الفيديوهات: ما بيظهرش خالص لو المادة ملهاش فيديوهات (ولا بيعطّل أي حاجة)
      if (videoLessons.length) {
        html += '<section class="unit vids-sec">' +
          '<div class="unit-h"><span class="u-n">🎬</span><b>فيديوهات المادة</b>' +
          '<span class="u-c">' + DR.plural(videoLessons.length, 'فيديو واحد', 'فيديوهان', 'فيديوهات', 'فيديو') + '</span></div>';
        videoLessons.forEach(function (v) {
          html += '<a class="lesson-row vid-row" href="#/lesson/' + v.id + '">' +
            '<span class="lr-ico vid-ico">' + DR.icon('play') + '</span>' +
            '<span class="lr-t">' + titleHtml(v.title) +
            '<span>' + esc(v.unit) + (v.download ? ' · بيتشاهد أوفلاين' : ' · على يوتيوب') + '</span></span>' +
            '<span class="lr-dots">' + DR.icon('back') + '</span></a>';
        });
        html += '</section>';
      }
      });
    }

    html += '</div></div>';
    return html;
  };

  /* عنوان الدرس ما يتقطعش بنقط: ٣ سطور كاملة، ولو لسه طويل الخط يصغّر درجة */
  function fitLessonTitles() {
    const list = document.querySelectorAll('.lesson-row .lr-t b');
    if (!list.length) return;
    // قراءة كل الارتفاعات الأول وبعدها الكتابة: قراءة/كتابة متبادلة على مئات الصفوف
    // كانت بتعمل reflow لكل عنوان وتبطّئ فتح المادة على الموبايل.
    const items = [];
    for (let i = 0; i < list.length; i++) {
      list[i].classList.remove('fit-2', 'fit-3');
      items.push(list[i]);
    }
    const lh = parseFloat(getComputedStyle(items[0]).lineHeight) || 20;
    const tall = items.map(function (b) { return b.scrollHeight > lh * 3 + 2; });
    items.forEach(function (b, i) { if (tall[i]) b.classList.add('fit-2', 'fit-3'); });
  }


  /* عنوان الدرس: العربي واللاتيني كل واحد في سطر لوحده، ومفيش لزق بينهم */
  function titleParts(t) {
    const s = String(t || '').trim();
    const parts = [];
    let cur = '', curType = '';
    for (let i = 0; i < s.length; i++) {
      const ch = s[i];
      const t2 = /[\u0600-\u06FF]/.test(ch) ? 'ar' : (/[A-Za-z]/.test(ch) ? 'en' : (curType || 'other'));
      if (curType && t2 !== curType && (t2 === 'ar' || t2 === 'en')) {
        parts.push({ type: curType, text: cur });
        cur = ''; curType = t2;
      } else if (!curType) curType = t2;
      cur += ch;
    }
    if (cur) parts.push({ type: curType, text: cur });
    return parts.filter(function (p) { return p.text.trim(); });
  }

  function titleHtml(t) {
    const parts = titleParts(t);
    if (parts.length < 2) return '<b dir="auto"' + (DR.isLatinText(t) ? ' class="lat-num"' : '') + '>' + esc(t) + '</b>';
    return '<b class="lr-title" dir="auto">' + parts.map(function (p) {
      const cls = p.type === 'en' ? 'tt-en' : 'tt-ar';
      const dir = p.type === 'en' ? 'ltr' : 'rtl';
      return '<span class="' + cls + '" dir="' + dir + '">' + esc(p.text.trim()) + '</span>';
    }).join('') + '</b>';
  }

  DR.after.subject = function () { fitLessonTitles(); };
  DR.after.home = function () { fitLessonTitles(); };

  DR.actions['retry-term'] = function (el) {
    const subId = el.getAttribute('data-sub');
    const termId = el.getAttribute('data-term');
    const sub = C.subjectsById[subId];
    const term = sub && sub.terms.filter(function (t) { return t.id === termId; })[0];
    if (term) { term.error = ''; term.loading = false; }
    DR.render();
  };

  DR.actions['pick-term'] = function (el) {
    termPick[el.getAttribute('data-sub')] = el.getAttribute('data-term');
    DR.render();
  };

  /* ---------------- الدرس ---------------- */
  DR.screens.lesson = function (id) {
    const l = C.lessonsById[id];
    if (!l) {
      const sid = C.lessonSubjectId(id);
      const sub = C.subjectsById[sid];
      if (!sub) { setTimeout(function () { DR.go('/grades'); }, 0); return ''; }
      if (DR._lessonMiss[id]) return notFoundScreen(id);
      if (DR._loadingLesson !== id) {
        DR._loadingLesson = id;
        C.loadSubject(sid).then(function () {
          DR._loadingLesson = '';
          if (!C.lessonsById[id]) { DR._lessonMiss[id] = true; }
          DR.render();
        })
          .catch(function () { DR._loadingLesson = ''; DR._lessonMiss[id] = true; DR.render(); });
      }
      return '<div class="screen">' + DR.topbar({ title: 'بنفتح الدرس…' }) +
        '<div class="pad"><div class="card empty big"><span class="boot-spin"></span><b>جارٍ تنزيل الدرس</b>' +
        '<span>لحظة واحدة…</span></div></div></div>';
    }
    // بننزّل ملف الدرس في الخلفية أول ما الصفحة تفتح، عشان «ابدأ» يبقى جاهز فورًا
    if (l.ready && l.file && !l.loaded && !l.loading && !l.error && !DR._preloading[l.id]) {
      DR._preloading[l.id] = true;
      C.loadLesson(l.id).then(function () { DR.render(); }).catch(function () {});
    }

    const totalLevels = (C.baseLevels ? C.baseLevels(l) : (l.examCount || l.exams.length || 5));
    const qCount = l.questionCount || l.questions.length;
    const cur = S.currentLevel(l.id, totalLevels);
    const rec = S.lessonRec(l.id);
    const bankPct = qCount ? Math.min(100, Math.round((rec.answered || 0) / qCount * 100)) : 0;
    const coreLevels = (l.levels || []).filter(function (x) { return !x.extra; });
    const levelMeta = coreLevels.length ? coreLevels : l.exams.filter(function (ex) { return !ex.extra; }).map(function (ex) {
      return { level: ex.level, label: ex.levelLabel, passPercent: ex.passPercent, totalScore: ex.totalScore, minutes: ex.minutes, count: ex.items.length };
    });
    const hasVideo = !!(l.video || l.video_id || l.download);
    const done = S.isComplete(l.id, totalLevels);
    S.noteLesson(l);

    let html = '<div class="screen">' +
      DR.topbar({ title: l.title, sub: l.subjectName + ' · ' + l.unitName + (curriculumLabel() ? ' · ' + curriculumLabel() : '') }) +
      '<div class="pad">' +
      '<section class="lesson-hero" style="--c:' + l.subjectColor + '">' +
      '<span class="lh-pill">' + DR.subjectIcon(l, 16) + ' ' + esc(l.subjectName) + ' · ' + esc(l.gradeName) + '</span>' +
      '<h1 dir="auto"' + (DR.isLatinText(l.title) ? ' class="lat-num"' : '') + '>' + esc(l.title) + '</h1>' +
      '<div class="lh-meta">' +
      (l.page ? '<span class="meta-chip">📖 صفحة ' + DR.arNum(l.page) + ' في الكتاب</span>' : '') +
      (l.type && l.type !== 'درس' ? '<span class="meta-chip">' + esc(l.type) + '</span>' : '') +
      '</div>' +
      '<div class="lh-prog">' + DR.dots(l.id, totalLevels) +
      (totalLevels > 0 ? '<span>' + (done ? 'أتممت الدرس 🎉' : 'المستوى ' + cur + ' من ' + totalLevels) + '</span>' : '') + '</div>' +
      '</section>';

    if (!l.ready) {
      html += '<div class="card empty big"><span class="e-ico">🚧</span>' +
        '<b>الدرس ده قيد التجهيز</b>' +
        '<span>الدرس موجود في المنهج، وستُضاف أسئلته وامتحاناته قريبًا.</span>' +
        (l.objectives.length ? '<div class="obj-list">' + l.objectives.map(o => '<span>' + esc(o) + '</span>').join('') + '</div>' : '') +
        '<a class="btn btn-ghost" href="#/subject/' + l.subjectId + '">رجوع للمنهج</a></div></div></div>';
      return html;
    }

    html +=
      /* ١) الشرح */
      '<article class="card block">' +
      '<div class="block-h"><span class="bh-ico">🎬</span><b>الشرح</b>' +
      '<span class="bh-tag">فيديو الدرس</span></div>' +
      (l.hasExplanation
        ? '<a class="ex-link" href="#/explain/' + l.id + '">' + DR.icon('book') + ' اقرأ شرح الدرس المكتوب</a>'
        : '') +
      (hasVideo
        ? '<div class="vid-wrap" data-lesson="' + l.id + '"><div class="vid-slot"><span class="tiny">بجهّز الفيديو…</span></div></div>' +
          '<div class="vid-actions" id="vidActions"></div>'
        : '<div class="vid-empty"><span class="ve-ico">🎬</span><b>فيديو الدرس لم يُسجَّل بعد</b>' +
          '<span>كل درس سيصدر له فيديو شرح على قناتنا على يوتيوب، ويُحمَّل على الهاتف مرة واحدة ويُشاهد دون إنترنت. الدرس جاهز بأسئلته وامتحاناته حتى نزول الفيديو.</span></div>') +
      '</article>' +

      /* المفردات — جدول بدل السرد */
      ((l.vocab && l.vocab.length)
        ? '<article class="card block vocab-block">' +
          '<div class="block-h"><span class="bh-ico">📒</span><b>المفردات</b>' +
          '<span class="bh-tag">' + DR.arNum(l.vocab.length) + ' كلمة</span></div>' +
          DR.vocabTable(l.vocab) +
          '</article>'
        : '') +
      /* أهداف الدرس */
      (l.objectives.length
        ? '<article class="card block"><div class="block-h"><span class="bh-ico">🎯</span><b>ماذا ستتعلم في الدرس؟</b></div>' +
          '<div class="obj-list">' + l.objectives.map(o => '<span>' + esc(o) + '</span>').join('') + '</div></article>'
        : '') +

      /* ٢) الأسئلة */
      '<article class="card block">' +
      '<div class="block-h"><span class="bh-ico">✏️</span><b>الأسئلة</b>' +
      '<span class="bh-tag">' + DR.plural(qCount,'سؤال واحد','سؤالان','أسئلة','سؤالًا') + (l.hasExtra && l.extraCount ? ' · منها ' + l.extraCount + ' تدريب إضافي' : '') + '</span></div>' +
      '<p class="block-p">بنك أسئلة الدرس كله — تُجيب وتشاهد التصحيح، ولماذا هذه الإجابة صحيحة، ولماذا اختيارك غلط.</p>' +
      '<div class="mini-stats"><span><b>' + (rec.answered || 0) + '</b> إجابة</span>' +
      '<span><b>' + (rec.correct || 0) + '</b> صح</span>' +
      '<span><b>' + bankPct + '%</b> من البنك</span></div>' +
      '<button class="btn btn-primary wide" data-act="start-bank" data-id="' + l.id + '">ابدأ الأسئلة</button>' +
      '</article>' +

      /* ٣) الامتحانات */
      '<article class="card block">' +
      '<div class="block-h"><span class="bh-ico">🏆</span><b>الامتحانات</b>' +
      '<span class="bh-tag">' + totalLevels + ' مستويات</span></div>' +
      '<p class="block-p">كل مستوى امتحان كامل بدرجاته ونسبة نجاحه. النجاح فيه يفتح الذي يليه.</p>' +
      '<div class="levels">';

    // مجموع الامتحان اللي بيتصحح آليًا: السؤال المقالي مش داخل الدرجة (زي splitOpen في quizview)
    function autoTotalOf(ex, fallback) {
      if (!ex || !ex.items || !ex.items.length) return fallback;
      let hasOpen = false, total = 0;
      ex.items.forEach(function (it) {
        if (it && it.q && it.q.type === 'open') { hasOpen = true; return; }
        total += Number(it.score) || 0;
      });
      return (hasOpen && total > 0) ? total : fallback;
    }
    function autoTotalFor(level, fallback) {
      const ex = (l.exams || []).filter(function (e) { return !e.extra && Number(e.level) === Number(level); })[0];
      return autoTotalOf(ex, fallback);
    }

    levelMeta.forEach(function (m) {
      const lv = S.level(l.id, m.level);
      const unlocked = S.isLevelUnlocked(l.id, m.level);
      const totalScore = autoTotalFor(m.level, m.totalScore || 100);
      let state = 'locked', label = 'مغلق حتى النجاح في المستوى السابق', btn = 'مقفول';
      if (lv.passed) { state = 'passed'; label = 'نجحت فيه · أفضل نتيجة ' + lv.best + '/' + totalScore; btn = 'أعد'; }
      else if (unlocked) { state = 'open'; label = (lv.tries ? 'أحسن نتيجة ' + lv.best + '/' + totalScore + ' · ' : '') + 'نجاح ' + (m.passPercent || 50) + '٪'; btn = 'ابدأ'; }
      html += '<div class="lvl ' + state + '">' +
        '<span class="lvl-n">' + (lv.passed ? '✓' : m.level) + '</span>' +
        '<span class="lvl-t"><b>' + (m.label ? 'المستوى ' + m.level + ' · ' + esc(m.label) : 'المستوى ' + m.level) + '</b>' +
        '<span>' + label + (m.minutes ? ' · ' + m.minutes + ' دقيقة' : '') + (m.count ? ' · ' + DR.plural(m.count,'سؤال واحد','سؤالان','أسئلة','سؤالًا') : '') + '</span></span>' +
        (unlocked
          ? '<button class="btn btn-sm ' + (lv.passed ? 'btn-ghost' : 'btn-primary') + '" data-act="start-exam" data-id="' + l.id + '" data-l="' + m.level + '">' + btn + '</button>'
          : '<span class="lvl-lock">' + DR.icon('lock') + '</span>') +
        '</div>';
    });

    html += '</div>' +
      (done ? '<div class="done-note">' + DR.icon('check') + ' أتممت الدرس ونجحت في كل المستويات.</div>' : '') +
      '</article>' +

      /* تدريب إضافي: امتحانات مفتوحة، مش مستويات ومش بتقفل حاجة */
      (((l.extraExams && l.extraExams.length) || (l.practiceLevels && l.practiceLevels.length))
        ? '<article class="card block"><div class="block-h"><span class="bh-ico">➕</span><b>تدريب إضافي</b>' +
          '<span class="bh-tag">' + ((l.extraExams && l.extraExams.length) || l.practiceLevels.length) + ' تدريب · مفتوح</span></div>' +
          '<p class="block-p">تدريبات إضافية على الدرس نفسه — مفتوحة دائمًا، ليست مستويات ولا تغلق ما بعدهادها.</p>' +
          '<div class="levels">' +
          (function () {
            if (l.extraExams && l.extraExams.length) return DR._showAllExtra ? l.extraExams : l.extraExams.slice(0, 8);
            const pl = l.practiceLevels || [];
            return DR._showAllExtra ? pl : pl.slice(0, 8);
          })().map(function (ex, i) {
            const best = S.level(l.id, ex.level);
            return '<div class="lvl open">' +
              '<span class="lvl-n">' + (i + 1) + '</span>' +
              '<span class="lvl-t"><b>' + esc(ex.title || ex.label || ('تدريب إضافي ' + (i + 1))) + '</b>' +
              '<span>' + ((ex.items && ex.items.length) || ex.count || 0) + ' سؤال · النجاح ' + (ex.passPercent || ex.pass_percentage || 50) + '٪' +
              (best && best.best ? ' · أحسن نتيجة ' + best.best + '/' + autoTotalOf(ex, ex.totalScore || 100) : '') + '</span></span>' +
              '<button class="btn btn-sm btn-ghost" data-act="start-exam" data-id="' + l.id + '" data-l="' + ex.level + '" data-extra="1">ابدأ</button>' +
              '</div>';
          }).join('') +
          '</div>' +
          ((((l.extraExams && l.extraExams.length) || (l.practiceLevels && l.practiceLevels.length))) > 8
            ? (DR._showAllExtra
                ? '<button class="btn btn-sm btn-ghost" data-act="toggle-extra">اعرض أقل</button>'
                : '<button class="btn btn-sm btn-ghost" data-act="toggle-extra">اعرض كل التدريبات (' + ((l.extraExams && l.extraExams.length) || l.practiceLevels.length) + ')</button>')
            : '') +
          '</article>'
        : '') +
      '</div></div>';
    return html;
  };

  /* ---------------- شرح الدرس (أول حاجة الطالب يشوفها) ---------------- */
  // شاشة «الدرس غير موجود» — بتقفل أي محاولة تحميل فاشلة بدل ما الصفحة تفضل تلف
  function notFoundScreen(id) {
    return '<div class="screen">' + DR.topbar({ title: 'الدرس غير موجود' }) +
      '<div class="pad"><div class="card empty big"><span class="e-ico">🔍</span>' +
      '<b>لم نعثر على هذا الدرس</b>' +
      '<span>قد يكون الرابط قديمًا أو تغيّر مكان الدرس.</span>' +
      '<a class="btn btn-primary" href="#/grades">اختار صفك من الأول</a></div></div></div>';
  }

  function explainLoading(l, sub) {
    return '<div class="screen explain-screen">' +
      DR.topbar({ title: l ? l.title : 'بنفتح الدرس…', sub: sub || '' }) +
      '<div class="pad ex-pad">' +
      '<div class="card empty big"><span class="boot-spin"></span><b>بنفتح الدرس…</b>' +
      '<span>لحظة واحدة…</span></div></div></div>';
  }

  // بنحوّل على صفحة الدرس من غير ما نسيب الشاشة دي في تاريخ التنقل
  function skipToLesson(l) {
    try { history.replaceState(null, '', '#/lesson/' + l.id); }
    catch (e) { setTimeout(function () { DR.go('/lesson/' + l.id); }, 0); return; }
    setTimeout(function () { DR.render(); }, 0);
  }

  DR.screens.explain = function (id) {
    const l = C.lessonsById[id];

    // الدرس لسه ما اتحمّلش من ملف الترم — بنجيب الترم الأول
    if (!l) {
      const sid = C.lessonSubjectId(id);
      const sub = C.subjectsById[sid];
      if (!sub) { setTimeout(function () { DR.go('/grades'); }, 0); return ''; }
      // الدرس غير موجود بعد ما نزّلنا المادة؟ بنوقف المحاولة ونقول للطالب، مش نلف في حلقة
      if (DR._lessonMiss[id]) return notFoundScreen(id);
      if (DR._loadingLesson !== id) {
        DR._loadingLesson = id;
        C.loadSubject(sid).then(function () {
          DR._loadingLesson = '';
          if (!C.lessonsById[id]) { DR._lessonMiss[id] = true; }
          DR.render();
        })
          .catch(function () { DR._loadingLesson = ''; DR._lessonMiss[id] = true; DR.render(); });
      }
      return explainLoading(null, '');
    }

    // ملف الدرس فيه الشرح نفسه — بننزّله في الخلفية
    if (l.ready && l.file && !l.loaded && !l.loading && !l.error && !DR._preloading[l.id]) {
      DR._preloading[l.id] = true;
      C.loadLesson(l.id).then(function () { DR.render(); }).catch(function () { DR.render(); });
    }

    const subLine = l.subjectName + ' · ' + l.unitName + (curriculumLabel() ? ' · ' + curriculumLabel() : '');

    // درس من غير شرح: الشاشة بتتخطى لوحدها وتفتح الدرس زي الأول
    if (l.loaded && !(l.explanation || []).length) {
      skipToLesson(l);
      return explainLoading(l, subLine);
    }

    // ملف الدرس ما نزلش: لو عارفين إن فيه شرح بنورّي زرار المحاولة، وإلا بنرجع لصفحة الدرس زي الأول
    if (l.error) {
      if (!l.hasExplanation) { skipToLesson(l); return explainLoading(l, subLine); }
      return '<div class="screen explain-screen">' + DR.topbar({ title: l.title, sub: subLine }) +
        '<div class="pad ex-pad"><div class="card empty big"><span class="e-ico">📡</span>' +
        '<b>لم أتمكن من تنزيل الدرس</b><span>' + esc(l.error) + '</span>' +
        '<button class="btn btn-primary" data-act="retry-lesson" data-id="' + l.id + '">أعد المحاولة</button></div></div></div>';
    }

    // درس لسه بيتجهّز: مكانه صفحة الدرس
    if (!l.ready) {
      skipToLesson(l);
      return explainLoading(l, subLine);
    }

    if (!l.loaded) return explainLoading(l, subLine);

  // نص عربي وإنجليزي مخلوط: نعزل كل مقطع عربي في <bdi dir="rtl"> عشان اتجاهه ما يقلبش الجملة
  const AR_RUN = /[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF][\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF\s\u060C\u061B\u061F\u00AB\u00BB\u2026\u0660-\u0669.,!?():;'"\/\-\u2013\u2014]*[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]|[\u0600-\u06FF\u0750-\u077F\uFB50-\uFDFF\uFE70-\uFEFF]/g;
  // النص بيتعرض زي ما هو مع عزل المقتبس «...» (FSI/PDI) — من غير تقسيمه لـ<bdi>
  // لكل مقطع عربي، لأن التقسيم ده كان بيخلي علامات «» تقفز مكانها جوه السطر.
  function bidiHtml(p) {

    return DR.bidiHtml(p);
  }

  // النص المقتبس «...» بيتعزل كوحدة واحدة (FSI/PDI) عشان علاماته ما تقفزش
  // لما السطر فيه حروف لاتينية أو رموز، وبعدها بنعلّم الكلمة المشروحة بخط أعرض.
  const QUOTE = /\u2068([\s\S]*?)\u2069/g;
  function isolateQuotes(s) {
    return String(s == null ? '' : s).replace(/«([^»]{1,160})»/g, function (_, inner) {
      return '\u2068«' + inner + '»\u2069';
    });
  }

  // ---------- جداول الشرح: كلمة/معنى، غلط/صح، خطوة/إيه نعمله ----------
  function tableKind(heading) {
    const h = String(heading || '');
    if (/مفردات|معاني|معنى المفردات/.test(h)) return 'vocab';
    if (/أخطاء|اخطاء/.test(h)) return 'errors';
    if (/^طريقة|طرق|خطوات/.test(h)) return 'steps';
    return '';
  }

  function cell(raw) {
    const html = bidiHtml(isolateQuotes(String(raw == null ? '' : raw).trim()))
      .replace(QUOTE, '<b class="ex-term">\u2068$1\u2069</b>');
    return html;
  }

  function buildTable(kind, body) {
    const rows = [];
    body.forEach(function (raw, i) {
      const t = String(raw == null ? '' : raw).trim();
      if (!t) return;
      if (kind === 'vocab') {
        const m = t.match(/^«([^»]{1,80})»\s*([\s\S]*)$/);
        if (m) rows.push([cell('«' + m[1] + '»'), cell(m[2].replace(/^[،,.:]\s*/, ''))]);
        else rows.push([cell(t), '']);
        return;
      }
      if (kind === 'errors') {
        const parts = t.split(/،?\s*و?الصواب\s*/);
        if (parts.length >= 2) {
          const wrong = parts[0].replace(/^و?غلط\s+(إننا\s+)?/, '').trim();
          const right = parts.slice(1).join(' والصواب ').trim();
          rows.push([cell(wrong || parts[0]), cell(right)]);
        } else {
          rows.push([cell(t.replace(/^و?غلط\s+(إننا\s+)?/, '')), '']);
        }
        return;
      }
      // steps: الخطوة الأولى عمود رقم، والتانية إيه اللي نعمله
      rows.push([cell(String(i + 1)), cell(t)]);
    });
    return rows;
  }

  function renderTable(kind, heading, body) {
    const rows = buildTable(kind, body);
    const filled = rows.filter(function (r) { return r[1]; }).length;
    // محتاجين صف واحد على الأقل فيه عمودين، وإلا نعرض القسم بنود عادية
    if (rows.length < 2 || (kind !== 'steps' && filled < 1)) return '';
    const heads = kind === 'vocab' ? ['الكلمة', 'معناها']
      : kind === 'errors' ? ['الغلط', 'الصواب']
        : ['الخطوة', 'إيه اللي نعمله'];
    let out = '<div class="ex-table-wrap"><table class="ex-table ex-table--' + kind + '">' +
      '<thead><tr><th>' + heads[0] + '</th><th>' + heads[1] + '</th></tr></thead><tbody>';
    rows.forEach(function (r) {
      out += r[1]
        ? '<tr><td class="k">' + r[0] + '</td><td class="v">' + r[1] + '</td></tr>'
        : '<tr><td class="full" colspan="2">' + r[0] + '</td></tr>';
    });
    return out + '</tbody></table></div>';
  }

  // كل بند في الشرح عنصر لوحده: عنوان فرعي لو سطر قصير من غير نقطة، وإلا بند عادي
  function exParagraph(p) {
    const raw = String(p == null ? '' : p).trim();
    if (!raw) return '';
    const html = bidiHtml(isolateQuotes(raw)).replace(QUOTE, '<b class="ex-term">\u2068$1\u2069</b>');
    const isSub = raw.length <= 46 && !/[.،:؛!؟]$/.test(raw) && raw.indexOf('«') < 0;
    if (isSub) return '<p class="ex-sub" dir="auto">' + html + '</p>';
    return '<p class="ex-item" dir="auto">' + html + '</p>';

  }

    const secs = l.explanation || [];
    // نطاق جسم الدرس: الصفحات المتصلة اللي بتبدأ من صفحة الدرس. أي قسم صفحته بعيدة
    // (زي نص استماع في آخر الكتاب) بيتكتب لوحده في نفس الليبيل بدل ما يوسّع المدى.
    function pageChip() {
      if (!l.page) return '';
      // المدى بيتاخد من page_book نفسه (المصدر الوحيد للمدى) — عشان الشيب ما يناقضش مقدمة الدرس.
      const pbDigits = String(l.pageBook || '').replace(/[\u0660-\u0669]/g, function (d) {
        return '0123456789'['\u0660\u0661\u0662\u0663\u0664\u0665\u0666\u0667\u0668\u0669'.indexOf(d)];
      }).match(/\d+/g);
      if (pbDigits && pbDigits.length) {
        const a = parseInt(pbDigits[0], 10);
        const b = parseInt(pbDigits[pbDigits.length - 1], 10);
        if (a > 0) {
          const plo = Math.min(a, b || a), phi = Math.max(a, b || a);
          const seenP = {}, farP = [];
          secs.forEach(function (s) {
            const p2 = s.page;
            if (typeof p2 !== 'number' || p2 <= 0 || (p2 >= plo && p2 <= phi)) return;
            const label2 = String(s.heading || '').trim();
            const txt2 = (label2 ? label2 + ' ' : '') + 'ص' + DR.arNum(p2);
            if (!seenP[txt2]) { seenP[txt2] = 1; farP.push(txt2); }
          });
          return '<span class="meta-chip">📖 صفحة ' + DR.arNum(plo) + (phi > plo ? ' إلى ' + DR.arNum(phi) : '') +
            ' في الكتاب' + (farP.length ? ' · ' + farP.join(' · ') : '') + '</span>';
        }
      }
      const uniq = secs.map(function (s) { return s.page; })
        .filter(function (p) { return typeof p === 'number' && p > 0; })
        .sort(function (a, b) { return a - b; })
        .filter(function (p, i, a) { return i === 0 || p !== a[i - 1]; });
      let lo = null, hi = null;
      uniq.forEach(function (p) {
        if (p < l.page) return;
        if (lo === null) { lo = p; hi = p; return; }
        if (p - hi <= 3) hi = p;
      });
      if (lo === null) { lo = l.page; hi = l.page; }
      const seen = {}, far = [];
      secs.forEach(function (s) {
        const p = s.page;
        if (typeof p !== 'number' || p <= 0 || (p >= lo && p <= hi)) return;
        const label = String(s.heading || '').trim();
        const txt = (label ? label + ' ' : '') + 'ص' + DR.arNum(p);
        if (!seen[txt]) { seen[txt] = 1; far.push(txt); }
      });
      return '<span class="meta-chip">📖 صفحة ' + DR.arNum(lo) + (hi > lo ? ' إلى ' + DR.arNum(hi) : '') +
        ' في الكتاب' + (far.length ? ' · ' + far.join(' · ') : '') + '</span>';
    }

    let html = '<div class="screen explain-screen">' +
      DR.topbar({ title: l.title, sub: subLine }) +
      '<div class="pad ex-pad">' +
      '<header class="ex-hero" style="--c:' + l.subjectColor + '">' +
      '<span class="lh-pill">' + DR.subjectIcon(l, 16) + ' ' + esc(l.subjectName) + ' · ' + esc(l.gradeName) + '</span>' +
      '<h1 dir="auto"' + (DR.isLatinText(l.title) ? ' class="lat-num"' : '') + '>' + esc(l.title) + '</h1>' +
      '<div class="lh-meta">' +
      pageChip() +
      '<span class="meta-chip">' + DR.plural(secs.length, 'قسم واحد', 'قسمان', 'أقسام', 'قسمًا') + '</span>' +
      '</div></header>';

    secs.forEach(function (s, i) {
      html += '<section class="ex-sec' + (s.enrichment ? ' ex-sec--enrich' : '') + '">' +

        '<div class="ex-h"><span class="ex-n">' + DR.arNum(i + 1) + '</span>' +
        '<h2 dir="auto">' + DR.bidiHtml(s.heading) + '</h2>' +

        (s.enrichment ? '<span class="ex-badge">ركن إثرائي</span>' : '') +
        (s.page ? '<span class="ex-pg">' + (s.page_type === 'lesson' ? 'صفحة الدرس ' : 'صفحة ') + DR.arNum(s.page) + '</span>' : '') + '</div>' +
        '<div class="ex-body">' +
        (function () {
          const kind = tableKind(s.heading);
          // جدول الكاتب (table:{headers,rows}) بيغلب أي استنتاج من النص
          const tbl = s.table ? DR.tableHtml(s.table) : (kind ? renderTable(kind, s.heading, s.body) : '');
          return tbl || s.body.map(exParagraph).join('');
        })() + '</div>' +
        '</section>';
    });

    html += '</div>' +
      '<div class="ex-bar">' +
      '<a class="ex-more" href="#/lesson/' + l.id + '">فيديو الدرس والامتحانات</a>' +
      '<button class="btn btn-primary wide big" data-act="start-explain" data-id="' + l.id + '">ابدأ الأسئلة</button>' +
      '</div></div>';
    return html;
  };

  DR.actions['toggle-extra'] = function () {
    DR._showAllExtra = !DR._showAllExtra;
    DR.render();
  };

  DR.actions['start-explain'] = function (el) {
    const id = el.getAttribute('data-id');
    const l = C.lessonsById[id];
    if (!l) return;
    if (!l.loaded) {
      C.loadLesson(id).then(function () { DR.go('/lesson/' + id); })
        .catch(function () { DR.toast('لم أتمكن من تنزيل الدرس — تحقق من الاتصال بالإنترنت'); });
      return;
    }
    if (DR.startBank && l.questions && l.questions.length) { DR.startBank(id); return; }
    DR.go('/lesson/' + id);
  };

  DR.actions['retry-lesson'] = function (el) {
    const l = C.lessonsById[el.getAttribute('data-id')];
    if (!l) return;
    l.error = '';
    l.loading = false;
    delete DR._preloading[l.id];
    DR.render();
  };

  /* ---------------- الفيديو: يوتيوب + تحميل أوفلاين ---------------- */
  // id فيديو يوتيوب من أى شكل لينك (watch?v= / youtu.be/ / embed/)
  function ytId(lesson) {
    if (lesson.video_id) return String(lesson.video_id).trim();
    const u = String(lesson.video || '');
    const m = u.match(/(?:v=|youtu\.be\/|embed\/|shorts\/)([A-Za-z0-9_-]{6,})/);
    return m ? m[1] : '';
  }

  DR.loadVideo = function (lesson, wrap) {
    const slot = wrap.querySelector('.vid-slot');
    const actions = document.getElementById('vidActions');
    if (!slot) return;

    function actionsHTML(cached) {
      let out = '';
      if (cached) out += '<span class="vid-badge ok">' + DR.icon('check') + ' متاح أوفلاين</span>';
      if (lesson.video) out += '<a class="btn btn-sm btn-ghost" href="' + esc(lesson.video) + '" target="_blank" rel="noopener">' + DR.icon('play') + ' شاهد على يوتيوب</a>';
      if (cached) out += '<button class="btn btn-sm btn-ghost" data-act="del-video" data-id="' + lesson.id + '">امسح التحميل</button>';
      else if (lesson.download) out += '<button class="btn btn-sm btn-primary" data-act="dl-video" data-id="' + lesson.id + '">' + DR.icon('download') + ' حمّل الفيديو على الموبايل</button>';
      return out;
    }

    VideoStore.get(lesson.id).then(function (blob) {
      if (blob) {
        const url = URL.createObjectURL(blob);
        slot.innerHTML = '<video controls playsinline preload="metadata" src="' + url + '"></video>';
        if (actions) actions.innerHTML = actionsHTML(true);
        return;
      }
      if (lesson.download) {
        slot.innerHTML = '<div class="vid-notdl"><span class="ve-ico">📥</span>' +
          '<b>الفيديو مش متحمّل على الجهاز</b>' +
          '<span>حمّله مرة واحدة، وبعدها يتشاف من غير نت في أي وقت.</span></div>';
        if (actions) actions.innerHTML = actionsHTML(false);
        return;
      }
      const vid = ytId(lesson);
      if (vid) {
        slot.innerHTML = '<div class="vid-embed"><iframe src="https://www.youtube-nocookie.com/embed/' + esc(vid) +
          '?rel=0&playsinline=1" title="فيديو الدرس" loading="lazy" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen" allowfullscreen></iframe></div>';
        if (actions) actions.innerHTML = actionsHTML(false);
      } else {
        slot.innerHTML = '<div class="vid-yt"><b>الفيديو على يوتيوب</b>' +
          '<a class="btn btn-sm btn-primary" href="' + esc(lesson.video) + '" target="_blank" rel="noopener">افتح الفيديو</a></div>';
        if (actions) actions.innerHTML = '';
      }
    }).catch(function () {
      slot.innerHTML = '<div class="vid-yt"><b>الفيديو على يوتيوب</b>' +
        '<a class="btn btn-sm btn-primary" href="' + esc(lesson.video) + '" target="_blank" rel="noopener">افتح الفيديو</a></div>';
    });
  };

  DR.after.lesson = function (id) {
    const l = C.lessonsById[id];
    if (!l || !(l.video || l.video_id || l.download)) return;
    const wrap = document.querySelector('.vid-wrap');
    if (wrap) DR.loadVideo(l, wrap);
  };

  DR.actions['dl-video'] = function (el) {
    const id = el.getAttribute('data-id');
    const l = C.lessonsById[id];
    if (!l || !l.download) return;
    el.disabled = true;
    el.textContent = 'بحمّل…';
    fetch(l.download, { mode: 'cors' })
      .then(function (r) { if (!r.ok) throw new Error('http ' + r.status); return r.blob(); })
      .then(function (blob) {
        if (blob.size < 1000) throw new Error('ملف فاضي');
        return VideoStore.put(id, blob).then(function () { return blob.size; });
      })
      .then(function (size) {
        DR.toast('الفيديو اتحفظ على الجهاز (' + Math.round(size / 1024 / 1024 * 10) / 10 + ' ميجا) — هيشتغل من غير نت');
        DR.render();
      })
      .catch(function () {
        el.disabled = false;
        el.innerHTML = DR.icon('download') + ' حمّل الفيديو على الموبايل';
        DR.toast('مش قادر أحمّل الفيديو — لازم يكون رابط ملف مباشر');
      });
  };

  DR.actions['del-video'] = function (el) {
    const id = el.getAttribute('data-id');
    DR.ask({ title: 'تمسح الفيديو من الجهاز؟', text: 'هيتشال من التخزين، وتقدر تحمّله تاني وقت ما تحب.', ok: 'امسح', danger: true })
      .then(function (ok) {
        if (!ok) return;
        VideoStore.del(id).then(function () { DR.toast('اتمسح'); DR.render(); });
      });
  };

  /* ---------------- التقدم ---------------- */
  DR.screens.progress = function () {
    const st = S.state;
    const grade = C.gradeById[st.gradeId];
    if (!grade) return DR.screens.grades();
    const readySubjects = grade.subjects.filter(s => s.ready);
    const pct = S.gradePct(grade);
    const stats = S.stats(grade);
    const acc = stats.answered ? Math.round(stats.correct / stats.answered * 100) : 0;
    const totalLessons = grade.stats ? grade.stats.ready : 0;
    const totalExams = grade.stats ? grade.stats.exams : 0;
    const doneLessons = S.completedLessons(grade);
    const reviewN = S.reviewCount();

    let html = '<div class="screen">' + DR.topbar({ title: 'تقدمي', sub: grade.name, back: false }) +
      '<div class="pad">' +
      '<section class="card hero">' + DR.ring(pct, 92) +
      '<div class="hero-t"><b>تقدمك الكلي</b>' +
      '<span>' + doneLessons + ' من ' + DR.plural(totalLessons,'درس واحد مكتمل','درسين مكتملين','دروس مكتملة','درسًا مكتملًا') + ' · ' + stats.passed + ' من ' + DR.plural(totalExams,'مستوى واحد','مستويين','مستويات','مستوى') + '</span>' +
      '<span class="hero-hint">' + (S.lastActive() ? 'آخر نشاط ' + DR.ago(S.lastActive()) : 'ابدأ أول درس النهاردة') + '</span>' +
      '</div></section>' +
      '<div class="stat-grid">' +
      '<div class="stat"><b>' + stats.passed + '</b><span>مستوى عدّيته</span></div>' +
      '<div class="stat"><b>' + stats.exams + '</b><span>امتحان دخلته</span></div>' +
      '<div class="stat"><b>' + stats.answered + '</b><span>سؤال جاوبته</span></div>' +
      '<div class="stat"><b>' + acc + '%</b><span>إجابات صح</span></div>' +
      '</div>' +
      '<h2 class="sec-h">المواد</h2>';

    readySubjects.forEach(function (sub) {
      const p = S.subjectPct(sub);
      const passed = S.passedIn(sub.id + '/');
      html += '<div class="card subj flat" style="--c:' + sub.color + '">' +
        '<span class="s-ico" style="color:' + (sub.color || 'var(--primary)') + '">' + DR.subjectIcon(sub) + '</span>' +
        '<span class="s-body"><b>' + esc(sub.name) + '</b>' +
        '<span>' + passed + ' من ' + DR.plural(statsOf(sub).exams,'مستوى واحد','مستويين','مستويات','مستوى') + '</span>' +
        '<span class="bar"><i style="width:' + p + '%"></i></span></span>' +
        '<span class="s-pct">' + p + '<small>%</small></span></div>';
    });

    html += '<a class="card review-card" href="#/review"><span class="rc-ico">🔁</span>' +
      '<span class="gc-t"><b>' + (reviewN ? reviewN + ' سؤال مستحق للمراجعة' : 'مفيش أسئلة مستحقة') + '</b>' +
      '<span>' + (reviewN ? 'راجعها عشان تثبت في دماغك' : 'أي سؤال تغلط فيه هيرجع لك بعد يوم') + '</span></span>' +
      '<span class="gc-go">' + DR.icon('back') + '</span></a>' +
      '</div></div>';
    return html;
  };

  /* ---------------- المراجعة ---------------- */
  /* ---------------- الأدوار: طالب / مدرس / ولي أمر ---------------- */
  const ROLES = [
    { id: 'student', icon: '🎒', name: 'طالب', desc: 'بتحل الأسئلة والامتحانات، وتتابع تقدمك ومراجعتك.' },
    { id: 'teacher', icon: '🧑‍🏫', name: 'مدرس', desc: 'بتفتح أي درس وشرحه وأسئلته، وبتاخد تقرير الطالب اللي على الجهاز وتبعته واتساب.' },
    { id: 'parent', icon: '👨‍👩‍👦', name: 'ولي أمر', desc: 'بتشوف تقرير الأسبوع وتقدم الطالب — من غير ما تحل أسئلة.' }
  ];

  function roleName(id) {
    const r = ROLES.filter(function (x) { return x.id === id; })[0];
    return r ? r.name : 'طالب';
  }

  DR.screens.roles = function () {
    const cur = S.state.role || 'student';
    let html = '<div class="screen">' + DR.topbar({ title: 'الأدوار', sub: 'من يستخدم البرنامج دلوقتي؟', back: true }) +
      '<div class="pad">' +
      '<p class="tiny muted">البرنامج كله على الجهاز — مفيش حسابات ولا سيرفر. الدور بيغيّر شكل الرئيسية بس: الطالب بيحل، والمدرس وولي الأمر بيشوفوا التقرير والتقدم.</p>';

    ROLES.forEach(function (r) {
      const on = r.id === cur;
      html += '<button class="card role-card' + (on ? ' on' : '') + '" data-act="set-role" data-role="' + r.id + '">' +
        '<span class="rc-ico">' + r.icon + '</span>' +
        '<span class="gc-t"><b>' + r.name + '</b><span>' + r.desc + '</span></span>' +
        '<span class="role-tick">' + (on ? DR.icon('check') : '') + '</span></button>';
    });

    html += '<a class="btn btn-ghost wide" href="#/report">شوف تقرير الأسبوع</a>' +
      '<p class="tiny muted center">التقرير بيتبعت واتساب من زرار «ابعت التقرير» — مش محتاج نت.</p>' +
      '</div></div>';
    return html;
  };

  DR.actions['set-role'] = function (el) {
    const role = el.getAttribute('data-role');
    S.setRole(role);
    DR.toast('بقيت في وضع ' + roleName(role));
    DR.render();
  };

  DR.actions['open-roles'] = function () { DR.go('/roles'); };

  /* ---------------- تقرير الأسبوع لولي الأمر ---------------- */
  function reportDateRange(w) {
    const from = new Date(w.since);
    const opts = { day: 'numeric', month: 'long' };
    try {
      return from.toLocaleDateString('ar-EG', opts) + ' → النهاردة';
    } catch (e) {
      return 'آخر ' + w.days + ' أيام';
    }
  }

  DR.reportText = function (w) {
    const st = S.state;
    const lines = [];
    lines.push('تقرير أسبوعي — ' + (st.name || 'الطالب'));
    lines.push(reportDateRange(w));
    if (w.answers) lines.push('• ' + DR.plural(w.answers,'سؤال واحد','سؤالان','أسئلة','سؤالًا') + '، ' + w.accuracy + '٪ صح');
    if (w.passed || w.exams) lines.push('• عدّى ' + w.passed + ' مستوى' + (w.exams ? ' من ' + DR.plural(w.exams,'امتحان واحد','امتحانين','امتحانات','امتحانًا') : ''));
    if (w.mastered) lines.push('• اتقن ' + DR.plural(w.mastered,'سؤال واحد','سؤالان','أسئلة','سؤالًا') + ' من المراجعة');
    if (w.activeDays) lines.push('• نشاط في ' + DR.plural(w.activeDays,'يوم واحد','يومين','أيام','يومًا') + ' من ' + w.days);
    const weak = S.weakLessons().slice(0, 3);
    if (weak.length) {
      lines.push('• محتاج تركيز في: ' + weak.map(function (x) {
        return (x.title || 'درس') + ' (' + x.n + ')';
      }).join('، '));
    }
    if (!w.answers && !w.exams) lines.push('مفيش نشاط في الفترة دي.');
    lines.push('— تطبيق الطالب الناجح');
    // نفس أرقام الشاشات (عربي-هندي) في نص الواتساب كمان
    return lines.join('\n').replace(/[0-9]/g, function (d) { return '٠١٢٣٤٥٦٧٨٩'.charAt(Number(d)); });
  };

  DR.screens.report = function () {
    const w = S.weekStats(7);
    // نحمّل الدروس اللي في التقرير عشان أسماءها تبان (مرة واحدة بس)
    if (!DR._reportLoading) {
      const ids = w.lessons.slice(0, 6).map(function (l) { return l.id; });
      const need = ids.filter(function (id) {
        const l = C.lessonsById[id];
        return l && l.file && !l.loaded && !l.loading;
      });
      if (need.length) {
        DR._reportLoading = true;
        let left = need.length;
        need.forEach(function (id) {
          C.loadLesson(id).then(function () { if (--left <= 0) { DR._reportLoading = false; DR.render(); } })
            .catch(function () { if (--left <= 0) { DR._reportLoading = false; DR.render(); } });
        });
      }
    }
    const st = S.state;
    const grade = C.gradeById[st.gradeId];
    const weak = S.weakLessons();

    let html = '<div class="screen">' + DR.topbar({ title: 'تقرير الأسبوع', sub: grade ? grade.name : '', back: true }) +
      '<div class="pad">';

    if (!w.answers && !w.exams) {
      html += '<div class="card empty big"><span class="e-ico">📊</span><b>لا يوجد نشاط بعد الأسبوع ده</b>' +
        '<span>أول ما تحل أسئلة أو امتحانات، التقرير هيتكوّن لوحده — وتقدر تبعته لأي حد في أي وقت.</span>' +
        '<a class="btn btn-primary" href="#/home">روح للمواد</a></div></div></div>';
      return html;
    }

    html += '<section class="card hero">' + DR.ring(w.accuracy, 92) +
      '<div class="hero-t"><b>أسبوع ' + esc(st.name || 'الطالب') + '</b>' +
      '<span>' + reportDateRange(w) + '</span>' +
      '<span class="hero-hint">' + DR.plural(w.answers,'سؤال واحد','سؤالان','أسئلة','سؤالًا') + ' في ' + w.activeDays + ' يوم نشاط</span></div></section>' +

      '<div class="stat-grid">' +
      '<div class="stat"><b>' + w.answers + '</b><span>سؤال حلّه</span></div>' +
      '<div class="stat"><b>' + w.accuracy + '%</b><span>إجابات صح</span></div>' +
      '<div class="stat"><b>' + w.passed + '</b><span>مستوى عدّاه</span></div>' +
      '<div class="stat"><b>' + w.mastered + '</b><span>سؤال اتقنه</span></div>' +
      '</div>';

    if (w.subjects.length) {
      html += '<h2 class="sec-h">المواد</h2><div class="card list">';
      w.subjects.forEach(function (sub) {
        const acc = sub.answers ? Math.round(sub.correct / sub.answers * 100) : 0;
        html += '<div class="list-row"><span style="display:flex;align-items:center;gap:6px">' + DR.subjectIcon(sub, 18) + ' ' + esc(sub.name || sub.id) + '</span>' +
          '<b class="rv-when">' + DR.plural(sub.answers,'سؤال واحد','سؤالان','أسئلة','سؤالًا') + ' · ' + acc + '%</b></div>';
      });
      html += '</div>';
    }

    if (w.lessons.length) {
      html += '<h2 class="sec-h">أكتر دروس اشتغل عليها</h2><div class="card list">';
      w.lessons.slice(0, 5).forEach(function (l) {
        html += '<div class="list-row"><span><b>' + esc(l.title || 'درس') + '</b></span>' +
          '<b class="rv-when">' + DR.plural(l.answers,'سؤال واحد','سؤالان','أسئلة','سؤالًا') + (l.passed ? ' · عدّى ' + l.passed + ' مستوى' : '') + '</b></div>';
      });
      html += '</div>';
    }

    if (weak.length) {
      html += '<h2 class="sec-h">محتاج تركيز</h2><div class="card list">';
      weak.slice(0, 5).forEach(function (x) {
        html += '<div class="list-row"><span>' + esc(x.title || 'درس') + '</span><b class="rv-when">' + DR.plural(x.n,'سؤال واحد','سؤالان','أسئلة','سؤالًا') + '</b></div>';
      });
      html += '</div>';
      html += '<a class="btn btn-ghost wide" href="#/review">راجع الأسئلة دي (' + w.reviewAll + ')</a>';
    }

    if (!st.name) {
      html += '<a class="card review-card" href="#/settings"><span class="rc-ico">✏️</span>' +
        '<span class="gc-t"><b>اكتب اسم الطالب</b><span>عشان اسمه يبان في التقرير اللي هتبعته</span></span>' +
        '<span class="gc-go">' + DR.icon('back') + '</span></a>';
    }
    const wa = S.whatsappNumber();
    html += '<button class="btn btn-primary wide big" data-act="share-whatsapp">' +
      (wa ? 'ابعت على واتساب (' + esc(wa) + ')' : 'ابعت على واتساب — اكتب رقم ولي الأمر') + '</button>' +
      '<button class="btn btn-ghost wide" data-act="share-report">نسخ / مشاركة التقرير</button>' +
      '<p class="tiny muted center">التقرير بيتكوّن من نشاط الطالب على الجهاز نفسه — مفيش بيانات بتطلع لأي حد غير اللي تبعتهوله بنفسك.</p>' +
      '</div></div>';
    return html;
  };

  // واتساب من غير API مدفوع: لينك wa.me جاهز بالرسالة — بيفتح واتساب على الجهاز
  DR.actions['share-whatsapp'] = function () {
    const w = S.weekStats(7);
    const text = DR.reportText(w);
    const num = S.whatsappNumber();
    if (!num) { DR.toast('اكتب رقم ولي الأمر في الإعدادات الأول'); DR.go('/settings'); return; }
    const url = 'https://wa.me/' + num + '?text=' + encodeURIComponent(text);
    const a = document.createElement('a');
    a.href = url; a.target = '_blank'; a.rel = 'noopener';
    document.body.appendChild(a); a.click(); a.remove();
    DR.toast('بنفتح واتساب…');
  };

  DR.actions['share-report'] = function () {
    const w = S.weekStats(7);
    const text = DR.reportText(w);
    if (navigator.share) {
      navigator.share({ title: 'تقرير الأسبوع', text: text }).catch(function () {});
      return;
    }
    const done = function () { DR.toast('اتنسخ — الصقه في واتساب أو أي رسالة'); };
    if (navigator.clipboard && navigator.clipboard.writeText) {
      navigator.clipboard.writeText(text).then(done).catch(function () { DR.ask({ title: 'التقرير', text: text, ok: 'تمام' }); });
    } else {
      DR.ask({ title: 'التقرير', text: text, ok: 'تمام' });
    }
  };

  function reviewLessonName(e) {
    const l = C.lessonsById[e.lessonId];
    return (l && l.title) || (e.snap && e.snap.lessonTitle) || 'درس';
  }

  const REVIEW_STAGE = ['مراجعة أولى', 'مراجعة أخرى', 'مراجعة تالتة'];

  DR.screens.review = function () {
    const due = S.reviewDue();
    const all = S.reviewAll();
    const soon = all.filter(function (e) { return e.due > Date.now(); })
      .sort(function (a, b) { return a.due - b.due; });

    const st = S.state;
    const grade = C.gradeById[st.gradeId];

    let html = '<div class="screen">' + DR.topbar({ title: 'المراجعة', sub: 'الأسئلة اللي غلطت فيها', back: false }) +
      '<div class="pad">';

    if (!all.length) {
      html += '<div class="card empty big"><span class="e-ico">🌟</span><b>مفيش أسئلة محتاجة مراجعة</b>' +
        '<span>أي سؤال تغلط فيه، البرنامج بيرجّعه لك بكرة، وبعدها بعد أسبوع، وبعدها بعد شهر — لحد ما تتقنه.</span>' +
        '<a class="btn btn-primary" href="#/home">روح للمواد</a></div>';
    } else if (!due.length) {
      const next = all.slice().sort((a, b) => a.due - b.due)[0];
      html += '<div class="card empty big"><span class="e-ico">⏳</span><b>' + DR.plural(all.length,'سؤال واحد مستني دوره','سؤالان مستنيان دورهما','أسئلة مستنية دورها','سؤالًا مستنيًا دوره') + '</b>' +
        '<span>أقرب سؤال هيرجع لك ' + DR.until(next.due) + '. أي غلطة جديدة بتتحسب فورًا.</span>' +
        '<a class="btn btn-ghost" href="#/home">روح للمواد</a></div>';
    } else {
      html += '<section class="card hero">' + DR.ring(Math.min(100, due.length * 10), 80) +
        '<div class="hero-t"><b>' + DR.plural(due.length,'سؤال واحد مستحق النهاردة','سؤالان مستحقان النهاردة','أسئلة مستحقة النهاردة','سؤالًا مستحقًا النهاردة') + '</b>' +
        '<span>من ' + DR.plural(new Set(due.map(d => d.lessonId)).size,'درس واحد','درسين','دروس','درسًا') + '</span>' +
        '<span class="hero-hint">جاوب صح وهيرجع بعد أسبوع، وبعدها بعد شهر، وبعدها يخرج من المراجعة.</span></div></section>' +
        '<button class="btn btn-primary wide big" data-act="start-review">ابدأ المراجعة (' + due.length + ')</button>';

      const byLesson = {};
      due.forEach(function (e) {
        const name = reviewLessonName(e);
        byLesson[name] = (byLesson[name] || 0) + 1;
      });
      html += '<h2 class="sec-h">الأسئلة دي من</h2><div class="card list">';
      Object.keys(byLesson).forEach(function (name) {
        html += '<div class="list-row"><span>' + esc(name) + '</span><b>' + byLesson[name] + '</b></div>';
      });
      html += '</div>';
    }

    if (soon.length) {
      html += '<h2 class="sec-h">الأسئلة الجاية</h2><div class="card list">';
      soon.slice(0, 8).forEach(function (e) {
        html += '<div class="list-row"><span><b>' + esc(reviewLessonName(e)) + '</b>' +
          (e.snap && e.snap.text ? '<span class="tiny muted rv-q" dir="auto">' + esc(String(e.snap.text).slice(0, 70)) + '</span>' : '') +
          '</span><b class="rv-when">' + esc(REVIEW_STAGE[e.step] || 'مراجعة') + ' · ' + DR.until(e.due) + '</b></div>';
      });
      if (soon.length > 8) {
        html += '<div class="list-row"><span class="tiny muted">و' + DR.plural(soon.length - 8,'سؤال واحد كمان','سؤالان كمان','أسئلة كمان','سؤالًا كمان') + '</span><b></b></div>';
      }
      html += '</div>';
    }

    if (S.masteredCount && S.masteredCount()) {
      html += '<div class="card mastered-card"><span class="mc-ico">🏅</span>' +
        '<span class="gc-t"><b>اتقنت ' + DR.plural(S.masteredCount(),'سؤال واحد','سؤالان','أسئلة','سؤالًا') + '</b>' +
        '<span>الأسئلة دي عدّت المراحل التلاتة وخرجت من المراجعة</span></span></div>';
    }

    if (grade) {
      html += '<p class="tiny muted center">المراجعة بتشتغل على كل الدروس اللي ذاكرتها — دلوقتي ' + esc(grade.name) + '.</p>';
    }
    html += '</div></div>';
    return html;
  };

  /* ---------------- الرجوع لجزء الدرس من الشرح ---------------- */
  DR.jumpToExplain = function (lessonId, page, sec) {
    if (!lessonId) return;
    DR._explainJump = { id: lessonId, page: page || 0, sec: (typeof sec === 'number' && !isNaN(sec)) ? sec : null };
    if (DR.route().name === 'explain' && DR.route().arg === lessonId) DR.render();
    else DR.go('/explain/' + lessonId);
  };

  DR.after.explain = function (id) {
    const jump = DR._explainJump;
    if (!jump || jump.id !== id) return;
    const secs = [].slice.call(document.querySelectorAll('.ex-sec'));
    if (!secs.length) return;
    DR._explainJump = null;
    let target = null;
    if (jump.sec !== null && secs[jump.sec]) {
      target = secs[jump.sec];
    } else if (!jump.page && DR._explainQuestion) {
      const m = DR.matchSection(C.lessonsById[id], DR._explainQuestion);
      if (m && secs[m.index]) target = secs[m.index];
    } else if (jump.page) {
      secs.forEach(function (sec) {
        const badge = sec.querySelector('.ex-pg');
        // أرقام الصفحات معروضة عربي-هندي (صفحة ١٢) — لازم تتحوّل قبل parseInt
        const badgeTxt = badge ? String(badge.textContent).replace(/[٠-٩]/g, function (d) {
          return String('٠١٢٣٤٥٦٧٨٩'.indexOf(d));
        }) : '';
        const pg = badge ? parseInt(badgeTxt.replace(/[^0-9]/g, ''), 10) : 0;
        if (pg && pg <= jump.page) target = sec;
      });
    }
    DR._explainQuestion = null;
    if (!target) return;
    target.classList.add('hit');
    setTimeout(function () { target.scrollIntoView({ block: 'start', behavior: 'smooth' }); }, 80);
    setTimeout(function () { target.classList.remove('hit'); }, 4500);
  };

})();
