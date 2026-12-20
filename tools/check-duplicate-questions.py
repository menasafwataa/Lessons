#!/usr/bin/env python3
"""Find duplicate questions inside a single lesson.

A duplicate is the SAME question text WITH the same options and the same
answer appearing more than once in one lesson's bank. That is filler, not a
legitimate repeat: it inflates the question count without teaching anything.

This is deliberately NOT the same check as check-duplicate-options.py, which
looks for two options inside one question that mean the same thing. Keep the
two checks separate; do not merge them.

Scope rule: only questions whose text AND options match exactly (after
whitespace normalisation) count. A lesson may legitimately ask about the same
word twice with different options or a different question, so a loose version
that keys on the question text alone would flag real content. Do not loosen it.

Usage:
  python3 tools/check-duplicate-questions.py            # summary per subject
  python3 tools/check-duplicate-questions.py --json     # machine readable
  python3 tools/check-duplicate-questions.py --lesson PATH
"""
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "content", "eg")


def norm(text):
    if text is None:
        return ""
    return re.sub(r"\s+", " ", str(text)).strip()


def key_of(q):
    opts = tuple(norm(o) for o in (q.get("options") or []))
    return (norm(q.get("question")), opts)


def scan_lesson(path):
    with open(path, encoding="utf-8") as fh:
        data = json.load(fh)
    seen = {}
    dups = []
    for q in data.get("questions") or []:
        k = key_of(q)
        if not k[0]:
            continue
        if k in seen:
            seen[k].append(q.get("id"))
            dups.append((k[0], seen[k][0], q.get("id"), len(seen[k]) - 1))
        else:
            seen[k] = [q.get("id")]
    return dups


def lessons():
    for grade in sorted(os.listdir(ROOT)):
        gdir = os.path.join(ROOT, grade)
        if not os.path.isdir(gdir):
            continue
        for subject in sorted(os.listdir(gdir)):
            sdir = os.path.join(gdir, subject)
            if not os.path.isdir(sdir):
                continue
            for term in sorted(os.listdir(sdir)):
                tdir = os.path.join(sdir, term)
                if not os.path.isdir(tdir):
                    continue
                for name in sorted(os.listdir(tdir)):
                    if name.endswith(".json"):
                        yield grade, subject, term, os.path.join(tdir, name)


def main():
    only = None
    if "--lesson" in sys.argv:
        only = sys.argv[sys.argv.index("--lesson") + 1]
    rows = []
    for grade, subject, term, path in lessons():
        if only and os.path.abspath(path) != os.path.abspath(only):
            continue
        dups = scan_lesson(path)
        if dups:
            rows.append({"grade": grade, "subject": subject, "term": term,
                         "lesson": os.path.basename(path)[:-5],
                         "extra": len(dups), "dups": dups})
    if "--json" in sys.argv:
        print(json.dumps({"lessons_affected": len(rows),
                          "extra_questions": sum(r["extra"] for r in rows),
                          "rows": rows}, ensure_ascii=False, indent=1))
        return
    per = {}
    for r in rows:
        k = (r["grade"], r["subject"])
        a, b = per.get(k, (0, 0))
        per[k] = (a + 1, b + r["extra"])
    for (grade, subject), (n_lessons, n_extra) in sorted(per.items()):
        print(f"{grade:5s} {subject:18s} lessons={n_lessons:3d} extra_questions={n_extra:4d}")
    print(f"TOTAL lessons_affected={len(rows)} extra_questions={sum(r['extra'] for r in rows)}")
    if "--verbose" in sys.argv:
        for r in rows:
            print(f"  {r['grade']}/{r['subject']}/{r['term']}/{r['lesson']}: {r['extra']} repeats")
            for text, first, dup, _ in r["dups"]:
                print(f"    {first} == {dup}: {text[:60]}")


if __name__ == "__main__":
    main()
