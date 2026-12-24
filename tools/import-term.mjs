#!/usr/bin/env node
/* ============================================================
   استيراد مادة كاملة (ملف ترم من وكلاء المحتوى + ملفات الدروس)
   ------------------------------------------------------------
   الملف اللي بييجي من وكلاء المحتوى شكله:
     { id, name, book_title, units:[{id,order,title,lessons:[{id,title,page_book,
       objectives, content_ready, question_count, exam_count, questions, exams,
       explanation}]}], past_exams:[...] }

   الأداة بتحوّله لشكل البرنامج:
     content/<country>/<grade>/<slug>/term1.json           خفيف: بيانات الدروس بس + مسار كل درس
     content/<country>/<grade>/<slug>/term1/<lesson>.json  الأسئلة والامتحانات والشرح للدرس
     content/<country>/<grade>/<slug>/term1/past-exams.json امتحانات سابقة (البرنامج مش بيحمّلها)
   وبتحدّث content/index.json (المادة تظهر في القايمة).

   الاستخدام:
     node tools/import-term.mjs --term <ملف> --lessons <فولدر> \
       --subject "الرياضيات" --slug math [--grade "الصف الرابع الابتدائي"] [--check]
   ============================================================ */
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(new URL('..', import.meta.url).pathname);
const INDEX_FILE = 'content/index.json';
const args = process.argv.slice(2);
const opt = (name, def = '') => { const i = args.indexOf('--' + name); return i >= 0 ? args[i + 1] : def; };
const CHECK = args.includes('--check');
const TERM_IN = opt('term');
const LESSONS_DIR = opt('lessons');
const SUBJECT = opt('subject');
const SLUG = opt('slug');
const GRADE = opt('grade', 'الصف الرابع الابتدائي');
const COUNTRY = opt('country', 'eg');

if (!TERM_IN || !SUBJECT || !SLUG) {
  console.log('استخدم: node tools/import-term.mjs --term <ملف> [--lessons <فولدر>] --subject "الرياضيات" --slug math [--grade "..."] [--check]');
  process.exit(1);
}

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

function normExplanation(raw, warn) {
  if (!Array.isArray(raw)) { if (raw != null) warn('explanation مش مصفوفة'); return []; }
  const out = [];
  raw.forEach((sec, i) => {
    if (!sec || typeof sec !== 'object') return;
    const heading = String(sec.heading == null ? '' : sec.heading).trim();
    const body = (Array.isArray(sec.body) ? sec.body : []).map(p => String(p == null ? '' : p).trim()).filter(Boolean);
    if (!heading) warn('قسم شرح ' + (i + 1) + ' من غير عنوان');
    if (!body.length) warn('قسم شرح ' + (i + 1) + ' من غير فقرات');
    if (typeof sec.page !== 'number' || !(sec.page > 0)) warn('قسم شرح ' + (i + 1) + ' من غير صفحة');
    out.push({ heading, page: (typeof sec.page === 'number' && sec.page > 0) ? sec.page : null, body });
  });
  return out;
}

function checkLesson(src, id) {
  const warn = [];
  const qs = Array.isArray(src.questions) ? src.questions : [];
  qs.forEach((q, i) => {
    if (!q || typeof q.question !== 'string' || !q.question.trim()) warn.push(id + ': سؤال ' + (i + 1) + ' من غير نص');
    if (!Array.isArray(q.options) || q.options.length < 2) warn.push(id + ': سؤال ' + (i + 1) + ' من غير اختيارات');
    if (typeof q.correct_index !== 'number' || q.correct_index < 0 || q.correct_index >= (q.options || []).length) warn.push(id + ': سؤال ' + (i + 1) + ' correct_index غلط');
  });
  const exams = Array.isArray(src.exams) ? src.exams : [];
  exams.forEach((e, i) => {
    if (!e || !Array.isArray(e.questions) || !e.questions.length) { warn.push(id + ': امتحان ' + (i + 1) + ' من غير أسئلة'); return; }
    const sum = e.questions.reduce((n, it) => n + (it.score || 0), 0);
    if (e.total_score && sum !== e.total_score) warn.push(id + ': مجموع درجات امتحان ' + (i + 1) + ' = ' + sum + ' مش ' + e.total_score);
  });
  const explanation = normExplanation(src.explanation, m => warn.push(id + ': ' + m));
  const w = explanation.reduce((n, s) => n + s.body.reduce((m, p) => m + words(p), 0), 0);
  if (explanation.length) {
    if (!['هنعمل إيه النهاردة؟', 'ماذا نتعلم في هذا الدرس؟'].includes(explanation[0].heading)) warn.push(id + ': أول قسم "' + explanation[0].heading + '"');
    const last = explanation[explanation.length - 1];
    if (last.heading !== 'ما تعلمناه') warn.push(id + ': آخر قسم "' + last.heading + '"');
    if (w < 300 || w > 600) warn.push(id + ': عدد كلمات الشرح ' + w + ' (المطلوب 300–600)');
  }
  return { explanation, words: w, questions: qs.length, exams: exams.length, warn };
}

function levelsOf(exams) {
  return (exams || []).map((e, i) => ({
    level: e.level || e.order || (i + 1),
    label: e.level_label || '',
    pass_score: (typeof e.pass_score === 'number') ? e.pass_score : Math.ceil((e.total_score || 100) * ((e.pass_percentage || 60) / 100)),
    total_score: e.total_score || 100,
    pass_percentage: (typeof e.pass_percentage === 'number') ? e.pass_percentage : 60,
    minutes: e.duration_minutes || 0,
    count: (e.questions || []).length
  }));
}

function emptyStats() { return { units: 0, lessons: 0, ready: 0, questions: 0, exams: 0 }; }
function sumStats(list) { const out = emptyStats(); for (const s of list) for (const k of Object.keys(out)) out[k] += (s && s[k]) || 0; return out; }

const raw = readJSON(path.resolve(TERM_IN));
// شكلين مقبولين: {units:[...]} من وكلاء المحتوى، أو {term:{units:[...]}} بشكل البرنامج
const APP_SHAPE = !!(raw.term && Array.isArray(raw.term.units));
const RAW_UNITS = APP_SHAPE ? raw.term.units : raw.units;
if (!Array.isArray(RAW_UNITS)) { console.log('ملف الترم مش فيه units ولا term.units'); process.exit(1); }
const RAW_TERM = APP_SHAPE ? raw.term : raw;

const lessonFiles = new Map();
if (LESSONS_DIR && fs.existsSync(LESSONS_DIR)) {
  const walk = d => {
    for (const f of fs.readdirSync(d).sort()) {
      const p = path.join(d, f);
      if (fs.statSync(p).isDirectory()) walk(p);
      else if (f.endsWith('.json')) {
        try {
          const j = readJSON(p);
          const lid = j && (j.lesson || j.id);
          if (lid && Array.isArray(j.questions)) lessonFiles.set(lid, j);
        } catch (e) {}
      }
    }
  };
  walk(LESSONS_DIR);
}

const gradeId = gradeIdFromName(GRADE) || 'p4';
const termRel = COUNTRY + '/' + gradeId + '/' + SLUG + '/term1.json';
const termPath = path.join(ROOT, 'content', termRel);
const lessonDirRel = COUNTRY + '/' + gradeId + '/' + SLUG + '/term1';

// البرنامج بيعرف ترمين بس: term-1 و term-2
const TERM_ID = (RAW_TERM.id === 'term-2' || /الثاني/.test(RAW_TERM.name || '')) ? 'term-2' : 'term-1';
const termOut = {
  format_version: '4.0',
  country: COUNTRY,
  grade: GRADE,
  subject: { id: (APP_SHAPE && raw.subject && raw.subject.id) || SLUG, name: (APP_SHAPE && raw.subject && raw.subject.name) || SUBJECT },
  term: { id: TERM_ID, name: RAW_TERM.name || 'الفصل الدراسي الأول', book_title: RAW_TERM.book_title || '', units: [] }
};

const rows = [];
let ready = 0, lessons = 0, questions = 0, exams = 0;

for (const u of RAW_UNITS) {
  const unit = { id: u.id, order: u.order, title: u.title, lessons: [] };
  for (const l of u.lessons || []) {
    lessons++;
    const isReady = !!l.content_ready;
    const src = lessonFiles.get(l.id) || (isReady && !APP_SHAPE ? l : null);
    const entry = {
      id: l.id,
      order: l.order,
      title: l.title,
      type: l.type || 'درس',
      page_book: firstBookPage(l.page_book),
      objectives: Array.isArray(l.objectives) ? l.objectives : [],
      content_ready: isReady && !!src,
      question_count: 0,
      exam_count: 0,
      levels: [],
      file: ''
    };
    if (l.concept) entry.concept = l.concept;
    if (Array.isArray(l.source_pages)) entry.source_pages = l.source_pages;

    if (isReady && src) {
      const res = checkLesson(src, l.id);
      const lessonRel = l.file || (lessonDirRel + '/' + l.id + '.json');
      entry.file = lessonRel;
      entry.question_count = (src.questions || []).length;
      entry.exam_count = (src.exams || []).length;
      entry.levels = levelsOf(src.exams);
      entry.has_explanation = res.explanation.length > 0;
      if (!CHECK) {
        writeJSON(path.join(ROOT, 'content', lessonRel), {
          format_version: '4.0',
          lesson: l.id,
          title: l.title || src.title || '',
          explanation: res.explanation,
          questions: src.questions || [],
          exams: src.exams || []
        });
      }
      ready++; questions += entry.question_count; exams += entry.exam_count;
      rows.push({ id: l.id, sections: res.explanation.length, words: res.words, q: entry.question_count, ex: entry.exam_count, warn: res.warn });
    } else if (isReady && !src) {
      rows.push({ id: l.id, sections: 0, words: 0, q: 0, ex: 0, warn: [l.id + ': content_ready بس مفيش ملف ولا أسئلة'] });
    }
    unit.lessons.push(entry);
  }
  termOut.term.units.push(unit);
}

if (!CHECK) {
  writeJSON(termPath, termOut);
  if (Array.isArray(RAW_TERM.past_exams) && RAW_TERM.past_exams.length) {
    writeJSON(path.join(ROOT, 'content', lessonDirRel, 'past-exams.json'), {
      format_version: '4.0',
      term: termOut.term.id,
      subject: SUBJECT,
      note: 'امتحانات سابقة — مش بتتحمّل في البرنامج (مفيش شاشة ليها لسه)',
      exams: RAW_TERM.past_exams
    });
  }

  const indexPath = path.join(ROOT, INDEX_FILE);
  const index = readJSON(indexPath);
  let country = (index.countries || []).find(c => c.id === COUNTRY);
  if (!country) { country = { id: COUNTRY, name: COUNTRY === 'eg' ? 'مصر' : COUNTRY, order: (index.countries || []).length + 1, icon: '🌍', grades: [] }; index.countries.push(country); }
  let grade = country.grades.find(g => g.name === GRADE);
  if (!grade) { grade = { name: GRADE, subjects: [] }; country.grades.push(grade); }
  let subject = grade.subjects.find(s => s.name === SUBJECT);
  if (!subject) { subject = { id: SLUG, name: SUBJECT, terms: [] }; grade.subjects.push(subject); }
  const stats = { units: termOut.term.units.length, lessons, ready, questions, exams };
  // نشيل أي مدخل قديم لنفس الملف برقم ترم تاني
  subject.terms = subject.terms.filter(t => !(t.file === termRel && t.id !== termOut.term.id));
  let tentry = subject.terms.find(t => t.id === termOut.term.id);
  if (!tentry) { tentry = { id: termOut.term.id, name: termOut.term.name }; subject.terms.push(tentry); }
  tentry.name = termOut.term.name;
  tentry.book_title = termOut.term.book_title;
  tentry.file = termRel;
  tentry.stats = stats;
  subject.stats = sumStats(subject.terms.map(t => t.stats));
  grade.stats = sumStats(grade.subjects.map(s => s.stats));
  country.stats = sumStats(country.grades.map(g => g.stats));
  writeJSON(indexPath, index);
}

console.log((CHECK ? 'فحص' : 'استيراد') + ': ' + SUBJECT + ' — ' + termOut.term.name);
console.log('ملف الترم: ' + termRel);
console.log('دروس: ' + lessons + ' (جاهز ' + ready + ') · أسئلة ' + questions + ' · امتحانات ' + exams);
if (Array.isArray(RAW_TERM.past_exams) && RAW_TERM.past_exams.length) console.log('امتحانات سابقة: ' + RAW_TERM.past_exams.length + ' (اتحفظوا في ' + lessonDirRel + '/past-exams.json)');
console.log('\nالدروس الجاهزة:');
for (const r of rows) {
  console.log('- ' + r.id + ': ' + r.sections + ' قسم' + (r.words ? ' / ' + r.words + ' كلمة' : '') + ' · ' + r.q + ' سؤال · ' + r.ex + ' امتحان' + (r.warn.length ? '' : ' ✓'));
  for (const w of r.warn) console.log('    ⚠ ' + w);
}
const bad = rows.filter(r => r.warn.length).length;
console.log('\n' + (bad ? bad + ' درس فيهم ملاحظات' : 'كله تمام'));

// صفحة الدرس في الكتاب: رقم، أو نص فيه مدى/أجزاء زي "255-258,275" → أول رقم
function firstBookPage(v) {
  if (typeof v === 'number' && Number.isFinite(v)) return v;
  if (typeof v === 'string') {
    const m = v.match(/[0-9]+/);
    if (m) return parseInt(m[0], 10);
  }
  if (Array.isArray(v) && v.length) return firstBookPage(v[0]);
  return null;
}
