/* ============================================================
   برنامج الدروس — تحميل المحتوى
   الترتيب: دولة → صف → مادة → ترم → وحدات → دروس → (أسئلة + امتحانات)

   المحتوى مقسّم:
   - content/index.json : الدول والصفوف والمواد والترمات وأسماء ملفاتها + إحصائيات صغيرة
   - content/<country>/<grade>/<subject>/<term>.json : وحدات ودروس وأسئلة وامتحانات الترم
   البرنامج بينزّل الـindex بس في الأول، وملف الترم لما الطالب يفتحه،
   وبيخزّن كل ملف على الجهاز عشان يفتح أوفلاين في المرة الجاية.
   ============================================================ */
(function () {
  'use strict';

  const C = window.CURRICULUM;
  const ST = window.STRUCTURE;
  const URL_INDEX = 'content/index.json';
  const KEY_INDEX = 'drosi.index.v5';
  const KEY_TERM = 'drosi.term.v5:';
  const KEY_PAST = 'drosi.past.v5:';
  const FORMAT = '4.0';
  const OLD_KEYS = /^drosi\.(index|term|past)\.v[1-4]/;   // أي محتوى محفوظ بصيغة قديمة بيتمسح

  // بنمسح أي محتوى محفوظ بالصيغة القديمة عشان ميتعارضش مع الفهرس الجديد
  function purgeOldContent() {
    try {
      const drop = [];
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (OLD_KEYS.test(k)) drop.push(k);
      }
      drop.forEach(function (k) { localStorage.removeItem(k); });
      return drop.length;
    } catch (e) { return 0; }
  }

  // كاش المحتوى المحفوظ في المتصفح (ملفات الترم + أوراق الامتحانات).
  // بيتشال أول ما بصمة الفهرس (build) تتغيّر، عشان أي نشر جديد يوصل للطالب
  // من غير ما يمسح حاجة بإيده.
  function purgeContentCache() {
    try {
      const drop = [];
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (k && (k.indexOf(KEY_TERM) === 0 || k.indexOf(KEY_PAST) === 0)) drop.push(k);
      }
      drop.forEach(function (k) { localStorage.removeItem(k); });
      return drop.length;
    } catch (e) { return 0; }
  }

  /* ميزانية كاش المحتوى في localStorage.
     ملف الدرس الواحد ~٠٫٣ ميجا، والسقف في المتصفح ٥ ميجا تقريبًا — كاش الدروس
     كان بيملا الـlocalStorage في أقل من ٢٠ درس، وبعدها حفظ التقدم نفسه بيفشل بصمت.
     الأوفلاين الحقيقي شغال من كاش الـservice worker، فبنحتفظ بملفات الترم الصغيرة بس. */
  const CONTENT_BUDGET = 1.2 * 1024 * 1024;
  function contentBytes() {
    let n = 0;
    try {
      for (let i = 0; i < localStorage.length; i++) {
        const k = localStorage.key(i);
        if (!k) continue;
        if (k.indexOf(KEY_TERM) === 0 || k.indexOf(KEY_PAST) === 0) {
          n += (k.length + (localStorage.getItem(k) || '').length) * 2;
        }
      }
    } catch (e) {}
    return n;
  }
  function cacheContent(key, json) {
    try {
      const size = (key.length + JSON.stringify(json).length) * 2;
      if (size > CONTENT_BUDGET) return false;
      if (contentBytes() + size > CONTENT_BUDGET) purgeContentCache();
      localStorage.setItem(key, JSON.stringify(json));
      return true;
    } catch (e) { return false; }
  }

  function cachedJson(key) {
    let raw = null;
    try { raw = localStorage.getItem(key); } catch (e) { return null; }
    if (!raw) return null;
    try { return JSON.parse(raw); } catch (e) { try { localStorage.removeItem(key); } catch (e2) {} return null; }
  }

  const ORDINALS = { 'الأول': 1, 'الاول': 1, 'الأولى': 1, 'الثاني': 2, 'الثانى': 2, 'الثانية': 2, 'الثالث': 3, 'الثالثة': 3, 'الرابع': 4, 'الرابعة': 4, 'الخامس': 5, 'الخامسة': 5, 'السادس': 6, 'السادسة': 6 };

  function gradeIdFromName(name) {
    const n = String(name || '');
    let ord = 0;
    Object.keys(ORDINALS).forEach(function (k) { if (!ord && n.indexOf(k) >= 0) ord = ORDINALS[k]; });
    if (n.indexOf('ابتدائي') >= 0) return 'p' + ord;
    if (n.indexOf('إعدادي') >= 0 || n.indexOf('اعدادي') >= 0) return 'prep' + ord;
    if (n.indexOf('ثانوي') >= 0) return 'sec' + ord;
    if (n.indexOf('كي جي') >= 0 || n.indexOf('KG') >= 0) return (n.indexOf('٢') >= 0 || n.indexOf('2') >= 0) ? 'kg2' : 'kg1';
    return null;
  }

  // أسماء بتيجي من الفهرس بشكل مختلف عن هيكل المواد — بنطابقها بالمُعرّف
  // عشان ما نعملش مادة تانية لنفس المادة (كان بيطلع «English» فاضية جنب «اللغة الإنجليزية»).
  const NAME_SLUG_ALIAS = {
    'اللغة الإنجليزية': 'en',
    'اللغة الفرنسية': 'fr',
    'الرياضيات بالفرنسية': 'math-fr',
    'اكتشف — Découverte': 'discover',
    'التربية الدينية': 'rel'
  };

  function subjectSlug(name, jsonId) {
    const m = ST.SUBJECTS[name];
    if (m) return m[0];
    if (NAME_SLUG_ALIAS[name]) return NAME_SLUG_ALIAS[name];
    return String(jsonId || 'subject').replace(/[^a-z0-9-]/gi, '');
  }

  function subjectMeta(name, jsonId) {
    const m = ST.SUBJECTS[name];
    if (m) return { slug: m[0], icon: m[1], color: m[2] };
    const slug = subjectSlug(name, jsonId);
    const base = ST.SUBJECTS[Object.keys(ST.SUBJECTS).filter(function (k) { return ST.SUBJECTS[k][0] === slug; })[0]] || null;
    return { slug: slug, icon: base ? base[1] : '📘', color: base ? base[2] : '#64748b' };
  }

  // الترمين دايمًا موجودين: اللي فيه محتوى بيفتح، واللي مفيهوش «بيتجهّز»
  function ensureTwoTerms(terms) {
    const byId = {};
    terms.forEach(function (t) { byId[t.id] = t; });
    const out = [
      { id: 'term-1', name: 'الفصل الدراسي الأول' },
      { id: 'term-2', name: 'الفصل الدراسي الثاني' }
    ].map(function (b) {
      return byId[b.id] || {
        id: b.id, name: b.name, bookTitle: '', file: '',
        stats: emptyStats(), units: [], loaded: false, loading: false, error: '',
        ready: false, placeholder: true
      };
    });
    terms.forEach(function (t) { if (!out.some(function (o) { return o.id === t.id; })) out.push(t); });
    return out;
  }

  function emptyStats() { return { units: 0, lessons: 0, ready: 0, questions: 0, exams: 0 }; }

  // مجموع دروس الفهرس — بنستخدمه عشان منرجعش لنسخة أقدم
  function totalLessons(idx) {
    let n = 0;
    try {
      (idx.countries || []).forEach(function (c) {
        (c.grades || []).forEach(function (g) { n += (g.stats && g.stats.lessons) || 0; });
      });
    } catch (e) { }
    return n;
  }

  function addStats(a, b) {
    a.units += b.units || 0; a.lessons += b.lessons || 0; a.ready += b.ready || 0;
    a.questions += b.questions || 0; a.exams += b.exams || 0;
    return a;
  }

  /* ---------------- بناء الفهرس من index.json ---------------- */
  function buildIndex(json) {
    const countries = [];
    const countryById = {};
    const allGrades = [];
    const gradeById = {};
    const subjectsById = {};
    const stages = [];
    const warnings = [];

    const jsonCountries = (json.countries && json.countries.length) ? json.countries : [];

    jsonCountries.forEach(function (jc, ci) {
      const cid = jc.id || ('c' + (ci + 1));
      const country = {
        id: cid, name: jc.name || cid, icon: jc.icon || '🌍', order: jc.order || (ci + 1),
        curriculum: jc.curriculum || '', authority: jc.authority || '',
        grades: [], stats: emptyStats(), hasContent: false
      };

      const structGrades = (cid === 'eg') ? ST.GRADES : ((ST.COUNTRY_GRADES && ST.COUNTRY_GRADES[cid]) || []);
      const grades = structGrades.map(function (g) {
        return {
          id: cid + '-' + g.id, rawId: g.id, countryId: cid,
          name: g.name, stage: g.stage, icon: g.icon, color: g.color,
          track: g.track || 'general',
          subjects: [], stats: emptyStats(), hasContent: false
        };
      });

      // مواد البنية (لكل صف) — بتبقى موجودة حتى لو مفيش محتوى
      grades.forEach(function (grade) {
        (ST.GRADE_SUBJECTS[grade.rawId] || []).forEach(function (name) {
          const meta = subjectMeta(name);
          const subject = {
            id: cid + '/' + grade.rawId + '/' + meta.slug,
            countryId: cid, gradeId: grade.id, gradeName: grade.name,
            name: name, icon: meta.icon, color: meta.color,
            terms: [], stats: emptyStats(), ready: false, hasContent: false
          };
          // خطة الأزهر: الوحدات من خطط المقررات الرسمية، واللي مش منشور بيبان بسببه
          const plan = (ST.AZHAR_PLAN || {})[grade.rawId];
          if (plan && plan[name]) {
            subject.plan = plan[name];
            subject.missing = !!plan[name].missing;
          }
          grade.subjects.push(subject);
          subjectsById[subject.id] = subject;
        });
      });

      (jc.grades || []).forEach(function (jg) {
        let rawId = gradeIdFromName(jg.name);
        // صفوف الأزهر في الفهرس اسمها «الأزهر — الصف الثاني الابتدائي»، وكانت بتتطابق
        // بالرقم مع الصف العادي (p2) فمحتوى القرآن كان بيظهر جوه الصف العادي.
        // بنحوّل المسار لصف الأزهر (az-p2) قبل المطابقة.
        if ((jg.track === 'azhar' || String(jg.name || '').indexOf('أزهر') >= 0) && rawId && rawId.indexOf('az-') !== 0) {
          rawId = 'az-' + rawId;
        }
        let grade = grades.filter(function (g) { return g.rawId === rawId; })[0];
        if (!grade) {
          const gid = rawId || ('g' + grades.length);
          grade = {
            id: cid + '-' + gid, rawId: gid, countryId: cid,
            name: jg.name || gid, stage: jg.stage || 'أخرى', icon: jg.icon || '📘', color: jg.color || '#64748b',
            subjects: [], stats: emptyStats(), hasContent: false
          };
          grades.push(grade);
          warnings.push('صف جديد من الملف: ' + (jg.name || gid));
        }

        (jg.subjects || []).forEach(function (js) {
          // مطابقة بالمُعرّف الأول (اسم مختلف لنفس المادة) وبعدين بالاسم
          // الـid اللي جاي من الفهرس هو المصدر: بنستخدمه لما يكون مادة موجودة فعلًا في الفهرس
          // وخريطة الأسماء الثابتة مش لاقية له مادة. الخريطة تفضل fallback للمواد القديمة،
          // ومفيش slug مخترع: لو الاتنين مش موجودين، بنرجع لسلوك الخريطة القديم.
          const idSlug = String(js.id || '').replace(/[^a-z0-9-]/gi, '');
          const mappedSlug = subjectSlug(js.name, js.id);
          const indexHasSlug = function (sl) {
            return !!(sl && (jg.subjects || []).some(function (x) { return String(x.id) === sl; }));
          };
          const slug0 = (idSlug && indexHasSlug(idSlug) && !indexHasSlug(mappedSlug)) ? idSlug : mappedSlug;
          const targetId = cid + '/' + grade.rawId + '/' + slug0;
          let subject = grade.subjects.filter(function (s) { return s.id === targetId || s.name === js.name; })[0];
          if (subject && subject.id !== targetId && slug0 === idSlug && indexHasSlug(idSlug)) {
            delete subjectsById[subject.id];
            subject.id = targetId;
            subjectsById[targetId] = subject;
          }
          if (!subject) {
            const meta = subjectMeta(js.name, js.id);
            subject = {
              id: cid + '/' + grade.rawId + '/' + slug0,
              countryId: cid, gradeId: grade.id, gradeName: grade.name,
              name: js.name, icon: meta.icon, color: meta.color,
              terms: [], stats: emptyStats(), ready: false, hasContent: false
            };
            grade.subjects.push(subject);
            subjectsById[subject.id] = subject;
          }

          subject.terms = (js.terms || []).map(function (t) {
            const stats = Object.assign(emptyStats(), t.stats || {});
            return {
              id: t.id,
              name: t.name,
              bookTitle: t.book_title || '',
              file: t.file || '',
              stats: stats,
              units: [],
              loaded: false,
              loading: false,
              error: '',
              ready: stats.ready > 0,
              placeholder: !t.file
            };
          });

          subject.terms = ensureTwoTerms(subject.terms);
          subject.hasContent = subject.terms.some(function (t) { return t.ready; });
          subject.ready = subject.hasContent;
          subject.stats = subject.terms.reduce(function (acc, t) { return addStats(acc, t.stats); }, emptyStats());
          if (subject.ready) grade.hasContent = true;
        });
      });

      grades.forEach(function (g) {
        g.stats = g.subjects.reduce(function (acc, s) { return addStats(acc, s.stats); }, emptyStats());
        country.grades.push(g);
        allGrades.push(g);
        gradeById[g.id] = g;
        country.stats = addStats(country.stats, g.stats);
        if (g.hasContent) country.hasContent = true;
        if (stages.indexOf(g.stage) === -1) stages.push(g.stage);
      });

      countries.push(country);
      countryById[cid] = country;
    });

    C.countries = countries;
    C.tracks = ST.TRACKS || [];
    C.countryById = countryById;
    C.selectableCountries = countries.filter(function (c) { return c.hasContent; });
    C.grades = allGrades;
    C.gradeById = gradeById;
    C.stages = stages;
    C.subjectsById = subjectsById;
    C.lessonsById = {};
    C.questionsById = {};
    C.contentVersion = json.format_version || '';
    C.contentGeneratedAt = json.generated_at || '';
    C.source = json.source || null;
    C.warnings = warnings;
    C.loaded = true;
  }

  /* ---------------- بناء وحدات ترم من ملفه ---------------- */
  function buildTerm(subject, term, json) {
    const questionsById = C.questionsById;
    const lessonsById = C.lessonsById;
    if (json.term && json.term.partial_note) term.partial_note = json.term.partial_note;

    term.units = ((json.term && json.term.units) || json.units || []).map(function (u, ui) {
      const mkLesson = function (l, li) {
        const lessonId = subject.id + '/' + l.id;
          const lesson = {
            id: lessonId,
            jsonId: l.id,
            title: l.title || ('الدرس ' + (li + 1)),
            type: l.type || 'درس',
            order: l.order || (li + 1),
            page: firstBookPage(l.page_book),
            pageBook: l.page_book || '',
            objectives: l.objectives || [],
            vocab: l.vocab || [],
            hasExplanation: !!l.has_explanation,   // فيه شرح مكتوب؟ (شاشة الشرح قبل الأسئلة)
            explanation: [],                        // أقسام الشرح — بتتحمّل مع ملف الدرس
            ready: !!l.content_ready,
            video: l.video || '',
            video_id: l.video_id || '',
            download: l.download || '',
            countryId: subject.countryId,
            gradeId: subject.gradeId,
            gradeName: subject.gradeName,
            subjectId: subject.id,
            subjectName: subject.name,
            subjectColor: subject.color,
            subjectIcon: subject.icon,
            termId: term.id,
            termName: term.name,
            unitId: subject.id + '/' + (u.id || ('u' + (ui + 1))),
            unitName: u.title || '',
            questions: [],
            exams: []
          };

          // الأسئلة والامتحانات بتتحمّل في ملف الدرس لما الطالب يفتحه
          lesson.questions = [];
          lesson.exams = [];
          lesson.file = l.file || '';
          lesson.loaded = !l.file;
          lesson.loading = false;
          lesson.error = '';
          lesson.questionCount = l.question_count || 0;
          lesson.examCount = l.exam_count || 0;
          lesson.levels = (l.levels || []).map(function (e, ei) {
            const lbl = e.label || '';
            return {
              level: e.level || (ei + 1),
              label: lbl,
              extra: /^\s*تدريب/.test(lbl),
              passScore: (typeof e.pass_score === 'number') ? e.pass_score : 50,
              totalScore: e.total_score || 100,
              passPercent: (typeof e.pass_percentage === 'number') ? e.pass_percentage : 50,
              minutes: e.minutes || 0,
              count: e.count || 0
            };
          });

          const practice = lesson.levels.filter(function (x) { return x.extra; });
          lesson.practiceLevels = practice;
          const coreLevels = lesson.levels.filter(function (x) { return !x.extra; }).length;
          if (coreLevels) lesson.baseExamCount = coreLevels;

          lessonsById[lessonId] = lesson;
          return lesson;
      };

      return {
        id: subject.id + '/' + (u.id || ('u' + (ui + 1))),
        jsonId: u.id,
        name: u.title || ('الوحدة ' + (ui + 1)),
        order: u.order || (ui + 1),
        termId: term.id,
        subjectId: subject.id,
        lessons: (u.lessons || []).map(mkLesson),
        extraLessons: (u.extra_lessons || []).map(mkLesson)
      };
    });

    // Keep the generated index total so the subject header matches the grade list.
    const indexedQuestions = term.stats.questions;
    let ready = 0, lessons = 0, exams = 0;
    term.units.forEach(function (u) {
      u.lessons.forEach(function (l) {
        lessons += 1;
        if (l.ready) {
          ready += 1;
          exams += (l.examCount || l.exams.length);
        }
      });
    });
    term.stats = { units: term.units.length, lessons: lessons, ready: ready, questions: indexedQuestions, exams: exams };
    term.loaded = true;
    term.error = '';

    // تحديث إحصائيات المادة/الصف/الدولة
    subject.stats = subject.terms.reduce(function (acc, t) { return addStats(acc, t.stats); }, emptyStats());
    subject.ready = subject.terms.some(function (t) { return t.ready; });
    const grade = C.gradeById[subject.gradeId];
    if (grade) {
      grade.stats = grade.subjects.reduce(function (acc, s) { return addStats(acc, s.stats); }, emptyStats());
      grade.hasContent = grade.subjects.some(function (s) { return s.ready; });
      const country = C.countryById[grade.countryId];
      if (country) {
        country.stats = country.grades.reduce(function (acc, g) { return addStats(acc, g.stats); }, emptyStats());
        country.hasContent = country.grades.some(function (g) { return g.hasContent; });
      }
    }
  }

  /* ---------------- مقارنة إجابات «أكمل» ----------------
     بنوحّد الهمزات والتشكيل والتطويل والمسافات والأرقام والعلامات، عشان «أحمد» و«احمد»
     و«أحمَد» يتقبلوا كلهم، وبرضه «٩٩» و«99». */
  C.normAnswerText = function (s, caseSensitive) {
    let t = String(s == null ? '' : s);
    t = t.replace(/[\u064B-\u0652\u0670\u0640]/g, '');
    t = t.replace(/[أإآٱ]/g, 'ا').replace(/ى/g, 'ي').replace(/ئ/g, 'ي').replace(/ؤ/g, 'و').replace(/ة/g, 'ه');
    t = t.replace(/[٠-٩]/g, function (d) { return String(d.charCodeAt(0) - 0x0660); });
    t = t.replace(/[۰-۹]/g, function (d) { return String(d.charCodeAt(0) - 0x06F0); });
    t = t.replace(/[؟?،,.؛;:!«»"'\(\)\[\]\{\}]/g, ' ');
    t = t.replace(/\s+/g, ' ').trim();
    if (!caseSensitive) t = t.toLowerCase();
    return t;
  };

  // قائمة صيغ إجابة سؤال «أكمل»: مصفوفة زي ما هي، أو نص واحد، أو answer النصي.
  // في المحتوى القديم الإجابة كانت بتتخزن نص مش مصفوفة، والكود ما كانش بيقبلها
  // فالسؤال كان بيتصحح غلط دايمًا والإجابة الصح تطلع فاضية.
  // كل الأشكال اللي ظهرت في المحتوى بتتحوّل هنا لقائمة نصية واحدة:
  //   نص واحد · مصفوفة نصوص · مصفوفة فيها كائنات/أرقام · كائن {value|text|answer|accepted}
  //   · مصفوفة جوه مصفوفة · ولو مفيش answers بنقع على answer النصي.
  function flattenAnswers(v, out, depth) {
    if (v == null || depth > 3) return out;
    if (typeof v === 'string') { out.push(v); return out; }
    if (typeof v === 'number') { out.push(String(v)); return out; }
    if (Array.isArray(v)) {
      for (let i = 0; i < v.length; i++) flattenAnswers(v[i], out, depth + 1);
      return out;
    }
    if (typeof v === 'object') {
      const keys = ['value', 'text', 'answer', 'accepted', 'correct_answer', 'accepted_answers'];
      for (let k = 0; k < keys.length; k++) {
        if (v[keys[k]] != null) flattenAnswers(v[keys[k]], out, depth + 1);
      }
    }
    return out;
  }

  function answersList(q) {
    if (!q) return [];
    const raw = [];
    flattenAnswers(q.answers, raw, 0);
    if (!raw.length) flattenAnswers(q.answer, raw, 0);
    return raw
      .map(function (a) { return String(a == null ? '' : a).trim(); })
      .filter(function (a) { return !!a; });
  }
  C.answersList = answersList;

  // سؤال «أكمل» بيتقبل أي صيغة من الإجابات المسجّلة
  C.checkFill = function (q, raw) {
    const list = answersList(q);
    if (!list.length) return false;
    const v = C.normAnswerText(raw, q.caseSensitive);
    if (!v) return false;
    for (let i = 0; i < list.length; i++) {
      if (C.normAnswerText(list[i], q.caseSensitive) === v) return true;
    }
    return false;
  };

  function normalizeRubric(raw) {
    const items = Array.isArray(raw) ? raw : (raw ? [raw] : []);
    return items.map(function (item) {
      if (typeof item === 'string') return { criterion: item.trim(), points: 1 };
      if (!item || typeof item !== 'object') return null;
      const criterion = String(item.criterion || item.text || item.point || '').trim();
      const points = (typeof item.points === 'number' && item.points > 0) ? item.points : 1;
      return criterion ? { criterion: criterion, points: points } : null;
    }).filter(Boolean);
  }

  // أسباب الاختيارات الغلط: بناخد الكائنات الكاملة بس (option_text + reason).
  // في المحتوى القديم الحقل ده كان قايمة نصوص، والواجهة كانت بتقرا option_text
  // فكانت بتطلع خانة سبب فاضية — النص الخام بيتشال من العرض بدل ما يظهر فاضي.
  function normalizeWrong(raw) {
    if (!Array.isArray(raw)) return [];
    return raw.map(function (w) {
      if (!w || typeof w !== 'object' || Array.isArray(w)) return null;
      const text = String(w.option_text == null ? '' : w.option_text).trim();
      const reason = String(w.reason == null ? '' : w.reason).trim();
      if (!text || !reason) return null;
      return {
        option_index: (typeof w.option_index === 'number') ? w.option_index : null,
        option_text: text,
        reason: reason,
        generic: !!w.generic
      };
    }).filter(Boolean);
  }

  function normQuestion(q, lessonId, lessonTitle, subjectId, idPrefix) {
    // حارس: بعض الملفات بتخزّن المفتاح boolean (true/false) بدل 0/1.
    // JS بيفهرس true=1 وfalse=0، فالمفتاح بيتقلب والإجابة بتتصحح بالعكس.
    if (q && (q.correct_index === true || q.correct_index === false)) {
      q = Object.assign({}, q, { correct_index: q.correct_index === true ? 1 : 0 });
    }
    const options = (q.options || []).slice();
    // مفتاح الإجابة الغايب مايتخمّنش: كان بيتحسب 0 (أول خيار) فبيصحّح غلط.
    // بنعلّم السؤال «إجابة مش مسجلة» بدل ما نخترع إجابة.
    const hasKey = typeof q.correct_index === 'number' && q.correct_index >= 0 && q.correct_index < options.length;
    const answer = hasKey ? q.correct_index : -1;
    // نوع السؤال: اختيار / صح وغلط / أكمل / مقالي
    const tRaw = String(q.type || '').toLowerCase();
    // تسميات عربية للأنواع (بيستخدمها بعض المحتوى): «صح وخطأ» · «إكمال» · «سؤال مقالي»
    const tAr = tRaw.replace(/\s+/g, '');
    const isOpenLabel = /^(سؤالمقالي|مقالي|مقالة|سؤالمقالي)$/.test(tAr);
    const isFillLabel = /^(إكمال|اكمال|أكمل|اكمل|فراغات)$/.test(tAr);
    const isTFLabel = /^(صحوخطأ|صحوخطا|صحأوخطأ|صح|خطأ|خطا)$/.test(tAr);
    const fillAnswers = answersList(q);
    // وجود حقل answers (مصفوفة أو نص) هو اللي بيعرّف سؤال «أكمل» — مش answer لوحده،
    // عشان الأسئلة المقالية اللي فيها answer ما تتقلبش «أكمل»
    const hasFillKey = (Array.isArray(q.answers) && q.answers.some(function (a) { return String(a == null ? '' : a).trim(); }))
      || (typeof q.answers === 'string' && !!q.answers.trim());
    const isFill = tRaw === 'fill' || tRaw === 'blank' || tRaw === 'complete' || tRaw === 'fill_blank' || isFillLabel
      || (hasFillKey && !options.length);
    // سؤال من غير خيارات ومن غير إجابة إكمال = مقالي، مهما كان نوعه المكتوب
    // (عشان مفيش سؤال يظهر للتلميذ بخيارات صفر)
    const isOpen = !isFill && (tRaw === 'open' || tRaw === 'essay' || tRaw === 'written' || isOpenLabel || !options.length);
    const isTF = !isFill && !isOpen && (tRaw === 'true_false' || tRaw === 'tf' || isTFLabel
      || (options.length === 2
        && /^(صح|صواب|true|vrai)$/i.test(String(options[0]).trim())
        && /^(غلط|خطأ|false|faux)$/i.test(String(options[1]).trim())));
    return {
      id: lessonId + '#' + (idPrefix || q.id),
      jsonId: q.id,
      lessonId: lessonId,
      lessonTitle: lessonTitle,
      subjectId: subjectId,
      text: q.question || '',
      options: options,
      answer: answer,
      answerMissing: isFill ? !fillAnswers.length : !hasKey,
      answerText: isFill ? fillAnswers.join(' أو ') : (hasKey ? (q.answer || options[answer] || '') : ''),
      // نوع السؤال للعرض: mcq | tf | fill | open
      type: isFill ? 'fill' : (isOpen ? 'open' : (isTF ? 'tf' : 'mcq')),
      answers: isFill ? fillAnswers : [],
      caseSensitive: !!q.case_sensitive,
      // إجابة نموذجية للأسئلة المفتوحة (إعراب/استخراج/تعبير): بتتعرض للمقارنة، ومش بتتصحح آليًا
      modelAnswer: (hasKey || isFill) ? '' : String(q.correct_answer || q.answer || ''),
      rubric: normalizeRubric(q.rubric),
      image: q.image ? ((window.__IMAGES__ && window.__IMAGES__[q.image]) || ('content/' + q.image)) : '',
      explain: q.explanation || '',
      wrong: normalizeWrong(q.wrong_options),
      diff: q.difficulty || 1,
      diffLabel: (window.DR && DR.diffLabel) ? DR.diffLabel(q.difficulty, q.difficulty_label) : (q.difficulty_label || ''),
      // صفحة السؤال في الكتاب (لو المحتوى فيها book_page) — بندوّر عليها وقت العرض بس
      page: (typeof q.book_page === 'number') ? q.book_page : ((typeof q.page === 'number') ? q.page : null),
      table: (q.table && typeof q.table === 'object') ? q.table : null
    };
  }

  /* ---------------- التحقق من شكل الملفات المحفوظة ---------------- */
  function isTermJson(j) {
    const units = (j && j.term && j.term.units) || (j && j.units);
    return Array.isArray(units) && units.length > 0;
  }

  function isLessonJson(j) {
    return !!(j && Array.isArray(j.questions) && Array.isArray(j.exams) && (j.questions.length || j.exams.length));
  }

  /* ---------------- شرح الدرس: {heading, page, body[]} ---------------- */
  function normExplanation(raw) {
    if (!Array.isArray(raw)) return [];
    const out = [];
    raw.forEach(function (sec) {
      if (!sec || typeof sec !== 'object') return;
      const heading = String(sec.heading == null ? '' : sec.heading).trim();
      const body = (Array.isArray(sec.body) ? sec.body : [])
        .map(function (p) { return String(p == null ? '' : p).trim(); })
        .filter(function (p) { return !!p; });
      const table = (sec.table && typeof sec.table === 'object') ? sec.table : null;
      if (!heading && !body.length && !table) return;
      out.push({
        heading: heading,
        page: (typeof sec.page === 'number' && sec.page > 0) ? sec.page : null,
        page_type: (sec.page_type === 'lesson') ? 'lesson' : 'question',
        body: body,
        table: table
      });
    });
    return out;
  }

  /* ---------------- تحميل ملف درس ---------------- */
  const pendingLessons = {};
  // كل درس بيفضل في C.questionsById للأبد — بعد ٢٥ درس الرام بيوصل ٢٠+ م.ب على الموبايل.
  // بنحتفظ بآخر ٣ دروس بس، واللي قبلهم بيتشال (وبيتحمّل تاني لو الطالب رجع له).
  const loadedOrder = [];
  const KEEP_LOADED = 3;

  function evictOldLessons() {
    while (loadedOrder.length > KEEP_LOADED) {
      const old = loadedOrder.shift();
      (old.questions || []).forEach(function (q) { if (q && q.id) delete C.questionsById[q.id]; });
      (old.exams || []).forEach(function (ex) {
        (ex.items || []).forEach(function (it) { if (it && it.q && it.q.id) delete C.questionsById[it.q.id]; });
      });
      old.loaded = false;
    }
  }

  function fillLesson(lesson, json) {
    // الفيديو بيتقرا من ملف الدرس نفسه (مش من المانيفست)
    if (json.video) lesson.video = json.video;
    if (json.video_id) lesson.video_id = json.video_id;
    if (json.download) lesson.download = json.download;
    const questionsById = C.questionsById;
    if (Array.isArray(json.vocab)) lesson.vocab = json.vocab;
    lesson.explanation = normExplanation(json.explanation);
    lesson.hasExplanation = lesson.explanation.length > 0;
    lesson.questions = (json.questions || []).map(function (q) {
      return normQuestion(q, lesson.id, lesson.title, lesson.subjectId, q.id);
    });

    // بنك الدرس نفسه — بنستخدمه عشان نكمّل جدول السؤال في بنود الامتحان
    const bankById = {};
    lesson.questions.forEach(function (q) { bankById[q.id] = q; });
    lesson.exams = (json.exams || []).map(function (e, ei) {
      return normExam(e, lesson, ei, 0, false, bankById);
    });
    // الأرقام المعروضة تتبع الملف نفسه، مش الفهرس المحفوظ (الفهرس ممكن يبقى قديم)
    lesson.questionCount = lesson.questions.length;
    lesson.examCount = lesson.exams.length;
    // ملف الدرس نفسه بيقول عدد المستويات الحقيقية — أي حاجة زيادة بتيجي من -extra.json
    lesson.baseExamCount = lesson.exams.length;

    lesson.questions.forEach(function (q) { questionsById[q.id] = q; });
    lesson.exams.forEach(function (ex) {
      ex.items.forEach(function (it) { if (it.q && it.q.id) questionsById[it.q.id] = it.q; });
    });
    // نحمّل صور الأسئلة مع ملف الدرس، فالـservice worker بيخزّنها وتشتغل أوفلاين
    const imgs = [];
    lesson.questions.forEach(function (q) { if (q.image && imgs.indexOf(q.image) === -1) imgs.push(q.image); });
    imgs.forEach(function (src) { const im = new Image(); im.decoding = 'async'; im.src = src; });

    lesson.loaded = true;
    lesson.loading = false;
    lesson.error = '';
    const at = loadedOrder.indexOf(lesson);
    if (at >= 0) loadedOrder.splice(at, 1);
    loadedOrder.push(lesson);
    evictOldLessons();
  }

  /* ---------------- ملف أسئلة إضافي للدرس ----------------
     content/<...>/term1/<lesson-id>-extra.json — نفس شكل ملف الدرس (questions + exams)
     من غير شرح. لو الملف مش موجود، مفيش أي تغيير في السلوك.
  */
  function extraPath(lesson) {
    return String(lesson.file || '').replace(/\.json$/, '') + '-extra.json';
  }

  function normExam(e, lesson, ei, levelOffset, extra, bank) {
    const total = e.total_score || 100;
    const passScore = (typeof e.pass_score === 'number') ? e.pass_score
      : Math.ceil(total * ((e.pass_percentage || 50) / 100));
    return {
      id: lesson.id + '#' + (extra ? 'extra-' : '') + (e.id || ('exam-' + (ei + 1))),
      level: levelOffset + (e.level || e.order || (ei + 1)),
      // عناوين التدريب الإضافي بنولّدها إحنا: عناوين الملفات كلها نسخة واحدة مكرّرة
      // («امتحان إضافي ١ — تدريب من برّه الكتاب») ومش بتاعة الدرس، فمش بنستخدمها.
      title: extra ? ('امتحان تدريب إضافي — ' + (ei + 1)) : (e.title || ('امتحان المستوى ' + (ei + 1))),
      levelLabel: e.level_label || '',
      totalScore: total,
      passScore: passScore,
      passPercent: (typeof e.pass_percentage === 'number') ? e.pass_percentage : Math.round(passScore / total * 100),
      minutes: e.duration_minutes || 0,
      extra: !!extra,
      items: (e.questions || []).map(function (it, ii) {
        // جدول السؤال في بنك الدرس بس — بنجيبه بالـid قبل الرسم
        let qq = it.question || {};
        if (qq && !qq.table) {
          const bt3 = (bank && qq.id && bank[qq.id] && bank[qq.id].table) || bankTableFor(qq.id);
          if (bt3) qq = Object.assign({}, qq, { table: bt3 });
        }
        return {
          qid: it.question_id,
          score: it.score || Math.round(total / Math.max(1, (e.questions || []).length)),
          order: ii,
          q: normQuestion(qq, lesson.id, lesson.title, lesson.subjectId, it.question_id)
        };
      })
    };
  }

  function fillExtra(lesson, json) {
    const questionsById = C.questionsById;
    const qs = (json.questions || []).map(function (q) {
      const nq = normQuestion(q, lesson.id, lesson.title, lesson.subjectId, q.id);
      nq.extra = true;
      return nq;
    });
    // عدد امتحانات الدرس الأساسية قبل ما نضيف الإضافية (المستويات بتتحسب عليهم بس)
    if (typeof lesson.baseExamCount !== 'number') lesson.baseExamCount = lesson.exams.length;
    const baseLevels = lesson.exams.reduce(function (m, e) { return Math.max(m, e.level || 0); }, 0);
    const exs = (json.exams || []).map(function (e, ei) {
      return normExam(e, lesson, ei, baseLevels, true);
    });

    lesson.questions = lesson.questions.concat(qs);
    lesson.exams = lesson.exams.concat(exs);
    qs.forEach(function (q) { questionsById[q.id] = q; });
    exs.forEach(function (ex) {
      ex.items.forEach(function (it) { if (it.q && it.q.id) questionsById[it.q.id] = it.q; });
    });

    lesson.extraExams = (lesson.extraExams || []).concat(exs);
    lesson.extraCount = qs.length;
    lesson.extraExamCount = exs.length;
    lesson.extraPages = json.source_pages || json.sourcePages || null;
    lesson.hasExtra = (qs.length + exs.length) > 0;
    lesson.questionCount = lesson.questions.length;
    lesson.examCount = lesson.exams.length;

    const imgs = [];
    qs.forEach(function (q) { if (q.image && imgs.indexOf(q.image) === -1) imgs.push(q.image); });
    imgs.forEach(function (src) { const im = new Image(); im.decoding = 'async'; im.src = src; });
  }

  const pendingExtra = {};
  // بنجرّب ملف الإضافي مرة واحدة لكل درس؛ لو مش موجود بنكمّل عادي.
  // التنزيل نفسه بيبدأ بالتوازي مع ملف الدرس (كان بيتعمل بعده، فبيضيف رحلة شبكة
  // كاملة قبل أول رسم للشرح على الموبايل)، والتطبيق على الدرس بيستنى الدرس يتحمّل.
  function fetchExtra(lesson) {
    if (lesson.extraChecked) return Promise.resolve(null);
    lesson.extraChecked = true;
    const path = extraPath(lesson);
    if (pendingExtra[path]) return pendingExtra[path];

    pendingExtra[path] = fetch('content/' + path, { cache: 'no-cache' })
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .catch(function () { return null; })   // مفيش ملف إضافي أو النت قطع — عادي
      .finally(function () { delete pendingExtra[path]; });

    return pendingExtra[path];
  }

  function loadExtra(lesson, pre) {
    return Promise.resolve(pre || fetchExtra(lesson)).then(function (json) {
      if (json) {
        try { fillExtra(lesson, json); } catch (e) { /* ملف إضافي بايظ مايكسرش الدرس */ }
      }
      return lesson;
    });
  }

  // عدد المستويات الأساسية (من غير التدريب الإضافي) — ده اللي بيتحسب في التقدم والقفل
  C.baseLevels = function (lesson) {
    if (!lesson) return 5;
    if (typeof lesson.baseExamCount === 'number') return lesson.baseExamCount;
    const base = (lesson.exams || []).filter(function (e) { return !e.extra; }).length;
    return base || lesson.examCount || 5;
  };

  C.loadLesson = function (lessonId) {
    const lesson = C.lessonsById[lessonId];
    if (!lesson) return Promise.reject(new Error('درس غير معروف'));
    if (lesson.loaded) return Promise.resolve(lesson);
    if (!lesson.file) return Promise.reject(new Error('مفيش ملف للدرس ده'));
    if (pendingLessons[lesson.file]) return pendingLessons[lesson.file];

    const key = KEY_TERM + lesson.file;
    lesson.loading = true;
    // بنبدأ ملف الإضافي هنا عشان يمشي مع ملف الدرس في نفس الوقت
    const extraP = fetchExtra(lesson);

    pendingLessons[lesson.file] = fetch('content/' + lesson.file, { cache: 'no-cache' })
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (json) {
        // ملف الدرس مش بيتخزن في localStorage (كاش الـSW بيكفي للأوفلاين)
        fillLesson(lesson, json);
        return loadExtra(lesson, extraP).then(function () { return lesson; });
      })
      .catch(function (err) {
        const cached = cachedJson(key);
        if (cached && isLessonJson(cached)) {
          fillLesson(lesson, cached);
          return loadExtra(lesson, extraP).then(function () { return lesson; });
        }
        lesson.loading = false;
        const _code = String((err && err.message) || '').replace(/^HTTP\s*/, '');
        lesson.error = /^4\d\d$/.test(_code)
          ? 'ملف الدرس غير موجود على السيرفر (خطأ ' + _code + ') — المشكلة في المحتوى، مش في النت'
          : 'لم أتمكن من تنزيل الدرس — تحقق من الاتصال بالإنترنت';
        throw err;
      })
      .finally(function () { delete pendingLessons[lesson.file]; });

    return pendingLessons[lesson.file];
  };

  /* ---------------- تحميل ترم واحد ---------------- */
  const pending = {};

  C.termLoaded = function (subjectId, termId) {
    const s = C.subjectsById[subjectId];
    if (!s) return false;
    const t = s.terms.filter(function (x) { return x.id === termId; })[0];
    return !!(t && t.loaded);
  };

  /* ---------------- امتحانات سابقة ----------------
     الملف جنب ملف الترم: content/<term.file minus .json>/past-exams.json
     ويقبل المصفوفة باسم exams أو past_exams (المواد القديمة استخدمت الاسمين). */
  function pastExamsPath(term) {
    return String(term.file || '').replace(/\.json$/, '') + '/past-exams.json';
  }

  const PAST_CLASS_LABEL = {
    official_administered: 'ورق رسمي — امتُحن فيه الطلاب',
    ministry_assessment: 'تقييم رسمي من الوزارة — كتاب الأداءات والتقييمات',
    commercial_assessment_book: 'من إعداد ناشر خارجي (مش وزارة)',
    official_model_paper: 'نموذج رسمي منشور',
    official_style_model: 'نماذج استرشادية — من إعداد ناشر خارجي (مش وزارة)',
    teacher_model: 'نموذج من إعداد مدرّس — مش ورقة وزارة',
    ministry_model_exam: 'نموذج امتحان من الوزارة',
    school_exam: 'امتحان إدارة تعليمية — مش ورقة وزارة',
    external_practice_paper: 'ورقة تدريب من جهة تعليمية — مش وزارة مصر',
    published_monthly_model: 'نموذج شهري منشور',
    training: 'نماذج تدريبية',
    ministry_weekly: 'كتاب الأداءات والتقييمات — تدريب أسبوعي',
    generated_practice: 'تدريب مولَّد من شرح الدرس — ليس من الوزارة',
    midterm_model: 'نموذج نصف العام',
    model_exam: 'نماذج امتحانات استرشادية'
  };
  C.pastClassLabel = function (k) { return PAST_CLASS_LABEL[k] || PAST_CLASS_LABEL.training; };

  // أسئلة الورقة: الاختيار من متعدد و«صح/غلط» بيدخلوا محرك الأسئلة،
  // والأسئلة المفتوحة (open) بتروح لقسم «أسئلة مقالية» في آخر الورقة — مش بتتصحح ومش محسوبة.
  // جدول السؤال ممكن يكون في بنك الدرس بس — مفتاح البنك شكله '<lessonId>#<qid>'
  function bankTableFor(qid) {
    if (!qid || !C.questionsById) return null;
    const direct = C.questionsById[qid];
    if (direct && direct.table) return direct.table;
    const suffix = '#' + qid;
    const keys = Object.keys(C.questionsById);
    for (let i = 0; i < keys.length; i++) {
      const k = keys[i];
      if (k.length > suffix.length && k.slice(-suffix.length) === suffix) {
        const q = C.questionsById[k];
        if (q && q.table) return q.table;
      }
    }
    return null;
  }

  function pastExamQuestions(exam, examId) {
    const raw = Array.isArray(exam && exam.questions) ? exam.questions : [];
    const items = [], essays = [];
    raw.forEach(function (q, i) {
      if (!q) return;
      const no = q.no || q.number || (i + 1);
      const type = String(q.type || '').toLowerCase();
      const opts = Array.isArray(q.options) ? q.options : [];
      const fillAnswers = answersList(q);
      const hasFillKey = (Array.isArray(q.answers) && q.answers.some(function (a) { return String(a == null ? '' : a).trim(); }))
        || (typeof q.answers === 'string' && !!q.answers.trim());
      const isFill = type === 'fill' || type === 'blank' || type === 'complete' || type === 'fill_blank'
        || (hasFillKey && !opts.length);
      const isOpen = !isFill && ((type === 'open' || type === 'essay' || type === 'written')
        || (!opts.length && type !== 'true_false' && type !== 'tf'));
      if (isOpen) {
        // سؤال مقالي: بيتحسب لو الورقة محددة درجته (marks) — الطالب يقارن إجابته بالنموذج ويقدّر درجته بنفسه
        if (!q.table) { const bt = bankTableFor(q.id); if (bt) q = Object.assign({}, q, { table: bt }); }
        const essayMarks = Number(q.marks);
        const modelAnswer = String(q.correct_answer || q.answer || '');
        essays.push({
          no: no,
          page: (typeof q.book_page === 'number') ? q.book_page : ((typeof q.page === 'number') ? q.page : null),
          table: (q.table && typeof q.table === 'object') ? q.table : null,
          text: q.question || q.text || '',
          modelAnswer: modelAnswer,
          rubric: normalizeRubric(q.rubric),
          explain: q.explanation || '',
          marks: (isFinite(essayMarks) && essayMarks > 0) ? essayMarks : 1,
          selfGraded: !!modelAnswer.trim()
        });
        return;
      }
      let base = q;
      if (!opts.length && !isFill) {
        // «صح/غلط» جاي في الملف بدون خيارات: بنولّد الخيارين من correct_index (أو من نص الإجابة)
        const ans = String(q.correct_answer || q.answer || '').trim();
        const ciNum = q.correct_index === true ? 1 : (q.correct_index === false ? 0 : q.correct_index);
        const ci = (typeof ciNum === 'number' && ciNum >= 0 && ciNum <= 1)
          ? ciNum
          : (/(خطأ|غلط|false)/i.test(ans) ? 1 : 0);
        base = Object.assign({}, q, {
          options: ['صح', 'غلط'],
          correct_index: ci,
          correct_answer: ['صح', 'غلط'][ci]
        });
      }
      // جدول السؤال ممكن يكون في بنك الدرس بس (نسخة الامتحان مش شايلة الحقل) — بنجيبه من البنك
      if (!base.table && base.id) { const bt2 = bankTableFor(base.id); if (bt2) base = Object.assign({}, base, { table: bt2 }); }
      const norm = normQuestion(base, '', '', '', examId + '-q' + no);
      const itemMarks = Number(q.marks);
      norm.marks = (isFinite(itemMarks) && itemMarks > 0) ? itemMarks : 1;
      items.push(norm);
    });
    return { items: items, essays: essays };
  }

  function buildPastExams(term, json) {
    const arr = Array.isArray(json && json.exams) ? json.exams
      : (Array.isArray(json && json.past_exams) ? json.past_exams : []);
    term.pastExams = arr.map(function (e, i) {
      const cls = e.paper_class || e.paperClass
        || (e.source_type === 'official' ? 'official_administered' : 'training');
      const id = e.id || ('pe-' + (i + 1));
      const built = pastExamQuestions(e, id);
      return {
        id: id,
        title: e.title || ('امتحان ' + (i + 1)),
        year: e.year == null ? '' : String(e.year),
        // العدّاد للأسئلة اللي بتتصحح بس — المقالي بيتعرض جنبه ومش داخل العدّ
        count: built.items.length,
        essayCount: built.essays.length,
        // مجموع درجات الورقة = الموضوعي + المقالي (اللي الطالب بيصححه بنفسه)
        totalMarks: built.items.reduce(function (s, it) { return s + (Number(it.marks) || 1); }, 0) +
          built.essays.reduce(function (s, e) { return s + (Number(e.marks) || 1); }, 0),
        essayMarks: built.essays.reduce(function (s, e) { return s + (Number(e.marks) || 1); }, 0),
        items: built.items,
        essays: built.essays,
        paperClass: cls,
        source: (e.source && (e.source.name || e.source.title)) || e.source_name || '',
        note: e.note || '',
        // ملاحظة مفتاح الإجابة: «الإجابات مراجَعة وغير منشورة من الوزارة» — بتتعرض للطالب
        answerNote: String(e.answer_key_note || ''),
        // مفتاح الإجابة مش من الوزارة؟ (الورقة الأصلية بدون إجابات والبانيه كتبها)
        officialAnswerKey: e.official_answer_key !== false
      };
    });
    term.pastExamsLoaded = true;
  }

  // التحميل الجاري بيتشارك: لو حد تاني بيحمّل نفس الملف بنستنى نفس الـpromise
  // (قبل كده كنا بنرجّع فورًا بقائمة فاضية، فاللينك المباشر لورقة كان بيقول «مش موجودة»)
  const pendingPast = {};

  C.loadPastExams = function (term) {
    if (!term || !term.file) return Promise.resolve(term);
    if (term.pastExamsLoaded) return Promise.resolve(term);
    if (term.pastExamsLoading) return pendingPast[term.file] || Promise.resolve(term);
    term.pastExamsLoading = true;
    const path = pastExamsPath(term);
    const key = KEY_PAST + path;
    const job = fetch('content/' + path, { cache: 'no-cache' })
      .then(function (r) { if (!r.ok) throw new Error('HTTP ' + r.status); return r.json(); })
      .then(function (json) {
        try { localStorage.setItem(key, JSON.stringify(json)); } catch (e) {}
        buildPastExams(term, json);
      })
      .catch(function () {
        // مفيش ملف امتحانات سابقة للمادة دي: القسم مايظهرش، وده مش خطأ
        let cached = null;
        try { cached = localStorage.getItem(key); } catch (e) {}
        if (cached) { try { buildPastExams(term, JSON.parse(cached)); } catch (e2) { term.pastExams = []; } }
        else term.pastExams = [];
        term.pastExamsLoaded = true;
      })
      .then(function () {
        term.pastExamsLoading = false;
        delete pendingPast[term.file];
        return term;
      });
    pendingPast[term.file] = job;
    return job;
  };

  C.loadTerm = function (subjectId, termId) {
    const subject = C.subjectsById[subjectId];
    if (!subject) return Promise.reject(new Error('مادة غير معروفة'));
    const term = subject.terms.filter(function (t) { return t.id === termId; })[0];
    if (!term) return Promise.reject(new Error('ترم غير معروف'));
    if (term.loaded) return Promise.resolve(term);
    if (!term.file) return Promise.reject(new Error('مفيش ملف محتوى للترم ده'));
    if (pending[term.file]) return pending[term.file];

    const key = KEY_TERM + term.file;
    term.loading = true;

    pending[term.file] = fetch('content/' + term.file, { cache: 'no-cache' })
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (json) {
        cacheContent(key, json);
        buildTerm(subject, term, json);
        term.loading = false;
        // امتحانات سابقة بتتحمّل بعد الترم — لو مفيش ملف، القسم مايظهرش
        C.loadPastExams(term).then(function () { if (typeof DR !== 'undefined' && DR.render) DR.render(); }).catch(function () {});
        return term;
      })
      .catch(function (err) {
        let cached = null;
        try { cached = localStorage.getItem(key); } catch (e) {}
        if (cached) {
          try {
            buildTerm(subject, term, JSON.parse(cached));
            term.loading = false;
            return term;
          } catch (e2) {
            try { localStorage.removeItem(key); } catch (e3) {}
          }
        }
        term.loading = false;
        term.error = 'مش قادر أنزّل المنهج — اتأكد من النت';
        throw err;
      })
      .finally(function () { delete pending[term.file]; });

    return pending[term.file];
  };

  // تحميل كل ترمات مادة (لما الطالب يفتح درس من لينك مباشر)
  C.loadSubject = function (subjectId) {
    const subject = C.subjectsById[subjectId];
    if (!subject) return Promise.reject(new Error('مادة غير معروفة'));
    const todo = subject.terms.filter(function (t) { return t.file && !t.loaded; });
    return Promise.all(todo.map(function (t) { return C.loadTerm(subjectId, t.id).catch(function () { return null; }); }));
  };

  C.lessonSubjectId = function (lessonId) {
    const parts = String(lessonId || '').split('/');
    return parts.length >= 3 ? parts.slice(0, 3).join('/') : '';
  };

  C.gradeIdFromName = gradeIdFromName;
  C.readyLessons = function (subject) {
    const out = [];
    (subject.terms || []).forEach(function (t) {
      t.units.forEach(function (u) {
        u.lessons.forEach(function (l) { if (l.ready) out.push(l); });
      });
    });
    return out;
  };
  C.countryOf = function (gradeId) {
    const g = C.gradeById[gradeId];
    return g ? C.countryById[g.countryId] : null;
  };

  C.load = function () {
    C.purgedOldKeys = purgeOldContent();

    // نسخة الملف الواحد: الفهرس والتيرمات مدموجين في الصفحة
    if (window.__CONTENT__) {
      buildIndex(window.__CONTENT__);
      const files = window.__TERMS__ || {};
      C.loadLesson = function (lessonId) {
        const lesson = C.lessonsById[lessonId];
        if (!lesson) return Promise.reject(new Error('غير موجود'));
        if (!lesson.loaded) {
          const data = files[lesson.file];
          if (!data) return Promise.reject(new Error('مفيش ملف'));
          fillLesson(lesson, data);
        }
        return Promise.resolve(lesson);
      };
      C.loadTerm = function (subjectId, termId) {
        const subject = C.subjectsById[subjectId];
        const term = subject && subject.terms.filter(function (t) { return t.id === termId; })[0];
        if (!subject || !term) return Promise.reject(new Error('غير موجود'));
        if (!term.loaded) {
          const data = files[term.file];
          if (!data) return Promise.reject(new Error('مفيش ملف'));
          buildTerm(subject, term, data);
        }
        return Promise.resolve(term);
      };
      C.offlineContent = false;
      return Promise.resolve();
    }

    return fetch(URL_INDEX, { cache: 'no-cache' })
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (json) {
        const cached = cachedJson(KEY_INDEX);
        const freshBuild = json && json.build;
        const oldBuild = cached && cached.build;
        // بصمة مختلفة = نشر جديد: كاش المحتوى القديم بيتشال فورًا
        if (freshBuild && freshBuild !== oldBuild) purgeContentCache();
        let best = json;
        // لو الموقع رجّع نسخة أقدم من اللي عندنا، بنكمل باللي عندنا —
        // بس لما البصمة تكون واحدة (وإلا يبقى ده نشر جديد ومش تراجع)
        const sameBuild = !!freshBuild && freshBuild === oldBuild;
        if ((sameBuild || !freshBuild) && cached && cached.format_version === FORMAT && totalLessons(cached) > totalLessons(json)) best = cached;
        try { localStorage.setItem(KEY_INDEX, JSON.stringify(best)); } catch (e) {}
        buildIndex(best);
        C.offlineContent = best !== json;
      })
      .catch(function (err) {
        const cached = cachedJson(KEY_INDEX);
        if (cached && cached.format_version === FORMAT) {
          buildIndex(cached);
          C.offlineContent = true;
          return;
        }
        try { localStorage.removeItem(KEY_INDEX); } catch (e) {}
        throw err;
      });
  };
})();

// صفحة الدرس في الكتاب: رقم، أو نص فيه مدى/أجزاء زي "255-258,275" أو "ص١٤-١٦" → أول رقم
function firstBookPage(v) {
  if (typeof v === 'number' && isFinite(v)) return v;
  if (typeof v === 'string') {
    const m = v.match(/[0-9٠-٩]+/);
    if (m) {
      const n = parseInt(m[0].replace(/[٠-٩]/g, d => '٠١٢٣٤٥٦٧٨٩'.indexOf(d)), 10);
      if (isFinite(n)) return n;
    }
  }
  if (Array.isArray(v) && v.length) return firstBookPage(v[0]);
  return null;
}
