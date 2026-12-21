#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""شكل الامتحان الموحّد: ١٠ أسئلة × ١٠ درجات = ١٠٠، وترتيب الأنواع
اختيار → صح/خطأ → إكمال → مقالي. الأداة مش بتحذف ومش بتضيف أسئلة؛
بتقول على أي امتحان مخالف وبتصلّح الترتيب بس.

  python3 tools/normalize-exam-shape.py --all --check
  python3 tools/normalize-exam-shape.py --all
"""
import argparse
import glob
import json

TYPE_RANK = {'mcq': 0, 'tf': 1, 'fill': 2, 'open': 3}
GRADES = ['prep1', 'prep2', 'prep3', 'sec3']
EXAM_QS = 10
Q_SCORE = 10
EXAM_TOTAL = 100


def qtype(it):
    if not isinstance(it, dict):
        return None
    q = it.get('question')
    return q.get('type') if isinstance(q, dict) else None


def detect_indent(raw):
    for line in raw.split('\n')[1:4]:
        if line.startswith(' ') and line.strip():
            return len(line) - len(line.lstrip(' '))
    return 2


def process(path, fix):
    if path.endswith('past-exams.json'):
        return []  # امتحانات سابقة مؤرشفة: شكلها من الورقة الأصلية ومش درس
    raw = open(path, encoding='utf-8').read()
    d = json.loads(raw)
    exams = d.get('exams') or []
    if not exams:
        return []
    problems = []
    changed = False
    for e in exams:
        qs = e.get('questions') or []
        if len(qs) != EXAM_QS:
            problems.append('%s: %d questions' % (e.get('id'), len(qs)))
        if any((it.get('score') or 0) != Q_SCORE for it in qs):
            problems.append('%s: score != 10' % e.get('id'))
        if (e.get('total_score') or EXAM_TOTAL) != EXAM_TOTAL:
            problems.append('%s: total_score != 100' % e.get('id'))
        ordered = sorted(qs, key=lambda it: TYPE_RANK.get(qtype(it), 9))
        if fix and ordered != qs:
            e['questions'] = ordered
            changed = True
    if fix and changed:
        out = json.dumps(d, ensure_ascii=False, indent=detect_indent(raw))
        if raw.endswith('\n'):
            out += '\n'
        open(path, 'w', encoding='utf-8').write(out)
    return problems


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--grade')
    ap.add_argument('--subject')
    ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    if a.subject:
        paths = sorted(glob.glob(a.subject.rstrip('/') + '/term1/*.json'))
    else:
        grades = [a.grade] if a.grade else (GRADES if a.all else GRADES)
        paths = []
        for g in grades:
            paths += sorted(glob.glob('content/eg/%s/*/term1/*.json' % g))
    bad = 0
    for p in paths:
        pr = process(p, not a.check)
        if pr:
            bad += 1
            for x in pr[:4]:
                print('  %s %s' % (p.replace('content/eg/', ''), x))
    print('%s: %d files, %d exams with shape problems' % ('CHECK' if a.check else 'SORTED', len(paths), bad))


if __name__ == '__main__':
    main()
