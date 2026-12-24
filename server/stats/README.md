# عدّادات برنامج الطالب

الموقع ساكن على GitHub Pages، فمفيش سيرفر يعدّ. العدّاد هنا: **Cloudflare Worker + D1** على نفس حساب مينا، الخطة المجانية (من غير بطاقة).

## اللي بيتسجل

| النوع | بيتحسب إمتى | الاسم المتخزّن |
|---|---|---|
| `visit` | كل مرة الموقع أو التطبيق يفتح (مرة في الجلسة) | `web` أو `apk` |
| `grade` | أول ما الطالب يفتح صف (مرة في الجلسة) | `eg/p4` |
| `subject` | أول ما يفتح مادة (مرة في الجلسة) | `eg/p4/math` |
| `apk` | كل دوسة على زرار تحميل التطبيق في الموقع | رقم النسخة (`v1.1.8`) |

**مفيش بيانات شخصية:** مفيش IP متخزّن، مفيش كوكيز، مفيش معرّف جهاز، مفيش أسماء. الصف اللي في القاعدة: `day · kind · name · n`.

## المسارات

```
POST /hit    {"t":"visit","p":"web"}   · {"t":"grade","g":"eg/p4"} · {"t":"subject","s":"eg/p4/math"} · {"t":"apk"}
GET  /stats  هيدر x-stats-key          → الأرقام كلها (النهاردة · آخر ٧ أيام · الإجمالي · آخر ٣٠ يوم · رسم ١٤ يوم)
GET  /health
```

`/stats` مقفول بمفتاح (`STATS_KEY` سر في الـWorker). شاشة العدادات في الموقع بتطلبه مرة واحدة وبيتحفظ على الجهاز.

## النشر

محتاج توكن Cloudflare فيه: **Workers Scripts: Edit** + **D1: Edit** + **Account Settings: Read**.

```bash
CF_TOKEN_FILE=/tmp/cf.txt STATS_KEY_FILE=/tmp/key.txt node server/stats/deploy.mjs
```

السكربت (`deploy.mjs`) بيعمل كل حاجة من غير wrangler: بيلاقي الحساب، بيعمل قاعدة `talib_stats` وبيشغّل `schema.sql`، بيرفع الووركر بالربط، بيخزّن `STATS_KEY` كسر، وبيطبع العنوان (`https://talib-stats.<subdomain>.workers.dev`) ونتيجة `/health`. آمن يتشغّل أكتر من مرة.

لو حبيت بـwrangler: `wrangler d1 create talib_stats` → `wrangler d1 execute talib_stats --remote --file=schema.sql` → `wrangler secret put STATS_KEY` → `wrangler deploy`، والربط في `wrangler.toml`:

```toml
name = "talib-stats"
main = "worker.js"
compatibility_date = "2024-11-01"

[[d1_databases]]
binding = "DB"
database_name = "talib_stats"
database_id = "<id من wrangler d1 create>"
```

## في الموقع

`assets/js/stats.js` بيعمل الحاجات دي:

- بيبعت الفتحة/الصف/المادة (fire-and-forget: لو النت قطع أو الـWorker وقع، البرنامج بيكمّل عادي ومفيش رسالة خطأ).
- شاشة `#/stats` — للمالك بس: بتظهر بمفتاح، ومش موجودة في أي قائمة ولا زرار للطالب.
- زرار «حمّل البرنامج على الموبايل» في شاشة الصفوف والإعدادات (في الموقع بس، مش جوه التطبيق).

## حدود معروفة

- تحميل الـAPK بيتحسب **من زرار الموقع**؛ التحميل المباشر من صفحة GitHub Releases مش بيتحسب.
- أي عدّاد عام ممكن حد ينفخه بطلبات متكرّرة. من غير معرّف مستخدم (وهو ممنوع) مفيش طريقة تمنعها ١٠٠٪.
- أرقام التطبيق (فتحات `apk`) بتبدأ تظهر من أول نسخة APK جديدة فيها `assets/js/stats.js`.
