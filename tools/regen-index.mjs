#!/usr/bin/env node
/* ============================================================
   إعادة حساب أرقام content/index.json من ملفات الترم نفسها.
   الاستخدام:  node tools/regen-index.mjs
   ليه؟ عشان الرئيسية تقول نفس الرقم اللي الطالب بيشوفه فعلًا:
   عدد الدروس الجاهزة وعدد الامتحانات والأسئلة.
   ============================================================ */
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(process.cwd(), 'content');
const INDEX = path.join(ROOT, 'index.json');

const idx = JSON.parse(fs.readFileSync(INDEX, 'utf8'));

function termStats(file) {
  const p = path.join(ROOT, file);
  if (!fs.existsSync(p)) return null;
  const d = JSON.parse(fs.readFileSync(p, 'utf8'));
  const units = (d.term && d.term.units) || d.units || [];
  let lessons = 0, ready = 0, questions = 0, exams = 0;
  for (const u of units) {
    for (const l of (u.lessons || [])) {
      lessons += 1;
      if (l.content_ready && l.file) {
        ready += 1;
        questions += l.question_count || 0;
        exams += l.exam_count || 0;
      }
    }
  }
  return { units: units.length, lessons, ready, questions, exams };
}

const zero = () => ({ units: 0, lessons: 0, ready: 0, questions: 0, exams: 0 });
const add = (a, b) => ({ units: a.units + b.units, lessons: a.lessons + b.lessons, ready: a.ready + b.ready, questions: a.questions + b.questions, exams: a.exams + b.exams });
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

let changed = 0;
for (const country of idx.countries || []) {
  for (const grade of country.grades || []) {
    let gtot = zero();
    for (const sub of grade.subjects || []) {
      let stot = zero();
      for (const t of sub.terms || []) {
        if (!t.file) continue;
        const ts = termStats(t.file);
        if (!ts) continue;
        if (!same(t.stats || {}, ts)) { t.stats = ts; changed += 1; }
        stot = add(stot, ts);
      }
      if (!same(sub.stats || {}, stot)) { sub.stats = stot; changed += 1; }
      gtot = add(gtot, stot);
    }
    if (!same(grade.stats || {}, gtot)) { grade.stats = gtot; changed += 1; }
  }
}

idx.generated_at = new Date().toISOString().slice(0, 10);
fs.writeFileSync(INDEX, JSON.stringify(idx, null, 1) + '\n', 'utf8');

const totals = (idx.countries || []).flatMap(c => c.grades || []).map(g => g.stats || zero());
console.log('اتحدّث', changed, 'سجل في index.json');
console.log('الإجمالي:', totals.map(t => t.ready + ' درس / ' + t.exams + ' امتحان').join(' · '));
