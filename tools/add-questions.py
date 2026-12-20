#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إضافة أسئلة مكتوبة باليد لملف درس (من غير أي تعديل على الأسئلة الموجودة).

  python3 tools/add-questions.py --lesson content/eg/p1/math/term1/ma1-l1.json --questions /tmp/q.json

ملف الأسئلة: مصفوفة JSON، كل سؤال فيه:
  type: mcq | true_false | fill | open
  question, difficulty (1-5), explanation
  mcq:  options (٤) + correct_index  (+ answer = نص الخيار الصح)
  tf:   answer "صح" أو "خطأ"
  fill: answers (كل الصيغ) + answer
  open: correct_answer + rubric: [{criterion, points}] (points must be positive)
المعرّفات بتتولّد تلقائيًا بعد آخر معرّف في الدرس، والعدد في ملف الدرس وملف الترم بيتحدّث.
"""
import argparse
import json
import os
import re
import sys

LABELS = {1: 'سهل جدًا', 2: 'سهل', 3: 'متوسط', 4: 'صعب', 5: 'صعب جدًا'}


def next_ids(questions, lesson_id, n):
    prefix = lesson_id + '-q'
    if questions:
        m = re.match(r'^(.*?)(\d+)$', str(questions[-1].get('id') or ''))
        if m:
            prefix = m.group(1)
    mx = 0
    for q in questions:
        m = re.search(r'(\d+)$', str(q.get('id') or ''))
        if m:
            mx = max(mx, int(m.group(1)))
    return ['%s%02d' % (prefix, mx + i + 1) for i in range(n)]


def normalize(q, qid, lesson):
    t = q.get('type') or 'mcq'
    d = int(q.get('difficulty') or 3)
    out = {
        'id': qid,
        'type': t,
        'difficulty': d,
        'difficulty_label': q.get('difficulty_label') or LABELS.get(d, 'متوسط'),
        'origin': 'book',
        'question': q['question'],
    }
    if t == 'mcq':
        opts = q.get('options') or []
        assert len(opts) == 4, 'mcq محتاج ٤ اختيارات: ' + q['question'][:50]
        ci = q.get('correct_index')
        assert isinstance(ci, int) and 0 <= ci < 4, 'correct_index غلط: ' + q['question'][:50]
        out['options'] = opts
        out['correct_index'] = ci
        out['answer'] = opts[ci]
        if q.get('wrong_options'):
            out['wrong_options'] = q['wrong_options']
    elif t == 'true_false':
        ans = q.get('answer')
        assert ans in ('صح', 'خطأ'), 'صح/خطأ محتاج إجابة: ' + q['question'][:50]
        out['options'] = ['صح', 'غلط']
        out['correct_index'] = 0 if ans == 'صح' else 1
        out['answer'] = ans
    elif t == 'fill':
        answers = [a for a in (q.get('answers') or [q.get('answer')]) if a]
        assert answers, 'فراغ محتاج إجابة: ' + q['question'][:50]
        out['options'] = []
        out['answers'] = answers
        out['case_sensitive'] = False
        out['answer'] = answers[0]
    elif t == 'open':
        model = q.get('correct_answer') or q.get('answer')
        assert model, 'مقالي محتاج إجابة نموذجية: ' + q['question'][:50]
        rubric = q.get('rubric') or []
        assert isinstance(rubric, list) and rubric, 'مقالي محتاج rubric فيه نقاط تصحيح: ' + q['question'][:50]
        points = []
        for item in rubric:
            assert isinstance(item, dict) and str(item.get('criterion') or '').strip(), 'كل نقطة rubric محتاجة criterion'
            score = item.get('points')
            assert isinstance(score, (int, float)) and score > 0, 'كل نقطة rubric محتاجة points موجبة'
            points.append({'criterion': str(item['criterion']).strip(), 'points': score})
        out['options'] = []
        out['correct_answer'] = model
        out['answer'] = model
        out['rubric'] = points
    else:
        raise SystemExit('نوع مش معروف: ' + t)
    out['explanation'] = q.get('explanation') or ''
    out['source_pages'] = q.get('source_pages') or lesson.get('source_pages') or ''
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--lesson', required=True)
    ap.add_argument('--questions', required=True)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    lesson = json.load(open(a.lesson, encoding='utf-8'))
    new = json.load(open(a.questions, encoding='utf-8'))
    qs = lesson.get('questions') or []
    ids = next_ids(qs, lesson.get('id') or os.path.basename(a.lesson)[:-5], len(new))
    have = set(q.get('question') for q in qs)
    added = []
    for q, qid in zip(new, ids):
        if q.get('question') in have:
            continue
        added.append(normalize(q, qid, lesson))
        have.add(q.get('question'))
    if a.dry:
        print('هيتضاف %d سؤال (منهم %d مكرر اتخطى)' % (len(added), len(new) - len(added)))
        for q in added[:3]:
            print(' ', json.dumps(q, ensure_ascii=False)[:160])
        return 0
    lesson['questions'] = qs + added
    lesson['question_count'] = len(lesson['questions'])
    with open(a.lesson, 'w', encoding='utf-8') as f:
        json.dump(lesson, f, ensure_ascii=False, indent=1)
        f.write('\n')
    # تحديث ملف الترم
    lf = lesson.get('file')
    if lf:
        term_path = os.path.join('content', os.path.dirname(lf), '..', 'term1.json')
        term_path = os.path.normpath(term_path)
        if os.path.exists(term_path):
            term = json.load(open(term_path, encoding='utf-8'))
            for u in term.get('term', {}).get('units', []):
                for l in u.get('lessons', []):
                    if l.get('file') == lf:
                        l['question_count'] = len(lesson['questions'])
            with open(term_path, 'w', encoding='utf-8') as f:
                json.dump(term, f, ensure_ascii=False, indent=1)
                f.write('\n')
    print('%s: +%d سؤال → %d' % (os.path.basename(a.lesson), len(added), len(lesson['questions'])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
