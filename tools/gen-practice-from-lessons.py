#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يولّد امتحانات تدريبية من بنك أسئلة المادة نفسها لأي صف-مادة مالهاش ورق حقيقي.

- كل ورقة ١٠ أسئلة، بتتجمع من دروس المادة بالتناوب (سؤال من كل درس بالدور).
- paper_class = generated_practice، ومكتوب على الورقة إنها تدريب مش ورق وزارة.
- مفيش توليد لمادة أسئلتها أقل من ٣٠ سؤال (بتتسجّل في التقرير باسمها).
  python3 tools/gen-practice-from-lessons.py [--dry] [--max-papers 10]
"""
import glob
import json
import os
import sys

DRY = "--dry" in sys.argv
MAX_PAPERS = 10
PER_PAPER = 10
MIN_BANK = 30

AUTH = "مولَّد من بنك أسئلة المادة في المنهج نفسه — مش ورقة وزارة"


def lesson_files(term_path):
    base = term_path.replace(".json", "")
    out = []
    for f in sorted(glob.glob(base + "/*.json")):
        if f.endswith("past-exams.json"):
            continue
        try:
            d = json.load(open(f, encoding="utf-8"))
        except Exception:
            continue
        qs = d.get("questions") or []
        if qs:
            out.append((d, qs))
    return out


def main():
    made = []
    skipped = []
    for term_path in sorted(glob.glob("content/eg/*/*/term*.json")):
        grade = term_path.split("/")[2]
        subject = term_path.split("/")[3]
        past_path = term_path.replace(".json", "") + "/past-exams.json"
        past = {}
        if os.path.exists(past_path):
            past = json.load(open(past_path, encoding="utf-8"))
        exams = past.get("exams") or []
        real = [e for e in exams if e.get("paper_class") not in ("generated_practice", "ministry_weekly")]
        if real:
            continue
        print("..", grade, subject, flush=True)
        lessons = lesson_files(term_path)
        bank = []
        for d, qs in lessons:
            for q in qs:
                has_ans = bool(q.get("answer") or q.get("correct_answer"))
                if not has_ans:
                    continue
                if q.get("options") or q.get("type") in ("tf", "fill", "open"):
                    bank.append((d.get("id"), q))
        if len(bank) < MIN_BANK:
            skipped.append((grade, subject, len(bank)))
            continue
        # توزيع بالتناوب على الدروس
        by_lesson = {}
        for lid, q in bank:
            by_lesson.setdefault(lid, []).append(q)
        order = list(by_lesson)
        inter = []
        idx = 0
        while len(inter) < len(bank):
            added = False
            for lid in order:
                if idx < len(by_lesson[lid]):
                    inter.append((lid, by_lesson[lid][idx]))
                    added = True
            if not added:
                break
            idx += 1
        n_papers = min(MAX_PAPERS, len(inter) // PER_PAPER)
        new_exams = []
        for p in range(n_papers):
            chunk = inter[p * PER_PAPER:(p + 1) * PER_PAPER]
            qs = []
            for i, (lid, q) in enumerate(chunk, 1):
                qq = {
                    "no": i, "type": q.get("type", "mcq"), "section": None,
                    "question": q.get("question"), "options": q.get("options") or [],
                    "answer": q.get("answer") or q.get("correct_answer") or "",
                    "correct_answer": q.get("answer") or q.get("correct_answer") or "",
                    "explanation": q.get("explanation") or "",
                    "page_source": "lesson",
                    "from_lesson": lid,
                }
                if q.get("correct_index") is not None:
                    qq["correct_index"] = q["correct_index"]
                qs.append(qq)
            new_exams.append({
                "id": "pe-%s-%s-practice-%02d" % (grade, subject, p + 1),
                "title": "تدريب على المادة — ورقة %d (أسئلة من بنك المادة نفسه، مش ورقة وزارة)" % (p + 1),
                "year": "2026/2027",
                "paper_class": "generated_practice",
                "origin": "generated-from-lesson",
                "authority": AUTH,
                "source": {"name": "بنك أسئلة المادة في المنهج"},
                "source_url": "",
                "question_count": len(qs),
                "official_answer_key": False,
                "answer_key_note": "الإجابات من شرح الدرس نفسه اللي اتولدت منه الأسئلة.",
                "questions": qs,
            })
        if new_exams:
            made.append((grade, subject, len(new_exams), len(bank)))
            if not DRY:
                os.makedirs(os.path.dirname(past_path), exist_ok=True)
                past.setdefault("exams", [])
                existing = {e.get("id") for e in past["exams"]}
                past["exams"] = [e for e in new_exams if e["id"] not in existing] + past["exams"]
                past["exam_count"] = len(past["exams"])
                json.dump(past, open(past_path, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("مواد اتولدت لها أوراق:", len(made), "· أوراق:", sum(m[2] for m in made))
    for m in made:
        print("  ", m)
    print("مواد اتخطّت (بنك أقل من %d سؤال):" % MIN_BANK, len(skipped))
    for s in skipped:
        print("  ", s)


main()
