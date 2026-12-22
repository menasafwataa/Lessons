#!/usr/bin/env node
/* ============================================================
   دمج ملفات الدروس (شرح + أسئلة + امتحانات) في المحتوى
   ------------------------------------------------------------
   الاستخدام:
     node tools/merge-lessons.mjs <ملف-أو-فولدر> [...]
     node tools/merge-lessons.mjs --check <ملف-أو-فولدر> [...]     فحص من غير كتابة
     node tools/merge-lessons.mjs --dest content/eg/p4/math/term1.json <ملف-أو-فولدر> [...]

   بيقبل:
   - ملفات دروس بالشكل اللي في content/.../term1/u1-l1.json
   - ملف ترم كامل بالشكل اللي في content/eg/p4/social-studies/term1.json
   - ملف index.json جديد (لو المادة جديدة وليها فهرس محدّث)

   بيعمل إيه:
   - بيحط ملفات الدروس في مكانها وبيحدّث ملف الترم (content_ready / question_count /
     exam_count / levels / has_explanation) وإحصائيات الترم والمادة والصف والدولة في الفهرس.
   - لو المادة جديدة، بيضيف لها مدخل في content/index.json (صف + مادة + ترم) عشان تظهر للطالب.
   - --check بيقول الملاحظات بس من غير ما يكتب أي حاجة.
   ============================================================ */
import fs from 'node:fs';
import { spawnSync } from 'node:child_process';
import path from 'node:path';

const ROOT = path.resolve(new URL('..', import.meta.url).pathname);
const INDEX_FILE = 'content/index.json';
const DEFAULT_TERM = 'content/eg/p4/social-studies/term1.json';

const SLUGS = {
  'الدراسات الاجتماعية': 'social', 'الرياضيات': 'math', 'العلوم': 'sci', 'اللغة العربية': 'ar',
  'English': 'en', 'التربية الدينية': 'rel', 'المهارات المهنية': 'skills',
  'تكنولوجيا المعلومات': 'it', 'القيم واحترام الآخر': 'values', 'اكتشف': 'discover'
};

const args = process.argv.slice(2);
const CHECK = args.includes('--check');
const FORCE = args.includes('--force');
const destIdx = args.indexOf('--dest');
const DEST = destIdx >= 0 ? args[destIdx + 1] : '';
const inputs = args.filter((a, i) => a !== '--check' && a !== '--force' && a !== '--dest' && !(destIdx >= 0 && i === destIdx + 1));

const readJSON = p => JSON.parse(fs.readFileSync(p, 'utf8'));
// ما نكتبش ملف محتواه ما اتغيّرش: الكتابة على ملف سليم بتعمل تعارض لأي وكيل تاني
let written = 0, skipped = 0;
function writeJSON(p, o) {
  const text = JSON.stringify(o);
  if (fs.existsSync(p)) {
    try {
      const cur = fs.readFileSync(p, 'utf8');
      if (JSON.stringify(JSON.parse(cur)) === text) { skipped += 1; return false; }
    } catch (e) { /* ملف مش مقروء: نكتبه */ }
  }
  fs.mkdirSync(path.dirname(p), { recursive: true });
  fs.writeFileSync(p, text);
  written += 1;
  return true;
}
const words = s => String(s || '').trim().split(/\s+/).filter(Boolean).length;
const abs = rel => path.join(ROOT, rel);


// الفهرس بيتكتب بنفس تنسيق باقي الملفات (مسافة واحدة) — عشان ما يعملش فرق تنسيق مع أي وكيل تاني
function writeJSONPretty(p, o) {
  const text = JSON.stringify(o, null, 1) + '\n';
  if (fs.existsSync(p)) {
    try {
      if (fs.readFileSync(p, 'utf8') === text) { skipped += 1; return false; }
    } catch (e) {}
  }
  fs.mkdirSync(path.dirname(p), { recursive: true });
  fs.writeFileSync(p, text);
  written += 1;
  return true;
}

function collect(p, out = []) {
  const st = fs.statSync(p);
  if (st.isDirectory()) {
    for (const f of fs.readdirSync(p).sort()) {
      if (f.endsWith('.json')) collect(path.join(p, f), out);
    }
  } else if (p.endsWith('.json')) {
    out.push(p);
  }
  return out;
}

/* ---------- الشرح ---------- */
function normExplanation(raw, warn) {
  if (raw == null) return [];
  if (!Array.isArray(raw)) { warn('explanation مش مصفوفة — هيتجاهل'); return []; }
  const out = [];
  raw.forEach((sec, i) => {
    if (!sec || typeof sec !== 'object') { warn('قسم شرح ' + (i + 1) + ' مش كائن — هيتجاهل'); return; }
    const heading = String(sec.heading == null ? '' : sec.heading).trim();
    const body = (Array.isArray(sec.body) ? sec.body : []).map(p => String(p == null ? '' : p).trim()).filter(Boolean);
    if (!heading) warn('قسم شرح ' + (i + 1) + ' من غير عنوان');
    if (!body.length) warn('قسم شرح ' + (i + 1) + ' من غير فقرات');
    if (typeof sec.page !== 'number' || !(sec.page > 0)) warn('قسم شرح ' + (i + 1) + ' من غير رقم صفحة صحيح');
    out.push({ heading, page: (typeof sec.page === 'number' && sec.page > 0) ? sec.page : null, body });
  });
  return out;
}

function checkLesson(j) {
  const problems = [];
  const warn = m => problems.push(m);
  const qs = Array.isArray(j.questions) ? j.questions : (warn('مفيش مصفوفة questions'), []);
  qs.forEach((q, i) => {
    if (!q || typeof q.question !== 'string' || !q.question.trim()) warn('سؤال ' + (i + 1) + ' من غير نص');
    if (!Array.isArray(q.options) || q.options.length < 2) warn('سؤال ' + (i + 1) + ' من غير اختيارات');
    if (typeof q.correct_index !== 'number' || q.correct_index < 0 || q.correct_index >= (q.options || []).length)
      warn('سؤال ' + (i + 1) + ': correct_index غلط');
  });
  const exams = Array.isArray(j.exams) ? j.exams : (warn('مفيش مصفوفة exams'), []);
  exams.forEach((e, i) => { if (!e || !Array.isArray(e.questions) || !e.questions.length) warn('امتحان ' + (i + 1) + ' من غير أسئلة'); });
  const explanation = normExplanation(j.explanation, warn);
  if (explanation.length) {
    if (!['هنعمل إيه النهاردة؟', 'ماذا نتعلم في هذا الدرس؟'].includes(explanation[0].heading)) warn('أول قسم مش «هنعمل إيه النهاردة؟» ولا «ماذا نتعلم في هذا الدرس؟» — لقيت: ' + explanation[0].heading);
    const last = explanation[explanation.length - 1];
    if (last.heading !== 'اللي اتعلمناه') warn('آخر قسم مش «اللي اتعلمناه» — لقيت: ' + last.heading);
    const w = explanation.reduce((n, s) => n + s.body.reduce((m, p) => m + words(p), 0), 0);
    if (w < 300 || w > 600) warn('عدد كلمات الشرح ' + w + ' (المطلوب 300–600)');
    problems.wordCount = w;
  } else {
    warn('الدرس من غير explanation (هيفتح على صفحة الدرس عادي)');
  }
  return { problems, explanation, questions: qs.length, exams: exams.length };
}

/* ---------- إحصائيات ---------- */
function emptyStats() { return { units: 0, lessons: 0, ready: 0, questions: 0, exams: 0 }; }
function sumStats(list) {
  const out = emptyStats();
  for (const s of list) for (const k of Object.keys(out)) out[k] += (s && s[k]) || 0;
  return out;
}
function termStats(term) {
  let ready = 0, lessons = 0, questions = 0, exams = 0, extraExams = 0, extraLessons = 0;
  for (const u of term.term.units) for (const l of u.lessons) {
    lessons++;
    if (!l.content_ready) continue;
    ready++;
    questions += l.question_count || 0;
    exams += l.exam_count || 0;
    if (l.file) {
      const extra = path.join(ROOT, 'content', String(l.file).replace(/\.json$/, '-extra.json'));
      if (fs.existsSync(extra)) {
        try {
          const ex = JSON.parse(fs.readFileSync(extra, 'utf8'));
          questions += Array.isArray(ex.questions) ? ex.questions.length : 0;
          extraExams += Array.isArray(ex.exams) ? ex.exams.length : 0;
          extraLessons += 1;
        } catch (e) {}
      }
    }
  }
  const out = { units: term.term.units.length, lessons, ready, questions, exams };
  if (extraExams) out.extraExams = extraExams;
  if (extraLessons) out.extraLessons = extraLessons;
  return out;
}

/* ---------- مدخل الفهرس للمادة/الترم ---------- */
function ensureIndexEntry(index, term, termFile) {
  const countryId = term.country || 'eg';
  let country = (index.countries || []).find(c => c.id === countryId);
  if (!country) { country = { id: countryId, name: countryId, order: (index.countries || []).length + 1, icon: '🌍', grades: [] }; index.countries.push(country); }

  const gradeName = term.grade || '';
  let grade = country.grades.find(g => g.name === gradeName);
  if (!grade) { grade = { name: gradeName, order: country.grades.length + 4, subjects: [] }; country.grades.push(grade); }

  const subjName = (term.subject && term.subject.name) || '';
  let subject = grade.subjects.find(s => s.name === subjName);
  if (!subject) {
    const slug = SLUGS[subjName] || String((term.subject && term.subject.id) || 'subject').replace(/[^a-z0-9-]/gi, '') || 'subject';
    subject = { id: slug, name: subjName, terms: [] };
    grade.subjects.push(subject);
  }
  const termId = (term.term && term.term.id) || 'term-1';
  let entry = subject.terms.find(t => t.id === termId);
  if (!entry) { entry = { id: termId, name: (term.term && term.term.name) || 'الفصل الدراسي الأول', book_title: (term.term && term.term.book_title) || '', file: termFile, stats: emptyStats() }; subject.terms.push(entry); }
  entry.file = termFile;
  entry.name = (term.term && term.term.name) || entry.name;
  entry.book_title = (term.term && term.term.book_title) || entry.book_title || '';
  entry.stats = termStats(term);

  // إجماليات المادة/الصف/الدولة
  subject.stats = sumStats(subject.terms.map(t => t.stats));
  grade.stats = sumStats(grade.subjects.map(s => s.stats));
  country.stats = sumStats(country.grades.map(g => g.stats));
  return entry;
}

/* ---------- الدمج ---------- */
function main() {
  if (!inputs.length) { console.log('استخدم: node tools/merge-lessons.mjs [--check] [--dest path] <ملف أو فولدر> [...]'); process.exit(1); }
  const files = inputs.flatMap(p => collect(path.resolve(p)));
  if (!files.length) { console.log('مفيش ملفات JSON في المدخلات'); process.exit(1); }

  const index = readJSON(abs(INDEX_FILE));
  let termPath = DEST || '';
  let term = termPath && fs.existsSync(abs(termPath)) ? readJSON(abs(termPath)) : null;
  if (!termPath) termPath = DEFAULT_TERM;
  if (!term && fs.existsSync(abs(termPath))) term = readJSON(abs(termPath));

  const parsed = [];
  for (const f of files) {
    try { parsed.push({ file: f, json: readJSON(f) }); }
    catch (e) { console.log('✗ ' + path.basename(f) + ' — JSON غلط: ' + e.message); }
  }

  // ملف فهرس جديد؟
  for (const p of parsed) {
    if (p.json && Array.isArray(p.json.countries) && !p.json.questions) {
      console.log('• ' + path.basename(p.file) + ' — فهرس جديد (' + p.json.countries.length + ' دولة)');
      if (!CHECK) { Object.keys(index).forEach(k => delete index[k]); Object.assign(index, p.json); }
      p.used = true;
    }
  }

  // ملف ترم؟
  for (const p of parsed) {
    if (p.used || !(p.json.term && Array.isArray(p.json.term.units))) continue;
    console.log('• ' + path.basename(p.file) + ' — ملف ترم: ' + ((p.json.subject && p.json.subject.name) || '') + ' / ' + ((p.json.term && p.json.term.name) || ''));
    if (!term || !sameTerm(term, p.json)) {
      if (term) console.log('  (ملف ترم لمادة تانية — بنشتغل على اللي في الإيد: ' + ((p.json.subject && p.json.subject.name) || '') + ')');
      term = p.json;
      if (!DEST) {
        // مسار الملف من الفهرس لو المادة موجودة، وإلا بنستنتجه من الصف والمادة
        const hit = findTermEntry(index, p.json);
        termPath = hit ? ('content/' + hit.file) : deriveTermPath(p.json);
      }
    } else {
      // دمج: بنستبدل بيانات الدروس بالجديدة وبنسيب أي شرح/أسئلة محفوظة
      const byId = new Map();
      for (const u of term.term.units) for (const l of u.lessons) byId.set(l.id, l);
      for (const u of p.json.term.units) for (const l of u.lessons) {
        const cur = byId.get(l.id);
        if (cur) Object.assign(cur, l); else byId.set(l.id, l);
      }
      term.term.book_title = p.json.term.book_title || term.term.book_title;
    }
    p.used = true;
  }

  if (!term) { console.log('مفيش ملف ترم في المدخلات ولا في ' + termPath); process.exit(1); }
  console.log('ملف الترم: ' + termPath + (fs.existsSync(abs(termPath)) ? '' : ' (جديد)'));

  const byId = new Map();
  for (const u of term.term.units) for (const l of u.lessons) byId.set(l.id, l);
  // مسارات الملفات في الفهرس من غير بادئة content/ (البرنامج بيضيفها لوحده)
  const termRel = termPath.replace(/^\.?\/?content\//, '');
  const termDir = path.posix.dirname(termRel);

  const rows = [];
  for (const p of parsed) {
    if (p.used) continue;
    const j = p.json;
    const id = j.lesson || j.id || path.basename(p.file, '.json');
    const entry = byId.get(id);
    if (!entry) { console.log('✗ ' + path.basename(p.file) + ' — الدرس "' + id + '" مش موجود في ' + termPath); continue; }
    if (!FORCE && entry.title && j.title && String(entry.title).trim() !== String(j.title).trim()) {
      console.log('✗ ' + path.basename(p.file) + ' — عنوان الدرس مش مطابق: في الترم "' + entry.title + '" وفي الملف "' + j.title + '"');
      console.log('   (لو ده صح زوّد --force، أو ابعت ملف الترم الجديد مع الملفات)');
      continue;
    }
    const res = checkLesson(j);
    const rel = entry.file || path.posix.join(termDir, id + '.json');

    if (!CHECK) {
      writeJSON(abs('content/' + rel), j);
      entry.file = rel;
      entry.content_ready = true;
      entry.question_count = res.questions;
      entry.exam_count = res.exams;
      entry.has_explanation = res.explanation.length > 0;
      if (Array.isArray(j.exams) && j.exams.length) {
        entry.levels = j.exams.map((e, i) => ({
          level: e.level || e.order || (i + 1),
          label: e.level_label || '',
          pass_score: (typeof e.pass_score === 'number') ? e.pass_score : Math.ceil((e.total_score || 100) * ((e.pass_percentage || 60) / 100)),
          total_score: e.total_score || 100,
          pass_percentage: (typeof e.pass_percentage === 'number') ? e.pass_percentage : 60,
          minutes: e.duration_minutes || 0,
          count: (e.questions || []).length
        }));
      }
    }
    rows.push({ id, sections: res.explanation.length, words: res.problems.wordCount || 0, q: res.questions, ex: res.exams, problems: res.problems });
  }

  if (!CHECK) {
    writeJSON(abs(termPath), term);
    ensureIndexEntry(index, term, termRel);
    writeJSONPretty(abs(INDEX_FILE), index);
    // الأرقام النهائية بتتحسب بأداة الفهرس الوحيدة — عشان ما يبقاش فيه رقمان مختلفان
    const bi = spawnSync(process.execPath, ['tools/build-index.mjs'], { stdio: 'inherit' });
    if (bi.status !== 0) console.log('تحذير: build-index رجع بكود ' + bi.status);
  }

  console.log('\n' + (CHECK ? 'فحص' : 'دمج') + ': ' + rows.length + ' ملف درس');
  for (const r of rows) {
    console.log('- ' + r.id + ': ' + r.sections + ' قسم' + (r.words ? ' / ' + r.words + ' كلمة' : '') + ' · ' + r.q + ' سؤال · ' + r.ex + ' امتحان' + (r.problems.length ? '' : ' ✓'));
    for (const pr of r.problems) console.log('    ⚠ ' + pr);
  }
  const bad = rows.filter(r => r.problems.length).length;
  console.log('\n' + (bad ? bad + ' ملف فيهم ملاحظات' : 'كله تمام'));
}

const ORDINALS = { 'الأول': 1, 'الاول': 1, 'الأولى': 1, 'الثاني': 2, 'الثانى': 2, 'الثانية': 2, 'الثالث': 3, 'الثالثة': 3, 'الرابع': 4, 'الرابعة': 4, 'الخامس': 5, 'الخامسة': 5, 'السادس': 6, 'السادسة': 6 };
function gradeIdFromName(name) {
  const n = String(name || '');
  let ord = 0;
  Object.keys(ORDINALS).forEach(k => { if (!ord && n.indexOf(k) >= 0) ord = ORDINALS[k]; });
  if (n.indexOf('ابتدائي') >= 0) return 'p' + ord;
  if (n.indexOf('إعدادي') >= 0 || n.indexOf('اعدادي') >= 0) return 'prep' + ord;
  if (n.indexOf('ثانوي') >= 0) return 'sec' + ord;
  if (n.indexOf('كي جي') >= 0 || n.indexOf('KG') >= 0) return (n.indexOf('٢') >= 0 || n.indexOf('2') >= 0) ? 'kg2' : 'kg1';
  return '';
}

// مسار ملف ترم لمادة لسه مالهاش مكان: content/<country>/<grade>/<subject>/term1.json
function deriveTermPath(term) {
  const country = term.country || 'eg';
  const gid = gradeIdFromName(term.grade || '') || 'p4';
  const name = (term.subject && term.subject.name) || '';
  const slug = SLUGS[name] || String((term.subject && term.subject.id) || 'subject').replace(/[^a-z0-9-]/gi, '') || 'subject';
  const tid = ((term.term && term.term.id) === 'term-2') ? 'term2' : 'term1';
  return 'content/' + country + '/' + gid + '/' + slug + '/' + tid + '.json';
}

function sameTerm(a, b) {
  const an = (a.subject && a.subject.name) || '', bn = (b.subject && b.subject.name) || '';
  const at = (a.term && a.term.id) || '', bt = (b.term && b.term.id) || '';
  return an === bn && at === bt && (a.grade || '') === (b.grade || '');
}

function findTermEntry(index, term) {
  const subjName = term.subject && term.subject.name;
  const termId = term.term && term.term.id;
  for (const c of index.countries || []) for (const g of c.grades || []) for (const s of g.subjects || []) {
    if (s.name !== subjName) continue;
    for (const t of s.terms || []) if (t.id === termId && t.file) return t;
  }
  return null;
}

main();
console.log(`ملفات اتكتبت: ${written} · ملفات ما اتلمستش (محتواها زي ما هو): ${skipped}`);
