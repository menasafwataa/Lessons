-- قاعدة عدّادات برنامج الطالب (Cloudflare D1)
-- كل صف = يوم + نوع + اسم + عدد. مفيش أي بيانات عن الشخص نفسه.
--   kind = visit   · name = web | apk        (فتحة الموقع / فتحة التطبيق)
--   kind = grade   · name = eg/p4            (صف)
--   kind = subject · name = eg/p4/math       (مادة)
--   kind = apk     · name = v1.1.8           (تحميل من زرار الموقع، لكل نسخة)

CREATE TABLE IF NOT EXISTS hits (
  day  TEXT    NOT NULL,
  kind TEXT    NOT NULL,
  name TEXT    NOT NULL DEFAULT '',
  n    INTEGER NOT NULL DEFAULT 0,
  PRIMARY KEY (day, kind, name)
);

CREATE INDEX IF NOT EXISTS hits_kind_day ON hits (kind, day);

CREATE TABLE IF NOT EXISTS meta (
  k TEXT PRIMARY KEY,
  v TEXT NOT NULL
);
