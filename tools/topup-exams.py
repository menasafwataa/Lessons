#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تزويد الدرس بامتحانات لحد ١٠ من بنك أسئلته نفسه.

ما بيولّدش أي سؤال جديد: كل امتحان بيتجمّع من أسئلة الدرس الموجودة والمتحقَّق منها،
بترتيب الصعوبة، و١٠ أسئلة × ١٠ درجات = ١٠٠.

  python3 tools/topup-exams.py --all            كل المواد
  python3 tools/topup-exams.py --subject content/eg/p1/math
  python3 tools/topup-exams.py --subject content/eg/p1/math --dry
"""
import argparse
import glob
import json
import os
import sys

LEVEL_LABELS = {1: 'سهل جدًا', 2: 'سهل', 3: 'متوسط', 4: 'صعب', 5: 'صعب جدًا'}
EXAM_LEVELS = [
    ('سهل جدًا', 50, 10), ('سهل', 55, 10), ('متوسط', 60, 15), ('صعب', 65, 15),
    ('صعب جدًا', 70, 20), ('مراجعة مختلطة', 65, 20), ('الاختبار النهائي', 75, 25),
]


def build_exams(lesson, lesson_id, need):
    exams = lesson.get('exams') or []
    questions = lesson.get('questions') or []
    if need <= 0 or len(questions) < 10:
        return []
    pool = sorted(questions, key=lambda q: (q.get('difficulty') or 1, str(q.get('id'))))
    easy = [q for q in pool if (q.get('difficulty') or 1) <= 2]
    mid = [q for q in pool if (q.get('difficulty') or 1) == 3]
    hard = [q for q in pool if (q.get('difficulty') or 1) >= 4]
    out = []
    used_ids = {e.get('id') for e in exams}
    base = max([e.get('level') or 0 for e in exams] or [0])
    for k in range(need):
        level = base + k + 1
        if level <= len(EXAM_LEVELS):
            label, pass_pct, minutes = EXAM_LEVELS[level - 1]
        else:
            label, pass_pct, minutes = ('تدريب إضافي %s' % str(level - len(EXAM_LEVELS)).translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')), 60, 15)
        pick = []
        for group, take in ((easy, 4), (mid, 4), (hard, 2)):
            if not group:
                continue
            for j in range(take):
                q = group[(k * 3 + j * 2) % len(group)]
                if q in pick:
                    q = group[(k * 3 + j * 2 + 1) % len(group)]
                if q not in pick:
                    pick.append(q)
        for q in pool:
            if len(pick) >= 10:
                break
            if q not in pick:
                pick.append(q)
        if len(pick) < 10:
            break
        n = level
        while '%s-exam-%d' % (lesson_id, n) in used_ids:
            n += 1
        new_id = '%s-exam-%d' % (lesson_id, n)
        used_ids.add(new_id)
        out.append({
            'id': new_id,
            'order': level, 'title': 'امتحان المستوى %d — %s' % (level, label),
            'level': level, 'level_label': label, 'total_score': 100,
            'pass_percentage': pass_pct, 'pass_score': pass_pct, 'duration_minutes': minutes,
            'questions': [{'question_id': q['id'], 'score': 10, 'question': json.loads(json.dumps(q))}
                          for q in pick[:10]],
        })
    return out


def effective_exams(path, d):
    n = len(d.get('exams') or [])
    extra = path.replace('.json', '-extra.json')
    if os.path.exists(extra):
        try:
            n += len(json.load(open(extra, encoding='utf-8')).get('exams') or [])
        except Exception:
            pass
    return n


def levels_for(exams):
    return [{
        'level': e.get('level'), 'label': e.get('level_label') or '',
        'pass_score': e.get('pass_score'), 'total_score': e.get('total_score'),
        'pass_percentage': e.get('pass_percentage'), 'minutes': e.get('duration_minutes'),
        'count': len(e.get('questions') or []),
    } for e in exams]


def process_subject(term_path, min_exams=10, dry=False):
    term = json.load(open(term_path, encoding='utf-8'))
    added = 0
    touched = 0
    for u in term.get('term', {}).get('units', []):
        for l in u.get('lessons', []):
            if not l.get('content_ready') or not l.get('file'):
                continue
            path = os.path.join('content', l['file'])
            if not os.path.exists(path):
                continue
            d = json.load(open(path, encoding='utf-8'))
            have = effective_exams(path, d)
            need = min_exams - have
            if need <= 0:
                continue
            new = build_exams(d, d.get('id') or l['id'], need)
            if not new:
                continue
            touched += 1
            added += len(new)
            if not dry:
                d['exams'] = (d.get('exams') or []) + new
                d['exam_count'] = len(d['exams'])
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump(d, f, ensure_ascii=False, indent=1)
                    f.write('\n')
                l['exam_count'] = len(d['exams'])
                l['levels'] = levels_for(d['exams'])
    if touched and not dry:
        with open(term_path, 'w', encoding='utf-8') as f:
            json.dump(term, f, ensure_ascii=False, indent=1)
            f.write('\n')
    return {'term': term_path, 'lessons': touched, 'exams': added}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--subject')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--min-exams', type=int, default=10)
    a = ap.parse_args()
    terms = []
    if a.all:
        terms = sorted(glob.glob('content/eg/*/*/term*.json'))
    elif a.subject:
        terms = sorted(glob.glob(a.subject.rstrip('/') + '/term*.json'))
    if not terms:
        print('مفيش ملفات ترم')
        return 1
    tot_l = tot_e = 0
    for t in terms:
        r = process_subject(t, a.min_exams, a.dry)
        tot_l += r['lessons']
        tot_e += r['exams']
        if r['lessons']:
            print('%-45s lessons=%3d exams=+%d' % (t, r['lessons'], r['exams']))
    print('--- total lessons=%d exams=+%d' % (tot_l, tot_e))
    return 0


if __name__ == '__main__':
    sys.exit(main())
