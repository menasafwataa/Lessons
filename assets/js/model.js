/* ============================================================
   برنامج الدروس — تحميل المحتوى
   الترتيب: دولة → صف → مادة → ترم → وحدات → دروس → (أسئلة + امتحانات)
   بيقرا content/lessons-content.json زي ما هو، وبيبني منه الفهرس.
   الدولة اللي ملهاش محتوى فعلي مبتظهرش للاختيار.
   ============================================================ */
(function () {
  'use strict';

  const C = window.CURRICULUM;
  const ST = window.STRUCTURE;
  const URL_CONTENT = 'content/lessons-content.json';
  const CACHE_KEY = 'drosi.content.v1';

  const ORDINALS = { 'الأول': 1, 'الاول': 1, 'الأولى': 1, 'الثاني': 2, 'الثانى': 2, 'الثانية': 2, 'الثالث': 3, 'الثالثة': 3, 'الرابع': 4, 'الرابعة': 4, 'الخامس': 5, 'الخامسة': 5, 'السادس': 6, 'السادسة': 6 };

  // اسم الصف في ملف المحتوى ← معرّفه داخل الدولة (p4 / prep1 / sec3 / kg1)
  function gradeIdFromName(name) {
    const n = String(name || '');
    let ord = 0;
    Object.keys(ORDINALS).forEach(function (k) { if (!ord && n.indexOf(k) >= 0) ord = ORDINALS[k]; });
    if (n.indexOf('ابتدائي') >= 0) return 'p' + ord;
    if (n.indexOf('إعدادي') >= 0 || n.indexOf('اعدادي') >= 0) return 'prep' + ord;
    if (n.indexOf('ثانوي') >= 0) return 'sec' + ord;
    if (n.indexOf('كي جي') >= 0 || n.indexOf('KG') >= 0 || n.indexOf('Kg') >= 0) return (n.indexOf('٢') >= 0 || n.indexOf('2') >= 0) ? 'kg2' : 'kg1';
    return null;
  }

  function subjectMeta(name, jsonId) {
    const m = ST.SUBJECTS[name];
    if (m) return { slug: m[0], icon: m[1], color: m[2] };
    return { slug: (jsonId || 'subject').replace(/[^a-z0-9-]/gi, ''), icon: '📘', color: '#64748b' };
  }

  // الترمين دايمًا ظاهرين للمادة: اللي فيه محتوى بيفتح، واللي مفيهوش «بيتجهّز»
  function normalizeTerms(subject, terms) {
    const byId = {};
    terms.forEach(function (t) { byId[t.id] = t; });
    const base = [
      { id: 'term-1', name: 'الفصل الدراسي الأول' },
      { id: 'term-2', name: 'الفصل الدراسي الثاني' }
    ];
    const out = base.map(function (b) {
      return byId[b.id] || { id: b.id, name: b.name, bookTitle: '', units: [], placeholder: true };
    });
    terms.forEach(function (t) {
      if (!out.some(function (o) { return o.id === t.id; })) out.push(t);
    });
    out.forEach(function (t) {
      t.placeholder = !!t.placeholder;
      t.ready = (t.units || []).some(function (u) {
        return (u.lessons || []).some(function (l) { return l.ready; });
      });
    });
    return out;
  }

  function normQuestion(q, lessonId, lessonTitle, subjectId, idPrefix) {
    const options = (q.options || []).slice();
    const answer = typeof q.correct_index === 'number' ? q.correct_index : 0;
    return {
      id: lessonId + '#' + (idPrefix || q.id),
      jsonId: q.id,
      lessonId: lessonId,
      lessonTitle: lessonTitle,
      subjectId: subjectId,
      text: q.question || '',
      options: options,
      answer: answer,
      answerText: q.answer || options[answer] || '',
      explain: q.explanation || '',
      wrong: q.wrong_options || [],
      diff: q.difficulty || 1,
      diffLabel: q.difficulty_label || ''
    };
  }

  function build(json) {
    const countries = [];
    const countryById = {};
    const allGrades = [];
    const gradeById = {};
    const subjectsById = {};
    const lessonsById = {};
    const questionsById = {};
    const stages = [];
    const warnings = [];

    const jsonCountries = (json.countries && json.countries.length)
      ? json.countries
      : [{ id: 'eg', name: 'مصر', icon: '🇪🇬', order: 1, grades: json.grades || [] }];

    jsonCountries.forEach(function (jc, ci) {
      const cid = jc.id || ('c' + (ci + 1));
      const country = {
        id: cid,
        name: jc.name || cid,
        icon: jc.icon || '🌍',
        order: jc.order || (ci + 1),
        grades: [],
        hasContent: false
      };

      // صفوف الدولة: من هيكل البرنامج (مصر) + أي صف جديد في الملف
      const structGrades = (cid === 'eg') ? ST.GRADES : ((ST.COUNTRY_GRADES && ST.COUNTRY_GRADES[cid]) || []);
      const grades = structGrades.map(function (g) {
        return {
          id: cid + '-' + g.id, rawId: g.id, countryId: cid,
          name: g.name, stage: g.stage, icon: g.icon, color: g.color,
          subjects: [], hasContent: false
        };
      });

      // مواد البنية لكل صف
      grades.forEach(function (grade) {
        (ST.GRADE_SUBJECTS[grade.rawId] || []).forEach(function (name) {
          const meta = subjectMeta(name);
          const subject = {
            id: cid + '/' + grade.rawId + '/' + meta.slug,
            countryId: cid, gradeId: grade.id, gradeName: grade.name,
            name: name, icon: meta.icon, color: meta.color,
            terms: [], units: [], lessonCount: 0, readyCount: 0, questionCount: 0, ready: false
          };
          grade.subjects.push(subject);
          subjectsById[subject.id] = subject;
        });
      });

      // محتوى الدولة من الملف
      (jc.grades || []).forEach(function (jg) {
        const rawId = gradeIdFromName(jg.name);
        let grade = grades.filter(function (g) { return g.rawId === rawId; })[0];

        if (!grade) {
          const gid = rawId || ('g' + grades.length);
          grade = {
            id: cid + '-' + gid, rawId: gid, countryId: cid,
            name: jg.name || gid, stage: jg.stage || 'أخرى', icon: jg.icon || '📘', color: jg.color || '#64748b',
            subjects: [], hasContent: false
          };
          grades.push(grade);
          warnings.push('صف جديد من الملف: ' + (jg.name || gid));
        }

        (jg.subjects || []).forEach(function (js) {
          let subject = grade.subjects.filter(function (s) { return s.name === js.name; })[0];
          if (!subject) {
            const meta = subjectMeta(js.name, js.id);
            subject = {
              id: cid + '/' + grade.rawId + '/' + meta.slug,
              countryId: cid, gradeId: grade.id, gradeName: grade.name,
              name: js.name, icon: meta.icon, color: meta.color,
              terms: [], units: [], lessonCount: 0, readyCount: 0, questionCount: 0, ready: false
            };
            grade.subjects.push(subject);
            subjectsById[subject.id] = subject;
          }

          subject.terms = (js.terms || []).map(function (t) {
            return {
              id: t.id,
              name: t.name,
              bookTitle: t.book_title || '',
              units: (t.units || []).map(function (u, ui) {
                return {
                  id: subject.id + '/' + u.id,
                  jsonId: u.id,
                  name: u.title || ('الوحدة ' + (ui + 1)),
                  order: u.order || (ui + 1),
                  termId: t.id,
                  subjectId: subject.id,
                  lessons: (u.lessons || []).map(function (l, li) {
                    const lessonId = subject.id + '/' + l.id;
                    const lesson = {
                      id: lessonId,
                      jsonId: l.id,
                      title: l.title || ('الدرس ' + (li + 1)),
                      type: l.type || 'درس',
                      order: l.order || (li + 1),
                      page: (typeof l.page_book === 'number') ? l.page_book : null,
                      objectives: l.objectives || [],
                      ready: !!l.content_ready,
                      video: l.video || '',
                      download: l.download || '',
                      countryId: cid,
                      gradeId: grade.id,
                      gradeName: grade.name,
                      subjectId: subject.id,
                      subjectName: subject.name,
                      subjectColor: subject.color,
                      subjectIcon: subject.icon,
                      termId: t.id,
                      termName: t.name,
                      unitId: subject.id + '/' + u.id,
                      unitName: u.title || '',
                      questions: (l.questions || []).map(function (q) {
                        return normQuestion(q, lessonId, l.title, subject.id, q.id);
                      }),
                      exams: (l.exams || []).map(function (e, ei) {
                        const total = e.total_score || 100;
                        const passScore = (typeof e.pass_score === 'number') ? e.pass_score
                          : Math.ceil(total * ((e.pass_percentage || 60) / 100));
                        return {
                          id: lessonId + '#' + (e.id || ('exam-' + (ei + 1))),
                          level: e.level || e.order || (ei + 1),
                          title: e.title || ('امتحان المستوى ' + (ei + 1)),
                          levelLabel: e.level_label || '',
                          totalScore: total,
                          passScore: passScore,
                          passPercent: (typeof e.pass_percentage === 'number') ? e.pass_percentage : Math.round(passScore / total * 100),
                          minutes: e.duration_minutes || 0,
                          items: (e.questions || []).map(function (it, ii) {
                            const q = it.question || {};
                            return {
                              qid: it.question_id,
                              score: it.score || Math.round(total / Math.max(1, (e.questions || []).length)),
                              order: ii,
                              q: normQuestion(q, lessonId, l.title, subject.id, it.question_id)
                            };
                          })
                        };
                      })
                    };

                    lesson.questions.forEach(function (q) { questionsById[q.id] = q; });
                    lesson.exams.forEach(function (ex) {
                      ex.items.forEach(function (it) { if (it.q && it.q.id) questionsById[it.q.id] = it.q; });
                    });
                    lessonsById[lessonId] = lesson;

                    subject.lessonCount += 1;
                    if (lesson.ready) {
                      subject.readyCount += 1;
                      subject.questionCount += lesson.questions.length;
                    }
                    return lesson;
                  })
                };
              })
            };
          });

          subject.terms = normalizeTerms(subject, subject.terms);
          subject.units = subject.terms.reduce(function (all, t) { return all.concat(t.units); }, []);
          subject.ready = subject.readyCount > 0;
          if (subject.ready) grade.hasContent = true;
        });
      });

      grades.forEach(function (g) {
        country.grades.push(g);
        allGrades.push(g);
        gradeById[g.id] = g;
        if (g.hasContent) country.hasContent = true;
        if (stages.indexOf(g.stage) === -1) stages.push(g.stage);
      });

      countries.push(country);
      countryById[cid] = country;
    });

    C.countries = countries;
    C.countryById = countryById;
    C.selectableCountries = countries.filter(function (c) { return c.hasContent; });
    C.grades = allGrades;
    C.gradeById = gradeById;
    C.stages = stages;
    C.subjectsById = subjectsById;
    C.lessonsById = lessonsById;
    C.questionsById = questionsById;
    C.contentVersion = json.format_version || '';
    C.contentGeneratedAt = json.generated_at || '';
    C.source = json.source || null;
    C.warnings = warnings;
    C.loaded = true;
  }

  // أدوات بتستخدمها الشاشات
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
  C.allLessons = function (subject) {
    const out = [];
    (subject.terms || []).forEach(function (t) {
      t.units.forEach(function (u) { u.lessons.forEach(function (l) { out.push(l); }); });
    });
    return out;
  };
  C.countryOf = function (gradeId) {
    const g = C.gradeById[gradeId];
    return g ? C.countryById[g.countryId] : null;
  };

  C.load = function () {
    // نسخة الملف الواحد: المحتوى مدموج جوه الصفحة
    if (window.__CONTENT__) {
      build(window.__CONTENT__);
      C.offlineContent = false;
      return Promise.resolve();
    }
    return fetch(URL_CONTENT, { cache: 'no-cache' })
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (json) {
        try { localStorage.setItem(CACHE_KEY, JSON.stringify(json)); } catch (e) { /* مساحة */ }
        build(json);
        C.offlineContent = false;
      })
      .catch(function (err) {
        let cached = null;
        try { cached = localStorage.getItem(CACHE_KEY); } catch (e) {}
        if (cached) {
          build(JSON.parse(cached));
          C.offlineContent = true;
          return;
        }
        throw err;
      });
  };
})();
