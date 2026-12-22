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

Third, separate signal (--text-repeats): the SAME question text appearing more
than once with DIFFERENT options or a different answer. The pupil sees the same
question twice, so the change of options does not make it new content. The exact
check above cannot see these because it keys on text plus options.

Second, separate signal (--low-distinct): a lesson whose number of DISTINCT
question texts is less than half its total question count. That catches a bank
padded with the same question in different option orders, which the exact
duplicate check above cannot see. The threshold is exactly "fewer than half",
nothing else; do not tune it.

Usage:
  python3 tools/check-duplicate-questions.py            # summary per subject
  python3 tools/check-duplicate-questions.py --json     # machine readable
  python3 tools/check-duplicate-questions.py --lesson PATH
  python3 tools/check-duplicate-questions.py --low-distinct [--verbose]
  python3 tools/check-duplicate-questions.py --text-repeats [--verbose]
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


def low_distinct(threshold_ratio=0.5):
    """Lessons where distinct question texts are fewer than half the questions."""
    rows = []
    for grade, subject, term, path in lessons():
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        qs = data.get("questions") or []
        if not qs:
            continue
        texts = {norm(q.get("question")) for q in qs}
        if len(texts) < len(qs) * threshold_ratio:
            counts = {}
            for q in qs:
                k = norm(q.get("question"))
                counts[k] = counts.get(k, 0) + 1
            top = max(counts.values())
            rows.append({"grade": grade, "subject": subject, "term": term,
                         "lesson": os.path.basename(path)[:-5],
                         "questions": len(qs), "distinct": len(texts),
                         "most_repeated": top})
    rows.sort(key=lambda r: (r["distinct"], -r["questions"]))
    return rows


def text_repeats():
    """Same question text repeated with different options or a different answer."""
    rows = []
    for grade, subject, term, path in lessons():
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        groups = {}
        for q in data.get("questions") or []:
            t = norm(q.get("question"))
            if not t:
                continue
            opts = tuple(norm(o) for o in (q.get("options") or []))
            groups.setdefault(t, []).append((opts, norm(q.get("answer")), q.get("id")))
        hits = []
        for t, items in groups.items():
            if len(items) < 2:
                continue
            # skip pure exact duplicates: those belong to the exact check
            sigs = {(o, a) for o, a, _ in items}
            if len(sigs) < 2:
                continue
            hits.append({"text": t, "count": len(items), "variants": len(sigs),
                         "ids": [i for _, _, i in items]})
        if hits:
            hits.sort(key=lambda h: -h["count"])
            rows.append({"grade": grade, "subject": subject, "term": term,
                         "lesson": os.path.basename(path)[:-5],
                         "repeats": len(hits),
                         "extra": sum(h["count"] - 1 for h in hits),
                         "rows": hits})
    rows.sort(key=lambda r: -r["extra"])
    return rows


def stem_norm(text):
    """Stem comparison key: punctuation and spacing dropped, diacritics KEPT.

    Diacritics change meaning in Arabic ((عِ) vs (عُ) are different questions),
    so they must not be stripped here; punctuation and spacing do not.
    """
    if text is None:
        return ""
    s = re.sub(r"[^\w\u0600-\u06FF ]", " ", str(text))
    return re.sub(r"\s+", " ", s).strip()


def exam_repeats():
    """Same question stem twice inside ONE exam.

    Normalisation strips whitespace only: Arabic diacritics are meaningful, so
    (عِ) and (عُ) are two different questions and must not be merged.
    """
    rows = []
    for grade, subject, term, path in lessons():
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        extra = 0
        detail = []
        for e in data.get("exams") or []:
            seen = {}
            for qq in e.get("questions") or []:
                q = qq.get("question", qq)
                raw = q.get("question") if isinstance(q, dict) else q
                t = stem_norm(raw)
                if not t:
                    continue
                seen[t] = seen.get(t, 0) + 1
            n = sum(v - 1 for v in seen.values() if v > 1)
            if n:
                extra += n
                detail.append({"exam": e.get("id"), "extra": n,
                               "texts": [k for k, v in seen.items() if v > 1][:3]})
        if extra:
            rows.append({"grade": grade, "subject": subject, "term": term,
                         "lesson": os.path.basename(path)[:-5],
                         "extra": extra, "exams": detail})
    rows.sort(key=lambda r: -r["extra"])
    return rows


def cross_exam_repeats():
    """Same stem in two DIFFERENT exams of one lesson — معلومة بس، مش عيب.

    أوراق تدريب مختلفة، والتكرار بينها طبيعي. الرقم ده للتقارير فقط.
    """
    rows = []
    for grade, subject, term, path in lessons():
        with open(path, encoding="utf-8") as fh:
            data = json.load(fh)
        seen = {}
        for e in data.get("exams") or []:
            for qq in e.get("questions") or []:
                q = qq.get("question", qq)
                raw = q.get("question") if isinstance(q, dict) else q
                t = stem_norm(raw)
                if t:
                    seen.setdefault(t, set()).add(e.get("id"))
        extra = sum(len(v) - 1 for v in seen.values() if len(v) > 1)
        if extra:
            rows.append({"grade": grade, "subject": subject, "lesson": os.path.basename(path)[:-5],
                         "extra": extra})
    rows.sort(key=lambda r: -r["extra"])
    return rows


def main():
    if "--cross-exam" in sys.argv:
        rows = cross_exam_repeats()
        print("تكرار بين امتحانات مختلفة (معلومة، مش عيب): %d صف في %d ملف"
              % (sum(r["extra"] for r in rows), len(rows)))
        for r in rows[:20]:
            print("  %s %s %s · %d" % (r["grade"], r["subject"], r["lesson"], r["extra"]))
        return 0
    if "--exam-repeats" in sys.argv:
        rows = exam_repeats()
        total_files = len(rows)
        total_extra = sum(r["extra"] for r in rows)
        if "--json" in sys.argv:
            print(json.dumps({"files_affected": total_files, "extra_rows": total_extra,
                              "rows": rows}, ensure_ascii=False, indent=1))
        else:
            per = {}
            for r in rows:
                k = (r["grade"], r["subject"])
                a, b = per.get(k, (0, 0))
                per[k] = (a + 1, b + r["extra"])
            for (grade, subject), (nf, ne) in sorted(per.items()):
                print(f"{grade:5s} {subject:18s} files={nf:4d} extra_rows={ne:4d}")
            print(f"TOTAL files={total_files} extra_rows={total_extra}")
            if "--verbose" in sys.argv:
                for r in rows:
                    print(f"  {r['grade']}/{r['subject']}/{r['term']}/{r['lesson']}: {r['extra']} extra rows")
        if "--fail" in sys.argv and total_extra:
            sys.exit(1)
        return
    if "--text-repeats" in sys.argv:
        rows = text_repeats()
        if "--json" in sys.argv:
            print(json.dumps({"lessons_affected": len(rows),
                              "extra_questions": sum(r["extra"] for r in rows),
                              "rows": rows}, ensure_ascii=False, indent=1))
            return
        per = {}
        for r in rows:
            k = (r["grade"], r["subject"])
            a, b = per.get(k, (0, 0))
            per[k] = (a + r["repeats"], b + r["extra"])
        for (grade, subject), (n_groups, n_extra) in sorted(per.items()):
            print(f"{grade:5s} {subject:18s} repeated_texts={n_groups:4d} extra_questions={n_extra:4d}")
        print(f"TOTAL lessons_affected={len(rows)} extra_questions={sum(r['extra'] for r in rows)}")
        if "--verbose" in sys.argv:
            for r in rows:
                print(f"  {r['grade']}/{r['subject']}/{r['term']}/{r['lesson']}: {r['repeats']} repeated texts")
                for h in r["rows"]:
                    print(f"    {h['count']}x, {h['variants']} variants: {h['text'][:70]}")
        return
    if "--low-distinct" in sys.argv:
        rows = low_distinct()
        if "--json" in sys.argv:
            print(json.dumps({"lessons": len(rows), "rows": rows},
                             ensure_ascii=False, indent=1))
            return
        per = {}
        for r in rows:
            per[(r["grade"], r["subject"])] = per.get((r["grade"], r["subject"]), 0) + 1
        for (grade, subject), n in sorted(per.items()):
            print(f"{grade:5s} {subject:18s} lessons={n:3d}")
        print(f"TOTAL lessons={len(rows)}")
        if "--verbose" in sys.argv:
            for r in rows:
                print(f"  {r['grade']}/{r['subject']}/{r['lesson']}: "
                      f"{r['questions']} questions, {r['distinct']} distinct, "
                      f"most repeated {r['most_repeated']}x")
        return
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
