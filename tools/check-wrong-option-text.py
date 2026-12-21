#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""جيت: نص سبب الاختيار الغلط لازم يطابق الاختيار اللي فهرسه بيشاور عليه.

أي سكربت بيلفّ ترتيب الاختيارات (زي balance-answers.py) لازم يحرّك
wrong_options معاها. الجيت ده بيمسك الحالة اللي الفهرس اتحرك والنص لأ.

  python3 tools/check-wrong-option-text.py --check
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'term1.json', 'past-exams.json'}


def norm(s):
    return re.sub(r'\s+', ' ', str(s or '')).strip()


def files():
    for f in sorted(glob.glob(os.path.join(ROOT, 'content/eg/**/term1/*.json'), recursive=True)):
        if os.path.basename(f) not in SKIP:
            yield f


def copies(doc):
    for q in doc.get('questions') or []:
        yield q
    for ex in doc.get('exams') or []:
        for it in ex.get('questions') or []:
            q = it.get('question')
            if isinstance(q, dict):
                yield q


def main():
    bad = 0
    files_n = 0
    for f in files():
        files_n += 1
        doc = json.load(open(f, encoding='utf-8'))
        for q in copies(doc):
            if q.get('type') != 'mcq':
                continue
            opts = [norm(x) for x in q.get('options') or []]
            ci = q.get('correct_index')
            for w in q.get('wrong_options') or []:
                idx = w.get('option_index')
                txt = norm(w.get('option_text'))
                ok = isinstance(idx, int) and 0 <= idx < len(opts) and opts[idx] == txt and idx != ci
                if not ok:
                    bad += 1
                    if bad <= 20:
                        print('%s · %s · index=%s · نص=%r · الاختيارات=%s'
                              % (os.path.relpath(f, ROOT), q.get('id'), idx, txt, opts))
    if bad:
        print('فيه %d سبب مربوط باختيار تاني (%d ملف اتفحص)' % (bad, files_n))
        return 1
    print('سليم: كل نص في wrong_options مطابق للاختيار اللي فهرسه بيشاور عليه (%d ملف).' % files_n)
    return 0


if __name__ == '__main__':
    sys.exit(main())
