/* فحص ملف المحتوى: بيتأكد إن الشجرة كاملة وإن كل سؤال وامتحان سليم */
import fs from 'node:fs';

const file = new URL('../content/lessons-content.json', import.meta.url);
const data = JSON.parse(fs.readFileSync(file, 'utf8'));
const errors = [];
const warns = [];
const err = (m) => errors.push(m);

const lessonsSeen = new Set();
const qSeen = new Set();
let lessons = 0, readyLessons = 0, questions = 0, exams = 0, locked = 0;

const countries = data.countries || (data.grades ? [{ id: 'eg', name: 'مصر', grades: data.grades }] : []);
if (!Array.isArray(countries) || !countries.length) err('الملف مفيهوش دول');

countries.forEach((country) => {
  if (!country.id || !country.name) err('دولة من غير id أو اسم');
  (country.grades || []).forEach((g) => {
  if (!g.name) err('صف من غير اسم');
  (g.subjects || []).forEach((s) => {
    if (!s.name) err('مادة من غير اسم في ' + g.name);
    (s.terms || []).forEach((t) => {
      if (!t.units || !t.units.length) err('ترم من غير وحدات: ' + (t.name || t.id));
      (t.units || []).forEach((u) => {
        if (!u.lessons || !u.lessons.length) err('وحدة من غير دروس: ' + (u.title || u.id));
        (u.lessons || []).forEach((l) => {
          lessons++;
          if (!l.id) err('درس من غير id: ' + l.title);
          if (lessonsSeen.has(l.id)) err('درس مكرر: ' + l.id);
          lessonsSeen.add(l.id);
          if (!l.title) err('درس من غير عنوان: ' + l.id);
          if (typeof l.page_book !== 'number') warns.push('درس من غير رقم صفحة: ' + l.title);

          if (!l.content_ready) {
            locked++;
            if ((l.questions || []).length || (l.exams || []).length) warns.push('درس مش جاهز وفيه أسئلة: ' + l.title);
            return;
          }

          readyLessons++;
          const bank = l.questions || [];
          if (!bank.length) err('درس جاهز من غير أسئلة: ' + l.title);
          questions += bank.length;

          bank.forEach((q) => {
            if (!q.id) err('سؤال من غير id في ' + l.title);
            if (qSeen.has(q.id)) err('سؤال مكرر: ' + q.id);
            qSeen.add(q.id);
            if (!q.question) err('سؤال من غير نص: ' + q.id);
            if (!Array.isArray(q.options) || q.options.length !== 4) err('سؤال مش ٤ اختيارات: ' + q.id);
            if (typeof q.correct_index !== 'number' || q.correct_index < 0 || q.correct_index > 3) err('correct_index غلط: ' + q.id);
            if (q.answer !== q.options[q.correct_index]) err('answer مش مطابق للاختيار الصح: ' + q.id);
            if (!q.explanation) err('سؤال من غير شرح: ' + q.id);
            if (!Array.isArray(q.wrong_options) || q.wrong_options.length !== 3) err('سؤال مش ٣ أسباب للاختيارات الغلط: ' + q.id);
            if (q.difficulty < 1 || q.difficulty > 5) err('صعوبة غلط: ' + q.id);
          });

          const ex = l.exams || [];
          if (ex.length !== 5) err('عدد الامتحانات ' + ex.length + ' بدل ٥: ' + l.title);
          exams += ex.length;
          const levels = ex.map((e) => e.level).sort((a, b) => a - b);
          if (JSON.stringify(levels) !== JSON.stringify([1, 2, 3, 4, 5])) err('مستويات الامتحانات مش ١..٥: ' + l.title);
          let prevPass = 0;
          ex.slice().sort((a, b) => a.level - b.level).forEach((e) => {
            const sum = (e.questions || []).reduce((n, it) => n + (it.score || 0), 0);
            if (sum !== (e.total_score || 100)) err('مجموع درجات الامتحان ' + sum + ' ≠ ' + e.total_score + ': ' + e.id);
            if (typeof e.pass_score !== 'number') err('امتحان من غير درجة نجاح: ' + e.id);
            if (e.pass_percentage < prevPass) err('نسبة النجاح مش متصاعدة: ' + e.id);
            prevPass = e.pass_percentage;
            (e.questions || []).forEach((it) => {
              if (!it.question || !it.question.question) err('سؤال جوه الامتحان ناقص: ' + e.id);
              if (!bank.some((b) => b.id === it.question_id)) err('سؤال الامتحان مش في البنك: ' + it.question_id);
            });
          });
        });
      });
    });
  });
});
});

console.log('الدول: ' + countries.length + ' · الصفوف: ' + countries.reduce((n, c) => n + (c.grades || []).length, 0) + ' · الدروس: ' + lessons + ' (جاهز ' + readyLessons + ' · مقفول ' + locked + ')');
console.log('الأسئلة: ' + questions + ' · الامتحانات: ' + exams);
countries.forEach((c) => console.log('  - ' + c.name + ': ' + (c.grades || []).length + ' صف'));
if (warns.length) console.log('\nتنبيهات (' + warns.length + '):\n - ' + warns.slice(0, 8).join('\n - '));
if (errors.length) {
  console.log('\nأخطاء (' + errors.length + '):\n - ' + errors.join('\n - '));
  process.exit(1);
}
console.log('\n✓ ملف المحتوى سليم');
