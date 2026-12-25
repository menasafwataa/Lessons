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

      // عدّاد الاستخدام: عدّ واحد لكل فتح. مفيش أي بيانات عن الطالب.
      // حد ٥٠ فتحة لكل IP في اليوم — بنخزن hash(IP + اليوم + سر) بس،
      // مفيش IP خام ولا user agent ولا referrer ولا أي معرّف دائم.
      if (req.method === 'POST' && parts[0] === 'hit' && parts.length === 1) {
        const day = new Date().toISOString().slice(0, 10);
        const ip = req.headers.get('CF-Connecting-IP') || '';
        const salt = env.HIT_SALT || 'lessons-static-salt';
        const data = new TextEncoder().encode(ip + '|' + day + '|' + salt);
        const digest = await crypto.subtle.digest('SHA-256', data);
        const id = Array.from(new Uint8Array(digest)).slice(0, 12)
          .map(b => b.toString(16).padStart(2, '0')).join('');
        const rk = 'rl:' + day + ':' + id;
        const seen = Number(await env.GROUPS.get(rk)) || 0;
        if (seen >= 50) return json({ ok: true });   // فوق الحد: رد عادي من غير زيادة
        await env.GROUPS.put(rk, String(seen + 1), { expirationTtl: 172800 });
        const k = 'hit:' + day;
        const cur = Number(await env.GROUPS.get(k)) || 0;
        await env.GROUPS.put(k, String(cur + 1));
        return json({ ok: true });
      }

      // قراءة العدّادات (محمية بمفتاح الإحصاء)
      if (req.method === 'GET' && parts[0] === 'hits') {
        const key = url.searchParams.get('key') || '';
        if (!env.STATS_KEY || key !== env.STATS_KEY) return json({ error: 'forbidden' }, 403);
        const out = {};
        let cursor;
        do {
          const page = await env.GROUPS.list({ prefix: 'hit:', cursor });
          for (const k of page.keys) {
            if (!k.name.startsWith('hit:')) continue;   // مش عدّاد فتحات (مثلاً مفتاح حد المعدّل)
            out[k.name.slice(4)] = Number(await env.GROUPS.get(k.name)) || 0;
          }
          cursor = page.cursor;
        } while (cursor);
        return json({ hits: out });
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

      // ===== عدّاد الأجهزة =====
      // أرقام الجهاز بس: النسخة، الموبايل، إصدار أندرويد، مصدر التثبيت، عدد الفتحات،
      // أول وآخر فتح، عدد الامتحانات. مفيش اسم ولا رقم ولا أي محتوى شخصي.
      // البلد/المدينة بيتحسبوا هنا من الشبكة (request.cf) — مش GPS.
      if (parts[0] === 'stats' && req.method === 'POST') {
        const body = await req.json().catch(() => ({}));
        const device = String(body.device || '').replace(/[^a-f0-9]/gi, '').slice(0, 40);
        if (!device) return json({ error: 'no_device' }, 400);
        const cf = req.cf || {};
        const row = {
          device,
          version: String(body.version || '').slice(0, 20),
          model: String(body.model || '').slice(0, 60),
          android: String(body.android || '').slice(0, 40),
          installer: String(body.installer || '').slice(0, 60),
          opens: num(body.opens),
          first: num(body.first, 4000000000000),
          last: num(body.last, 4000000000000),
          exams: num(body.exams),
          tookExam: !!body.tookExam,
          paid: !!body.paid,
          country: String(cf.country || ''),
          city: String(cf.city || ''),
          at: Date.now()
        };
        const prev = await env.GROUPS.get('s:' + device);
        if (prev) {
          try {
            const p0 = JSON.parse(prev);
            if (p0 && p0.first && row.first) row.first = Math.min(p0.first, row.first);
            if (p0 && p0.at) row.firstSeen = p0.firstSeen || p0.at;
          } catch (e) { }
        }
        if (!row.firstSeen) row.firstSeen = Date.now();
        await env.GROUPS.put('s:' + device, JSON.stringify(row));
        return json({ ok: true });
      }

      if (parts[0] === 'stats' && req.method === 'GET') {
        const key = url.searchParams.get('key') || '';
        if (!env.STATS_KEY || key !== env.STATS_KEY) return json({ error: 'forbidden' }, 403);
        const out = [];
        let cursor = undefined;
        do {
          const page = await env.GROUPS.list({ prefix: 's:', cursor });
          for (const k of page.keys) {
            const v = await env.GROUPS.get(k.name);
            if (v) { try { out.push(JSON.parse(v)); } catch (e) { } }
          }
          cursor = page.list_complete ? undefined : page.cursor;
        } while (cursor && out.length < 5000);
        const byVersion = {}, byCountry = {};
        let opens = 0, exams = 0, tookExam = 0;
        out.forEach(r => {
          byVersion[r.version || '?'] = (byVersion[r.version || '?'] || 0) + 1;
          byCountry[r.country || '?'] = (byCountry[r.country || '?'] || 0) + 1;
          opens += r.opens || 0;
          exams += r.exams || 0;
          if (r.tookExam) tookExam++;
        });
        return json({
          devices: out.length, opens, exams, tookExam,
          byVersion, byCountry,
          rows: out.sort((a, b) => (b.last || 0) - (a.last || 0)).slice(0, 300)
        });
      }

      return json({ error: 'not_found' }, 404);
    } catch (e) {
      return json({ error: 'server_error' }, 500);
    }
  }
};
