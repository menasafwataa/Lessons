/* ============================================================
   عدّادات برنامج الطالب — Cloudflare Worker + D1
   مجمّع بس: تاريخ + نوع (فتحة / صف / مادة / تحميل) + الاسم + العدد.
   مفيش IP متخزّن، مفيش كوكيز، مفيش معرّف جهاز، مفيش أي بيانات عن الطالب.

   المسارات:
   POST /hit    {t:'visit', p:'web'|'apk'}            → فتحة
                {t:'grade', g:'eg/p4'}                → صف اتفتح
                {t:'subject', s:'eg/p4/math'}         → مادة اتفتحت
                {t:'apk'}                             → تحميل من زرار الموقع
   GET  /stats  (هيدر x-stats-key)                     → كل الأرقام
   GET  /health                                        → فحص

   الرد على /hit دايمًا 200 لو الطلب سليم — الفشل مش بيوقف الموقع.
   ============================================================ */

const CORS = {
  'Access-Control-Allow-Origin': '*',
  'Access-Control-Allow-Methods': 'GET,POST,OPTIONS',
  'Access-Control-Allow-Headers': 'Content-Type,x-stats-key',
  'Access-Control-Max-Age': '86400'
};

const json = (obj, status = 200) => new Response(JSON.stringify(obj), {
  status,
  headers: { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', ...CORS }
});

/* اليوم بتوقيت القاهرة — عشان «النهاردة» عند مينا مش بتوقيت UTC */
const DAY_FMT = new Intl.DateTimeFormat('en-CA', {
  timeZone: 'Africa/Cairo', year: 'numeric', month: '2-digit', day: '2-digit'
});
const dayOf = (d = new Date()) => DAY_FMT.format(d);

function shiftDay(day, delta) {
  const p = String(day).split('-').map(Number);
  return new Date(Date.UTC(p[0], p[1] - 1, p[2]) + delta * 86400000).toISOString().slice(0, 10);
}

const KINDS = { visit: 1, grade: 1, subject: 1, apk: 1 };

/* أسماء لاتينية/أرقام/شرطة بس (معرفات الصفوف والمواد زي eg/p4/math) */
function cleanName(v, max = 60) {
  const s = String(v == null ? '' : v).trim();
  if (!s) return '';
  if (!/^[\w\/\-.\u0600-\u06FF]+$/.test(s)) return '';
  return s.slice(0, max);
}

/* ---------------- نسخة الـAPK الحالية ----------------
   بتتجاب من GitHub مرة كل ساعة وبتتخزّن في meta؛ لو GitHub وقع بنستخدم
   آخر نسخة معروفة. كده التحميل بيتحسب على النسخة الصح من غير ما الموقع
   يعرف أي حاجة عن الإصدارات. */
async function apkVersion(env) {
  const now = Date.now();
  let last = '';
  try {
    const row = await env.DB.prepare("SELECT v FROM meta WHERE k = 'apk_version'").first();
    if (row && row.v) {
      const o = JSON.parse(row.v);
      last = String(o.version || '');
      if (last && o.at && now - o.at < 3600000) return last;
    }
  } catch (e) { /* نكمّل */ }

  let version = last;
  try {
    const r = await fetch('https://api.github.com/repos/menasafwataa/Lessons/releases/latest', {
      headers: { 'Accept': 'application/vnd.github+json', 'User-Agent': 'talib-stats' },
      cf: { cacheTtl: 1800, cacheEverything: true }
    });
    if (r.ok) {
      const j = await r.json();
      const tag = String((j && j.tag_name) || '').trim();
      if (tag) version = tag.slice(0, 24);
    }
  } catch (e) { /* نستخدم آخر نسخة معروفة */ }

  if (!version) version = 'unknown';
  try {
    await env.DB.prepare("INSERT INTO meta (k, v) VALUES ('apk_version', ?) ON CONFLICT(k) DO UPDATE SET v = excluded.v")
      .bind(JSON.stringify({ version, at: now })).run();
  } catch (e) { /* مش مشكلة */ }
  return version;
}

async function hit(req, env) {
  let b = {};
  try { b = await req.json(); } catch (e) { return json({ error: 'bad_body' }, 400); }

  const t = String((b && b.t) || '');
  if (!KINDS[t]) return json({ error: 'bad_type' }, 400);

  let name = '';
  if (t === 'visit') name = (b.p === 'apk') ? 'apk' : 'web';
  else if (t === 'apk') name = await apkVersion(env);
  else name = cleanName(t === 'grade' ? b.g : b.s);
  if (!name) return json({ error: 'bad_name' }, 400);

  const day = dayOf();
  await env.DB.prepare(
    'INSERT INTO hits (day, kind, name, n) VALUES (?, ?, ?, 1) ' +
    'ON CONFLICT(day, kind, name) DO UPDATE SET n = n + 1'
  ).bind(day, t, name).run();

  return json({ ok: true });
}

function keyOk(req, env) {
  const want = String(env.STATS_KEY || '');
  if (!want) return false;
  const got = String(req.headers.get('x-stats-key') || new URL(req.url).searchParams.get('key') || '');
  if (got.length !== want.length) return false;
  let diff = 0;
  for (let i = 0; i < want.length; i++) diff |= got.charCodeAt(i) ^ want.charCodeAt(i);
  return diff === 0;
}

const n = (v) => { const x = Number(v); return Number.isFinite(x) && x > 0 ? x : 0; };

function byKind(rows) {
  const o = {};
  (rows || []).forEach((r) => { o[r.kind] = n(r.n); });
  return o;
}

async function stats(req, env) {
  if (!keyOk(req, env)) return json({ error: 'unauthorized' }, 401);

  const day = dayOf();
  const week = shiftDay(day, -6);
  const month = shiftDay(day, -29);
  const chartFrom = shiftDay(day, -13);

  const q = (sql, ...args) => env.DB.prepare(sql).bind(...args);
  const dim = 'SELECT name, SUM(n) AS total, ' +
    'SUM(CASE WHEN day = ? THEN n ELSE 0 END) AS today, ' +
    'SUM(CASE WHEN day >= ? THEN n ELSE 0 END) AS week ' +
    'FROM hits WHERE kind = ? GROUP BY name';

  const res = await env.DB.batch([
    q('SELECT kind, SUM(n) AS n FROM hits GROUP BY kind'),
    q('SELECT kind, SUM(n) AS n FROM hits WHERE day = ? GROUP BY kind', day),
    q('SELECT kind, SUM(n) AS n FROM hits WHERE day >= ? GROUP BY kind', week),
    q('SELECT kind, SUM(n) AS n FROM hits WHERE day >= ? GROUP BY kind', month),
    q(dim, day, week, 'visit'),
    q(dim, day, week, 'apk'),
    q(dim, day, week, 'grade'),
    q(dim, day, week, 'subject'),
    q('SELECT day, SUM(n) AS n FROM hits WHERE kind = ? AND day >= ? GROUP BY day', 'visit', chartFrom)
  ]);

  const rowsOf = (i) => (res[i] && res[i].results) || [];
  const total = byKind(rowsOf(0));
  const today = byKind(rowsOf(1));
  const weekK = byKind(rowsOf(2));
  const monthK = byKind(rowsOf(3));

  const opens = { today: today.visit || 0, week: weekK.visit || 0, month: monthK.visit || 0, total: total.visit || 0, web: null, apk: null };
  rowsOf(4).forEach((r) => {
    const v = { today: n(r.today), week: n(r.week), total: n(r.total) };
    if (r.name === 'web') opens.web = v;
    else if (r.name === 'apk') opens.apk = v;
  });
  if (!opens.web) opens.web = { today: 0, week: 0, total: 0 };
  if (!opens.apk) opens.apk = { today: 0, week: 0, total: 0 };

  const downloads = {
    today: today.apk || 0, week: weekK.apk || 0, month: monthK.apk || 0, total: total.apk || 0,
    versions: rowsOf(5).map((r) => ({ v: r.name, today: n(r.today), week: n(r.week), total: n(r.total) }))
      .sort((a, b) => b.total - a.total)
  };

  const series = [];
  const byDay = {};
  rowsOf(8).forEach((r) => { byDay[r.day] = n(r.n); });
  for (let i = 13; i >= 0; i--) {
    const d = shiftDay(day, -i);
    series.push({ d, n: byDay[d] || 0 });
  }

  const list = (i, limit) => rowsOf(i)
    .map((r) => ({ id: r.name, today: n(r.today), week: n(r.week), total: n(r.total) }))
    .sort((a, b) => (b.week - a.week) || (b.total - a.total))
    .slice(0, limit || 200);

  return json({
    ok: true,
    today: day,
    weekStart: week,
    opens,
    downloads,
    grades: list(6),
    subjects: list(7, 40),
    series
  });
}

export default {
  async fetch(req, env) {
    if (req.method === 'OPTIONS') return new Response(null, { status: 204, headers: CORS });

    const path = new URL(req.url).pathname.replace(/\/+$/, '') || '/';

    try {
      if (path === '/health') return json({ ok: true, day: dayOf() });
      if (path === '/hit' && req.method === 'POST') return await hit(req, env);
      if (path === '/stats' && req.method === 'GET') return await stats(req, env);
      return json({ error: 'not_found' }, 404);
    } catch (e) {
      return json({ error: 'server_error', message: String((e && e.message) || e).slice(0, 200) }, 500);
    }
  }
};
