#!/usr/bin/env python3
"""بوابة: ممنوع جذع سؤال مكرر جوه نفس الامتحان.

بيفحص ملفات الدروس (كل امتحان جوه `exams`) وملفات `past-exams.json`.
يرجع 0 لو نضيف، و1 لو فيه تكرار.

    python3 tools/check-exam-dup.py                 # كل المحتوى
    python3 tools/check-exam-dup.py <files…>        # ملفات محددة (للبوابة قبل الدفع)
"""
import glob
import json
import re
import sys


def norm(s):
    return re.sub(r'\s+', ' ', str(s or '')).strip()


def exam_list(d):
    for key in ('exams', 'past_exams'):
        if isinstance(d.get(key), list):
            return d[key]
    return []


def items_of(exam):
    """صفوف الامتحان: ملفات الدروس {question:{...}} وملفات الأوراق {no, question:"نص"}."""
    out = []
    for it in exam.get('questions') or []:
        if not isinstance(it, dict):
            continue
        q = it.get('question')
        if isinstance(q, dict):
            out.append(norm(q.get('question')))
        elif isinstance(q, str):
            out.append(norm(q))
    return [x for x in out if x]


def main(argv):
    files = argv[1:]
    if not files:
        files = [p for p in glob.glob('content/**/*.json', recursive=True)
                 if not p.endswith('index.json') and not p.endswith('_meta.json')]
    n_files = n_exams = n_dup = 0
    bad = []
    for p in files:
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        n_files += 1
        for e in exam_list(d):
            if not isinstance(e, dict):
                continue
            n_exams += 1
            items = items_of(e)
            seen = {}
            dups = 0
            for s in items:
                seen[s] = seen.get(s, 0) + 1
            dups = sum(c - 1 for c in seen.values() if c > 1)
            if dups:
                n_dup += dups
                bad.append((p, e.get('id'), dups))
    print('الملفات المفحوصة: %d · الامتحانات: %d · الصفوف المكررة: %d' % (n_files, n_exams, n_dup))
    if bad:
        print('فيه تكرار جوه الامتحان في %d ملف:' % len(set(b[0] for b in bad)))
        for p, eid, n in bad[:60]:
            print('  %s · %s · %d صف مكرر' % (p, eid, n))
        return 1
    print('صفر تكرار جوه أي امتحان ✔')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
