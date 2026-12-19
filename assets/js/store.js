/* ============================================================
   برنامج الدروس — التخزين
   كل تقدم الطالب على الموبايل نفسه (localStorage) — مفيش أي سيرفر.
   فيديوهات التحميل بتتخزن كملفات في IndexedDB عشان تتشاف أوفلاين.
   ============================================================ */
(function () {
  'use strict';

  const KEY = 'drosi.state.v1';
  const DAY = 24 * 60 * 60 * 1000;
  // جدول المراجعة: السؤال الغلط يرجع بكرة، وبعدها بعد أسبوع، وبعدها بعد شهر، وبعدها يتقن
  const REVIEW_DAYS = [1, 7, 30];

  const blank = () => ({
    v: 1,
    countryId: '',
    gradeId: '',
    name: '',
    progress: {},      // lessonId -> { levels: {1:{best,passed,at,tries}}, answered, correct, lastAt, completedAt }
    review: {},        // questionId -> { lessonId, step, due, wrong, lastAt }
    lastLesson: '',
    lastMeta: null,     // {id,title,subjectName,subjectColor,subjectIcon,examCount} عشان الرئيسية تفتح من غير تحميل المحتوى
    activity: [],
    mastered: 0        // عدد الأسئلة اللي اتقنتها (خرجت من المراجعة)
  });

  let state = blank();
  try {
    const raw = localStorage.getItem(KEY);
    if (raw) {
      const saved = JSON.parse(raw);
      state = Object.assign(blank(), saved);
      if (!state.progress || typeof state.progress !== 'object') state.progress = {};
      if (!state.review || typeof state.review !== 'object') state.review = {};
      if (!Array.isArray(state.activity)) state.activity = [];
    }
  } catch (e) { state = blank(); }

  function save() {
    try { localStorage.setItem(KEY, JSON.stringify(state)); } catch (e) { /* مساحة مليانة */ }
  }

  function lessonRec(lessonId) {
    if (!state.progress[lessonId]) {
      state.progress[lessonId] = { levels: {}, answered: 0, correct: 0, lastAt: 0, completedAt: null };
    }
    const rec = state.progress[lessonId];
    if (!rec.levels) rec.levels = {};
    return rec;
  }

  function pushActivity(ev) {
    ev.ts = ev.ts || Date.now();
    state.activity.push(ev);
    if (state.activity.length > 300) state.activity = state.activity.slice(-300);
  }

  const Store = {
    get state() { return state; },
    save: save,

    setCountry(countryId) { state.countryId = countryId; save(); },
    setGrade(gradeId) { state.gradeId = gradeId; save(); },
    setName(name) { state.name = String(name || '').slice(0, 40); save(); },

    lessonRec: lessonRec,

    // بنحفظ بيانات الدرس اللي الطالب فيه عشان الرئيسية تعرضه حتى قبل تحميل المحتوى
    noteLesson(lesson) {
      if (!lesson || !lesson.id) return;
      const prev = state.lastMeta;
      if (prev && prev.id === lesson.id && prev.title === lesson.title && prev.examCount === (lesson.examCount || 0)) return;
      state.lastMeta = {
        id: lesson.id,
        title: lesson.title || '',
        subjectName: lesson.subjectName || '',
        subjectColor: lesson.subjectColor || '',
        subjectIcon: lesson.subjectIcon || '',
        examCount: lesson.examCount || (lesson.exams && lesson.exams.length) || 0
      };
      save();
    },

    level(lessonId, level) {
      const rec = lessonRec(lessonId);
      return rec.levels[level] || { best: 0, passed: false, at: 0, tries: 0 };
    },

    passedLevels(lessonId) {
      const rec = lessonRec(lessonId);
      const out = [];
      Object.keys(rec.levels).forEach(function (k) {
        if (rec.levels[k] && rec.levels[k].passed) out.push(Number(k));
      });
      return out.sort(function (a, b) { return a - b; });
    },

    passedCount(lessonId) { return this.passedLevels(lessonId).length; },

    // المستوى المفتوح دلوقتي = أول مستوى لسه متعدّاش
    currentLevel(lessonId, total) {
      total = total || 5;
      for (let i = 1; i <= total; i++) if (!this.level(lessonId, i).passed) return i;
      return total;
    },

    isLevelUnlocked(lessonId, level) {
      if (level <= 1) return true;
      return this.level(lessonId, level - 1).passed;
    },

    isComplete(lessonId, total) {
      total = total || 5;
      return this.passedCount(lessonId) >= total;
    },

    lessonPct(lessonId, total) {
      total = total || 5;
      return Math.round(Math.min(1, this.passedCount(lessonId) / total) * 100);
    },

    // عدد المستويات اللي عدّاها الطالب في أي درس بيبدأ بـprefix
    passedIn(prefix) {
      let n = 0;
      const self = this;
      Object.keys(state.progress).forEach(function (k) {
        if (k.indexOf(prefix) === 0) n += self.passedCount(k);
      });
      return n;
    },

    completedIn(prefix) {
      let n = 0;
      Object.keys(state.progress).forEach(function (k) {
        if (k.indexOf(prefix) === 0 && state.progress[k].completedAt) n += 1;
      });
      return n;
    },

    subjectPct(subject) {
      const total = (subject && subject.stats) ? subject.stats.exams : 0;
      const sum = this.passedIn(subject.id + '/');
      return total ? Math.round(Math.min(1, sum / total) * 100) : 0;
    },

    gradePct(grade) {
      if (!grade) return 0;
      const total = grade.stats ? grade.stats.exams : 0;
      const sum = this.passedIn(grade.countryId + '/' + grade.rawId + '/');
      return total ? Math.round(Math.min(1, sum / total) * 100) : 0;
    },

    completedLessons(grade) {
      if (!grade) return 0;
      return this.completedIn(grade.countryId + '/' + grade.rawId + '/');
    },

    /* ---------- الإجابات ---------- */
    recordAnswer(lessonId, question, correct, mode) {
      const questionId = (question && question.id) || question;
      const rec = lessonRec(lessonId);
      rec.answered += 1;
      if (correct) rec.correct += 1;
      rec.lastAt = Date.now();
      state.lastLesson = lessonId;
      const lmeta = (window.CURRICULUM && window.CURRICULUM.lessonsById) ? window.CURRICULUM.lessonsById[lessonId] : null;
      if (lmeta) this.noteLesson(lmeta);
      pushActivity({ kind: 'answer', lessonId: lessonId, q: questionId, ok: !!correct, mode: mode || 'bank' });

      if (!correct) this.scheduleWrong(questionId, lessonId, question);
      else if (mode === 'review') this.reviewPassed(questionId);
      save();
    },

    // السؤال الغلط بيرجع بكرة، ولو غلط تاني بيرجع من أول السلم تاني
    scheduleWrong(questionId, lessonId, question) {
      const cur = state.review[questionId];
      const snap = (question && question.text) ? {
        text: question.text,
        options: question.options,
        answer: question.answer,
        answerText: question.answerText,
        image: question.image || '',
        explain: question.explain,
        wrong: question.wrong,
        diff: question.diff,
        diffLabel: question.diffLabel,
        lessonTitle: question.lessonTitle,
        lessonId: question.lessonId
      } : (cur && cur.snap) || null;

      state.review[questionId] = {
        lessonId: lessonId || (cur && cur.lessonId) || '',
        step: 0,
        wrong: (cur ? cur.wrong : 0) + 1,
        due: Date.now() + REVIEW_DAYS[0] * DAY,
        lastAt: Date.now(),
        snap: snap
      };
      save();
    },

    reviewPassed(questionId) {
      const cur = state.review[questionId];
      if (!cur) return;
      const step = (cur.step || 0) + 1;
      if (step >= REVIEW_DAYS.length) {
        // عدّى كل المراحل — اتقن السؤال وخرج من المراجعة
        delete state.review[questionId];
        state.mastered = (state.mastered || 0) + 1;
        pushActivity({ kind: 'mastered', lessonId: cur.lessonId, q: questionId });
      } else {
        cur.step = step;
        cur.due = Date.now() + REVIEW_DAYS[step] * DAY;
        cur.lastAt = Date.now();
      }
      save();
    },

    // درجة الامتحان من ١٠٠ (أو totalScore) ونجاح حسب درجة نجاح المستوى
    recordExam(lessonId, level, score, passScore, totalScore, totalLevels) {
      const rec = lessonRec(lessonId);
      const prev = rec.levels[level] || { best: 0, passed: false, at: 0, tries: 0 };
      const passed = score >= passScore;
      rec.levels[level] = {
        best: Math.max(prev.best || 0, score),
        passed: prev.passed || passed,
        at: (passed && !prev.passed) ? Date.now() : (prev.at || 0),
        tries: (prev.tries || 0) + 1
      };
      rec.lastAt = Date.now();
      state.lastLesson = lessonId;
      const lmeta2 = (window.CURRICULUM && window.CURRICULUM.lessonsById) ? window.CURRICULUM.lessonsById[lessonId] : null;
      if (lmeta2) this.noteLesson(lmeta2);
      if (this.isComplete(lessonId, totalLevels) && !rec.completedAt) rec.completedAt = Date.now();
      pushActivity({ kind: 'exam', lessonId: lessonId, level: level, score: score, total: totalScore, passed: passed });
      save();
      return passed;
    },

    /* ---------- المراجعة ---------- */
    reviewDue() {
      const now = Date.now();
      return Object.keys(state.review)
        .map(id => Object.assign({ id: id }, state.review[id]))
        .filter(e => e.due <= now)
        .sort((a, b) => a.due - b.due);
    },

    reviewCount() { return this.reviewDue().length; },

    masteredCount() { return state.mastered || 0; },

    // السؤال اللي جاي في المراجعة (أقرب واحد مستحق)
    reviewNext() {
      const all = this.reviewAll();
      if (!all.length) return null;
      return all.slice().sort((a, b) => a.due - b.due)[0];
    },

    // مرحلة السؤال في المراجعة: بكرة، بعد أسبوع، بعد شهر
    reviewStepLabel(step) {
      return ['بكرة', 'بعد أسبوع', 'بعد شهر'][step] || '';
    },

    reviewAll() {
      return Object.keys(state.review).map(id => Object.assign({ id: id }, state.review[id]));
    },

    /* ---------- تقارير ---------- */
    stats(grade) {
      const C = window.CURRICULUM;
      let answered = 0, correct = 0, lessons = 0, exams = 0, passed = 0;
      const ids = {};
      if (grade) grade.subjects.forEach(s => C.readyLessons(s).forEach(l => { ids[l.id] = 1; }));
      Object.keys(state.progress).forEach(function (lid) {
        if (grade && !ids[lid]) return;
        const rec = state.progress[lid];
        answered += rec.answered || 0;
        correct += rec.correct || 0;
        if (rec.answered) lessons += 1;
        Object.keys(rec.levels || {}).forEach(function (lv) {
          exams += (rec.levels[lv].tries || 0);
          if (rec.levels[lv].passed) passed += 1;
        });
      });
      return { answered: answered, correct: correct, lessons: lessons, exams: exams, passed: passed };
    },

    week() {
      const since = Date.now() - 7 * DAY;
      let answers = 0, correct = 0, exams = 0, passed = 0;
      const days = {};
      state.activity.forEach(function (ev) {
        if (ev.ts < since) return;
        days[new Date(ev.ts).toISOString().slice(0, 10)] = true;
        if (ev.kind === 'answer') { answers += 1; if (ev.ok) correct += 1; }
        if (ev.kind === 'exam') { exams += 1; if (ev.passed) passed += 1; }
      });
      return { answers: answers, correct: correct, exams: exams, passed: passed, days: Object.keys(days).length };
    },

    lastActive() {
      const rec = state.lastLesson ? state.progress[state.lastLesson] : null;
      return rec && rec.lastAt ? rec.lastAt : 0;
    },

    reset() {
      const countryId = state.countryId, gradeId = state.gradeId, name = state.name;
      state = blank();
      state.countryId = countryId; state.gradeId = gradeId; state.name = name;
      save();
    }
  };

  /* ============ فيديوهات محفوظة أوفلاين (IndexedDB) ============ */
  const Video = {
    _db: null,
    open() {
      if (this._db) return Promise.resolve(this._db);
      return new Promise(function (resolve, reject) {
        if (!window.indexedDB) return reject(new Error('المتصفح مش بيدعم التخزين'));
        const req = indexedDB.open('drosi-media', 1);
        req.onupgradeneeded = function () {
          const db = req.result;
          if (!db.objectStoreNames.contains('videos')) db.createObjectStore('videos');
        };
        req.onsuccess = function () { resolve(req.result); };
        req.onerror = function () { reject(req.error); };
      }).then(db => { this._db = db; return db; });
    },
    get(id) {
      return this.open().then(db => new Promise(function (resolve, reject) {
        const tx = db.transaction('videos', 'readonly');
        const req = tx.objectStore('videos').get(id);
        req.onsuccess = function () { resolve(req.result || null); };
        req.onerror = function () { reject(req.error); };
      }));
    },
    put(id, blob) {
      return this.open().then(db => new Promise(function (resolve, reject) {
        const tx = db.transaction('videos', 'readwrite');
        tx.objectStore('videos').put(blob, id);
        tx.oncomplete = function () { resolve(true); };
        tx.onerror = function () { reject(tx.error); };
      }));
    },
    del(id) {
      return this.open().then(db => new Promise(function (resolve, reject) {
        const tx = db.transaction('videos', 'readwrite');
        tx.objectStore('videos').delete(id);
        tx.oncomplete = function () { resolve(true); };
        tx.onerror = function () { reject(tx.error); };
      }));
    },
    keys() {
      return this.open().then(db => new Promise(function (resolve, reject) {
        const tx = db.transaction('videos', 'readonly');
        const req = tx.objectStore('videos').getAllKeys();
        req.onsuccess = function () { resolve(req.result || []); };
        req.onerror = function () { reject(req.error); };
      }));
    }
  };

  window.Store = Store;
  window.VideoStore = Video;
})();
