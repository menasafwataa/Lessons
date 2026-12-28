/* ============================================================
   برنامج الدروس — شاشة السؤال والامتحان والنتيجة
   ============================================================ */
(function () {
  'use strict';

  const DR = window.DR, C = DR.C, S = DR.S, QE = DR.QE, esc = DR.esc;
  // حروف الاختيارات: لحد ٥ حروف، وبعد كده أرقام عشان أي سؤال بأكتر من ٥ اختيارات ما يطلعش «undefined»
  const LETTERS = ['أ', 'ب', 'ج', 'د', 'هـ', '6', '7', '8'];

  /* خلط ثابت لترتيب الاختيارات وقت العرض.
     الباني بيطلّع الخيار الصح في مكان متكرر (٣١٪ من الأسئلة الصح أول خيار)، فالطالب
     بياخد باله. الخلط هنا محسوب من id السؤال — يعني نفس السؤال بنفس الترتيب في كل فتحة،
     والتتبّع بيفضل بالفهرس الأصلي (data-i) فالتصحيح والتفسير مش بيتأثرو. */
  function seedOf(str) {
    let h = 2166136261 >>> 0;
    str = String(str || '');
    for (let i = 0; i < str.length; i++) { h ^= str.charCodeAt(i); h = Math.imul(h, 16777619) >>> 0; }
    return h >>> 0;
  }
  function rngOf(seed) {
    let a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      let t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function optionOrder(q) {
    const n = (q.options || []).length;
    const idx = [];
    for (let i = 0; i < n; i++) idx.push(i);
    if (n < 3 || q.type === 'tf') return idx;          // صح/غلط والثنائي مش بيتخلطو
    const r = rngOf(seedOf('opt:' + (q.id || q.text || '')));
    for (let i = n - 1; i > 0; i--) {
      const j = Math.floor(r() * (i + 1));
      const t = idx[i]; idx[i] = idx[j]; idx[j] = t;
    }
    return idx;
  }

  let Q = null;        // الجلسة الحالية
  let timerId = null;

  function closePeek() {
    const b = document.getElementById('peekBox');
    if (b) b.remove();
  }

  function stopTimer() {
    if (timerId) { clearInterval(timerId); timerId = null; }
  }

  function modeLabel() {
    if (!Q) return '';
    if (Q.mode === 'exam') return Q.exam ? Q.exam.title : ('المستوى ' + Q.level);
    if (Q.mode === 'pastexam') return 'امتحان سابق';
    if (Q.mode === 'review') {
      const it = Q.items[Q.i];
      const rec = it && S.state.review[it.q.id];
      const step = rec ? rec.step : 0;
      return ['مراجعة أولى', 'مراجعة أخرى', 'مراجعة تالتة'][step] || 'مراجعة';
    }
    return 'بنك الأسئلة';
  }

  function start(opts) {
    stopTimer();
    closePeek();
    Q = {
      mode: opts.mode,
      lessonId: opts.lessonId || '',
      level: opts.level || 0,
      exam: opts.exam ? Object.assign({}, opts.exam) : null,
      items: opts.items || [],
      essays: (opts.essays || []).map(function (e, index) {
        return Object.assign({}, e, {
          no: (opts.mode === 'pastexam' && e.no) ? e.no : ((opts.items || []).length + index + 1),
          response: '',
          submitted: false
        });
      }),
      essayMode: opts.mode !== 'pastexam' && !(opts.items || []).length && !!(opts.essays || []).length,
      essayIndex: 0,
      essayBaseNo: (opts.items || []).length,
      // كل بنود الورقة بتتعدّ: الموضوعي + المقالي. استبعاد المقالي من العدّاد
      // كان بيخلي الطالب يشوف «٢٤ سؤال» في ورقة فيها ٣٤.
      totalQuestions: (opts.items || []).length + (opts.essays || []).length,
      pastArg: opts.pastArg || '',
      backTo: opts.backTo || '',
      i: 0,
      chosen: null,
      answers: [],
      score: 0,
      missing: (opts.items || []).filter(function (it) { return it.q && it.q.answerMissing; }).length,
      finished: false,
      startedAt: Date.now(),
      endsAt: (opts.exam && opts.exam.minutes) ? Date.now() + opts.exam.minutes * 60000 : 0
    };
    DR.go('/quiz');
  }

  function remaining() {
    if (!Q || !Q.endsAt) return '';
    const ms = Math.max(0, Q.endsAt - Date.now());
    const m = Math.floor(ms / 60000);
    const s = Math.floor((ms % 60000) / 1000);
    return m + ':' + (s < 10 ? '0' : '') + s;
  }

  /* ---------------- شاشة السؤال ---------------- */
  // اتجاه نص السؤال: إنجليزي → LTR، عربي → RTL (عشان علامة الاستفهام والفاصلة تتحط في مكانها الصح)
  function dirOf(t) {
    const m = String(t || '').match(/[A-Za-z\u0600-\u06FF]/);
    return (m && /[A-Za-z]/.test(m[0])) ? 'ltr' : 'rtl';
  }

  function rubricHtml(rubric) {
    const points = Array.isArray(rubric) ? rubric.filter(Boolean) : (rubric ? [rubric] : []);
    const rows = points.map(function (point) {
      const criterion = (point && typeof point === 'object') ? String(point.criterion || point.text || '') : String(point || '');
      const value = (point && typeof point === 'object' && typeof point.points === 'number') ? point.points : 1;
      return criterion ? '<li dir="auto"><span>' + DR.bidiHtml(criterion) + '</span><b>' + value + ' نقطة</b></li>' : '';
    }).filter(Boolean);
    const total = points.reduce(function (sum, point) { return sum + ((point && typeof point === 'object' && Number(point.points)) || 1); }, 0);
    // مفيش معايير مسجلة؟ منعرضش صندوق فاضي
    return rows.length
      ? '<div class="essay-rubric"><b>نقاط التصحيح · ' + total + ' نقطة</b><ul>' + rows.join('') + '</ul></div>'
      : '';
  }

  function renderEssayQuestion() {
    const essay = Q && Q.essays && Q.essays[Q.essayIndex];
    if (!essay) return '';
    const lesson = C.lessonsById[Q.lessonId];
    const total = (Q.mode === 'pastexam')
      ? (Q.items.length + Q.essays.length)
      : (Q.totalQuestions || (Q.items.length + Q.essays.length));
    const number = Q.essayBaseNo + Q.essayIndex + 1;
    const selfGraded = (Q.mode === 'pastexam') && !!essay.marks;
    const completed = Q.answers.length + Q.essays.filter(function (e) { return e.submitted; }).length;
    const pct = Math.round(completed / Math.max(1, total) * 100);
    const rightCount = Q.answers.filter(function (a) { return a.ok; }).length;
    const isExam = Q.mode === 'exam';
    let html = '<div class="screen quiz-screen">' +
      '<header class="quiz-top">' +
      '<button class="icon-btn" data-act="quit-quiz" aria-label="خروج">' + DR.icon('x') + '</button>' +
      '<div class="qt-meta"><b dir="auto"' + (DR.isLatinText(lesson ? lesson.title : (Q.exam ? Q.exam.title : '')) ? ' class="lat-num"' : '') + '>' + esc(lesson ? lesson.title : (Q.exam ? Q.exam.title : modeLabel())) + '</b>' +
      '<span>مقالي · سؤال ' + number + ' من ' + total + (essay.page ? ' · صفحة ' + DR.arNum(essay.page) : '') + '</span></div>' +
      '<span class="qt-score">' + (isExam ? Q.score + ' من ' + (Q.exam ? Q.exam.totalScore : 100)
        : (Q.mode === 'pastexam' ? Q.score + ' من ' + ((Q.exam && Q.exam.totalScore) || '—')
        : (Q.answers.length ? rightCount + ' صح من ' + Q.answers.length : 'بنك الأسئلة'))) + '</span>' +
      '</header><div class="qbar"><i style="width:' + pct + '%"></i></div>' +
      '<div class="pad"><div class="card qcard essay-answer-card">' +
      '<span class="qdiff">' + (selfGraded
        ? 'سؤال مقالي · ' + essay.marks + ' درجة — تقارن إجابتك بالنموذج وتقدّر درجتك'
        : 'سؤال مقالي · خارج الدرجة الآلية') + '</span>' +
      '<h2 class="qtext" dir="auto">' + DR.mathHtml(essay.text) + '</h2>' +
      (essay.table ? DR.tableHtml(essay.table) : '');

    if (!essay.submitted) {
      html += '<div class="essay-answer-form">' +
        '<label for="essayInput">اكتب إجابتك</label>' +
        '<textarea class="essay-in" id="essayInput" rows="6" dir="auto" placeholder="اكتب إجابتك هنا"></textarea>' +
        '<button class="btn btn-primary wide big" data-act="answer-essay">سلّم الإجابة</button>' +
        '</div>';
    } else {
      html += '<div class="essay-result">' +
        '<div class="essay-state">' + (selfGraded
          ? '✓ تم تسليم الإجابة. قارنها بالنموذج وقدّر درجتك.'
          : '✓ تم تسليم الإجابة، وهي خارج الدرجة الآلية.') + '</div>' +
        '<div class="essay-block"><b>إجابتك</b><p dir="' + (DR.isLatinText(essay.response) ? 'ltr' : 'auto') + '">' + DR.mathHtml(essay.response || '') + '</p></div>' +
        '<div class="essay-block"><b>الإجابة النموذجية</b><p dir="' + (DR.isLatinText(essay.modelAnswer) ? 'ltr' : 'auto') + '">' + DR.mathHtml(essay.modelAnswer || 'الإجابة النموذجية غير مسجلة.') + '</p></div>' +
        rubricHtml(essay.rubric) +
        (essay.explain ? '<div class="essay-block essay-explain"><b>من شرح الدرس</b><p dir="' + (DR.isLatinText(essay.explain) ? 'ltr' : 'auto') + '">' + DR.bidiHtml(essay.explain) + '</p></div>' : '') +
        (selfGraded
          ? '<div class="selfgrade">' +
            (essay.graded
              ? '<div class="sg-done">درجتك في السؤال: <b>' + essay.selfPoints + ' من ' + essay.marks + '</b></div>'
              : '<div class="sg-h">قدّر درجتك في السؤال:</div>' +
                '<div class="sg-btns">' +
                '<button class="btn sg-full" data-act="grade-essay" data-g="full">إجابة كاملة · ' + essay.marks + '</button>' +
                '<button class="btn sg-half" data-act="grade-essay" data-g="half">جزئية · ' + Math.ceil(essay.marks / 2) + '</button>' +
                '<button class="btn sg-zero" data-act="grade-essay" data-g="zero">مش إجابة · 0</button>' +
                '</div>') +
            '</div>'
          : '') +
        '</div>' +
        '<button class="btn btn-primary wide big" data-act="next-essay">' +
        (Q.essayIndex + 1 >= Q.essays.length ? 'اعرض النتيجة' : 'السؤال المقالي التالي') + '</button>';
    }
    html += '</div></div></div>';
    return html;
  }

  DR.screens.quiz = function () {
    if (!Q || (!Q.items.length && !Q.essays.length)) { setTimeout(function () { DR.go('/home'); }, 0); return ''; }
    if (Q.essayMode) return renderEssayQuestion();
    const item = Q.items[Q.i];
    const q = item.q;
    const answered = Q.chosen !== null;
    const totalQuestions = Q.totalQuestions || Q.items.length;
    const pct = Math.round((Q.i + (answered ? 1 : 0)) / Math.max(1, totalQuestions) * 100);
    const lesson = C.lessonsById[Q.lessonId];
    const isExam = Q.mode === 'exam';
    const rightCount = Q.answers.filter(a => a.ok).length;

    let html = '<div class="screen quiz-screen">' +
      '<header class="quiz-top">' +
      '<button class="icon-btn" data-act="quit-quiz" aria-label="خروج">' + DR.icon('x') + '</button>' +
      (Q.exam && Q.exam.keyNote ? '<div class="past-note" style="width:100%;text-align:center;font-size:12px;padding:2px 0 0">' + esc(Q.exam.keyNote) + '</div>' : '') +
      '<div class="qt-meta"><b dir="auto"' + (DR.isLatinText(lesson ? lesson.title : (Q.exam ? Q.exam.title : '')) ? ' class="lat-num"' : '') + '>' + esc(lesson ? lesson.title : (Q.exam ? Q.exam.title : modeLabel())) + '</b>' +
      '<span>' + esc(modeLabel()) + ' · سؤال ' + (Q.i + 1) + ' من ' + totalQuestions + ((q && q.page) ? ' · صفحة ' + DR.arNum(q.page) : '') + '</span></div>' +
      (isExam && Q.endsAt
        ? '<span class="qt-timer" id="qTimer">' + DR.arNum(remaining()) + '</span>'
        : '<span class="qt-score">' + ((isExam || Q.mode === 'pastexam')
            ? Q.score + ' من ' + (Q.exam ? Q.exam.totalScore : 100)
            : (Q.answers.length ? rightCount + ' صح من ' + Q.answers.length : 'لم تبدأ بعد')) + '</span>') +
      '</header>' +
      '<div class="qbar"><i style="width:' + pct + '%"></i></div>' +
      (Q.essays && Q.essays.length
        ? '<div class="essay-peek-wrap"><button class="essay-peek" data-act="peek-essays">' + DR.icon('book') +
          ' الأسئلة المقالية (' + (Q.mode === 'pastexam' ? Q.essays.length : Q.essays.filter(function (e) { return e.submitted; }).length + ' من ' + Q.essays.length) + ')</button></div>'
        : '') +
      '<div class="pad">' +
      '<div class="card qcard">' +
      (q.diffLabel ? '<span class="qdiff">' + esc(q.diffLabel) + '</span>' : '') +
      (q.extra ? '<span class="qdiff qextra">تدريب إضافي</span>' : '') +
      (q.image
        ? '<button class="qimg-btn qimg-loading" data-act="zoom-img" data-src="' + esc(q.image) + '" aria-label="كبّر الصورة">' +
          '<img class="qimg" src="' + esc(q.image) + '" alt="صورة السؤال" decoding="async" loading="eager"></button>' +
          '<span class="qimg-hint">' + DR.icon('zoom') + ' اضغط على الصورة للتكبير</span>'
        : '') +
      '<h2 class="qtext" dir="auto">' + DR.mathHtml(q.text) + '</h2>' +
      (q.table ? DR.tableHtml(q.table) : '');

    if (q.type === 'fill') {
      // «أكمل»: خانة كتابة بدل الاختيارات
      html += '<div class="fillbox" dir="' + dirOf(q.text) + '">' +
        '<input class="fill-in" id="fillInput" type="text" autocomplete="off" spellcheck="false" ' +
        (answered
          ? 'disabled value="' + esc(String(Q.chosen == null ? '' : Q.chosen)) + '"'
          : 'placeholder="اكتب الإجابة هنا"') + '>' +
        (answered ? '' : '<button class="btn btn-primary wide big" data-act="answer-fill">تحقّق من الإجابة</button>') +
        '</div>';
    } else if (q.options.length) {
      html += '<div class="options' + (q.type === 'tf' ? ' tf-options' : '') + '" dir="' + dirOf(q.text) + '">';
      optionOrder(q).forEach(function (idx, pos) {
        const opt = q.options[idx];
        let cls = 'option';
        if (answered) {
          if (!q.answerMissing && idx === q.answer) cls += ' right';
          else if (idx === Q.chosen) cls += ' wrong';
          else cls += ' dim';
        }
        html += '<button class="' + cls + '" data-act="answer" data-i="' + idx + '"' + (answered ? ' disabled' : '') + '>' +
          (q.type === 'tf' ? '' : '<span class="okey">' + LETTERS[pos] + '</span>') +
          '<span class="otext" dir="auto">' + DR.mathHtml(opt) + '</span>' +
          (answered && idx === q.answer ? '<span class="omark">' + DR.icon('check') + '</span>' : '') +
          (answered && idx === Q.chosen && idx !== q.answer ? '<span class="omark x">' + DR.icon('x') + '</span>' : '') +
          '</button>';
      });
      html += '</div>';
    }

    html += '</div>';

    if (answered) {
      const lastAns = Q.answers[Q.answers.length - 1];
      const ok = q.type === 'fill'
        ? !!(lastAns && lastAns.ok)
        : (!q.answerMissing && Q.chosen === q.answer);
      // التطابق بالفهرس الأول (المسار السريع)، وبعدين بالنص كـfallback: الفهرس ممكن يكون قديم،
      // فلو اعتمدنا على option_index بس الطالب بيشوف تفسير اختيار تاني — أو مفيش تفسير خالص.
      let chosenWrong = (q.wrong || []).filter(function (w) { return w.option_index === Q.chosen; })[0];
      if (!chosenWrong) {
        const chosenText = (q.options || [])[Q.chosen];
        if (typeof chosenText === 'string' && chosenText) {
          chosenWrong = (q.wrong || []).filter(function (w) { return w.option_text === chosenText; })[0];
        }
      }
      html += q.answerMissing
        ? '<div class="feedback">' +
          '<div class="fb-h">' + (q.modelAnswer ? 'إجابة نموذجية' : 'إجابة السؤال غير مسجلة') + '</div>' +
          (q.modelAnswer
            ? '<div class="fb-a">إجابتك: <b dir="auto">' + DR.mathHtml(q.options[Q.chosen] || '—') + '</b></div>' +
              '<div class="fb-a">الإجابة النموذجية: <b dir="auto">' + DR.mathHtml(q.modelAnswer) + '</b></div>' +
              '<div class="fb-w">السؤال المفتوح يُقارن بالإجابة النموذجية، ولا يُصحَّح آليًا وغير محسوب في الدرجة.</div>'
            : '<div class="fb-w">مفتاح الإجابة الناقص لا يُخمَّن — هذا السؤال غير محسوب في درجتك.</div>') +
          (q.explain ? '<div class="fb-w" dir="auto">' + DR.bidiHtml(q.explain) + '</div>' : '') +
          '</div>' +
          '<button class="btn btn-primary wide big" data-act="next-q">' +
          (Q.i + 1 >= Q.items.length ? (Q.essays.length ? 'إجابة الأسئلة المقالية' : 'اعرض النتيجة') : 'السؤال التالي') + '</button>'
        : '<div class="feedback ' + (ok ? 'ok' : 'bad') + '">' +
        '<div class="fb-h">' + (ok ? '✓ صح' : '✕ غلط') + '</div>' +
        (!ok && q.type === 'fill'
          ? '<div class="fb-a">إجابتك: <b dir="auto">' + esc(String(Q.chosen == null || Q.chosen === '' ? '—' : Q.chosen)) + '</b></div>'
          : '') +
        (!ok ? '<div class="fb-a">الإجابة الصح: <b dir="auto">' + DR.mathHtml(q.answerText) + '</b></div>' : '') +
        (!ok && chosenWrong && chosenWrong.reason && !chosenWrong.generic && chosenWrong.reason.trim() !== 'غير صحيح؛ لا يطابق ما ورد في الدرس.'
          ? '<div class="fb-why"><b>لماذا اختيار «<span dir="auto">' + DR.mathHtml(chosenWrong.option_text || '') + '</span>» غلط؟</b>' +
            '<span dir="auto">' + DR.bidiHtml(chosenWrong.reason) + '</span></div>'
          : '') +
        (q.explain ? '<div class="fb-w" dir="auto">' + DR.bidiHtml(q.explain) + '</div>' : '') +
        '</div>' +
        (!ok && Q.mode !== 'pastexam'
          ? (function () {
              // لو السؤال مالوش صفحة محفوظة، بندوّر على القسم المطابق في الشرح (طبقة العرض بس)
              const target = q.lessonId || Q.lessonId;
              const match = q.page ? null : DR.matchSection(C.lessonsById[target], q);
              const page = q.page || (match && match.page) || '';
              const sec = match ? match.index : '';
              // مفيش صفحة ومفيش قسم مطابق: الزرار مش هيعمل حاجة، فمنعرضهوش
              if (!page && (sec === '' || sec === null || typeof sec === 'undefined')) return '';
              return '<button class="btn btn-ghost wide fb-go" data-act="go-explain" data-id="' + esc(target) + '" data-page="' + page + '" data-sec="' + sec + '">' +
                'ارجع لجزء الدرس في الشرح</button>';
            })()
          : '') +
        '<button class="btn btn-primary wide big" data-act="next-q">' +
        (Q.i + 1 >= Q.items.length ? (Q.essays.length ? 'إجابة الأسئلة المقالية' : 'اعرض النتيجة') : 'السؤال التالي') + '</button>';
    } else {
      html += '<p class="tiny muted center">' +
        (q.type === 'fill' ? 'اكتب الإجابة في الخانة' : (q.type === 'tf' ? 'اختار صح أو غلط' : 'اختار إجابة واحدة')) + '</p>';
    }

    html += '</div></div>';
    return html;
  };

  // المؤقّت في الامتحانات
  DR.after.quiz = function () {
    stopTimer();
    // صورة السؤال لو مش موجودة على الجهاز: نشيلها بدل ما تبان مكسورة
    const qimg = document.querySelector('.qimg');
    if (qimg) {
      const dropImg = function () {
        const btn = qimg.closest('.qimg-btn');
        if (btn) btn.remove(); else qimg.remove();
        const hint = document.querySelector('.qimg-hint');
        if (hint) hint.remove();
      };
      const btnEl = qimg.closest('.qimg-btn');
      const clearLoading = function () { if (btnEl) btnEl.classList.remove('qimg-loading'); };
      if (qimg.complete && qimg.naturalWidth > 0) clearLoading();
      else qimg.addEventListener('load', clearLoading, { once: true });
      if (qimg.complete && qimg.naturalWidth === 0) dropImg();
      else qimg.addEventListener('error', dropImg, { once: true });
    }
    // «أكمل»: الخانة بتوقف عليه، وEnter بيسلّم الإجابة
    const fillIn = document.getElementById('fillInput');
    if (fillIn && !fillIn.disabled) {
      fillIn.focus();
      fillIn.addEventListener('keydown', function (ev) {
        if (ev.key === 'Enter') { ev.preventDefault(); DR.actions['answer-fill'](); }
      });
    }
    if (!Q || !Q.endsAt) return;
    const el = document.getElementById('qTimer');
    if (!el) return;
    timerId = setInterval(function () {
      const el2 = document.getElementById('qTimer');
      if (!el2) { stopTimer(); return; }
      el2.textContent = DR.arNum(remaining());
      if (Date.now() >= Q.endsAt) { stopTimer(); if (!beginEssayPhase()) finish(); }
    }, 1000);
  };

  function ensureLesson(lesson, then) {
    if (lesson.loaded) { then(); return; }
    DR.toast('جارٍ تنزيل الدرس…');
    C.loadLesson(lesson.id).then(then).catch(function () { DR.toast('لم أتمكن من تنزيل الدرس — تحقق من الاتصال بالإنترنت'); });
  }

  // بنك أسئلة الدرس — بيتنادى من صفحة الدرس ومن شاشة الشرح (زرار «ابدأ الأسئلة»)
  // بنفصل الأسئلة المفتوحة (المقالية) عن المصححة: مش بتتصحح ومش بتحسب في الدرجة
  function splitOpen(items, exam) {
    const graded = [], essays = [];
    (items || []).forEach(function (it) {
      const q = it && it.q;
      if (q && q.type === 'open') essays.push({
        id: q.id,
        no: essays.length + 1,
        text: q.text,
        modelAnswer: q.modelAnswer || '',
        rubric: q.rubric || [],
        explain: q.explain || ''
      });
      else graded.push(it);
    });
    // المقال خارج الدرجة الآلية، فمجموع الامتحان ونقطة النجاح يحسبوا الأسئلة المصححة بس.
    if (exam && essays.length) {
      const autoTotal = graded.reduce(function (sum, it) { return sum + (Number(it.score) || 0); }, 0);
      const passPercent = (typeof exam.passPercent === 'number') ? exam.passPercent : 60;
      exam.totalScore = autoTotal;
      exam.passScore = autoTotal > 0 ? Math.ceil(autoTotal * passPercent / 100) : 0;
    }
    return { graded: graded, essays: essays };
  }

  DR.startBank = function (lessonId) {
    const lesson = C.lessonsById[lessonId];
    if (!lesson) return;
    ensureLesson(lesson, function () {
      if (!lesson.questions.length) { DR.toast('هذا الدرس غير جاهز بعد'); return; }
      const sp = splitOpen(QE.buildBank(lesson));
      start({ mode: 'bank', lessonId: lesson.id, items: sp.graded, essays: sp.essays });
    });
  };

  DR.actions['start-bank'] = function (el) { DR.startBank(el.getAttribute('data-id')); };

  /* ---------------- امتحان سابق (ورقة وزارة/نموذج) ----------------
     الورقة بتفتح على محرك الأسئلة نفسه: اختيار من متعدد + صح/غلط بيتصححوا،
     والأسئلة المقالية بتتعرض في الآخر في قسم لوحده من غير تصحيح ولا درجة. */
  DR.screens.pastexam = function () {
    return '<div class="screen"><div class="pad"><div class="card"><p class="center muted">بنفتح الورقة…</p></div></div></div>';
  };

  DR.startPastExam = function (arg) {
    const parts = String(arg || '').split('/').filter(Boolean);
    const examId = parts.pop();
    const termId = parts.pop();
    const subId = parts.join('/');
    const sub = C.subjectsById[subId];
    const term = sub && sub.terms.filter(function (t) { return t.id === termId; })[0];
    const backTo = '/subject/' + subId;
    if (!sub || !term) { DR.toast('الورقة غير موجودة'); DR.go('/grades'); return; }
    C.loadTerm(subId, termId)
      .then(function (t) { return C.loadPastExams(t); })
      .then(function (t) {
        const exam = (t.pastExams || []).filter(function (e) { return e.id === examId; })[0];
        if (!exam) { DR.toast('الورقة غير موجودة'); DR.go(backTo); return; }
        if (!exam.items || !exam.items.length) { DR.toast('أسئلة هذه الورقة غير جاهزة بعد'); DR.go(backTo); return; }
        start({
          mode: 'pastexam',
          lessonId: '',
          pastArg: arg,
          backTo: backTo,
          exam: { id: exam.id, title: exam.title, minutes: 0, totalScore: exam.totalMarks || exam.items.length,
            keyNote: exam.officialAnswerKey === false ? (exam.answerNote || 'الإجابات من إعداد البرنامج — مش من الوزارة') : '' },
          items: exam.items.map(function (q) { return { q: q, score: Number(q.marks) || 1 }; }),
          essays: (exam.essays || []).map(function (e) { return Object.assign({}, e); })
        });
      })
      .catch(function () { DR.toast('لم أتمكن من تنزيل الورقة — تحقق من الاتصال بالإنترنت'); DR.go(backTo); });
  };

  DR.after.pastexam = function (arg) { DR.startPastExam(arg); };

  DR.actions['start-exam'] = function (el) {
    const lesson = C.lessonsById[el.getAttribute('data-id')];
    const level = parseInt(el.getAttribute('data-l'), 10);
    const isExtra = el.getAttribute('data-extra') === '1';
    if (!lesson) return;
    // التدريب الإضافي مفتوح دايمًا — القفل على مستويات الدرس الأساسية بس
    if (!isExtra && !S.isLevelUnlocked(lesson.id, level)) { DR.toast('يجب النجاح في المستوى السابق أولًا'); return; }
    ensureLesson(lesson, function () {
      const built = QE.buildExam(lesson, level);
      if (!built) { DR.toast('هذا الامتحان غير جاهز بعد'); return; }
      const sp = splitOpen(built.items, built.exam);
      start({ mode: 'exam', lessonId: lesson.id, level: level, exam: built.exam, items: sp.graded, essays: sp.essays });
    });
  };

  // بنبني أسئلة المراجعة، ولو الدرس لسه متحمّلش بنحمّله الأول
  function buildReviewItems(entries, done) {
    const missing = entries.filter(function (e) {
      return !C.questionsById[e.id] && !(e.snap && e.snap.text) && e.lessonId;
    });
    const ids = [];
    missing.forEach(function (e) { if (ids.indexOf(e.lessonId) < 0) ids.push(e.lessonId); });
    if (!ids.length) { done(QE.buildReview(entries)); return; }
    let left = ids.length;
    const fin = function () { if (--left <= 0) done(QE.buildReview(entries)); };
    ids.forEach(function (id) { C.loadLesson(id).then(fin).catch(fin); });
  }

  DR.actions['start-review'] = function () {
    const due = S.reviewDue();
    if (!due.length) { DR.toast('لا توجد أسئلة مستحقة الآن'); return; }
    buildReviewItems(due, function (items) {
      if (!items.length) { DR.toast('هذه الأسئلة تحتاج فتح الدرس أولًا'); return; }
      start({ mode: 'review', lessonId: items[0].q.lessonId || '', items: items });
    });
  };

  // «ذاكر الأخطاء دلوقتي» من شاشة النتيجة: مراجعة فورية لأخطاء الجلسة
  DR.actions['review-wrong'] = function () {
    if (!Q || !Q.items) return;
    const wrongIds = Q.answers.filter(function (a) { return !a.ok; }).map(function (a) { return a.id; });
    const items = Q.items.filter(function (it) { return wrongIds.indexOf(it.q.id) >= 0; });
    if (!items.length) { DR.toast('لا توجد أخطاء في هذه الجلسة'); return; }
    start({ mode: 'review', lessonId: Q.lessonId || items[0].q.lessonId || '', items: items });
  };

  /* ---------------- الرجوع لجزء الدرس من التصحيح ---------------- */
  DR.actions['go-explain'] = function (el) {
    const id = el.getAttribute('data-id');
    if (!id) return;
    const page = parseInt(el.getAttribute('data-page'), 10) || 0;
    const secRaw = el.getAttribute('data-sec');
    const sec = secRaw === null || secRaw === '' ? null : parseInt(secRaw, 10);
    const cur = Q.items && Q.items[Q.i] ? Q.items[Q.i].q : null;
    DR._explainQuestion = cur ? { text: cur.text, explain: cur.explain } : null;
    DR.jumpToExplain(id, page, sec);
  };

  /* ---------------- تكبير صورة السؤال ---------------- */
  function closeZoom() {
    const z = document.getElementById('zoomBox');
    if (z) z.remove();
    document.body.style.overflow = '';
  }

  DR.actions['zoom-img'] = function (el) {
    closeZoom();
    const src = el.getAttribute('data-src');
    if (!src) return;
    const box = document.createElement('div');
    box.className = 'zoombox';
    box.id = 'zoomBox';
    box.innerHTML = '<img src="' + esc(src) + '" alt="صورة السؤال">' +
      '<button class="zoom-x" aria-label="اقفل">' + DR.icon('x') + '</button>';
    box.addEventListener('click', closeZoom);
    document.body.appendChild(box);
    document.body.style.overflow = 'hidden';
  };

  DR.actions['answer'] = function (el) {
    if (!Q || Q.chosen !== null) return;
    const idx = parseInt(el.getAttribute('data-i'), 10);
    const item = Q.items[Q.i];
    // سؤال مفتاحه مش مسجل: مفيش تصحيح ومفيش خصم، ومش بيتسجل غلط في تقدّم الطالب
    if (item.q.answerMissing) {
      Q.chosen = idx;
      Q.answers.push({ id: item.q.id, chosen: idx, ok: false, missing: true, points: 0 });
      DR.render();
      return;
    }
    const ok = idx === item.q.answer;
    Q.chosen = idx;
    Q.answers.push({ id: item.q.id, chosen: idx, ok: ok, points: ok ? item.score : 0 });
    if (ok) Q.score += item.score;

    // السؤال اللي مفتاح إجابته ناقص (سؤال مفتوح) مش بيتحسب صح ولا غلط، ومش بيدخل المراجعة
    // امتحان سابق: مش بيتسجل في تقدّم الطالب خالص — بيتفرج عليه وخلاص
    if (!item.q.answerMissing && Q.mode !== 'pastexam') S.recordAnswer(item.q.lessonId || Q.lessonId, item.q, ok, Q.mode);
    DR.render();
  };

  // «أكمل»: بنقارن اللي اتكتب بأي صيغة مسجّلة بعد توحيد الهمزات والتشكيل والمسافات
  DR.actions['answer-fill'] = function () {
    if (!Q || Q.chosen !== null) return;
    const item = Q.items[Q.i];
    const el = document.getElementById('fillInput');
    const raw = el ? String(el.value || '') : '';
    if (!raw.trim()) { DR.toast('اكتب الإجابة الأول'); if (el) el.focus(); return; }
    const ok = !item.q.answerMissing && C.checkFill(item.q, raw);
    Q.chosen = raw;
    Q.answers.push({ id: item.q.id, chosen: raw, ok: ok, missing: !!item.q.answerMissing, points: ok ? item.score : 0 });
    if (ok) Q.score += item.score;
    // السؤال اللي إجابته مش مسجلة مايتسجلش غلط في تقدّم الطالب
    if (!item.q.answerMissing && Q.mode !== 'pastexam') S.recordAnswer(item.q.lessonId || Q.lessonId, item.q, ok, Q.mode);
    DR.render();
  };

  // الأسئلة المقالية بتتعرض قبل التسليم كمان (الأسئلة بس — الإجابة النموذجية بعد التسليم)
  DR.actions['peek-essays'] = function () {
    if (!Q || !Q.essays || !Q.essays.length) return;
    const old = document.getElementById('peekBox');
    if (old) old.remove();
    const box = document.createElement('div');
    box.className = 'peekbox';
    box.id = 'peekBox';
    box.innerHTML = '<div class="peek-card">' +
      '<div class="peek-h"><b>الأسئلة المقالية (' + Q.essays.length + ')</b>' +
      '<button class="zoom-x" data-act="close-peek" aria-label="اقفل">' + DR.icon('x') + '</button></div>' +
      '<p class="peek-note">هذه الأسئلة تأتي في آخر الورقة بدرجاتها. بعد ما تكتب إجابتك هيظهر النموذج، وتقدّر درجتك بنفسك (كاملة/جزئية/صفر)، ودرجتها بتدخل مجموع الورقة.</p>' +
      '<div class="peek-list">' +
      Q.essays.map(function (e) {
        return '<div class="peek-q"><b>' + esc(e.no) + '.</b> <span dir="auto">' + esc(e.text) + '</span></div>';
      }).join('') +
      '</div></div>';
    box.addEventListener('click', function (ev) {
      if (ev.target === box || ev.target.closest('[data-act="close-peek"]')) box.remove();
    });
    document.body.appendChild(box);
  };

  function beginEssayPhase() {
    if (!Q || !Q.essays.length) return false;
    Q.essayMode = true;
    Q.essayIndex = 0;
    Q.chosen = null;
    Q.endsAt = 0;
    stopTimer();
    DR.render();
    return true;
  }

  DR.actions['answer-essay'] = function () {
    if (!Q || !Q.essayMode) return;
    const essay = Q.essays[Q.essayIndex];
    const el = document.getElementById('essayInput');
    const response = el ? String(el.value || '').trim() : '';
    if (!response) { DR.toast('اكتب إجابتك الأول'); if (el) el.focus(); return; }
    essay.response = response;
    essay.submitted = true;
    DR.render();
  };

  // تصحيح الطالب لنفسه في الأسئلة المقالية: كاملة / جزئية / صفر
  DR.actions['grade-essay'] = function (el) {
    if (!Q || !Q.essayMode) return;
    const essay = Q.essays[Q.essayIndex];
    if (!essay || !essay.submitted) { DR.toast('سلّم إجابتك الأول'); return; }
    if (essay.graded) return;
    const g = el.getAttribute('data-g');
    const full = Number(essay.marks) || 1;
    const points = g === 'full' ? full : (g === 'half' ? Math.ceil(full / 2) : 0);
    essay.selfPoints = points;
    essay.graded = true;
    Q.score += points;
    DR.render();
  };

  DR.actions['next-essay'] = function () {
    if (!Q || !Q.essayMode) return;
    const essay = Q.essays[Q.essayIndex];
    if (!essay || !essay.submitted) { DR.toast('سلّم إجابتك الأول'); return; }
    if (Q.mode === 'pastexam' && essay.marks && !essay.graded) { DR.toast('قدّر درجتك في السؤال الأول'); return; }
    if (Q.essayIndex + 1 >= Q.essays.length) { finish(); return; }
    Q.essayIndex += 1;
    DR.render();
  };

  DR.actions['close-peek'] = function () { closePeek(); };

  DR.actions['next-q'] = function () {
    closePeek();
    if (!Q) return;
    if (Q.i + 1 >= Q.items.length) {
      if (beginEssayPhase()) return;
      finish();
      return;
    }
    Q.i += 1;
    Q.chosen = null;
    DR.render();
  };

  DR.actions['quit-quiz'] = function () {
    closePeek();
    if (!Q) { DR.go('/home'); return; }
    const back = Q.backTo || (Q.lessonId ? '/lesson/' + Q.lessonId : '/home');
    const essayAnswers = (Q.essays || []).filter(function (e) { return e.submitted; }).length;
    if (!Q.answers.length && !essayAnswers) { stopTimer(); Q = null; DR.go(back); return; }
    DR.ask({
      title: Q.mode === 'exam' ? 'هل تريد ترك الامتحان؟' : 'هل تريد ترك الأسئلة؟',
      text: essayAnswers ? 'ستفقد إجاباتك المقالية إذا خرجت الآن.' : (Q.mode === 'exam' ? 'لن يُحسب الامتحان إذا خرجت الآن.' : 'ستُسجَّل الإجابات التي أجبتها.'),
      ok: 'ترك', cancel: 'متابعة'
    }).then(function (ok) { if (ok) { stopTimer(); Q = null; DR.go(back); } });
  };

  function finish() {
    stopTimer();
    closePeek();
    const lesson = C.lessonsById[Q.lessonId];
    const totalLevels = C.baseLevels ? C.baseLevels(lesson) : (lesson ? lesson.exams.length : 5);
    const isExtraExam = !!(Q.exam && Q.exam.extra);

    if (Q.mode === 'pastexam') {
      // امتحان سابق: بيتحسب للطالب في الشاشة بس، ومش بيتسجل ولا بيفتح مستويات
      const correct = Q.answers.filter(a => a.ok).length;
      const essayPoints = (Q.essays || []).reduce(function (s, e) { return s + (Number(e.selfPoints) || 0); }, 0);
      const essayMarks = (Q.essays || []).reduce(function (s, e) { return s + (Number(e.marks) || 0); }, 0);
      const totalMarks = (Q.exam && Q.exam.totalScore) || (Q.items.length + essayMarks);
      Q.result = {
        kind: 'pastexam',
        correct: correct,
        total: Q.items.length,
        essays: (Q.essays || []).length,
        score: Q.score,
        totalMarks: totalMarks,
        essayPoints: essayPoints,
        essayMarks: essayMarks,
        counted: essayMarks > 0
      };
    } else if (Q.mode === 'exam' && Q.exam) {
      const exam = Q.exam;
      const hasGradedQuestions = exam.totalScore > 0;
      const passed = hasGradedQuestions && Q.score >= exam.passScore;
      // التدريب الإضافي مش مستوى؛ والامتحان اللي مفيهوش سؤال مصحح ما يسجلش نجاح أو رسوب.
      if (hasGradedQuestions) {
        if (isExtraExam) {
          S.pushExtraPractice(Q.lessonId, exam.id, Q.score, exam.totalScore);
        } else {
          S.recordExam(Q.lessonId, Q.level, Q.score, exam.passScore, exam.totalScore, totalLevels);
        }
      }
      Q.result = {
        kind: 'exam',
        extra: isExtraExam,
        unscored: !hasGradedQuestions,
        score: Q.score,
        total: exam.totalScore,
        passScore: exam.passScore,
        passPercent: exam.passPercent,
        passed: passed,
        level: Q.level,
        lastLevel: !isExtraExam && Q.level >= totalLevels
      };
    } else {
      const correct = Q.answers.filter(a => a.ok).length;
      Q.result = { kind: Q.mode, correct: correct, total: Q.items.length };
    }
    if (Q.mode !== 'pastexam' && Q.essays && Q.essays.length) {
      const answeredEssays = Q.essays.filter(function (e) { return e.submitted; }).length;
      Q.result.essaysAnswered = answeredEssays;
      Q.result.essaysTotal = Q.essays.length;
      Q.result.answeredCount = Q.answers.length + answeredEssays;
      Q.result.questionCount = Q.totalQuestions || (Q.items.length + Q.essays.length);
    }
    Q.finished = true;
    DR.go('/result');
  }

  /* ---------------- شاشة النتيجة ---------------- */
  DR.screens.result = function () {
    if (!Q || !Q.finished) { setTimeout(function () { DR.go('/home'); }, 0); return ''; }
    const r = Q.result;
    const lesson = C.lessonsById[Q.lessonId];
    const isExam = r.kind === 'exam';
    const pct = isExam ? (r.total ? Math.round(r.score / r.total * 100) : 0)
      : (r.kind === 'pastexam' && r.counted && r.totalMarks ? Math.round(r.score / r.totalMarks * 100)
      : (r.total ? Math.round(r.correct / r.total * 100) : 0));
    const missing = (Q.answers || []).filter(a => a.missing).length;
    const wrong = isExam ? Q.answers.filter(a => !a.ok && !a.missing).length : (r.total - r.correct);

    let title, sub, cls;
    if (isExam && r.unscored) {
      title = 'الامتحان مفيهوش أسئلة للتصحيح الآلي';
      sub = 'الإجابات المقالية تظهر في المراجعة، لكنها غير محسوبة في الدرجة أو التقدم.';
      cls = '';
    } else if (isExam && r.extra) {
      title = r.passed ? 'تمام — تدريب إضافي' : 'تدريب إضافي';
      sub = r.passed
        ? 'نجحت في التدريب. التدريب الإضافي ليس مستوى ولا يغلق شيئًا — يمكنك إعادته وقت ما تشاء.'
        : 'التدريب الإضافي غير محسوب على مستويات الدرس — أعده وقت ما تشاء، كل محاولة تفيدك.';
      cls = r.passed ? 'win' : 'lose';
    } else if (isExam) {
      if (r.passed && r.lastLevel) { title = 'أتممت الدرس كاملًا'; sub = 'نجحت في المستويات الخمسة. أصبح هذا الدرس محسوبًا في تقدمك.'; cls = 'win'; }
      else if (r.passed) { title = 'نجحت في المستوى ' + r.level; sub = 'المستوى ' + (r.level + 1) + ' اتفتح لك.'; cls = 'win'; }
      else { title = 'قريب جدًا'; sub = 'تحتاج ' + r.passScore + ' من ' + r.total + ' (نجاح ' + r.passPercent + '٪). أعد المحاولة، كل محاولة تفيدك.'; cls = 'lose'; }
    } else if (r.kind === 'review') {
      title = 'أتممت المراجعة';
      sub = wrong ? wrong + ' سؤال يحتاج تركيزًا — سيعود إليك مرة أخرى.' : 'كل الأسئلة صحيحة. الأسئلة التي أتممتها تخرج من المراجعة.';
      cls = wrong ? 'lose' : 'win';
    } else if (r.kind === 'pastexam') {
      title = 'أتممت الورقة';
      sub = r.counted
        ? 'درجتك ' + r.score + ' من ' + r.totalMarks + ' — منها ' + r.essayPoints + ' من ' + r.essayMarks +
          ' في الأسئلة المقالية بتقديرك لنفسك. الورقة للتدريب: لا تُسجَّل في تقدمك ولا تفتح مستويات.'
        : ('هذه الورقة للتدريب على شكل الامتحان — لا تُسجَّل في تقدمك ولا تفتح مستويات.' +
          (r.essays ? ' وفيه ' + DR.plural(r.essays,'سؤال مقالي واحد تحت.','سؤالان مقاليان تحت.','أسئلة مقالية تحت.','سؤالًا مقاليًا تحت.') : ''));
      cls = wrong ? 'lose' : 'win';
    } else {
      title = wrong ? 'أتممت بنك الأسئلة' : 'كل الأسئلة صح 🌟';
      sub = wrong ? DR.plural(wrong,'سؤال واحد غلط راح للمراجعة، وهيرجع لك بعد يوم.','سؤالان غلط راحا للمراجعة، وهيرجعان لك بعد يوم.','أسئلة غلط راحت للمراجعة، وهترجع لك بعد يوم.','سؤالًا غلطًا راحوا للمراجعة، وهيرجعون لك بعد يوم.') : 'بنك أسئلة الدرس كله صحيح. جرّب الامتحانات.';
      cls = wrong ? 'lose' : 'win';
    }

    let html = '<div class="screen result-screen ' + cls + '">' +
      '<div class="res-wrap">' +
      '<div class="res-ring">' + DR.ring(pct, 140) +
        (isExam && r.essaysTotal ? '<div class="essay-score-note">الدرجة المحسوبة من ' + r.total + '، + ' + DR.plural(r.essaysTotal,'سؤال مقالي واحد خارجها','سؤالان مقاليان خارجها','أسئلة مقالية خارجها','سؤالًا مقاليًا خارجها') + '</div>' : '') +
      '</div>' +
      '<h1>' + title + '</h1>' +
      '<p class="res-sub">' + esc(sub) + '</p>' +
      (missing ? '<p class="res-note">الامتحان غير مكتمل: ' + DR.plural(missing,'سؤال واحد إجابته غير مسجلة في المحتوى، وغير محسوب في الدرجة.','سؤالان إجابتهما غير مسجلة في المحتوى، وغير محسوبين في الدرجة.','أسئلة إجاباتها غير مسجلة في المحتوى، وغير محسوبة في الدرجة.','سؤالًا إجابته غير مسجلة في المحتوى، وغير محسوب في الدرجة.') + '</p>' : '') +
      '<div class="res-stats">' +
      (isExam
        ? '<span><b dir="ltr">' + r.score + ' / ' + r.total + '</b> الدرجة</span><span><b>' + wrong + '</b> غلط</span><span><b>' + r.passScore + '</b> النجاح</span>'
        : (r.kind === 'pastexam' && r.counted
          ? '<span><b dir="ltr">' + r.score + ' / ' + r.totalMarks + '</b> الدرجة</span>' +
            '<span><b dir="ltr">' + (r.score - r.essayPoints) + ' / ' + (r.totalMarks - r.essayMarks) + '</b> موضوعي</span>' +
            '<span><b dir="ltr">' + r.essayPoints + ' / ' + r.essayMarks + '</b> مقالي</span>'
          : '<span><b>' + r.correct + '</b> صح</span><span><b>' + wrong + '</b> غلط</span>')) +
      '</div>' +
      (r.essaysTotal ? '<p class="essay-answer-summary">أجبت على ' + r.answeredCount + ' من ' + r.questionCount + ' أسئلة، منها ' + r.essaysAnswered + ' من ' + r.essaysTotal + ' سؤال مقالي. المقال لا يدخل في الدرجة الآلية.</p>' : '');

    if (lesson) {
      html += '<div class="res-lesson"><span>' + esc(lesson.title) + '</span>' + DR.dots(lesson.id, C.baseLevels ? C.baseLevels(lesson) : lesson.exams.length) + '</div>';
    }

    if (r.kind === 'pastexam' && Q.essays && Q.essays.length) {
      html += '<div class="past-essays">' +
        '<div class="pe-h">أسئلة مقالية</div>' +
        '<p class="pe-sub">' + (r.counted
          ? 'الأسئلة المقالية — قارنت إجابتك بالنموذج وقدّرت درجتك بنفسك، ودرجتها داخلة في مجموع الورقة.'
          : 'هذه الأسئلة مفتوحة — تُقرأ وتُصحَّح يدويًا، وغير محسوبة في درجة الاختيار.') + '</p>' +
        Q.essays.map(function (e) {
          return '<div class="pe-q"><div class="pe-t"><b>' + esc(e.no) + '.</b> <span dir="auto">' + esc(e.text) + '</span></div>' +
            (typeof e.selfPoints === 'number' ? '<div class="pe-g">درجتك: <b>' + e.selfPoints + ' من ' + (e.marks || 1) + '</b></div>' : '') +
            (e.modelAnswer ? '<div class="pe-a">إجابة نموذجية: <span dir="' + (DR.isLatinText(e.modelAnswer) ? 'ltr' : 'auto') + '">' + esc(e.modelAnswer) + '</span></div>' : '') +
            rubricHtml(e.rubric) +
            (e.explain ? '<div class="pe-x" dir="auto">' + esc(e.explain) + '</div>' : '') +
            '</div>';
        }).join('') +
        '</div>';
    }

    if (r.essaysTotal && Q.essays && Q.mode !== 'pastexam') {
      html += '<div class="past-essays lesson-essay-review">' +
        '<div class="pe-h">إجابات المقال</div>' +
        Q.essays.map(function (e) {
          return '<div class="pe-q"><div class="pe-t"><b>' + esc(e.no) + '.</b> <span dir="auto">' + esc(e.text) + '</span></div>' +
            '<div class="pe-a">إجابتك: <span dir="' + (DR.isLatinText(e.response) ? 'ltr' : 'auto') + '">' + esc(e.response || '') + '</span></div>' +
            '<div class="pe-a">الإجابة النموذجية: <span dir="' + (DR.isLatinText(e.modelAnswer) ? 'ltr' : 'auto') + '">' + esc(e.modelAnswer || '') + '</span></div>' +
            rubricHtml(e.rubric) +
            '</div>';
        }).join('') +
        '</div>';
    }

    html += '<div class="res-actions">';
    if (isExam && !r.extra && r.passed && !r.lastLevel) {
      html += '<button class="btn btn-primary wide big" data-act="next-level">المستوى ' + (r.level + 1) + '</button>';
    } else if (isExam && !r.extra && r.passed && r.lastLevel) {
      html += '<a class="btn btn-primary wide big" href="#/progress">اعرض تقدمك</a>';
    } else if (isExam || r.kind === 'bank' || r.kind === 'pastexam') {
      html += '<button class="btn btn-primary wide big" data-act="retry">أعد المحاولة</button>';
    }
    if (wrong && r.kind !== 'review' && r.kind !== 'pastexam') {
      html += '<button class="btn btn-ghost wide" data-act="review-wrong">راجع الأخطاء الآن (' + wrong + ')</button>';
    }
    html += '<a class="btn btn-ghost wide" href="' + (Q.backTo ? '#' + Q.backTo : (lesson ? '#/lesson/' + lesson.id : '#/home')) + '">رجوع</a>';
    html += '</div></div></div>';
    return html;
  };

  DR.actions['retry'] = function () {
    if (!Q) return;
    const lesson = C.lessonsById[Q.lessonId];
    if (Q.mode === 'pastexam' && Q.pastArg) {
      DR.go('/pastexam/' + Q.pastArg);
    } else if (Q.mode === 'exam' && lesson) {
      const built = QE.buildExam(lesson, Q.level);
      if (built) {
        const sp = splitOpen(built.items, built.exam);
        start({ mode: 'exam', lessonId: lesson.id, level: Q.level, exam: built.exam, items: sp.graded, essays: sp.essays });
      }
    } else if (Q.mode === 'bank' && lesson) {
      const sp = splitOpen(QE.buildBank(lesson));
      start({ mode: 'bank', lessonId: lesson.id, items: sp.graded, essays: sp.essays });
    } else if (Q.mode === 'review') {
      const items = QE.buildReview(S.reviewDue());
      if (!items.length) { DR.go('/review'); return; }
      start({ mode: 'review', lessonId: items[0].q.lessonId, items: items });
    }
  };

  DR.actions['next-level'] = function () {
    if (!Q) return;
    const lesson = C.lessonsById[Q.lessonId];
    if (!lesson) return;
    const lvl = Math.min(lesson.exams.length, Q.level + 1);
    const built = QE.buildExam(lesson, lvl);
    if (!built) { DR.toast('هذا المستوى غير جاهز بعد'); return; }
    const sp = splitOpen(built.items, built.exam);
    start({ mode: 'exam', lessonId: lesson.id, level: lvl, exam: built.exam, items: sp.graded, essays: sp.essays });
  };

  DR.currentQuiz = function () { return Q; };
  DR.clearQuiz = function () { stopTimer(); Q = null; };
})();
