/* ============================================================
   جروب المدرس — أصغر سيرفر ممكن (Cloudflare Worker + KV)
   كل البيانات: كود الجروب، اسم مستعار للطالب، وأرقام تقدّمه. مفيش بيانات شخصية.

   المسارات:
   POST /group            {teacher}            → {code}
   POST /group/:code/progress {student, lessons, answers, accuracy, passed, mastered, weak}
   GET  /group/:code      → {code, students:[...], updatedAt}

   الحماية: كود من ٦ حروف، والكتابة بمفتاح كتابة (writeKey) بيرجع مرة واحدة مع الكود
   عشان المدرس يوزّعه على طلابه.
   ============================================================ */

const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type'
};

const json = (obj, status = 200) => new Response(JSON.stringify(obj), {
  status,
  headers: { 'Content-Type': 'application/json; charset=utf-8', ...CORS }
});

const CODE_ALPHABET = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789'; // بدون حروف بتتلخبط

function makeCode(n = 6) {
  let s = '';
  const buf = new Uint8Array(n);
  crypto.getRandomValues(buf);
  for (let i = 0; i < n; i++) s += CODE_ALPHABET[buf[i] % CODE_ALPHABET.length];
  return s;
}

function makeKey() {
  const buf = new Uint8Array(16);
  crypto.getRandomValues(buf);
  return Array.from(buf).map(b => b.toString(16).padStart(2, '0')).join('');
}

const num = (v, max = 1000000) => {
  const n = Number(v);
  return Number.isFinite(n) && n >= 0 ? Math.min(Math.round(n), max) : 0;
};

export default {
  async fetch(req, env) {
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });

    const url = new URL(req.url);
    const parts = url.pathname.split('/').filter(Boolean);

    try {
      // إنشاء جروب
      if (req.method === 'POST' && parts[0] === 'group' && parts.length === 1) {
        const body = await req.json().catch(() => ({}));
        const code = makeCode();
        const writeKey = makeKey();
        const rec = {
          code,
          teacher: String(body.teacher || '').slice(0, 40),
          writeKey,
          createdAt: Date.now(),
          updatedAt: Date.now(),
          students: []
        };
        await env.GROUPS.put('g:' + code, JSON.stringify(rec));
        return json({ code, writeKey });
      }

      // الطالب يبعت ملخص تقدّمه
      if (req.method === 'POST' && parts[0] === 'group' && parts[2] === 'progress') {
        const code = String(parts[1] || '').toUpperCase();
        const raw = await env.GROUPS.get('g:' + code);
        if (!raw) return json({ error: 'code_not_found' }, 404);
        const rec = JSON.parse(raw);
        const body = await req.json().catch(() => ({}));
        const key = String(body.writeKey || '');
        if (key !== rec.writeKey) return json({ error: 'bad_key' }, 403);

        const student = String(body.student || 'طالب').slice(0, 30);
        const row = {
          student,
          lessons: num(body.lessons),
          answers: num(body.answers),
          accuracy: num(body.accuracy, 100),
          passed: num(body.passed),
          mastered: num(body.mastered),
          weak: String(body.weak || '').slice(0, 60),
          at: Date.now()
        };
        rec.students = (rec.students || []).filter(s => s.student !== student);
        rec.students.push(row);
        rec.students.sort((a, b) => b.answers - a.answers);
        rec.students = rec.students.slice(0, 200);
        rec.updatedAt = Date.now();
        await env.GROUPS.put('g:' + code, JSON.stringify(rec));
        return json({ ok: true, count: rec.students.length });
      }

      // المدرس يشوف الجروب
      if (req.method === 'GET' && parts[0] === 'group' && parts[1]) {
        const code = String(parts[1]).toUpperCase();
        const raw = await env.GROUPS.get('g:' + code);
        if (!raw) return json({ error: 'code_not_found' }, 404);
        const rec = JSON.parse(raw);
        return json({
          code: rec.code,
          teacher: rec.teacher,
          updatedAt: rec.updatedAt,
          students: rec.students || []
        });
      }

      return json({ error: 'not_found' }, 404);
    } catch (e) {
      return json({ error: 'server_error' }, 500);
    }
  }
};
