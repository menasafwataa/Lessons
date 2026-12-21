#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يدمج أوراق الأرشيف المنقولة يدويًا (tools/archive-papers/*.json) في ملفات past-exams.json.

كل ملف في tools/archive-papers هو ورقة واحدة: مصدرها الرسمي + أسئلتها كما هي في الورقة.
السكربت ما بيلمسش أي ورقة موجودة، وما بيضيفش ورقة مرتين (بالـid)، وبيرجّع الأرقام.
  python3 tools/merge-archive-papers.py [--dry]
"""
import glob
import json
import os
import sys

AUTH = "وزارة التربية والتعليم والتعليم الفني — منصة الاختبارات الإلكترونية لأبنائنا في الخارج"


def build(p):
    qs = []
    for q in p["questions"]:
        opts = q["options"]
        ci = q["correct_index"]
        qs.append({
            "no": q["no"], "type": q.get("type", "mcq"), "section": None,
            "question": q["question"], "options": opts, "answer": opts[ci],
            "book_page": None, "explanation": q["explanation"],
            "correct_index": ci, "correct_answer": opts[ci], "page_source": "not_recorded",
        })
    entry = {
        "id": p["id"], "title": p["title"], "year": p["year"], "term": "الفصل الدراسي الأول",
        "grade": p["grade"], "paper_class": "official_administered", "authority": AUTH,
        "source_url": p["source_url"], "source_url_alt": "",
        "question_count": len(qs), "total_marks": None, "official_answer_key": False,
        "answer_key_note": "الورقة الرسمية منشورة بدون مفتاح إجابة؛ الإجابات محسوبة من السؤال نفسه ومراجَعة على المنهج.",
        "questions": qs,
    }
    if p.get("note"):
        entry["note"] = p["note"]
    return entry


def refresh(d):
    real = sum(1 for e in d["exams"] if "مولَّد" not in str(e.get("authority") or ""))
    gen = len(d["exams"]) - real
    classes = {}
    for e in d["exams"]:
        k = e.get("paper_class") or "unknown"
        classes[k] = classes.get(k, 0) + 1
    d["exam_count"] = len(d["exams"])
    d["provenance"] = {"real_papers": real, "generated_papers": gen, "by_class": classes}
    d["note"] = ("من %d ورقة في الملف: %d ورقة حقيقية من مصادر منشورة، و%d ورقة مولَّدة من شرح الدرس "
                 "(مصنَّفة generated_practice ومش منسوبة لأي جهة رسمية)." % (len(d["exams"]), real, gen))


def main():
    dry = "--dry" in sys.argv
    files = sorted(glob.glob("tools/archive-papers/*.json"))
    cache = {}
    added = []
    for f in files:
        p = json.load(open(f, encoding="utf-8"))
        path = p["subject_path"]
        if not os.path.isdir(os.path.dirname(path)):
            print("  ! مفيش مادة في المسار ده — مش هتتنقل:", p["id"], path)
            continue
        if path not in cache:
            if os.path.exists(path):
                cache[path] = json.load(open(path, encoding="utf-8"))
            else:
                term_path = os.path.dirname(path) + ".json"
                term = json.load(open(term_path, encoding="utf-8")) if os.path.exists(term_path) else {}
                subj = term.get("subject") or {}
                cache[path] = {
                    "format_version": "1.0", "country": "eg", "grade": p["grade"],
                    "subject": {"id": subj.get("id") or "", "name": subj.get("name") or ""},
                    "term": term.get("term") or {"id": "term-1", "name": "الفصل الدراسي الأول"},
                    "exam_count": 0, "target": 0, "note": "", "exams": [],
                    "created_by": "tools/merge-archive-papers.py",
                }
        d = cache[path]
        if any(e.get("id") == p["id"] for e in d["exams"]):
            continue
        d["exams"].insert(0, build(p))
        added.append((p["id"], path))
        refresh(d)
    if not dry:
        for path, d in cache.items():
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, indent=1)
                f.write("\n")
    print("paper files", len(files), "added", len(added), "(dry)" if dry else "")
    for pid, path in added:
        print("  +", pid, "->", path)


if __name__ == "__main__":
    main()
