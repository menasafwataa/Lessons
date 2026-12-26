#!/usr/bin/env node
/* ============================================================
   بناء content/index.json من شجرة المحتوى نفسها.
   الاستخدام:  node tools/build-index.mjs            (يكتب الفهرس)
              node tools/build-index.mjs --check     (يقول لو فيه مادة مش مسجلة، من غير كتابة)

   المشكلة اللي بيحلها: الفهرس كان بيتكتب بالإيد، فأي مادة ليها مجلد ودروس
   ما كانتش بتظهر غير لما حد يضيفها بنفسه. السكربت ده:
   - بيقرأ content/<country>/<grade>/<subject>/term*.json كلها
   - بيضيف أي مادة/ترم جديد مش موجود في الفهرس
   - بيحافظ على الاسم والترتيب والأيقونة واللون اللي موجودين (ومن content/_meta.json)
   - بيحسب الأرقام من ملفات الدروس نفسها: units · lessons · ready · questions · exams
   ما بيمسحش أي مدخل قديم: المدخلات اللي لسه من غير ملفات بتفضل زي ما هي.
   ============================================================ */
import fs from 'node:fs';
import path from 'node:path';
import crypto from 'node:crypto';

const ROOT = path.resolve(process.cwd(), 'content');
const INDEX = path.join(ROOT, 'index.json');
const META = path.join(ROOT, '_meta.json');
const CHECK = process.argv.includes('--check');

/* قراءة مقاومة للفشل: ٣ محاولات، وتسجيل أي ملف فشل بعدها (مش بنكتب فهرس ناقص) */
const READ_FAILS = new Set();
const READ_TRIES = 5;
const READ_BACKOFF = [50, 150, 300, 500]; // فاصل متزايد بين المحاولات
function readText(p) {
  let last = null;
  for (let i = 0; i < READ_TRIES; i++) {
    try { return fs.readFileSync(p, 'utf8'); }
    catch (e) {
      last = e;
      if (e && (e.code === 'ENOENT' || e.code === 'ENOTDIR')) return null;
      const why = (e && (e.code || e.message)) || 'unknown';
      console.error('  محاولة ' + (i + 1) + '/' + READ_TRIES + ' فشلت: ' + path.relative(process.cwd(), p) + ' (' + why + ')');
      const wait = READ_BACKOFF[Math.min(i, READ_BACKOFF.length - 1)];
      const until = Date.now() + wait;
      while (Date.now() < until) { /* انتظار قصير بين المحاولات */ }
    }
  }
  READ_FAILS.add(p);
  return null;
}


// ما نكتبش ملف محتواه ما اتغيّرش
function writeIfChanged(p, text) {
  try {
    if (fs.existsSync(p)) {
      const cur = fs.readFileSync(p, 'utf8');
      if (JSON.stringify(JSON.parse(cur)) === JSON.stringify(JSON.parse(text))) return false;
    }
  } catch (e) { /* ملف مش موجود أو مش مقروء */ }
  fs.writeFileSync(p, text);
  return true;
}

const base = JSON.parse(fs.readFileSync(INDEX, 'utf8'));
const meta = fs.existsSync(META) ? JSON.parse(fs.readFileSync(META, 'utf8')) : { grades: {}, subjects: {} };

const GRADE_META = {
  kg1: { name: 'كي جي ١', stage: 'المرحلة الابتدائية', icon: '🧸', color: '#f59e0b' },
  kg2: { name: 'كي جي ٢', stage: 'المرحلة الابتدائية', icon: '🧸', color: '#eab308' },
  p1: { name: 'الصف الأول الابتدائي', stage: 'المرحلة الابتدائية', icon: '🌱', color: '#0ea5e9' },
  p2: { name: 'الصف الثاني الابتدائي', stage: 'المرحلة الابتدائية', icon: '🌱', color: '#22c55e' },
  p3: { name: 'الصف الثالث الابتدائي', stage: 'المرحلة الابتدائية', icon: '🧮', color: '#14b8a6' },
  p4: { name: 'الصف الرابع الابتدائي', stage: 'المرحلة الابتدائية', icon: '📘', color: '#6366f1' },
  p5: { name: 'الصف الخامس الابتدائي', stage: 'المرحلة الابتدائية', icon: '📗', color: '#f97316' },
  p6: { name: 'الصف السادس الابتدائي', stage: 'المرحلة الابتدائية', icon: '🎓', color: '#8b5cf6' },
  prep1: { name: 'الصف الأول الإعدادي', stage: 'المرحلة الإعدادية', icon: '📐', color: '#0891b2', order: 8 },
  prep2: { name: 'الصف الثاني الإعدادي', stage: 'المرحلة الإعدادية', icon: '📏', color: '#7c3aed', order: 9 },
  prep3: { name: 'الصف الثالث الإعدادي', stage: 'المرحلة الإعدادية', icon: '🎓', color: '#db2777', order: 10 },
  sec1: { name: 'الصف الأول الثانوي', stage: 'المرحلة الثانوية', icon: '🔬', color: '#0d9488', order: 11 },
  sec2: { name: 'الصف الثاني الثانوي', stage: 'المرحلة الثانوية', icon: '🧪', color: '#7c3aed', order: 12 },
  sec3: { name: 'الصف الثالث الثانوي', stage: 'المرحلة الثانوية', icon: '🎓', color: '#b91c1c', order: 13 },
  'az-p2': { name: 'الأزهر — الصف الثاني الابتدائي', stage: 'المرحلة الابتدائية', icon: '🕌', color: '#0f766e', order: 14, track: 'azhar' },
  'az-p3': { name: 'الأزهر — الصف الثالث الابتدائي', stage: 'المرحلة الابتدائية', icon: '🕌', color: '#0f766e', order: 15, track: 'azhar' },
  'az-p4': { name: 'الأزهر — الصف الرابع الابتدائي', stage: 'المرحلة الابتدائية', icon: '🕌', color: '#0f766e', order: 16, track: 'azhar' },
  'az-p5': { name: 'الأزهر — الصف الخامس الابتدائي', stage: 'المرحلة الابتدائية', icon: '🕌', color: '#0f766e', order: 17, track: 'azhar' },
  'az-p6': { name: 'الأزهر — الصف السادس الابتدائي', stage: 'المرحلة الابتدائية', icon: '🕌', color: '#0f766e', order: 18, track: 'azhar' }
};

const SUBJECT_META = {
  arabic: 'اللغة العربية',
  english: 'English',
  french: 'Français',
  math: 'الرياضيات',
  'math-en': 'Math (English)',
  'math-fr': 'Math (Français)',
  science: 'العلوم',
  'science-en': 'Science',
  'social-studies': 'الدراسات الاجتماعية',
  'islamic-religion': 'التربية الدينية الإسلامية',
  'christian-religion': 'التربية الدينية المسيحية',
  ict: 'تكنولوجيا المعلومات والاتصالات',
  discover: 'اكتشف',
  values: 'القيم واحترام الآخر',
  skills: 'المهارات',
  it: 'تكنولوجيا المعلومات',
  'arabic-story': 'اللغة العربية — القصة',
  'arabic-nahw': 'اللغة العربية — النحو والصرف',
  'english-second-language': 'اللغة الإنجليزية — لغة ثانية',
  'french-first': 'اللغة الفرنسية',
  'french-first-story': 'اللغة الفرنسية — القصة',
  'french-second': 'اللغة الفرنسية — لغة ثانية',
  'integrated-science': 'العلوم المتكاملة',
  'integrated-science-en': 'Integrated Science',
  'pure-math-en': 'Pure Mathematics',
  'general-math-en': 'General Mathematics',
  'applied-math-en': 'Applied Mathematics',
  'applied-math-fr': 'Mathématiques appliquées',
  'physics-en': 'Physics',
  'chemistry-en': 'Chemistry',
  'biology-en': 'Biology',
  'statistics-en': 'Statistics',
  'statistics-fr': 'Statistique',
  history: 'التاريخ',
  geography: 'جغرافيا التنمية',
  'political-geography': 'الجغرافيا السياسية',
  philosophy: 'الفلسفة والمنطق',
  'psychology-sociology': 'علم النفس والاجتماع',
  citizenship: 'المواطنة وحقوق الإنسان',
  'national-education': 'التربية الوطنية'
};

const TERM_NAME = { 1: 'الفصل الدراسي الأول', 2: 'الفصل الدراسي الثاني' };

function subjectDisplayName(subjectId) {
  const known = meta.subjects && meta.subjects[subjectId];
  const knownName = known && typeof known.name === 'string' ? known.name : '';
  if (knownName && knownName !== subjectId) return knownName;
  return SUBJECT_META[subjectId] || knownName || subjectId;
}

/* ---------------- حساب أرقام ترم من ملفاته ---------------- */
const lessonCache = new Map();

/* درس معلّم "جاهز" وملفه مش موجود أو مساره غلط = بناء فاشل، مش درس بيتعدّى بصمت */
const FILE_PROBLEMS = new Set();
function noteFileProblem(termFile, lessonId, file, why) {
  FILE_PROBLEMS.add(`${termFile} · ${lessonId} · ${file || '(بدون مسار)'} · ${why}`);
}
function lessonCounts(file) {
  const p = path.join(ROOT, file);
  if (!fs.existsSync(p)) return null;
  if (lessonCache.has(p)) return lessonCache.get(p);
  let out = null;
  try {
    const d = JSON.parse(readText(p) ?? '');
    out = {
      questions: Array.isArray(d.questions) ? d.questions.length : 0,
      exams: Array.isArray(d.exams) ? d.exams.length : 0
    };
  } catch (e) { out = null; }
  lessonCache.set(p, out);
  return out;
}

function termStats(file) {
  const p = path.join(ROOT, file);
  if (!fs.existsSync(p)) return null;
  let d;
  try { d = JSON.parse(readText(p) ?? ''); } catch (e) { throw new Error('JSON مكسور في ' + file + ' — البناء وقف وما كتبش الفهرس: ' + e.message); }
  const units = (d.term && d.term.units) || d.units || [];
  const stats = { units: units.length, lessons: 0, ready: 0, questions: 0, exams: 0 };
  for (const u of units) {
    for (const l of (u.lessons || [])) {
      stats.lessons += 1;
      if (!l.file) { if (l.content_ready) noteFileProblem(file, l.id, '', 'مفيش مسار ملف'); continue; }
      if (!l.content_ready) continue;
      const ownDir = String(file).replace(/\.json$/, '') + '/';
      if (!String(l.file).startsWith(ownDir)) noteFileProblem(file, l.id, l.file, 'المسار مش نسبة لمجلد الترم');
      const c = lessonCounts(l.file);
      if (!c) { noteFileProblem(file, l.id, l.file, 'الملف مش موجود أو مش مقروء'); continue; }
      stats.ready += 1;
      stats.questions += c.questions;
      stats.exams += c.exams;
      const extraPath = path.join(ROOT, String(l.file).replace(/\.json$/, '-extra.json'));
      if (fs.existsSync(extraPath)) {
        try {
          const ex = JSON.parse(readText(extraPath) ?? '');
          stats.questions += Array.isArray(ex.questions) ? ex.questions.length : 0;
          const exN = Array.isArray(ex.exams) ? ex.exams.length : 0;
          stats.extraExams = (stats.extraExams || 0) + exN;
          stats.exams += exN; /* الموقع بيعرض امتحانات -extra.json للطالب (model.js: lesson.exams.concat) */
          stats.extraLessons = (stats.extraLessons || 0) + 1;
        } catch (e) { /* ملف إضافي مش مقروء: مش بنوقف البناء */ }
      }
    }
  }
  /* بنك امتحانات الشهور والسنين السابقة: بيُقرأ من past-exams.json جانب ملف الترم،
     ومش داخل في stats.exams (ده عدّاد امتحانات الدروس اللي الطالب بيشوفه في الدرس). */
  const bankPath = path.join(ROOT, String(file).replace(/\.json$/, ''), 'past-exams.json');
  if (fs.existsSync(bankPath)) {
    try {
      const bk = JSON.parse(readText(bankPath) ?? '');
      const arr = Array.isArray(bk.exams) ? bk.exams : [];
      stats.bankExams = arr.length;
      stats.bankQuestions = arr.reduce((n, e) => n + (Array.isArray(e.questions) ? e.questions.length : 0), 0);
    } catch (e) { /* ملف بنك مش مقروء: مش بنوقف البناء */ }
  }
  return stats;
}

/* ---------------- قراءة الشجرة ---------------- */
/* دروس موجودة على القرص وملهاش ملف ترم = مادة مخفية عن الفهرس (زي ما حصل في sec2) */
const ORPHAN_DIRS = new Set();

function scanTree() {
  const out = {}; // country -> grade -> subject -> { termN: file }
  const countries = fs.readdirSync(ROOT, { withFileTypes: true }).filter(e => e.isDirectory() && !e.name.startsWith('_') && e.name !== 'images');
  for (const c of countries) {
    const cdir = path.join(ROOT, c.name);
    const grades = fs.readdirSync(cdir, { withFileTypes: true }).filter(e => e.isDirectory());
    for (const g of grades) {
      const gdir = path.join(cdir, g.name);
      const subs = fs.readdirSync(gdir, { withFileTypes: true }).filter(e => e.isDirectory());
      for (const s of subs) {
        const sdir = path.join(gdir, s.name);
        const files = fs.readdirSync(sdir).filter(f => /^term\d+\.json$/.test(f));
        const entries = fs.readdirSync(sdir, { withFileTypes: true });
        for (const e of entries) {
          if (!e.isDirectory() || !/^term\d+$/.test(e.name)) continue;
          if (files.indexOf(e.name + '.json') !== -1) continue;
          let lessonFiles = 0;
          try { lessonFiles = fs.readdirSync(path.join(sdir, e.name)).filter(f => /\.json$/.test(f)).length; } catch (err) { lessonFiles = 0; }
          if (lessonFiles) ORPHAN_DIRS.add(`${c.name}/${g.name}/${s.name}/${e.name}/ · ${lessonFiles} ملف درس من غير ${e.name}.json`);
        }
        if (!files.length) continue;
        for (const f of files) {
          const n = parseInt(f.match(/\d+/)[0], 10);
          out[c.name] = out[c.name] || {};
          out[c.name][g.name] = out[c.name][g.name] || {};
          out[c.name][g.name][s.name] = out[c.name][g.name][s.name] || {};
          out[c.name][g.name][s.name][n] = `${c.name}/${g.name}/${s.name}/${f}`;
        }
      }
    }
  }
  return out;
}

const tree = scanTree();
const added = [];
  const NAME_CHANGES = [];
const zero = () => ({ units: 0, lessons: 0, ready: 0, questions: 0, exams: 0, extraExams: 0, extraLessons: 0, bankExams: 0, bankQuestions: 0 });
const addStats = (a, b) => ({
  units: a.units + b.units, lessons: a.lessons + b.lessons, ready: a.ready + b.ready,
  questions: a.questions + b.questions, exams: a.exams + b.exams,
  extraExams: (a.extraExams || 0) + (b.extraExams || 0),
  extraLessons: (a.extraLessons || 0) + (b.extraLessons || 0),
  bankExams: (a.bankExams || 0) + (b.bankExams || 0),
  bankQuestions: (a.bankQuestions || 0) + (b.bankQuestions || 0)
});

for (const country of base.countries || []) {
  const cTree = tree[country.id] || {};
  country.grades = country.grades || [];

  // مفتاح الصف: من مسار أول ملف ترم موجود فيه (eg/p4/... => p4)
  const keyOfGrade = (g) => {
    for (const s of g.subjects || []) for (const t of s.terms || []) {
      if (t.file && t.file.split('/')[0] === country.id) return t.file.split('/')[1];
    }
    return null;
  };

  const byKey = {};
  country.grades.forEach(g => { const k = keyOfGrade(g); if (k) byKey[k] = g; });

  // صفوف موجودة في الشجرة ومش في الفهرس
  for (const gradeKey of Object.keys(cTree)) {
    if (byKey[gradeKey]) continue;
    const m = GRADE_META[gradeKey] || { name: gradeKey, stage: 'المرحلة الابتدائية', icon: '📚', color: '#64748b' };
    const g = {
      name: m.name, stage: m.stage, icon: m.icon, color: m.color,
      track: m.track,
      subjects: [], stats: zero(),
      order: country.grades.length
    };
    country.grades.push(g);
    byKey[gradeKey] = g;
    added.push(`صف جديد: ${gradeKey} (${m.name})`);
  }

  for (const gradeKey of Object.keys(byKey)) {
    const grade = byKey[gradeKey];
    /* صفوف الأزهر بتاخد اسمها ومسارها من GRADE_META كل بناء — مش بس أول مرة */
    const gm = GRADE_META[gradeKey];
    if (gm) {
      grade.name = gm.name; grade.stage = gm.stage; grade.icon = gm.icon; grade.color = gm.color;
      if (gm.track) grade.track = gm.track;
      if (typeof gm.order === 'number') grade.order = gm.order;
    }
    const sTree = cTree[gradeKey] || {};
    grade.subjects = grade.subjects || [];

    for (const subjectId of Object.keys(sTree)) {
      let sub = (grade.subjects || []).find(s => s.id === subjectId);
      const known = meta.subjects && meta.subjects[subjectId];
      const displayName = subjectDisplayName(subjectId);
      /* اسم المادة بيتقرأ من termN.json بتاع الصف نفسه؛ _meta.json شبكة أمان بس */
      let termName = '';
      {
        const tm = sTree[subjectId] || {};
        for (const tk of Object.keys(tm).sort((a, b) => Number(a) - Number(b))) {
          try {
            const j = JSON.parse(readText(path.join(ROOT, tm[tk])) ?? '');
            const nm = j && j.subject && typeof j.subject === 'object' ? j.subject.name : '';
            if (nm && String(nm).trim()) { termName = String(nm).trim(); break; }
          } catch (e) { /* ملف ترم مكسور = termStats بيفشل البناء */ }
        }
      }
      const finalName = termName || displayName;
      if (!sub) {
        const maxOrder = grade.subjects.reduce((m, s) => Math.max(m, typeof s.order === 'number' ? s.order : -1), -1);
        sub = {
          id: subjectId,
          name: finalName,
          order: maxOrder + 1,
          terms: [],
          stats: zero()
        };
        if (known && known.icon) sub.icon = known.icon;
        grade.subjects.push(sub);
        added.push(`مادة جديدة: ${country.id}/${gradeKey}/${subjectId}`);
      } else if (sub.name !== finalName) {
        NAME_CHANGES.push(`${country.id}/${gradeKey}/${subjectId} · ${sub.name} → ${finalName}`);
        sub.name = finalName;
      }
      sub.terms = sub.terms || [];

      const termsMap = sTree[subjectId] || {};
      for (const termKey of Object.keys(termsMap).sort((a, b) => Number(a) - Number(b))) {
        const file = termsMap[termKey];
        const termNum = Number(termKey);
        const termId = 'term-' + termNum;
        let term = sub.terms.find(t => t.id === termId || t.file === file);
        let termJson = null;
        try { termJson = JSON.parse(readText(path.join(ROOT, file)) ?? ''); } catch (e) { termJson = null; }
        if (!term) {
          term = {
            id: termId,
            name: (termJson && termJson.term && termJson.term.name) || TERM_NAME[termNum] || ('الفصل ' + termNum),
            book_title: (termJson && termJson.term && termJson.term.book_title) || '',
            file
          };
          sub.terms.push(term);
          added.push(`ترم جديد: ${file}`);
        }
        term.file = file;
        const st = termStats(file);
        if (st) term.stats = st;
      }
      sub.terms.sort((a, b) => String(a.id).localeCompare(String(b.id), 'en', { numeric: true }));
    }
  }

  // ترتيب المواد بالـ order بتاعها (والمدخلات اللي من غير order في الآخر)
  country.grades.forEach(g => {
    g.subjects.sort((a, b) => (typeof a.order === 'number' ? a.order : 999) - (typeof b.order === 'number' ? b.order : 999));
  });
  country.grades.sort((a, b) => (a.order || 0) - (b.order || 0));

  // إجماليات
  for (const grade of country.grades) {
    let gtot = zero();
    for (const sub of grade.subjects || []) {
      let stot = zero();
      for (const t of sub.terms || []) stot = addStats(stot, t.stats || zero());
      sub.stats = stot;
      gtot = addStats(gtot, stot);
    }
    grade.stats = gtot;
  }
  let ctot = zero();
  for (const grade of country.grades) ctot = addStats(ctot, grade.stats || zero());
  country.stats = ctot;
}

base.generated_at = new Date().toISOString().slice(0, 10);

// بصمة المحتوى: بتتغيّر لما أي رقم أو اسم أو مادة في الفهرس تتغيّر، وبتفضل زي ما هي
// لو المحتوى ما اتغيّرش. الطالب بيستخدمها عشان كاشه يتجدّد لوحده من غير ما يمسح حاجة.
// (تاريخ البناء مش داخل في البصمة — التاريخ لوحده ما يستاهلش تنزيل محتوى تاني.)
function contentFingerprint(obj) {
  const copy = JSON.parse(JSON.stringify(obj));
  delete copy.build;
  copy.generated_at = '';
  return crypto.createHash('sha1').update(JSON.stringify(copy)).digest('hex').slice(0, 12);
}

if (CHECK) {
  console.log(added.length ? 'مش مسجّل في الفهرس:\n  ' + added.join('\n  ') : 'كل حاجة في الشجرة مسجّلة في الفهرس');
  process.exitCode = added.length ? 1 : 0;
} else if (ORPHAN_DIRS.size) {
  console.error('FAIL: ' + ORPHAN_DIRS.size + ' مجلد دروس من غير ملف ترم — الفهرس ما اتكتبش:');
  for (const f of ORPHAN_DIRS) console.error('  ' + f);
  process.exit(1);
} else if (FILE_PROBLEMS.size) {
  console.error('FAIL: ' + FILE_PROBLEMS.size + ' درس معلّم جاهز وملفه مش موجود/مساره غلط — الفهرس ما اتكتبش:');
  for (const f of FILE_PROBLEMS) console.error('  ' + f);
  process.exit(1);
} else if (READ_FAILS.size) {
  console.error('FAIL: ' + READ_FAILS.size + ' ملف مش مقروء بعد ' + READ_TRIES + ' محاولات — الفهرس ما اتكتبش:');
  for (const f of READ_FAILS) console.error('  ' + path.relative(process.cwd(), f));
  process.exit(1);
} else {
  base.build = contentFingerprint(base);
  const idxChanged = writeIfChanged(INDEX, JSON.stringify(base, null, 1) + '\n');

  // ملف الميتا: الأسماء والترتيب والأيقونات — عشان أي إعادة بناء تحافظ عليهم
  const metaOut = { grades: {}, subjects: {} };
  for (const country of base.countries || []) {
    for (const g of country.grades || []) {
      const k = (() => {
        for (const s of g.subjects || []) for (const t of s.terms || []) if (t.file) return t.file.split('/')[1];
        return null;
      })();
      if (k) metaOut.grades[k] = { name: g.name, stage: g.stage, icon: g.icon, color: g.color, order: g.order };
      for (const s of g.subjects || []) {
        if (!metaOut.subjects[s.id]) metaOut.subjects[s.id] = { name: s.name, order: s.order };
      }
    }
  }
  const metaChanged = writeIfChanged(META, JSON.stringify(metaOut, null, 1) + '\n');

  /* ---------------- has_extra + فهرس الدروس ---------------- */
  // علامة has_extra بتشيل طلب <الدرس>-extra.json اللي الموقع بيعمله لكل درس
  // مالوش أسئلة إضافية ويرجع 404 بهدوء.
  let termFilesChanged = 0;
  let hasExtraTrue = 0;
  const lessonsRows = [];
  const seenLessonIds = new Set();  // المفتاح مسار الملف: الـid بيتكرر بين المواد
  const gradeNameOf = (v, key) => {
    if (v && typeof v === 'object' && typeof v.name === 'string' && v.name) return v.name;
    if (typeof v === 'string' && v) {
      const g = meta.grades && meta.grades[v];
      return (g && g.name) || v;
    }
    const g2 = meta.grades && meta.grades[key];
    return (g2 && g2.name) || '';
  };
  const subjectNameOf = (v, key) => {
    if (v && typeof v === 'object' && typeof v.name === 'string' && v.name) return v.name;
    if (typeof v === 'string' && v) {
      const s = meta.subjects && meta.subjects[v];
      return (s && s.name) || v;
    }
    const s2 = meta.subjects && meta.subjects[key];
    return (s2 && s2.name) || '';
  };
  for (const countryId of Object.keys(tree)) {
    for (const gradeId of Object.keys(tree[countryId])) {
      for (const subjectId of Object.keys(tree[countryId][gradeId])) {
        for (const termN of Object.keys(tree[countryId][gradeId][subjectId])) {
          const rel = tree[countryId][gradeId][subjectId][termN];
          const abs = path.join(ROOT, rel);
          const raw = readText(abs);
          if (raw === null) continue;
          let d;
          try { d = JSON.parse(raw); } catch (e) { continue; }
          const units = (d.term && d.term.units) || d.units || [];
          const gName = gradeNameOf(d.grade, gradeId);
          const sName = subjectNameOf(d.subject, subjectId);
          const tName = (d.term && d.term.name) || TERM_NAME[termN] || '';
          let changed = false;
          for (const u of units) {
            for (const l of (u.lessons || [])) {
              if (!l || !l.file) continue;
              const has = fs.existsSync(path.join(ROOT, String(l.file).replace(/\.json$/, '-extra.json')));
              if (l.has_extra !== has) { l.has_extra = has; changed = true; }
              if (has) hasExtraTrue++;
              const lkey = l.file || l.id;
              if (lkey && !seenLessonIds.has(lkey)) {
                seenLessonIds.add(lkey);
                lessonsRows.push({
                  id: l.id,
                  title: l.title || '',
                  subject: sName,
                  grade: gName,
                  term: tName,
                  unit: u.title || '',
                  file: l.file,
                  ready: !!l.content_ready
                });
              }
            }
          }
          if (changed && writeIfChanged(abs, JSON.stringify(d, null, 1) + '\n')) termFilesChanged++;
        }
      }
    }
  }
  lessonsRows.sort((a, b) => (a.id < b.id ? -1 : a.id > b.id ? 1 : 0));
  const lessonsIdxChanged = writeIfChanged(path.join(ROOT, 'lessons-index.json'),
    JSON.stringify({ format_version: '1.0', count: lessonsRows.length, lessons: lessonsRows }, null, 1) + '\n');
  console.log(`has_extra: ${hasExtraTrue} درس عنده ملف إضافي · ملفات ترم اتغيرت: ${termFilesChanged}`);
  console.log(`lessons-index.json: ${lessonsRows.length} درس${lessonsIdxChanged ? '' : ' — ما اتلمسش'}`);

  let tot = zero();
  for (const country of base.countries || []) for (const g of country.grades || []) tot = addStats(tot, g.stats || zero());
  console.log(added.length ? 'أضاف:\n  ' + added.join('\n  ') : 'مفيش جديد — الفهرس محدّث');
  if (NAME_CHANGES.length) console.log('أسماء مواد اتغيّرت (' + NAME_CHANGES.length + '):\n  ' + NAME_CHANGES.join('\n  '));
  const subsCount = (base.countries || []).reduce((n, c) => n + (c.grades || []).reduce((m, g) => m + (g.subjects || []).length, 0), 0);
  const newSubs = added.filter(a => a.indexOf('مادة جديدة') === 0).length;
  console.log(`المواد المسجلة: ${subsCount} · الجديدة: ${newSubs}`);
  if (!idxChanged) console.log('index.json ما اتلمسش (محتواه زي ما هو)');
  if (!metaChanged) console.log('_meta.json ما اتلمسش (محتواه زي ما هو)');
  console.log(`TOTAL: ${tot.questions} سؤال · ${tot.ready} درس جاهز · ${tot.exams || 0} امتحان درس · ${tot.bankExams || 0} امتحان بنك`);
  for (const country of base.countries || []) {
    for (const g of country.grades || []) {
      const s = g.stats || zero();
      console.log(`${g.name}: ${s.ready} درس · ${s.questions} سؤال · ${(g.subjects || []).length} مادة`);
    }
  }
}
