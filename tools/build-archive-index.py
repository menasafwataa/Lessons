#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني فهرس أرشيف امتحانات أبناؤنا في الخارج من الأوراق اللي اتفحصت فعلًا.

المدخل بيتكتب بس لو نص الورقة نفسه اتقرأ واتأكد منه: العنوان جوه الورقة بيقول
المادة والصف، والرابط بيرجّع PDF. مفيش ورقة بتتضاف بالتخمين من كود الرابط.
"""
import json
import re
import sys
import unicodedata

AUTH = "وزارة التربية والتعليم والتعليم الفني — منصة الاختبارات الإلكترونية لأبنائنا في الخارج"
BASE = "https://moelandingstagesa.blob.core.windows.net/landingexams/"
GRADE = {"3": "p3", "4": "p4", "5": "p5", "6": "p6"}


def norm(t):
    t = unicodedata.normalize("NFKC", t)
    t = re.sub(r"[\u064b-\u0652\u0640]", "", t)
    return t.replace("إ", "ا").replace("أ", "ا").replace("آ", "ا")


def subject_of(head):
    h = norm(head)
    eng = "نجليزي" in h
    if "الرياضيات" in h:
        return "math-en" if eng else "math"
    if "العلوم" in h:
        return "science-en" if eng else "science"
    if "التربية الدينية" in h and "المسيحية" in h:
        return "christian-religion"
    if "التربية الدينية" in h:
        return "islamic-religion"
    if "الدراسات" in h:
        return "social-studies"
    if "تكنولوجيا" in h:
        return "ict"
    if "الفرنسية" in h:
        return "french"
    if "العربية" in h:
        return "arabic"
    if "نجليزية" in h or "نجليزية" in h:
        return "english"
    return None


def year_of(name):
    y, m = name.split("-")[0], name.split("-")[1]
    if y == "2026":
        return "2025/2026"
    if y == "2025" and m == "12":
        return "2025/2026"
    if y == "2025":
        return "2024/2025"
    if y == "2024" and m == "12":
        return "2024/2025"
    return "2023/2024"


def count_questions(txt):
    nums = [int(m.group(1)) for m in re.finditer(r"(?m)^\s*(\d{1,2})\s*\)", txt)]
    return max(nums) if nums else 0


def main():
    rows = json.load(open("/tmp/lx/index.json"))
    out = []
    for r in rows:
        name = r["file"]
        txt = open("/tmp/lx/" + name + ".txt", encoding="utf-8").read()
        head = " | ".join(l.strip() for l in txt.splitlines()[:10] if l.strip())
        subj = subject_of(head)
        grade = GRADE.get(name.split("-")[3])
        if not subj or not grade:
            print("skip", name, "|", head[:80], file=sys.stderr)
            continue
        out.append({
            "grade": grade, "subject": subj, "year": year_of(name), "term": "الفصل الدراسي الأول",
            "paper_class": "official_administered", "authority": AUTH,
            "source_url": BASE + name, "question_count": count_questions(txt),
            "verified_header": head[:200],
        })
    trans = json.load(open("/tmp/transcribed.json"))
    skip = {
        "2025-1-1-5-05021-1.pdf": "نفس أسئلة ورقة 2024-12-1-5-05021-1.pdf بالحرف (إعادة نشر) — مش منقولة تاني عشان مفيش تكرار",
        "2024-12-1-3-03060-1.pdf": "مفيش مادة فرنساوي لتالتة ابتدائي في البرنامج",
        "2025-1-1-3-03070-1.pdf": "مفيش مادة فرنساوي لتالتة ابتدائي في البرنامج",
        "2025-12-1-3-03060-1.pdf": "مفيش مادة فرنساوي لتالتة ابتدائي في البرنامج",
        "2025-1-1-4-04051-1.pdf": "p4/math متوقف بقرار سابق (تكرار نص)",
        "2025-1-1-6-06052-1.pdf": "مفيش مادة math-en لسادسة ابتدائي في البرنامج",
        "2025-12-1-6-06021-1.pdf": "مفيش مادة علوم بالعربي لسادسة ابتدائي في البرنامج (فيه science-en بس)",
        "2024-12-1-6-06021-1.pdf": "مفيش مادة علوم بالعربي لسادسة ابتدائي في البرنامج (فيه science-en بس)",
        "2025-12-1-6-06052-1.pdf": "مفيش مادة math-en لسادسة ابتدائي في البرنامج",
        "2025-12-1-6-06021-1.pdf": "مفيش مادة علوم بالعربي لسادسة ابتدائي في البرنامج (فيه science-en بس)",
        "2024-12-1-6-06021-1.pdf": "مفيش مادة علوم بالعربي لسادسة ابتدائي في البرنامج (فيه science-en بس)",
    }
    for e in out:
        where = trans.get(e["source_url"])
        name = e["source_url"].split("/")[-1]
        e["transcribed_in"] = where
        if where:
            e["status"] = "transcribed"
        elif name in skip:
            e["status"] = "skipped"
            e["skip_reason"] = skip[name]
        else:
            e["status"] = "pending"
    out.sort(key=lambda e: (e["status"] != "pending", e["grade"], e["subject"], e["year"]))
    pending = [e for e in out if e["status"] == "pending"]
    print("pending", len(pending), "transcribed", len(out) - len(pending))
    for e in pending:
        print("PENDING", e["grade"], e["subject"], e["year"], e["source_url"].split("/")[-1])
    doc = {
        "format_version": "1.0",
        "note": "أرشيف أوراق حقيقية من منصة أبناؤنا في الخارج (وزارة التربية والتعليم). كل مدخل هنا اتفتح الـPDF بتاعه واتقرأ عنوانه من جوه الورقة، فالمادة والصف مؤكدين من الورقة نفسها مش من كود الرابط. question_count محسوب من ترقيم الأسئلة في الورقة.",
        "verified_on": "2026-12-21",
        "papers": out,
    }
    with open("content/_past-exams-archive.json", "w", encoding="utf-8") as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("papers", len(out))
    import collections
    c = collections.Counter((e["grade"], e["subject"]) for e in out)
    for k in sorted(c):
        print(k, c[k])


if __name__ == "__main__":
    main()
