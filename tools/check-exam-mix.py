#!/usr/bin/env python3
"""بوابة: كل امتحان لازم فيه سؤال من كل نوع موجود في بنك الدرس.

امتحان كله اختياري في درس فيه إكمال ومقالي = عيب.
يرجع 0 لو نضيف، و1 لو فيه امتحان ناقصه نوع.

    python3 tools/check-exam-mix.py [files…]
"""
import glob
import json
import sys

NAMES = {'mcq': 'اختياري', 'tf': 'صح/غلط', 'true_false': 'صح/غلط', 'fill': 'إكمال', 'open': 'مقالي'}


def norm_type(q):
    t = str(q.get('type') or '').strip()
    if t in NAMES:
        return 'tf' if t == 'true_false' else t
    opts = q.get('options')
    if isinstance(opts, list) and len(opts) >= 2:
        return 'tf' if len(opts) == 2 and all(str(o).strip() in ('صح', 'خطأ', 'غلط', 'True', 'False', 'true', 'false') for o in opts) else 'mcq'
    if q.get('answers'):
        return 'fill'
    return 'open'


def main(argv):
    files = argv[1:]
    if not files:
        files = [p for p in glob.glob('content/**/*.json', recursive=True)
                 if not p.endswith('index.json') and not p.endswith('_meta.json')]
    n_files = n_exams = 0
    bad = []
    for p in files:
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        bank = [q for q in (d.get('questions') or []) if isinstance(q, dict)]
        if not bank:
            continue
        need = set(norm_type(q) for q in bank)
        if len(need) < 2:
            continue
        n_files += 1
        for e in d.get('exams') or []:
            if not isinstance(e, dict):
                continue
            items = [(it.get('question') or {}) for it in (e.get('questions') or []) if isinstance(it, dict)]
            if not items:
                continue
            n_exams += 1
            have = set(norm_type(q) for q in items)
            missing = need - have
            if missing:
                bad.append((p, e.get('id'), sorted(NAMES.get(m, m) for m in missing)))
    print('الملفات: %d · الامتحانات: %d · امتحانات ناقصة نوع: %d' % (n_files, n_exams, len(bad)))
    for p, eid, miss in bad[:40]:
        print('  %s · %s · ناقصه: %s' % (p, eid, ' · '.join(miss)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
