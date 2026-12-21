#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جدول أمانة بنك الامتحانات لكل مادة: ورق حقيقي · ورق مولَّد · أقدم سنة · المصدر."""
import glob
import json
import os

ROWS = []
SRC_LABEL = {
    "landing": "منصة أبناؤنا في الخارج (وزارة)",
    "assmt": "كتاب الأداءات والتقييمات (وزارة)",
    "other": "جهات منشورة أخرى",
    "teacher": "بنك أسئلة معلم (بدون رابط)",
}


def src_of(e):
    u = e.get("source_url") or ""
    if "landingexams" in u:
        return "landing"
    if "elearnningcontent" in u:
        return "assmt"
    if u:
        return "other"
    if "بنك أسئلة" in str(e.get("authority") or ""):
        return "teacher"
    return None


def years(e):
    y = str(e.get("year") or "")
    parts = [p for p in y.replace("-", "/").split("/") if p.isdigit()]
    return int(parts[0]) if parts else None


for term_path in sorted(glob.glob("content/eg/*/*/term*.json")):
    grade = term_path.split("/")[2]
    subject = term_path.split("/")[3]
    past = term_path.replace(".json", "") + "/past-exams.json"
    real = gen = weekly = 0
    oldest = None
    sources = {}
    if os.path.exists(past):
        d = json.load(open(past, encoding="utf-8"))
        for e in d.get("exams") or []:
            cls = e.get("paper_class")
            if cls == "generated_practice" or "مولَّد" in str(e.get("authority") or ""):
                gen += 1
                continue
            if cls == "ministry_weekly":
                weekly += 1
                continue
            real += 1
            s = src_of(e)
            if s:
                sources[s] = sources.get(s, 0) + 1
            yy = years(e)
            if yy and (oldest is None or yy < oldest):
                oldest = yy
    ROWS.append((grade, subject, real, gen, weekly, oldest, sources))

print("| صف | مادة | ورق حقيقي | ورق مولَّد | تدريب أسبوعي | أقدم سنة | المصدر |")
print("|---|---|---|---|---|---|---|")
for g, s, real, gen, weekly, oldest, sources in ROWS:
    src = " · ".join("%s %d" % (SRC_LABEL[k], v) for k, v in sorted(sources.items(), key=lambda x: -x[1])) or "—"
    print("| %s | %s | %d | %d | %d | %s | %s |" % (g, s, real, gen, weekly, oldest or "—", src or "—"))

tot_real = sum(r[2] for r in ROWS)
tot_gen = sum(r[3] for r in ROWS)
tot_week = sum(r[4] for r in ROWS)
zero = [r for r in ROWS if r[2] == 0]
print("\nإجمالي: مواد %d · ورق حقيقي %d · ورق مولَّد %d · تدريب أسبوعي %d · مواد بصفر ورق حقيقي %d"
      % (len(ROWS), tot_real, tot_gen, tot_week, len(zero)))
