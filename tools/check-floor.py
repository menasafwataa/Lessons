#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص حالة الحد الأدنى (٦٠ سؤال / ١٠ امتحانات) لكل مادة، وفحص سلامة الامتحانات.

  python3 tools/check-floor.py                 ملخص لكل مادة
  python3 tools/check-floor.py --json          نفس الملخص JSON
  python3 tools/check-floor.py --verify        فحص بنيوي لكل ملف درس (امتحانات وأسئلة)
"""
import glob
import json
import os
import sys

MIN_Q, MIN_EX = 60, 10


def effective(path, d):
    q = len(d.get('questions') or [])
    e = len(d.get('exams') or [])
    extra = path.replace('.json', '-extra.json')
    if os.path.exists(extra):
        x = json.load(open(extra, encoding='utf-8'))
        q += len(x.get('questions') or [])
        e += len(x.get('exams') or [])
    return q, e


def verify_lesson(path, d):
    errs = []
    ids = [q.get('id') for q in d.get('questions') or []]
    if len(ids) != len(set(ids)):
        errs.append('ids مكررة')
    for q in d.get('questions') or []:
        t = (q.get('type') or 'mcq')
        if t in ('mcq', '') and isinstance(q.get('options'), list) and q['options']:
            ci = q.get('correct_index')
            if not isinstance(ci, int) or ci < 0 or ci >= len(q['options']):
                errs.append('correct_index غلط في %s' % q.get('id'))
            elif q.get('answer') and str(q['answer']).strip() != str(q['options'][ci]).strip():
                errs.append('answer != options[correct_index] في %s' % q.get('id'))
        if t == 'true_false':
            if str(q.get('answer')).strip() not in ('صح', 'خطأ', 'صواب', 'غلط', 'true', 'false', 'True', 'False'):
                errs.append('صح/غلط بلا إجابة في %s' % q.get('id'))
        if t == 'fill' and not (q.get('answers') or []):
            errs.append('فراغ بلا إجابات في %s' % q.get('id'))
        if t == 'open' and not (q.get('correct_answer') or q.get('answer')):
            errs.append('مقالي بلا إجابة في %s' % q.get('id'))
        rubric = q.get('rubric')
        if rubric is not None:
            if not isinstance(rubric, list) or not rubric:
                errs.append('rubric لازم تكون قائمة غير فارغة في %s' % q.get('id'))
            else:
                for item in rubric:
                    if not isinstance(item, dict) or not str(item.get('criterion') or '').strip() or not isinstance(item.get('points'), (int, float)) or item.get('points') <= 0:
                        errs.append('rubric ناقص criterion/points في %s' % q.get('id'))
    bank = set(ids)
    exam_ids = [e.get('id') for e in d.get('exams') or []]
    if len(exam_ids) != len(set(exam_ids)):
        errs.append('exam ids مكررة')
    for e in d.get('exams') or []:
        qs = e.get('questions') or []
        total = sum((x.get('score') or 0) for x in qs)
        if total != (e.get('total_score') or 100):
            errs.append('درجات %s = %s' % (e.get('id'), total))
        if len(qs) != 10:
            errs.append('%s فيه %d سؤال' % (e.get('id'), len(qs)))
        for x in qs:
            if x.get('question_id') not in bank:
                errs.append('%s بيشاور على سؤال مش في البنك: %s' % (e.get('id'), x.get('question_id')))
    if os.path.getsize(path) > 400 * 1024:
        errs.append('الملف أكبر من ٤٠٠ كيلو')
    return errs


def main():
    as_json = '--json' in sys.argv
    do_verify = '--verify' in sys.argv
    rows = []
    problems = []
    for term in sorted(glob.glob('content/eg/*/*/term*.json')):
        d = json.load(open(term, encoding='utf-8'))
        g = term.split('/')[2]
        s = term.split('/')[3]
        qs = exs = 0
        lessons = ready = floor = 0
        below = []
        for u in d.get('term', {}).get('units', []):
            for l in u.get('lessons', []):
                lessons += 1
                if not l.get('content_ready') or not l.get('file'):
                    continue
                path = os.path.join('content', l['file'])
                if not os.path.exists(path):
                    continue
                ready += 1
                ld = json.load(open(path, encoding='utf-8'))
                q, e = effective(path, ld)
                qs += q
                exs += e
                if q >= MIN_Q and e >= MIN_EX:
                    floor += 1
                else:
                    below.append('%s (%dq/%de)' % (l['id'], q, e))
                if do_verify:
                    for err in verify_lesson(path, ld):
                        problems.append('%s: %s' % (l['file'], err))
        rows.append({'grade': g, 'subject': s, 'term': os.path.basename(term),
                     'lessons': lessons, 'ready': ready, 'floor_met': floor,
                     'below': below, 'questions': qs, 'exams': exs})
    if as_json:
        print(json.dumps({'rows': rows, 'problems': problems}, ensure_ascii=False))
        return 0
    tot = {'lessons': 0, 'ready': 0, 'floor': 0, 'q': 0, 'e': 0}
    print('%-5s %-20s %-6s %5s %5s %5s %7s %6s' % ('grade', 'subject', 'term', 'less', 'ready', 'floor', 'qs', 'exams'))
    for r in rows:
        tot['lessons'] += r['lessons']; tot['ready'] += r['ready']; tot['floor'] += r['floor_met']
        tot['q'] += r['questions']; tot['e'] += r['exams']
        print('%-5s %-20s %-6s %5d %5d %5d %7d %6d%s' % (
            r['grade'], r['subject'], r['term'], r['lessons'], r['ready'], r['floor_met'],
            r['questions'], r['exams'], '' if not r['below'] else '  below=%d' % len(r['below'])))
    print('--- lessons=%d ready=%d floor_met=%d below=%d questions=%d exams=%d' % (
        tot['lessons'], tot['ready'], tot['floor'], tot['ready'] - tot['floor'], tot['q'], tot['e']))
    if problems:
        print('!! %d مشكلة:' % len(problems))
        for p in problems[:40]:
            print('  ', p)
    return 0


if __name__ == '__main__':
    sys.exit(main())
