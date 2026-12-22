#!/usr/bin/env node
/* ============================================================
   تنويع أنواع الأسئلة في ملف درس واحد أو أكثر.
   الاستخدام:
     node tools/mix-question-types.mjs content/eg/p5/ict/term1/u1-l1.json
     node tools/mix-question-types.mjs --dir content/eg/p5/ict/term1
     node tools/mix-question-types.mjs --dir ... --dry     (يعرض من غير كتابة)

   التوزيع المستهدف لكل درس ٦٠ سؤال: 40 اختيار · 8 صح/غلط · 7 أكمل · 5 مقالي.
   - صح/غلط: نفس جملة السؤال بعد ما «......» تتحط مكانها الإجابة الصح (جملة صح)
     أو خيار غلط (جملة خطأ — كلمة واحدة بس اتغيّرت).
   - أكمل: نفس الجملة بدون خيارات + كل الصيغ المعقولة للإجابة.
   - مقالي: من عناوين شرح الدرس نفسه (مفيش تأليف من برّه الكتاب) + الإجابة النموذجية
     من نص الشرح.
   - نسخ الاختيار وصح/غلط وأكمل داخل الامتحانات بتتحدّث معاهم؛ المقال بيبقى في البنك فقط.
   - عدد الأسئلة والامتحانات ودرجات الامتحانات ما بتتغيّرش.
   ============================================================ */
import fs from 'node:fs';
import path from 'node:path';

// صح/غلط وأكمل بيتكتبوا باليد (tools/apply-tf-fill.mjs) — الأداة دي بتعمل المقالي بس.
// نسبة المقالي ٨٪ من إجمالي أسئلة الدرس (٦٠ → ٥ · ١٢٠ → ١٠).
const openFor = (total) => Math.max(1, Math.round(total * 0.08));

const args = process.argv.slice(2);
const dry = args.includes('--dry');
const dirIdx = args.indexOf('--dir');
let files = args.filter(a => !a.startsWith('--') && (dirIdx < 0 || args[args.indexOf(a) - 1] !== '--dir'));
if (dirIdx >= 0) {
  const dir = args[dirIdx + 1];
  files = fs.readdirSync(dir).filter(f => /^u\d+-l\d+\.json$/.test(f)).map(f => path.join(dir, f));
}
if (!files.length) { console.error('مفيش ملفات. استخدم --dir <مجلد> أو مسار ملف.'); process.exit(1); }

const DOTS = /\.{3,}|…{2,}/;

function stripDiacritics(s) {
  return String(s).replace(/[\u064B-\u0652\u0670\u0640]/g, '');
}

// كل الصيغ المعقولة للإجابة: بالنص زي ما هو، من غير الأقواس اللاتينية، بالهمزة وبدونها،
// وباللاتيني لوحده، ومن غير «ال» التعريف
function answerVariants(ans) {
  const out = new Set();
  const add = (v) => {
    const t = stripDiacritics(String(v || '')).replace(/\s+/g, ' ').trim();
    if (t && t.length <= 80) out.add(t);
  };
  add(ans);
  const noParen = String(ans).replace(/\([^)]*\)/g, ' ').replace(/\s+/g, ' ').trim();
  add(noParen);
  const latin = (String(ans).match(/\(([A-Za-z0-9 .\-]+)\)/) || [])[1];
  if (latin) add(latin);
  [ans, noParen].forEach(v => {
    add(v.replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه'));
    add(String(v).replace(/^ال/, ''));
    add(String(v).replace(/^ال/, '').replace(/[أإآ]/g, 'ا').replace(/ى/g, 'ي').replace(/ة/g, 'ه'));
  });
  return Array.from(out);
}

function pickSections(lesson, n) {
  const secs = (lesson.explanation || []).filter(s => s && s.heading && (s.body || []).length);
  const out = [];
  for (const s of secs) {
    if (out.length >= n) break;
    if (/تدريبات|خلاصة|هنعمل|النهاردة|ماذا نتعلم|مقدمة|أهداف/.test(s.heading)) continue;
    out.push(s);
  }
  return out;
}

function mixLesson(file) {
  const d = JSON.parse(fs.readFileSync(file, 'utf8'));
  const qs = d.questions || [];
  const existingOpen = qs.filter(q => ['open', 'essay', 'written'].includes(String(q.type || '').toLowerCase())).length;
  // نسبة المقال ٨٪ من عدد الأسئلة، مع الحفاظ على المقال الموجود وعدم تحويل الأنواع اليدوية.
  const MIX = { mcq: qs.length - openFor(qs.length), tf: 0, fill: 0, open: Math.max(0, openFor(qs.length) - existingOpen) };
  // حماية: لو الدرس فيه صح/غلط أو أكمل متألّفين باليد، الأداة ما تلمسهمش (كانت بترجّعهم اختيار)
  const handMade = qs.filter(q => {
    const t = String(q.type || 'mcq').toLowerCase();
    return t !== 'mcq' && t !== 'open' && t !== 'essay' && t !== 'written';
  }).length;
  if (handMade && !args.includes('--force')) {
    return { file, skipped: `فيه ${handMade} سؤال صح/غلط أو أكمل متألّف باليد — مش هلمسهم` };
  }
  if (qs.length < MIX.mcq + MIX.tf + MIX.fill + MIX.open) {
    return { file, skipped: `أسئلة قليلة (${qs.length})` };
  }
  const before = { mcq: 0, true_false: 0, fill: 0, open: 0 };
  qs.forEach(q => { before[q.type || 'mcq'] = (before[q.type || 'mcq'] || 0) + 1; });

  const used = new Set();
  const changed = new Map(); // id -> new question object

  // 1) صح/غلط
  const tfCandidates = qs.filter(q => DOTS.test(q.question || '')
    && String(q.answer || '').length <= 45
    && Array.isArray(q.wrong_options) && q.wrong_options.length);
  let tfCount = 0;
  for (const q of tfCandidates) {
    if (tfCount >= MIX.tf) break;
    if (used.has(q.id)) continue;
    const isTrue = tfCount % 2 === 0; // 4 صح و4 خطأ
    const wrong = q.wrong_options[0];
    const fillText = isTrue ? q.answer : (wrong && wrong.option_text);
    if (!fillText) continue;
    let statement = String(q.question).replace(DOTS, String(fillText)).replace(/\s+/g, ' ').trim();
    if (!/[.!؟]$/.test(statement)) statement += '.';
    const expl = isTrue
      ? (q.explanation || `الجملة صح: ${q.answer}.`)
      : `الجملة غلط — الصح: ${q.answer}.` + (q.explanation ? ' ' + q.explanation : '');
    changed.set(q.id, {
      id: q.id,
      type: 'true_false',
      difficulty: q.difficulty || 1,
      difficulty_label: q.difficulty_label || '',
      origin: q.origin || 'book',
      question: statement,
      options: ['صح', 'غلط'],
      correct_index: isTrue ? 0 : 1,
      answer: isTrue ? 'صح' : 'خطأ',
      explanation: expl,
      source_pages: q.source_pages || ''
    });
    used.add(q.id);
    tfCount += 1;
  }

  // 2) أكمل
  let fillCount = 0;
  for (const q of qs) {
    if (fillCount >= MIX.fill) break;
    if (used.has(q.id) || !DOTS.test(q.question || '')) continue;
    const variants = answerVariants(q.answer);
    if (!variants.length) continue;
    changed.set(q.id, {
      id: q.id,
      type: 'fill',
      difficulty: q.difficulty || 1,
      difficulty_label: q.difficulty_label || '',
      origin: q.origin || 'book',
      question: q.question,
      options: [],
      answers: variants,
      case_sensitive: false,
      answer: stripDiacritics(String(q.answer)).trim(),
      explanation: q.explanation || '',
      source_pages: q.source_pages || ''
    });
    used.add(q.id);
    fillCount += 1;
  }

  // 3) مقالي — من عناوين شرح الدرس
  const secs = pickSections(d, MIX.open);
  const openTargets = qs.filter(q => !used.has(q.id) && ['mcq', ''].includes(String(q.type || 'mcq').toLowerCase()));
  // لو الأقسام أقل من عدد المقالي المطلوب، بنسأل على نفس القسم بصيغة تانية
  const PROMPTS = [
    (h) => `اشرح «${h}» بأسلوبك في حدود ٤-٦ سطور، واذكر مثالًا من الدرس.`,
    (h) => `لخّص «${h}» في سطرين بكلامك، من غير نقل من الدرس.`,
    (h) => `اذكر مثالًا من الدرس على «${h}»، وفسّر ليه هو مثال مناسب.`
  ];
  let openCount = 0;
  const plan = [];
  for (let round = 0; round < PROMPTS.length && plan.length < MIX.open; round++) {
    for (const sec of secs) { if (plan.length < MIX.open) plan.push({ sec: sec, prompt: PROMPTS[round] }); }
  }
  for (let i = 0; i < plan.length && openCount < MIX.open && openTargets.length; i++) {
    const s = plan[i].sec;
    const q = openTargets.shift();
    if (!q) break;
    const body = (s.body || []).filter(Boolean);
    const model = body.slice(0, 2).join(' ').replace(/\s+/g, ' ').trim().slice(0, 600);
    const rubric = body.slice(0, 2).filter(Boolean).map(function (criterion) {
      return { criterion: String(criterion).trim(), points: 1 };
    });
    if (!model || !rubric.length) continue;
    changed.set(q.id, {
      id: q.id,
      type: 'open',
      difficulty: q.difficulty || 2,
      difficulty_label: q.difficulty_label || '',
      origin: q.origin || 'book',
      question: plan[i].prompt(s.heading),
      options: [],
      correct_answer: model,
      answer: model,
      rubric: rubric,
      explanation: '',
      source_pages: q.source_pages || (s.page ? `صفحة الكتاب ${s.page}` : '')
    });
    used.add(q.id);
    openCount += 1;
  }

  // 4) الباقي يحتفظ بنوعه كما هو.
  const newQuestions = qs.map(q => {
    if (changed.has(q.id)) return changed.get(q.id);
    return Object.assign({}, q);
  });

  // 5) نسخ الامتحانات
  let mirrored = 0;
  for (const ex of d.exams || []) {
    for (const item of ex.questions || []) {
      const id = item.question_id || (item.question && item.question.id);
      if (id && changed.has(id) && changed.get(id).type !== 'open') {
        item.question = JSON.parse(JSON.stringify(changed.get(id)));
        mirrored += 1;
      }
    }
  }

  const after = { mcq: 0, true_false: 0, fill: 0, open: 0 };
  newQuestions.forEach(q => { after[q.type || 'mcq'] = (after[q.type || 'mcq'] || 0) + 1; });

  if (!dry) {
    d.questions = newQuestions;
    fs.writeFileSync(file, JSON.stringify(d, null, 1) + '\n', 'utf8');
  }
  return { file, before, after, mirrored, total: newQuestions.length, exams: (d.exams || []).length };
}

let ok = 0;
for (const f of files) {
  try {
    const r = mixLesson(f);
    if (r.skipped) { console.log(`${f}: ${r.skipped}`); continue; }
    console.log(`${path.basename(f)}: ${r.total} سؤال · ${r.exams} امتحان · قبل ${JSON.stringify(r.before)} · بعد ${JSON.stringify(r.after)} · نسخ امتحانات متحدّثة ${r.mirrored}`);
    ok += 1;
  } catch (e) {
    console.error(`${f}: ${e.message}`);
  }
}
console.log(`${dry ? '(معاينة من غير كتابة) ' : ''}اتعمل ${ok} ملف`);
