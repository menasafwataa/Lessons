#!/usr/bin/env node
/* ============================================================
   إضافة صح/غلط + أكمل + مقالي مكتوبين بالإيد على ملف درس.
   - إضافة بس: ما بيمسحش ولا بيعدّل أي سؤال موجود، والامتحانات ما بتتلمسش.
   - الأسئلة الجديدة بتاخد ids جديدة بعد آخر id في الملف.
   - بيحدّث question_count في ملف الترم.
   الاستخدام: node tools/apply-authored.mjs tools/authored/<name>.json [--dry]
   ============================================================ */
import fs from 'node:fs';
import path from 'node:path';

const args = process.argv.slice(2);
const dry = args.includes('--dry');
const src = args.filter(a => !a.startsWith('--'))[0];
if (!src) { console.error('محتاج ملف التأليف'); process.exit(1); }

const A = JSON.parse(fs.readFileSync(src, 'utf8'));
const target = A.file;
const raw = fs.readFileSync(target, 'utf8');
const d = JSON.parse(raw);

const read = (p) => fs.readFileSync(p, 'utf8');
const writeLike = (p, data) => {
  const r = read(p);
  let txt;
  if (!r.includes('\n')) txt = JSON.stringify(data, null, 0);
  else if (r.startsWith('{\n  "')) txt = JSON.stringify(data, null, 2);
  else txt = JSON.stringify(data, null, 1);
  if (r.endsWith('\n')) txt += '\n';
  fs.writeFileSync(p, txt);
};

const qs = d.questions || [];
let maxn = 0;
for (const q of qs) {
  const m = /-q(\d+)$/.exec(String(q.id || ''));
  if (m) maxn = Math.max(maxn, parseInt(m[1], 10));
}
const lessonId = d.lesson || (qs[0] && String(qs[0].id).replace(/-q\d+$/, '')) || 'lesson';
const nextId = () => `${lessonId}-q${String(++maxn).padStart(2, '0')}`;

const FR = A.lang === 'fr';
const DIFF = FR ? { 1: 'très facile', 2: 'facile', 3: 'moyen', 4: 'difficile', 5: 'très difficile' } : { 1: 'سهل جدًا', 2: 'سهل', 3: 'متوسط', 4: 'صعب', 5: 'صعب جدًا' };
const TF_T = FR ? 'Vrai' : 'صح';
const TF_F = FR ? 'Faux' : 'غلط';
const added = { true_false: 0, fill: 0, open: 0 };
const newQs = [];
let i = 0;
for (const t of A.tf || []) {
  const diff = t.difficulty || [2, 3, 3, 4][i % 4];
  newQs.push({
    id: nextId(), type: 'true_false', difficulty: diff, difficulty_label: DIFF[diff], origin: 'book',
    question: t.statement, options: [TF_T, TF_F], correct_index: t.value ? 0 : 1,
    answer: t.value ? TF_T : TF_F,
    explanation: t.value ? (FR ? 'La phrase est conforme au texte de la leçon.' : 'الجملة مطابقة لنص شرح الدرس.') : (FR ? 'Phrase fausse — le correct : ' + t.fix : 'الجملة غلط — الصح: ' + t.fix),
    source_pages: t.page ? (FR ? 'page de la leçon ' + t.page : 'صفحة الدرس ' + t.page) : '', book_page: t.page || undefined, page_type: 'lesson'
  });
  added.true_false++; i++;
}
i = 0;
for (const f of A.fill || []) {
  const diff = f.difficulty || [3, 4, 4, 5][i % 4];
  const answers = f.answers && f.answers.length ? f.answers : [f.answer];
  newQs.push({
    id: nextId(), type: 'fill', difficulty: diff, difficulty_label: DIFF[diff], origin: 'book',
    question: f.question, options: [], answers, case_sensitive: false, answer: answers[0],
    explanation: FR ? 'Réponse tirée du texte de la leçon : ' + answers[0] + '.' : 'الإجابة من نص الدرس: ' + answers[0] + '.',
    source_pages: f.page ? (FR ? 'page de la leçon ' + f.page : 'صفحة الدرس ' + f.page) : '', book_page: f.page || undefined, page_type: 'lesson'
  });
  added.fill++; i++;
}
i = 0;
for (const o of A.open || []) {
  const diff = o.difficulty || [2, 3, 3, 4][i % 4];
  newQs.push({
    id: nextId(), type: 'open', difficulty: diff, difficulty_label: DIFF[diff], origin: 'book',
    question: o.q, options: [], correct_answer: o.a, answer: o.a, explanation: '',
    source_pages: o.p ? (FR ? 'page de la leçon ' + o.p : 'صفحة الدرس ' + o.p) : '', book_page: o.p || undefined, page_type: 'lesson',
    rubric: (o.r || []).map(c => (typeof c === 'string' ? { criterion: c, points: 1 } : c))
  });
  added.open++; i++;
}
for (const q of newQs) delete q.book_page;
for (const q of newQs) if (q.book_page === undefined) delete q.book_page;

const ids = new Set(qs.map(q => q.id));
for (const q of newQs) { if (ids.has(q.id)) { console.error('id مكرر: ' + q.id); process.exit(1); } ids.add(q.id); }

const out = { ...d, questions: qs.concat(newQs) };
console.log(`${target}: ${qs.length}→${out.questions.length} · +${added.true_false} صح/غلط · +${added.fill} أكمل · +${added.open} مقالي · امتحانات ${(d.exams || []).length} (ما اتلمستش)`);

// question_count في ملف الترم
const termFile = target.replace(/\/[^/]+\.json$/, '.json');
let t = null;
if (fs.existsSync(termFile)) {
  t = JSON.parse(read(termFile));
  const rel = target.replace(/^content\//, '');
  let found = false;
  for (const u of (t.term && t.term.units) || []) {
    for (const l of u.lessons || []) {
      if (l.file === rel) { l.question_count = out.questions.length; found = true; }
    }
  }
  if (!found) console.warn('⚠ الدرس مش موجود في ملف الترم: ' + rel);
}
if (dry) { console.log('(معاينة من غير كتابة)'); process.exit(0); }
writeLike(target, out);
if (t) writeLike(termFile, t);
console.log('اتكتب.');
