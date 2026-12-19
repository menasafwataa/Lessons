#!/usr/bin/env node
/* ============================================================
   إعادة حساب أرقام content/index.json من ملفات الترم نفسها.
   الاستخدام:  node tools/regen-index.mjs

   - عدد الدروس الجاهزة والأسئلة والامتحانات بيتحسب من ملفات الدروس نفسها،
     مش من أرقام مكتوبة بالإيد. لو lesson فيه file ومفيهوش question_count
     أو exam_count، الأداة بتفتح ملف الدرس وتعدّهم.
   - بتحذّر من الدروس اللي ليها file ومش متعلّم عليها content_ready
     (دي دروس موجودة على السيرفر بس مش بتظهر للطالب).
   ============================================================ */
import fs from 'node:fs';
import path from 'node:path';

const ROOT = path.resolve(process.cwd(), 'content');
const INDEX = path.join(ROOT, 'index.json');
const idx = JSON.parse(fs.readFileSync(INDEX, 'utf8'));

const cache = new Map();

function extraFileOf(file) {
  return String(file).replace(/\.json$/, '-extra.json');
}

function lessonCounts(file) {
  const p = path.join(ROOT, file);
  if (!fs.existsSync(p)) return null;
  if (cache.has(p)) return cache.get(p);
  let out = null;
  try {
    const d = JSON.parse(fs.readFileSync(p, 'utf8'));
    out = {
      questions: Array.isArray(d.questions) ? d.questions.length : 0,
      exams: Array.isArray(d.exams) ? d.exams.length : 0
    };
  } catch (e) {
    out = null;
  }
  cache.set(p, out);
  return out;
}

function termStats(file) {
  const p = path.join(ROOT, file);
  if (!fs.existsSync(p)) return { stats: null, warn: [`ملف الترم مش موجود: ${file}`] };
  const d = JSON.parse(fs.readFileSync(p, 'utf8'));
  const units = (d.term && d.term.units) || d.units || [];
  const stats = { units: units.length, lessons: 0, ready: 0, questions: 0, exams: 0 };
  const warn = [];
  for (const u of units) {
    for (const l of (u.lessons || [])) {
      stats.lessons += 1;
      if (!l.file) continue;
      const lessonPath = path.join(ROOT, 'content', l.file);
      const lessonExists = fs.existsSync(lessonPath);
      if (lessonExists && !l.content_ready) {
        // ملف الدرس موجود ومش متعلّم جاهز = شغل خلص وضاع من الموقع. ده خطأ مش تحذير.
        errors.push(`درس ملفه موجود ومش متعلّم جاهز: ${l.file}`);
        continue;
      }
      if (!lessonExists) {
        // مدخل في الفهرس لسه من غير ملف = درس لسه ما اتكتبش (مش خطأ)
        if (l.content_ready) errors.push(`درس متعلّم جاهز وملفه مش موجود: ${l.file}`);
        else warn.push(`درس لسه من غير ملف: ${l.file}`);
        continue;
      }
      if (!l.content_ready) {
        warn.push(`درس فيه ملف بس مش متعلّم جاهز: ${l.file}`);
        continue;
      }
      stats.ready += 1;
      // الأرقام من ملف الدرس نفسه (مش من عدّادات term1.json) — عشان مايتحسبوش مرتين
      let q = 0;
      let e = 0;
      const c = lessonCounts(l.file);
      if (c) {
        q = c.questions;
        e = c.exams;
      } else {
        warn.push(`مش قادر أقرا ملف الدرس: ${l.file}`);
      }
      stats.questions += q || 0;
      stats.exams += e || 0;

      // ملف أسئلة إضافي جنب ملف الدرس؟ نضيف عدده كمان
      const extraPath = path.join(ROOT, extraFileOf(l.file));
      if (fs.existsSync(extraPath)) {
        try {
          const ex = JSON.parse(fs.readFileSync(extraPath, 'utf8'));
          const xq = Array.isArray(ex.questions) ? ex.questions.length : 0;
          const xe = Array.isArray(ex.exams) ? ex.exams.length : 0;
          // الأسئلة الإضافية بتتحسب في مجموع الأسئلة، لكن الامتحانات الإضافية
          // مش مستويات — بتتحسب في عدّاد لوحده عشان «امتحان على مستويات» يفضل صح.
          stats.questions += xq;
          stats.extraExams = (stats.extraExams || 0) + xe;
          stats.extraLessons = (stats.extraLessons || 0) + 1;
        } catch (e2) {
          warn.push(`ملف إضافي مش مقروء: ${extraFileOf(l.file)}`);
        }
      }
    }
  }
  return { stats, warn };
}

const zero = () => ({ units: 0, lessons: 0, ready: 0, questions: 0, exams: 0 });
const add = (a, b) => ({
  units: a.units + b.units,
  lessons: a.lessons + b.lessons,
  ready: a.ready + b.ready,
  questions: a.questions + b.questions,
  exams: a.exams + b.exams,
  extraExams: (a.extraExams || 0) + (b.extraExams || 0),
  extraLessons: (a.extraLessons || 0) + (b.extraLessons || 0)
});
const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);

let changed = 0;
const warnings = [];
const errors = [];

for (const country of idx.countries || []) {
  for (const grade of country.grades || []) {
    let gtot = zero();
    for (const sub of grade.subjects || []) {
      let stot = zero();
      for (const t of sub.terms || []) {
        if (!t.file) continue;
        const { stats, warn } = termStats(t.file);
        warn.forEach(w => warnings.push(`${sub.id}: ${w}`));
        if (!stats) continue;
        if (!same(t.stats || {}, stats)) { t.stats = stats; changed += 1; }
        stot = add(stot, stats);
      }
      if (!same(sub.stats || {}, stot)) { sub.stats = stot; changed += 1; }
      gtot = add(gtot, stot);
    }
    if (!same(grade.stats || {}, gtot)) { grade.stats = gtot; changed += 1; }
  }
}

idx.generated_at = new Date().toISOString().slice(0, 10);
fs.writeFileSync(INDEX, JSON.stringify(idx, null, 1) + '\n', 'utf8');

console.log('اتحدّث', changed, 'سجل في index.json');
for (const country of idx.countries || []) {
  for (const grade of country.grades || []) {
    const s = grade.stats || zero();
    console.log(`${grade.name}: ${s.ready} درس جاهز · ${s.questions} سؤال · ${s.exams} امتحان`);
  }
}
if (errors.length) {
  console.log('\nأخطاء (' + errors.length + '):');
  errors.slice(0, 40).forEach(e => console.log('  ! ' + e));
  if (errors.length > 40) console.log('  … و' + (errors.length - 40) + ' كمان');
}
if (warnings.length) {
  console.log('\nتحذيرات (' + warnings.length + '):');
  warnings.slice(0, 40).forEach(w => console.log('  -', w));
  if (warnings.length > 40) console.log('  … و' + (warnings.length - 40) + ' كمان');
}
if (errors.length) process.exitCode = 1;
