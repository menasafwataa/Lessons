#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Remove near-duplicate questions from *-extra.json files and keep exams intact.

Rules (from the owner):
  * group by question text after stripping filler prefixes ("اختر الإجابة الصحيحة:", "تدريب:", "أكمل:");
    keep the first copy, drop the rest;
  * every exam must stay 10 questions x 100 marks with no two items of the same meaning;
    a colliding item is replaced by an unused question from the same file;
  * if a file cannot fill an exam, that exam is removed;
  * a file left with fewer than 10 questions goes on the "needs new questions" list (kept in the curriculum).
"""
import collections
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREF = re.compile(r'^(اختر الإجابة الصحيحة:\s*|تدريب:\s*|أكمل:\s*)')


def norm(text):
    return PREF.sub('', text or '').strip()


def process(path, apply=False):
    doc = json.load(open(path, encoding='utf-8'))
    qs = doc.get('questions') or []
    groups = collections.defaultdict(list)
    for q in qs:
        groups[norm(q.get('question'))].append(q)
    drop = {}
    for text, items in groups.items():
        for extra in items[1:]:
            drop[extra['id']] = items[0]['id']
    if not drop:
        return None
    kept = [q for q in qs if q['id'] not in drop]
    by_id = {q['id']: q for q in kept}
    removed_exams = []
    replaced = 0
    for ex in doc.get('exams') or []:
        items = ex.get('questions') or []
        used = set()
        new_items = []
        ok = True
        for it in items:
            qid = it.get('question_id')
            target = drop.get(qid, qid)
            if target in used or target not in by_id:
                # need a spare question from the same file
                spare = next((q['id'] for q in kept if q['id'] not in used), None)
                if spare is None:
                    ok = False
                    break
                target = spare
                replaced += 1
            used.add(target)
            if target != qid:
                it['question_id'] = target
                src = by_id[target]
                it['question'] = {k: v for k, v in src.items() if k != 'id'}
                if target != drop.get(qid, qid):
                    replaced += 1
            new_items.append(it)
        if not ok or len(new_items) != len(items):
            removed_exams.append(ex.get('id'))
        else:
            ex['questions'] = new_items
    if removed_exams:
        doc['exams'] = [e for e in (doc.get('exams') or []) if e.get('id') not in removed_exams]
    doc['questions'] = kept
    doc['question_count'] = len(kept)
    doc['exam_count'] = len(doc.get('exams') or [])
    if apply:
        with open(path, 'w', encoding='utf-8') as fh:
            json.dump(doc, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
    return dict(path=os.path.relpath(path, ROOT), before=len(qs), after=len(kept),
                removed=len(drop), exams_removed=len(removed_exams), replaced=replaced)


def main():
    apply = '--apply' in sys.argv
    rows = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'content/eg/**/term1/*-extra.json'), recursive=True)):
        r = process(path, apply)
        if r:
            rows.append(r)
    agg = collections.defaultdict(lambda: [0, 0, 0, 0, 0])
    for r in rows:
        g = r['path'].split('/')
        key = (g[2], g[3])
        a = agg[key]
        a[0] += 1; a[1] += r['before']; a[2] += r['after']
        a[3] += r['removed']; a[4] += r['exams_removed']
    print('%-5s %-16s %6s %8s %8s %8s %8s' % ('صف', 'مادة', 'ملفات', 'قبل', 'بعد', 'اتشال', 'امتحانات اتشالت'))
    T = [0] * 5
    for (g, s), a in sorted(agg.items()):
        print('%-5s %-16s %6d %8d %8d %8d %8d' % (g, s, a[0], a[1], a[2], a[3], a[4]))
        for i in range(5):
            T[i] += a[i]
    print('%-5s %-16s %6d %8d %8d %8d %8d' % ('المجموع', '', T[0], T[1], T[2], T[3], T[4]))
    low = [r for r in rows if r['after'] < 10]
    print('\nمحتاج أسئلة جديدة (أقل من ١٠ أسئلة): %d ملف' % len(low))
    for r in low:
        print('  ', r['path'], r['before'], '->', r['after'])
    json.dump(rows, open('/tmp/dedupe_result.json', 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(low, open('/tmp/dedupe_low.json', 'w', encoding='utf-8'), ensure_ascii=False)


if __name__ == '__main__':
    main()
