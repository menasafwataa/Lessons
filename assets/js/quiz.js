/* ============================================================
   برنامج الدروس — محرك الأسئلة والامتحانات
   بنك أسئلة الدرس للتدريب، والامتحانات الخمسة بتيجي جاهزة من ملف المحتوى
   (كل امتحان أسئلته ودرجاته ونسبة نجاحه).
   ============================================================ */
(function () {
  'use strict';

  const C = window.CURRICULUM;

  function shuffle(arr) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) {
      const j = Math.floor(Math.random() * (i + 1));
      const t = a[i]; a[i] = a[j]; a[j] = t;
    }
    return a;
  }

  window.QuizEngine = {
    shuffle: shuffle,

    // بنك أسئلة الدرس (تدريب) — كل الأسئلة
    buildBank: function (lesson) {
      return shuffle(lesson.questions).map(function (q) { return { q: q, score: 0 }; });
    },

    examOf: function (lesson, level) {
      return (lesson.exams || []).filter(function (e) { return e.level === level; })[0] || null;
    },

    // امتحان مستوى معيّن — أسئلته ودرجاته زي ما في الملف
    buildExam: function (lesson, level) {
      const exam = this.examOf(lesson, level);
      if (!exam) return null;
      return {
        exam: exam,
        items: exam.items.map(function (it) { return { q: it.q, score: it.score }; })
      };
    },

    // مراجعة الأسئلة اللي الطالب غلط فيها
    buildReview: function (entries) {
      return entries
        .map(function (e) {
          const q = C.questionsById[e.id];
          if (q) return q;
          if (e.snap && e.snap.text) return Object.assign({ id: e.id, lessonId: e.lessonId, subjectId: '' }, e.snap);
          return null;
        })
        .filter(Boolean)
        .slice(0, 20)
        .map(function (q) { return { q: q, score: 0 }; });
    }
  };
})();
