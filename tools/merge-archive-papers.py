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
import re
import sys

AUTH = "وزارة التربية والتعليم والتعليم الفني — منصة الاختبارات الإلكترونية لأبنائنا في الخارج"


def build(p):
    qs = []
    for q in p["questions"]:
        t = q.get("type", "mcq")
        if t == "open":
            qs.append({
                "no": q["no"], "type": "open", "section": None,
                "question": q["question"], "options": [],
                "answer": q.get("correct_answer", ""),
                "correct_answer": q.get("correct_answer", ""),
                "book_page": q.get("book_page"), "explanation": q["explanation"],
                "page_source": "book",
            })
            continue
        opts = q["options"]
        ci = q["correct_index"]
        qs.append({
            "no": q["no"], "type": t, "section": None,
            "question": q["question"], "options": opts, "answer": opts[ci],
            "book_page": q.get("book_page"), "explanation": q["explanation"],
            "correct_index": ci, "correct_answer": opts[ci], "page_source": "not_recorded",
        })
    entry = {
        "id": p["id"], "title": p["title"], "year": p["year"], "term": "الفصل الدراسي الأول",
        "grade": p["grade"], "paper_class": p.get("paper_class", "official_administered"),
        "authority": p.get("authority", AUTH),
        "source_url": p["source_url"], "source_url_alt": "",
        "question_count": len(qs), "total_marks": None, "official_answer_key": False,
        "answer_key_note": "الورقة الرسمية منشورة بدون مفتاح إجابة؛ الإجابات محسوبة من السؤال نفسه ومراجَعة على المنهج.",
        "questions": qs,
    }
    for k in ("note", "pages", "week", "book"):
        if p.get(k):
            entry[k] = p[k]
    return entry


WEEKLY_MARK = "-weekly-"
NOTE_RE = re.compile(r"من \d+ ورقة في الملف:[^.]*\.")


def weekly_lesson_papers(exams):
    """عدد الأوراق الأسبوعية المبنية من أسئلة الدروس (مش أوراق كتاب الأداءات)."""
    return sum(1 for e in exams
               if WEEKLY_MARK in str(e.get("id") or "")
               or (e.get("origin") or "") == "weekly")


def merged_provenance(old, computed, exams):
    """بيحدّث الأرقام في provenance ويسيب أي مفتاح موجود زي ما هو."""
    prov = dict(old or {})
    prov.update(computed)
    wk = weekly_lesson_papers(exams)
    if wk or "lesson_based_weekly_papers" in prov:
        prov["lesson_based_weekly_papers"] = wk
    return prov


def refreshed_note(old_note, sentence):
    """بيحدّث جملة الأرقام لو الـnote على القالب المعروف؛ غير كده بيسيبه زي ما هو."""
    old = str(old_note or "").strip()
    if not old:
        return sentence
    if NOTE_RE.search(old):
        return NOTE_RE.sub(sentence, old, count=1)
    return old


def guard(path, before, after):
    """قبل أي كتابة: ممنوع نفقد مفتاح provenance أو نقلّل عدد الامتحانات."""
    lost = set(before.get("provenance") or {}) - set(after.get("provenance") or {})
    if lost:
        raise SystemExit("مرفوض: %s — الكتابة كانت هتفقد مفاتيح provenance: %s"
                         % (path, ", ".join(sorted(lost))))
    if len(after.get("exams") or []) < len(before.get("exams") or []):
        raise SystemExit("مرفوض: %s — عدد الامتحانات بينقص (%d → %d)"
                         % (path, len(before.get("exams") or []), len(after.get("exams") or [])))


def refresh(d):
    exams = d["exams"]
    gen = sum(1 for e in exams if e.get("paper_class") == "generated_practice")
    weekly = sum(1 for e in exams if e.get("paper_class") == "ministry_weekly")
    real = len(exams) - gen - weekly
    classes = {}
    for e in exams:
        k = e.get("paper_class") or "unknown"
        classes[k] = classes.get(k, 0) + 1
    wk = weekly_lesson_papers(exams)
    d["exam_count"] = len(exams)
    d["provenance"] = merged_provenance(d.get("provenance"), {
        "real_papers": real, "weekly_practice_papers": weekly,
        "generated_papers": gen, "by_class": classes}, exams)
    if wk:
        sentence = ("من %d ورقة في الملف: %d ورقة امتحان حقيقية، و%d ورقة تدريب أسبوعي من كتاب الأداءات، "
                    "و%d ورقة أسبوعية مبنية من أسئلة الدرس (مش ورقة وزارية)، و%d ورقة مولَّدة من شرح الدرس "
                    "(مش منسوبة لأي جهة رسمية)." % (len(exams), real, weekly, wk, gen))
    else:
        sentence = ("من %d ورقة في الملف: %d ورقة امتحان حقيقية، و%d ورقة تدريب أسبوعي من كتاب الأداءات، "
                    "و%d ورقة مولَّدة من شرح الدرس (مش منسوبة لأي جهة رسمية)."
                    % (len(exams), real, weekly, gen))
    d["note"] = refreshed_note(d.get("note"), sentence)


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
            before = {}
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    before = json.load(f)
            guard(path, before, d)
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w", encoding="utf-8") as f:
                json.dump(d, f, ensure_ascii=False, indent=1)
                f.write("\n")
    print("paper files", len(files), "added", len(added), "(dry)" if dry else "")
    for pid, path in added:
        print("  +", pid, "->", path)


if __name__ == "__main__":
    main()
