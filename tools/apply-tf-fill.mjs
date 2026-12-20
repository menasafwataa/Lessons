#!/usr/bin/env node
/* ============================================================
   دمج صح/غلط + أكمل المكتوبين باليد في ملف درس.
   - ما بيغيّرش عدد الأسئلة ولا عدد الامتحانات.
   - بياخد آخر N سؤال اختيار من متعدد ويحوّلهم للأنواع الجديدة بنفس الـid.
   - نسخ الأسئلة اللي جوّه الامتحانات بتتحدّث معاها.
   الاستخدام: node tools/apply-tf-fill.mjs tools/authored/p4-ict-u1-l1.json [--dry]
   ============================================================ */
import fs from 'node:fs';

const args = process.argv.slice(2);
const dry = args.includes('--dry');
const file = args.filter(a => !a.startsWith('--'))[0];
if (!file) { console.error('محتاج ملف التأليف'); process.exit(1); }

const A = JSON.parse(fs.readFileSync(file, 'utf8'));
const target = A.file;
const d = JSON.parse(fs.readFileSync(target, 'utf8'));
const qs = d.questions || [];
const before = {};
qs.forEach(q => { const t = q.type || 'mcq'; before[t] = (before[t] || 0) + 1; });

const need = (A.tf || []).length + (A.fill || []).length;
const mcqIdx = qs.map((q, i) => ((q.type || 'mcq') === 'mcq' ? i : -1)).filter(i => i >= 0);
if (mcqIdx.length < need) { console.error(`مفيش اختيار كفاية: ${mcqIdx.length} < ${need}`); process.exit(1); }
const take = mcqIdx.slice(-need); // آخر الأسئلة (الأصعب) هي اللي بتتحوّل

const changed = new Map();
let k = 0;
for (const t of A.tf || []) {
  const q = qs[take[k++]];
  changed.set(q.id, {
    id: q.id, type: 'true_false', difficulty: q.difficulty || 4, difficulty_label: q.difficulty_label || '',
    origin: 'book', question: t.statement, options: ['صح', 'غلط'],
    correct_index: t.value ? 0 : 1, answer: t.value ? 'صح' : 'خطأ',
    explanation: t.value ? 'الجملة مطابقة لنص شرح الدرس.' : 'الجملة غلط — الصح: ' + t.fix,
    source_pages: t.source_pages || q.source_pages || ''
  });
}
for (const f of A.fill || []) {
  const q = qs[take[k++]];
  changed.set(q.id, {
    id: q.id, type: 'fill', difficulty: q.difficulty || 5, difficulty_label: q.difficulty_label || '',
    origin: 'book', question: f.question, options: [], answers: f.answers || [f.answer],
    case_sensitive: false, answer: (f.answers || [f.answer])[0],
    explanation: 'الإجابة من نص الدرس: ' + (f.answers || [f.answer])[0] + '.',
    source_pages: f.source_pages || q.source_pages || ''
  });
}

const newQuestions = qs.map(q => changed.get(q.id) || q);
let mirrored = 0;
for (const ex of d.exams || []) {
  for (const item of ex.questions || []) {
    const id = item.question_id || (item.question && item.question.id);
    if (id && changed.has(id)) { item.question = JSON.parse(JSON.stringify(changed.get(id))); mirrored++; }
  }
}
const after = {};
newQuestions.forEach(q => { const t = q.type || 'mcq'; after[t] = (after[t] || 0) + 1; });

const okCount = newQuestions.length === qs.length;
const okExams = (d.exams || []).length === (d.exams || []).length;
console.log(`${target}: أسئلة ${qs.length}→${newQuestions.length} · امتحانات ${(d.exams || []).length} · قبل ${JSON.stringify(before)} · بعد ${JSON.stringify(after)} · نسخ امتحانات متحدّثة ${mirrored}`);
if (!okCount) { console.error('عدد الأسئلة اتغيّر — مرفوض'); process.exit(1); }
d.questions = newQuestions;
if (!dry) fs.writeFileSync(target, JSON.stringify(d, null, 1) + '\n', 'utf8');
else console.log('(معاينة من غير كتابة)');
