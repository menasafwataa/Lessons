/* اختبار محلي للـWorker من غير Cloudflare ومن غير توكن.
   بيشغّل نفس الكود بـ KV مزيّف في الذاكرة.  node server/teacher-group/test.mjs  */
import worker from './worker.js';

const store = new Map();
const KV = {
  async get(k) { return store.has(k) ? store.get(k) : null; },
  async put(k, v) { store.set(k, v); },
  async delete(k) { store.delete(k); }
};
const env = { GROUPS: KV };
const base = 'https://x.workers.dev';

let pass = 0, fail = 0;
const ok = (name, cond, extra = '') => {
  if (cond) { pass++; console.log('PASS  ' + name); }
  else { fail++; console.log('FAIL  ' + name + (extra ? '  -> ' + extra : '')); }
};
const call = (method, path, body, e = env) => {
  const init = { method, headers: { 'Content-Type': 'application/json' } };
  if (body !== undefined) init.body = typeof body === 'string' ? body : JSON.stringify(body);
  return worker.fetch(new Request(base + path, init), e);
};

// 1) preflight
let r = await call('OPTIONS', '/group');
ok('OPTIONS /group -> 204 + CORS', r.status === 204 && r.headers.get('Access-Control-Allow-Origin') === '*');

// 2) إنشاء جروب
r = await call('POST', '/group', { teacher: 'أ. محمد' });
let j = await r.json();
ok('POST /group -> 200 مع كود ومفتاح', r.status === 200 && /^[A-HJ-NP-Z2-9]{6}$/.test(j.code) && /^[0-9a-f]{32}$/.test(j.writeKey), JSON.stringify(j));
const code = j.code, writeKey = j.writeKey;
ok('الكود متخزّن في KV', store.has('g:' + code));

// 3) إرسال تقدّم
r = await call('POST', `/group/${code}/progress`, { writeKey, student: 'سارة', lessons: 12, answers: 300, accuracy: 82, passed: 4, mastered: 40, weak: 'الرياضيات' });
j = await r.json();
ok('POST progress بمفتاح صح -> ok', r.status === 200 && j.ok === true && j.count === 1, JSON.stringify(j));

// 4) نفس الطالب تاني = بيحدّث مش بيتكرر
await call('POST', `/group/${code}/progress`, { writeKey, student: 'سارة', answers: 350 });
j = await (await call('GET', `/group/${code}`)).json();
ok('نفس الطالب بيتحدّث (count=1)', j.students.length === 1, JSON.stringify(j.students));
ok('الترتيب بالأكثر أسئلة + القيم اتحدّثت', j.students[0].answers === 350);

// 5) طالب تاني + الترتيب
await call('POST', `/group/${code}/progress`, { writeKey, student: 'علي', answers: 500 });
j = await (await call('GET', `/group/${code}`)).json();
ok('طالبين والترتيب بالأكثر أسئلة', j.students.length === 2 && j.students[0].student === 'علي', JSON.stringify(j.students.map(s => s.student)));

// 6) مفتاح غلط
r = await call('POST', `/group/${code}/progress`, { writeKey: 'bad', student: 'x' });
ok('مفتاح غلط -> 403 bad_key', r.status === 403 && (await r.json()).error === 'bad_key');

// 7) كود مش موجود
r = await call('POST', '/group/ZZZZZZ/progress', { writeKey, student: 'x' });
ok('كود مش موجود -> 404 code_not_found', r.status === 404 && (await r.json()).error === 'code_not_found');
r = await call('GET', '/group/ZZZZZZ');
ok('GET كود مش موجود -> 404', r.status === 404);

// 8) الكود بحروف صغيرة
r = await call('POST', `/group/${code.toLowerCase()}/progress`, { writeKey, student: 'منى', answers: 10 });
ok('الكود بحروف صغيرة بيشتغل', r.status === 200);

// 9) JSON بايظ ما بيكسرش
r = await call('POST', '/group', '{not json');
ok('JSON بايظ عند إنشاء جروب -> لسه 200', r.status === 200);
r = await call('POST', `/group/${code}/progress`, '{oops');
ok('JSON بايظ عند التقدّم -> 403 (مفتاح فاضي)', r.status === 403);

// 10) أرقام غلط / ضخمة / سالبة
await call('POST', `/group/${code}/progress`, { writeKey, student: 'أرقام', lessons: -5, answers: 1e12, accuracy: 999, passed: 'abc', mastered: null });
j = await (await call('GET', `/group/${code}`)).json();
const row = j.students.find(s => s.student === 'أرقام');
ok('أرقام غلط بتتحوّل لأصفار/حد أقصى', row && row.lessons === 0 && row.answers === 1000000 && row.accuracy === 100 && row.passed === 0, JSON.stringify(row));

// 11) قص الاسم والضعف
await call('POST', `/group/${code}/progress`, { writeKey, student: 'ط'.repeat(50), weak: 'و'.repeat(200) });
j = await (await call('GET', `/group/${code}`)).json();
const longRow = j.students.find(s => s.student.length === 30);
ok('اسم الطالب اتقص لـ30', longRow && longRow.student.length === 30);
ok('اسم المادة الضعيفة اتقص لـ60', longRow && longRow.weak.length === 60);

// 12) ما فيش تسريب للمفتاح ولا بيانات شخصية في القراءة
const raw = JSON.stringify(await (await call('GET', `/group/${code}`)).json());
ok('GET ما بيرجّعش writeKey', !raw.includes(writeKey));
ok('مفيش أي حقول إيميل/تليفون/IP في الرد', !/@|phone|email|ip/i.test(raw));

// 13) سقف 200 طالب
for (let i = 0; i < 205; i++) {
  store.set('g:' + code, JSON.stringify({ ...JSON.parse(store.get('g:' + code)), students: JSON.parse(store.get('g:' + code)).students }));
  await call('POST', `/group/${code}/progress`, { writeKey, student: 'طالب' + i, answers: i });
}
j = await (await call('GET', `/group/${code}`)).json();
ok('سقف 200 طالب', j.students.length === 200, 'count=' + j.students.length);

// 14) KV مش مربوط
r = await call('POST', '/group', { teacher: 'x' }, {});
ok('KV مش مربوط -> 500 server_error (مش انهيار)', r.status === 500 && (await r.json()).error === 'server_error');

// 15) مسار غريب
r = await call('GET', '/whatever');
ok('مسار غريب -> 404 not_found', r.status === 404 && (await r.json()).error === 'not_found');

// 16) التطبيق أوفلاين: السيرفر وقع => الطلب بيرمي error عادي (fetch reject) مش بيعلّق
ok('الكود مستقل: مفيش استدعاء خارجي جوه الـworker', !/fetch\s*\(/.test((await import('node:fs')).readFileSync(new URL('./worker.js', import.meta.url), 'utf8').replace(/async fetch\(req, env\)/, '')));

console.log('\n== النتيجة: نجح ' + pass + ' · فشل ' + fail);
process.exit(fail ? 1 : 0);
