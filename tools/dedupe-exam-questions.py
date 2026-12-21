#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إزالة تكرار أسئلة الامتحانات داخل الدرس — الأسئلة نفسها ما بتتلمسش.

القاعدة (قرار المالك): كل سؤال يظهر مرة واحدة بس في امتحانات الدرس؛
ولو الأسئلة الفريدة مش كفاية لامتحان كامل (١٠ أسئلة) الامتحان بيتشال
بدل ما يتكرر سؤال. أسئلة الدرس (questions) بتفضل زي ما هي.

  python3 tools/dedupe-exam-questions.py --file content/eg/.../x.json --dry
  python3 tools/dedupe-exam-questions.py --file content/eg/.../x.json
  python3 tools/dedupe-exam-questions.py --all --dry
"""
import argparse
import glob
import json
import os

PER_EXAM = 10
MIN_EXAMS = 4
SCORE = 10


def dedupe_lesson(d):
    exams = d.get('exams') or []
    if not exams:
        return None
    seen = set()
    pool = []
    for e in exams:
        for it in e.get('questions', []):
            qid = it.get('question_id')
            if qid in seen:
                continue
            seen.add(qid)
            pool.append(it)
    before_exams = len(exams)
    before_slots = sum(len(e.get('questions', [])) for e in exams)
    unique = len(pool)
    n_new = unique // PER_EXAM
    n_new = min(n_new, before_exams)
    if n_new < MIN_EXAMS:
        return {'skip': True, 'before_exams': before_exams, 'unique': unique}
    new_exams = []
    for k in range(n_new):
        base = exams[k]
        chunk = pool[k * PER_EXAM:(k + 1) * PER_EXAM]
        items = []
        for it in chunk:
            q = dict(it)
            q['score'] = SCORE
            items.append(q)
        ex = {kk: vv for kk, vv in base.items() if kk != 'questions'}
        ex['questions'] = items
        ex['total_score'] = PER_EXAM * SCORE
        ex['pass_score'] = ex.get('pass_score', 50)
        new_exams.append(ex)
    return {
        'before_exams': before_exams,
        'after_exams': len(new_exams),
        'slots_before': before_slots,
        'removed': before_slots - len(new_exams) * PER_EXAM,
        'unique': unique,
        'exams': new_exams,
    }


def apply(d, res):
    d['exams'] = res['exams']
    d['exam_count'] = len(res['exams'])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--file')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    files = []
    if a.file:
        files = [a.file]
    elif a.all:
        files = [f for f in glob.glob('content/eg/*/*/term1/*.json') if 'past-exams' not in f]
    else:
        print('محتاج --file أو --all')
        return
    tot_l = tot_rm = tot_ex_b = tot_ex_a = 0
    skipped = []
    for f in sorted(files):
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception as e:
            print('SKIP', f, e)
            continue
        res = dedupe_lesson(d)
        if not res:
            continue
        if res.get('skip'):
            skipped.append((f, res['before_exams'], res['unique']))
            continue
        tot_l += 1
        tot_rm += res['removed']
        tot_ex_b += res['before_exams']
        tot_ex_a += res['after_exams']
        if a.file:
            print(os.path.basename(f), '| امتحانات:', res['before_exams'], '→', res['after_exams'],
                  '| أسئلة فريدة:', res['unique'], '| خانات اتشالت:', res['removed'])
        if not a.dry:
            apply(d, res)
            json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('دروس: %d | امتحانات %d → %d | خانات اتشالت %d | دروس اتسابت (أقل من ٤ امتحانات): %d'
          % (tot_l, tot_ex_b, tot_ex_a, tot_rm, len(skipped)))
    for f, b, u in skipped[:20]:
        print('  SKIP', os.path.basename(f), 'امتحانات', b, 'أسئلة فريدة', u)


if __name__ == '__main__':
    main()
