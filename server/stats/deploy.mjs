/* نشر عدّاد برنامج الطالب على Cloudflare (Worker + D1) من غير wrangler.

   الاستخدام:
     CF_TOKEN_FILE=/path/to/token STATS_KEY_FILE=/path/to/key node deploy.mjs

   - التوكن: Cloudflare API token فيه Workers Scripts:Edit + D1:Edit + Account Settings:Read
   - المفتاح: نص عشوائي طويل (بيسيب في الـWorker كسر، وبيدخل بيه على شاشة العدادات)
   السكربت آمن يتشغّل أكتر من مرة: بيعيد استخدام قاعدة البيانات والووركر لو موجودين.
*/
import fs from 'node:fs';

const API = 'https://api.cloudflare.com/client/v4';
const SCRIPT = 'talib-stats';
const DB_NAME = 'talib_stats';

const token = fs.readFileSync(process.env.CF_TOKEN_FILE || '/dev/null', 'utf8').trim();
const statsKey = fs.readFileSync(process.env.STATS_KEY_FILE || '/dev/null', 'utf8').trim();
if (!token) throw new Error('CF_TOKEN_FILE فاضي');
if (!statsKey) throw new Error('STATS_KEY_FILE فاضي');

async function cf(path, init = {}) {
  const res = await fetch(API + path, {
    ...init,
    headers: { Authorization: 'Bearer ' + token, ...(init.headers || {}) }
  });
  const text = await res.text();
  let body = null;
  try { body = text ? JSON.parse(text) : null; } catch (e) { body = { raw: text.slice(0, 300) }; }
  if (!res.ok || (body && body.success === false)) {
    const errs = (body && body.errors) || [];
    throw new Error(path + ' → ' + res.status + ' ' + JSON.stringify(errs).slice(0, 400));
  }
  return body;
}

const log = (...a) => console.log(...a);

/* 1) الحساب */
const accounts = await cf('/accounts?per_page=50');
const acc = (accounts.result || []).find((a) => !process.env.CF_ACCOUNT || a.name === process.env.CF_ACCOUNT)
  || (accounts.result || [])[0];
if (!acc) throw new Error('مفيش حساب في التوكن ده');
log('account:', acc.name, acc.id);

/* 2) قاعدة البيانات */
let dbId = '';
const dbs = await cf(`/accounts/${acc.id}/d1/database?per_page=100`);
const found = (dbs.result || []).find((d) => d.name === DB_NAME);
if (found) { dbId = found.uuid; log('D1 موجودة:', dbId); }
else {
  const made = await cf(`/accounts/${acc.id}/d1/database`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name: DB_NAME })
  });
  dbId = made.result.uuid;
  log('D1 اتعملت:', dbId);
}

/* 3) الجداول */
const schema = fs.readFileSync(new URL('./schema.sql', import.meta.url), 'utf8');
for (const stmt of schema.split(';').map((s) => s.trim()).filter((s) => s && !/^--/.test(s))) {
  await cf(`/accounts/${acc.id}/d1/database/${dbId}/query`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ sql: stmt })
  });
}
log('الجداول جاهزة');

/* 4) الووركر */
const src = fs.readFileSync(new URL('./worker.js', import.meta.url), 'utf8');
const form = new FormData();
form.append('metadata', new Blob([JSON.stringify({
  main_module: 'worker.js',
  compatibility_date: '2024-11-01',
  bindings: [{ type: 'd1', name: 'DB', id: dbId }]
})], { type: 'application/json' }));
form.append('worker.js', new Blob([src], { type: 'application/javascript+module' }), 'worker.js');
await cf(`/accounts/${acc.id}/workers/scripts/${SCRIPT}`, { method: 'PUT', body: form });
log('الووركر اترفع');

/* 5) المفتاح كسر */
await cf(`/accounts/${acc.id}/workers/scripts/${SCRIPT}/secrets`, {
  method: 'PUT', headers: { 'Content-Type': 'application/json' },
  body: JSON.stringify({ name: 'STATS_KEY', text: statsKey, type: 'secret_text' })
});
log('المفتاح اتخزن');

/* 6) العنوان + فحص */
const sub = await cf(`/accounts/${acc.id}/workers/subdomain`);
const url = `https://${SCRIPT}.${sub.result.subdomain}.workers.dev`;
const health = await fetch(url + '/health').then((r) => r.json()).catch((e) => ({ error: String(e) }));
log('العنوان:', url);
log('فحص:', JSON.stringify(health));
