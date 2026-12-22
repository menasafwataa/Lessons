#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني ملف درس رياضيات P2 من ملف مصدر مختصر ويسجّله في term1.json.
الاستخدام: python3 tools/gen-p2math.py tools/p2math-src/<file>.json [--no-register]
"""
import json, os, sys

DIFF = {1:'سهل جدًا',2:'سهل',3:'متوسط',4:'صعب'}
LEVELS = [('فهم الدرس واستخراج المعلومات',10),('الأفكار والمفاهيم الأساسية',10),
          ('المصطلحات والمفاهيم',10),('التطبيق والتحليل',15),('الربط والاستنتاج',15)]
AR = str.maketrans('0123456789','٠١٢٣٤٥٦٧٨٩')

def build(src):
    lid = src['id']; qs = []
    for i, q in enumerate(src['questions'], 1):
        diff = 1 if i <= 10 else (2 if i <= 18 else (3 if i <= 26 else 4))
        base = {'id': '%s-q%02d' % (lid, i), 'difficulty': diff, 'difficulty_label': DIFF[diff]}
        if q['t'] == 'mcq':
            base.update({'question': q['q'], 'options': q['o'], 'correct_index': q['a'],
                         'answer': q['o'][q['a']], 'explanation': q['e']})
        elif q['t'] == 'tf':
            base.update({'question': q['q'], 'options': ['صح','غلط'],
                         'correct_index': 0 if q['a'] else 1,
                         'answer': 'صح' if q['a'] else 'غلط', 'explanation': q['e']})
        elif q['t'] == 'fill':
            _ans = q['ans']
            base.update({'question': q['q'], 'options': [], 'answers': _ans if isinstance(_ans, list) else [_ans], 'explanation': q['e']})
        else:
            raise SystemExit('نوع مش معروف: %r' % q['t'])
        if 'p' in q: base['book_page'] = q['p']
        qs.append(base)
    exams = []
    for k in range(1, 6):
        picked = [qs[(k-1+5*j) % len(qs)] for j in range(10)]
        lbl, mins = LEVELS[k-1]
        exams.append({'id': '%s-exam-%d' % (lid, k), 'order': k,
                      'title': 'امتحان المستوى %s — %s' % (['الأول','الثاني','الثالث','الرابع','الخامس'][k-1], lbl),
                      'level': k, 'level_label': lbl, 'total_score': 100,
                      'pass_percentage': 50, 'pass_score': 50, 'duration_minutes': mins,
                      'questions': [{'question_id': q['id'], 'score': 10, 'question': q} for q in picked]})
    return {'format_version': 4.0, 'lesson': lid, 'title': src['title'], 'questions': qs,
            'exams': exams, 'explanation': src['explanation'],
            'source_pages': src['source_pages'], 'question_count': len(qs),
            'page_book': src['source_pages']}

def main():
    path = sys.argv[1]
    src = json.load(open(path, encoding='utf-8'))
    lesson = build(src)
    out = 'content/eg/p2/math/term1/%s.json' % src['id']
    json.dump(lesson, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    if '--no-register' not in sys.argv:
        tp = 'content/eg/p2/math/term1.json'
        d = json.load(open(tp, encoding='utf-8')); t = d['term']
        meta = {'id': src['id'], 'order': 0, 'type': src.get('type','درس'), 'title': src['title'],
                'question_count': len(lesson['questions']), 'exam_count': len(lesson['exams']),
                'file': 'eg/p2/math/term1/%s.json' % src['id'],
                'page_book': src['source_pages'], 'source_pages': src['source_pages']}
        placed = False
        for u in t['units']:
            if u['id'] == src['unit']:
                u['lessons'].append(meta); placed = True
                for i, l in enumerate(u['lessons'], 1): l['order'] = i
        if not placed: raise SystemExit('وحدة مش موجودة: %s' % src['unit'])
        json.dump(d, open(tp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps({'lesson': src['id'], 'questions': len(lesson['questions']),
                      'exams': len(lesson['exams']), 'file': out}, ensure_ascii=False))

main()
