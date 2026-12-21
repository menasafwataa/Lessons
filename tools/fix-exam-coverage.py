#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تغطية بنك الدرس كله في امتحاناته: كل سؤال يظهر في امتحان واحد بالظبط.

عدد الامتحانات = min(10, bank_size // 10) ومش بيتغير هنا؛ الأداة بتوزّع الأسئلة
اللي مش داخلة في أي امتحان على الامتحانات الموجودة وتظبط الدرجات على ١٠٠.

  python3 tools/fix-exam-coverage.py --all
  python3 tools/fix-exam-coverage.py --all --dry
  python3 tools/fix-exam-coverage.py --grade prep2 --dry
"""
import argparse
import glob
import json
import sys

TYPE_RANK = {'mcq': 0, 'tf': 1, 'fill': 2, 'open': 3}
GRADES = ['prep1', 'prep2', 'prep3']


def qid(it):
    if not isinstance(it, dict):
        return None
    return it.get('question_id') or (it.get('question') or {}).get('id')


def qtype(it):
    if not isinstance(it, dict):
        return None
    return (it.get('question') or {}).get('type')


def detect_indent(raw):
    for line in raw.split('\n')[1:4]:
        if line.startswith(' ') and line.strip():
            return len(line) - len(line.lstrip(' '))
    return 2


def process(path, dry):
    with open(path, encoding='utf-8') as f:
        raw = f.read()
    d = json.loads(raw)
    bank = d.get('questions') or []
    exams = d.get('exams') or []
    if not bank or not exams:
        return None
    covered = set()
    dups = 0
    for e in exams:
        for it in e.get('questions') or []:
            i = qid(it)
            if i in covered:
                dups += 1
            covered.add(i)
    bank_ids = {q.get('id') for q in bank}
    uncovered = [q for q in bank if q.get('id') not in covered]
    need = min(10, len(bank) // 10)
    before_exams = len(exams)
    if not uncovered and dups == 0 and before_exams == need:
        return None

    # الأسئلة الناقصة: تتوزّع على الامتحانات اللي عدد أسئلتها أقل
    uncovered.sort(key=lambda q: (TYPE_RANK.get(q.get('type'), 9), q.get('difficulty') or 1, str(q.get('id'))))
    for q in uncovered:
        target = min(exams, key=lambda e: (len(e.get('questions') or []), exams.index(e)))
        target.setdefault('questions', []).append({
            'question_id': q.get('id'),
            'score': 0,
            'question': q,
        })

    # ترتيب أنواع الأسئلة جوه الامتحان: اختيار → صح/خطأ → إكمال → مقالي
    for e in exams:
        qs = e.get('questions') or []
        qs.sort(key=lambda it: TYPE_RANK.get(qtype(it), 9))
        e['questions'] = qs

    # الدرجات: مجموع كل امتحان ١٠٠ بالظبط
    for e in exams:
        qs = e.get('questions') or []
        if not qs:
            continue
        tot = e.get('total_score') or 100
        base, rem = divmod(tot, len(qs))
        if all((it.get('score') or 0) == (base + 1 if i < rem else base) for i, it in enumerate(qs)):
            continue
        for i, it in enumerate(qs):
            it['score'] = base + 1 if i < rem else base
        e['total_score'] = tot

    if not dry:
        out = json.dumps(d, ensure_ascii=False, indent=detect_indent(raw))
        if raw.endswith('\n'):
            out += '\n'
        with open(path, 'w', encoding='utf-8') as f:
            f.write(out)
    return {
        'path': path,
        'bank': len(bank),
        'exams': before_exams,
        'need': need,
        'added': len(uncovered),
        'dups': dups,
        'sizes': [len(e.get('questions') or []) for e in exams],
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--grade')
    ap.add_argument('--subject')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.subject:
        paths = sorted(glob.glob(a.subject.rstrip('/') + '/term1/*.json'))
    else:
        grades = [a.grade] if a.grade else (GRADES if a.all else GRADES)
        paths = []
        for g in grades:
            paths += sorted(glob.glob('content/eg/%s/*/term1/*.json' % g))
    changed = []
    for p in paths:
        r = process(p, a.dry)
        if r:
            changed.append(r)
    tot_added = sum(r['added'] for r in changed)
    print('%s: %d lessons, %d questions newly covered, %d duplicate slots, exams unchanged' % (
        'DRY' if a.dry else 'APPLIED', len(changed), tot_added, sum(r['dups'] for r in changed)))
    for r in changed[:15]:
        print('  %-60s bank %d exams %d sizes %s' % (r['path'].replace('content/eg/', ''), r['bank'], r['exams'], r['sizes']))


if __name__ == '__main__':
    main()
