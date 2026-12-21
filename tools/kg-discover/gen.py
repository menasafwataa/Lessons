#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني مادة اكتشف لكي جي ١ وكي جي ٢ من ملفات البيانات في data/.

الاستخدام:  python3 tools/kg-discover/gen.py kg1
            python3 tools/kg-discover/gen.py kg2

كل ملف data/<lesson>.txt فيه: lesson · page · obj · sec · mcq · tf · fill · open
والمولّد بيطلع ملف الدرس + term1.json بنفس شكل باقي المواد (format 4.0).
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(HERE, 'data')

LEVELS = [
    {'level': 1, 'label': 'سهل جدًا', 'pass_score': 50, 'total_score': 100, 'pass_percentage': 50, 'minutes': 10, 'count': 10},
    {'level': 2, 'label': 'سهل', 'pass_score': 55, 'total_score': 100, 'pass_percentage': 55, 'minutes': 10, 'count': 10},
    {'level': 3, 'label': 'متوسط', 'pass_score': 60, 'total_score': 100, 'pass_percentage': 60, 'minutes': 15, 'count': 10},
    {'level': 4, 'label': 'صعب', 'pass_score': 65, 'total_score': 100, 'pass_percentage': 65, 'minutes': 15, 'count': 10},
    {'level': 5, 'label': 'صعب جدًا', 'pass_score': 70, 'total_score': 100, 'pass_percentage': 70, 'minutes': 20, 'count': 10},
]
DIFF_LABEL = {1: 'سهل جدًا', 2: 'سهل', 3: 'متوسط', 4: 'صعب', 5: 'صعب جدًا'}


def parse(path):
    head, pages = None, {}
    rows = {'obj': [], 'sec': [], 'mcq': [], 'tf': [], 'fill': [], 'open': []}
    with open(path, encoding='utf-8') as fh:
        for raw in fh:
            line = raw.rstrip('\n')
            if not line.strip() or line.lstrip().startswith('#'):
                continue
            kind, _, rest = line.partition('|')
            parts = rest.split('|')
            if kind == 'lesson':
                head = {'id': parts[0], 'title': parts[1], 'page': int(parts[2]),
                        'pages': parts[3], 'unit': parts[4], 'order': int(parts[5])}
            elif kind == 'page':
                pages[int(parts[0])] = parts[1]
            elif kind == 'obj':
                rows['obj'].append(rest.strip())
            elif kind == 'sec':
                rows['sec'].append({'heading': parts[0], 'page': int(parts[1]),
                                    'body': [b for b in parts[2].split(';;') if b.strip()]})
            elif kind == 'mcq':
                rows['mcq'].append({'q': parts[0], 'correct': parts[1],
                                    'distractors': [parts[2], parts[3], parts[4]],
                                    'page': int(parts[5])})
            elif kind == 'tf':
                rows['tf'].append({'q': parts[0], 'a': parts[1], 'page': int(parts[2])})
            elif kind == 'fill':
                rows['fill'].append({'q': parts[0], 'a': [x for x in parts[1].split('~') if x],
                                     'page': int(parts[2])})
            elif kind == 'open':
                rows['open'].append({'q': parts[0], 'a': parts[1], 'page': int(parts[2])})
            else:
                raise SystemExit('سطر مش معروف في %s: %s' % (path, kind))
    if not head:
        raise SystemExit('مفيش سطر lesson في %s' % path)
    return head, pages, rows


AR = str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')


def why(pages, page, answer):
    ar = str(page).translate(AR)
    act = pages.get(page, '')
    if act:
        return 'من نشاط «%s» صفحة %s: %s' % (act, ar, answer)
    return 'صفحة %s: %s' % (ar, answer)


def build_questions(head, pages, rows):
    lid = head['id']
    seq = []
    buckets = [rows['mcq'], rows['tf'], rows['fill'], rows['open']]
    idx = [0, 0, 0, 0]
    while any(idx[i] < len(buckets[i]) for i in range(4)):
        for i in range(4):
            if idx[i] < len(buckets[i]):
                seq.append((i, buckets[i][idx[i]]))
                idx[i] += 1
    out = []
    for n, (kind, item) in enumerate(seq, 1):
        diff = (n - 1) % 5 + 1
        qid = '%s-q%02d' % (lid, n)
        page = item['page']
        if kind == 0:
            opts = [item['correct']] + item['distractors']
            q = {'id': qid, 'type': 'mcq', 'difficulty': diff, 'difficulty_label': DIFF_LABEL[diff],
                 'origin': 'book', 'question': item['q'], 'options': opts,
                 'correct_index': 0, 'answer': item['correct'],
                 'explanation': why(pages, page, item['correct']), 'book_page': page}
        elif kind == 1:
            q = {'id': qid, 'type': 'true_false', 'difficulty': diff, 'difficulty_label': DIFF_LABEL[diff],
                 'origin': 'book', 'question': item['q'], 'options': ['صح', 'خطأ'],
                 'correct_index': 0 if item['a'] == 'صح' else 1, 'answer': item['a'],
                 'explanation': why(pages, page, item['a']), 'book_page': page}
        elif kind == 2:
            q = {'id': qid, 'type': 'fill', 'difficulty': diff, 'difficulty_label': DIFF_LABEL[diff],
                 'origin': 'book', 'question': item['q'], 'options': [],
                 'answers': item['a'], 'answer': item['a'][0],
                 'explanation': why(pages, page, item['a'][0]), 'book_page': page}
        else:
            q = {'id': qid, 'type': 'open', 'difficulty': diff, 'difficulty_label': DIFF_LABEL[diff],
                 'origin': 'book', 'question': item['q'], 'options': [],
                 'correct_answer': item['a'], 'answer': item['a'],
                 'explanation': 'نموذج الإجابة: ' + item['a'], 'book_page': page}
        out.append(q)
    return out


def build_exams(head, qs):
    lid = head['id']
    by_diff = {}
    for q in qs:
        by_diff.setdefault(q['difficulty'], []).append(q['id'])
    exams = []
    plan = [
        (1, 1, 'امتحان المستوى الأول — سهل جدًا', 50, 10),
        (2, 2, 'امتحان المستوى الثاني — سهل', 55, 10),
        (3, 3, 'امتحان المستوى الثالث — متوسط', 60, 15),
        (4, 4, 'امتحان المستوى الرابع — صعب', 65, 15),
        (5, 5, 'امتحان المستوى الخامس — صعب جدًا', 70, 20),
    ]
    for order, (lvl, level_no, title, pct, mins) in enumerate(plan, 1):
        ids = by_diff.get(level_no, [])[:10]
        exams.append({'id': '%s-exam-%d' % (lid, order), 'order': order, 'title': title,
                      'level': lvl, 'level_label': LEVELS[level_no - 1]['label'],
                      'total_score': 100, 'pass_percentage': pct, 'pass_score': pct,
                      'duration_minutes': mins,
                      'questions': [{'question_id': i, 'score': 10} for i in ids]})
    all_ids = [q['id'] for q in qs]
    extras = [
        ('مراجعة مختلطة', 65, 20, all_ids[0:60:6]),
        ('الاختبار النهائي', 75, 25, all_ids[3:60:6]),
        ('تدريب إضافي ١', 60, 15, all_ids[1:60:6]),
        ('تدريب إضافي ٢', 60, 15, all_ids[4:60:6]),
        ('تدريب إضافي ٣', 60, 15, all_ids[2:60:6]),
    ]
    for k, (title, pct, mins, ids) in enumerate(extras, 6):
        ids = ids[:10]
        assert len(ids) == 10, (title, len(ids))
        exams.append({'id': '%s-exam-%d' % (lid, k), 'order': k, 'title': title,
                      'level': k, 'level_label': title,
                      'total_score': 100, 'pass_percentage': pct, 'pass_score': pct,
                      'duration_minutes': mins,
                      'questions': [{'question_id': i, 'score': 10} for i in ids]})
    return exams


def main():
    grade = sys.argv[1]
    spec = json.load(open(os.path.join(HERE, '%s.json' % grade), encoding='utf-8'))
    out_dir = os.path.join(ROOT, 'content', 'eg', grade, 'discover', 'term1')
    os.makedirs(out_dir, exist_ok=True)
    units = {}
    for name in sorted(os.listdir(DATA)):
        if not name.startswith(grade + '-') or not name.endswith('.txt'):
            continue
        head, pages, rows = parse(os.path.join(DATA, name))
        qs = build_questions(head, pages, rows)
        lesson = {'format_version': '4.0', 'lesson': head['id'], 'title': head['title'],
                  'questions': qs, 'exams': build_exams(head, qs),
                  'explanation': rows['sec'], 'source_pages': head['pages'],
                  'question_count': len(qs)}
        with open(os.path.join(out_dir, head['id'] + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(lesson, fh, ensure_ascii=False, indent=1)
        units.setdefault(head['unit'], []).append((head['order'], head, len(qs), len(lesson['exams'])))
        print('%s: %d سؤال · %d امتحان · %d أقسام' % (head['id'], len(qs), len(lesson['exams']), len(rows['sec'])))
    unit_list = []
    for u in spec['units']:
        lessons = []
        for order, head, nq, ne in sorted(units.get(u['id'], [])):
            lessons.append({'id': head['id'], 'order': order, 'title': head['title'], 'type': 'درس',
                            'page_book': head['page'],
                            'objectives': parse(os.path.join(DATA, '%s-%s.txt' % (grade, head['id'])))[2]['obj'],
                            'file': 'eg/%s/discover/term1/%s.json' % (grade, head['id']),
                            'content_ready': True, 'question_count': nq, 'exam_count': ne,
                            'has_explanation': True, 'levels': LEVELS,
                            'source_pages': 'صفحات الكتاب ' + head['pages']})
        unit_list.append({'id': u['id'], 'order': u['order'], 'title': u['title'], 'lessons': lessons})
    term = {'format_version': '4.0', 'country': 'eg', 'grade': spec['grade'],
            'subject': {'id': 'discover', 'name': 'اكتشف'},
            'term': {'id': 'term-1', 'name': 'الفصل الدراسي الأول',
                     'book_title': spec['book_title'], 'book_source': spec['book_source'],
                     'units': unit_list}}
    with open(os.path.join(ROOT, 'content', 'eg', grade, 'discover', 'term1.json'), 'w', encoding='utf-8') as fh:
        json.dump(term, fh, ensure_ascii=False, indent=1)
    print('تم: %s' % os.path.join('content/eg', grade, 'discover'))


if __name__ == '__main__':
    main()
