#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني ملف درس كامل (٧ أقسام + ٦٠ سؤالًا + ١٠ امتحانات) للمرحلة الثانوية.
    python3 tools/gen-sec.py <src.json> [--no-register]
src فيه كمان "grade": "sec1|sec2|sec3" و"subject": <slug>.
"""
import json, os, sys

ROOT = os.getcwd()
GRADES = {
    'sec1': ('الصف الأول الثانوي', 11),
    'sec2': ('الصف الثاني الثانوي', 12),
    'sec3': ('الصف الثالث الثانوي', 13),
}
GRADE_ID = 'sec3'
SUBJECT_DIRS = {
    'arabic': 'اللغة العربية', 'arabic-story': 'اللغة العربية — القصة', 'arabic-nahw': 'اللغة العربية — النحو والصرف',
    'english': 'اللغة الإنجليزية', 'english-second-language': 'اللغة الإنجليزية — لغة ثانية',
    'french-first': 'اللغة الفرنسية', 'french-first-story': 'اللغة الفرنسية — القصة', 'french-second': 'اللغة الفرنسية — لغة ثانية',
    'math': 'الرياضيات', 'math-en': 'Mathematics', 'integrated-science': 'العلوم المتكاملة', 'integrated-science-en': 'Integrated Science',
    'pure-math-en': 'Pure Mathematics', 'general-math-en': 'General Mathematics', 'applied-math-en': 'Applied Mathematics',
    'physics-en': 'Physics', 'chemistry-en': 'Chemistry', 'biology-en': 'Biology', 'statistics-en': 'Statistics', 'statistics-fr': 'Statistique',
    'physics': 'الفيزياء', 'chemistry': 'الكيمياء', 'biology': 'الأحياء', 'statistics': 'الإحصاء',
    'pure-math': 'الرياضيات البحتة', 'applied-math': 'الرياضيات التطبيقية',
    'history': 'التاريخ', 'geography': 'جغرافيا التنمية', 'political-geography': 'الجغرافيا السياسية',
    'philosophy': 'الفلسفة والمنطق', 'psychology-sociology': 'علم النفس والاجتماع',
    'citizenship': 'المواطنة وحقوق الإنسان', 'national-education': 'التربية الوطنية',
    'islamic-religion': 'التربية الدينية الإسلامية', 'christian-religion': 'التربية الدينية المسيحية',
}
DIFF = {1: 'سهل جدًا', 2: 'سهل', 3: 'متوسط', 4: 'صعب'}
LEVEL_LABELS = ['فهم الدرس واستخراج المعلومات', 'الأفكار والمفاهيم الأساسية',
                'المصطلحات والمفردات', 'التطبيق والتحليل', 'الربط والاستنتاج',
                'مراجعة مختلطة', 'الاختبار النهائي للدرس', 'تدريب مكثف',
                'امتحان نموذجي', 'الإتقان']
LEVEL_MINUTES = [15, 15, 15, 20, 20, 20, 25, 25, 30, 30]


def num_ar(n):
    return str(n).translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩'))



def _rotate_options(qid, opts, correct):
    """توزيع الإجابة على الاختيارات بترتيب ثابت مشتق من id السؤال."""
    import hashlib
    n = len(opts)
    k = int(hashlib.sha1(qid.encode('utf-8')).hexdigest(), 16) % n
    if k == 0:
        return opts, correct
    return opts[k:] + opts[:k], (correct - k) % n

def build(src, subject):
    lid = src['id']
    qs = []
    for i, q in enumerate(src['questions'], 1):
        qid = '%s-q%02d' % (lid, i)
        diff = 1 if i <= 20 else (2 if i <= 40 else (3 if i <= 52 else 4))
        base = {'id': qid, 'type': q['t'], 'difficulty': diff,
                'difficulty_label': DIFF[diff], 'origin': 'book',
                'question': q['q'], 'source_pages': q['p']}
        if q.get('table'):
            base['table'] = q['table']
        if q['t'] == 'mcq':
            _o, _a = _rotate_options(qid, q['o'], q['a'])
            base['options'] = _o
            base['correct_index'] = _a
            base['answer'] = _o[_a]
            base['explanation'] = q['e']
            wrong = []
            for j, opt in enumerate(_o):
                if j == _a:
                    continue
                wrong.append({'option_index': j, 'option_text': opt,
                              'reason': q['w'][len(wrong)]})
            base['wrong_options'] = wrong
        elif q['t'] == 'tf':
            base['options'] = ['صح', 'غلط']
            base['correct_index'] = 0 if q['a'] else 1
            base['answer'] = 'صح' if q['a'] else 'غلط'
            base['explanation'] = q['e']
        elif q['t'] == 'fill':
            base['options'] = []
            _ans = q['ans']
            base['answers'] = _ans if isinstance(_ans, list) else [_ans]
            base['explanation'] = q['e']
        elif q['t'] == 'open':
            base['options'] = []
            base['correct_answer'] = q['ans']
            base['rubric'] = [{'criterion': c, 'points': 2 if k == 0 else 1}
                              for k, c in enumerate(q.get('rubric') or
                                                    ['المعنى صحيح ومطابق للكتاب', 'الصياغة سليمة وواضحة'])]
            base['explanation'] = q['e']
        else:
            raise SystemExit('نوع سؤال مش معروف: %r' % q['t'])
        qs.append(base)

    levels = src.get('levels') or [{'label': l, 'minutes': m}
                                   for l, m in zip(LEVEL_LABELS, LEVEL_MINUTES)]
    # قاعدة الموقع: عدد الامتحانات = min(10, bank // 10)، وكل امتحان ١٠ أسئلة
    # مختلفة تغطي البنك كله مرة واحدة، وترتيب الأنواع اختيار → صح/خطأ → إكمال → مقالي.
    type_rank = {'mcq': 0, 'tf': 1, 'fill': 2, 'open': 3}
    pool = sorted(qs, key=lambda q: type_rank.get(q['type'], 9))
    n_exams = min(10, len(pool) // 10)
    exams = []
    for k in range(1, n_exams + 1):
        picked = pool[(k - 1) * 10:k * 10]
        exams.append({
            'id': '%s-exam%d' % (lid, k),
            'level': k,
            'level_label': levels[k - 1]['label'],
            'title': 'امتحان المستوى %s — %s' % ({1: 'الأول', 2: 'الثاني', 3: 'الثالث', 4: 'الرابع',
                                                   5: 'الخامس', 6: 'السادس', 7: 'السابع', 8: 'الثامن',
                                                   9: 'التاسع', 10: 'العاشر'}[k], levels[k - 1]['label']),
            'total_score': 100,
            'pass_score': 50,
            'duration_minutes': levels[k - 1].get('minutes', 20),
            'questions': [{'question_id': q['id'], 'score': 10, 'question': q} for q in picked],
        })


    # بوابة: ممنوع تكرار جذع السؤال داخل الامتحان الواحد (التشكيل معنوي، فما بنشيلهوش)
    for _e in exams:
        _seen = set()
        for _item in _e['questions']:
            _q = _item['question']
            _t = ' '.join(str((_q.get('question') if isinstance(_q, dict) else _q) or '').split())
            if _t and _t in _seen:
                raise SystemExit('تكرار جذع السؤال داخل %s: %r' % (_e['id'], _t[:80]))
            _seen.add(_t)

    lesson = {
        'id': lid, 'unit': src.get('unit') or lid.split('-')[0], 'order': src['order'], 'type': src.get('type', 'درس'),
        'title': src['title'], 'concept': src.get('concept', ''),
        'objectives': src.get('objectives', []),
        'content_ready': True,
        'question_count': len(qs), 'exam_count': len(exams),
        'file': 'eg/%s/%s/term1/%s.json' % (GRADE_ID, subject, lid),
        'page_book': src['page_book'],
        'source_pages': src['source_pages'],
        'explanation': src['explanation'],
        'questions': qs, 'exams': exams,
    }
    return lesson


def check(src, lesson):
    errs = []
    ex = lesson['explanation']
    if len(ex) != 7:
        errs.append('عدد الأقسام %d مش ٧' % len(ex))
    if ex and ex[0]['heading'] not in ('هنعمل إيه النهاردة؟', 'ماذا نتعلم في هذا الدرس؟'):
        errs.append('أول قسم لازم «هنعمل إيه النهاردة؟» أو «ماذا نتعلم في هذا الدرس؟»')
    if ex and ex[-1]['heading'] != 'ما تعلمناه':
        errs.append('آخر قسم لازم «ما تعلمناه»')
    for s in ex:
        if not isinstance(s.get('page'), int):
            errs.append('قسم من غير رقم صفحة: %s' % s.get('heading'))
        if not s.get('body'):
            errs.append('قسم فاضي: %s' % s.get('heading'))
    from collections import Counter
    c = Counter(q['t'] for q in src['questions'])
    want = {'mcq': 28, 'tf': 12, 'fill': 12, 'open': 8}
    if dict(c) != want:
        errs.append('توزيع الأسئلة %s مش %s' % (dict(c), want))
    from collections import Counter as _C
    dist = _C(q['correct_index'] for q in lesson['questions'] if q['type'] == 'mcq')
    top = max(dist.values()) if dist else 0
    if dist and top > 12:
        errs.append('إجابات MCQ مركّزة في اختيار واحد: %s (شغّل tools/shuffle-prep3.py)' % dict(dist))
    for q in lesson['questions']:
        if not q.get('source_pages'):
            errs.append('سؤال من غير source_pages: %s' % q['id'])
    if len(lesson['questions']) != 60:
        errs.append('عدد الأسئلة %d' % len(lesson['questions']))
    for e in lesson['exams']:
        if sum(x['score'] for x in e['questions']) != 100:
            errs.append('امتحان %s مجموع درجاته مش ١٠٠' % e['id'])
        ids = [x['question_id'] for x in e['questions']]
        if len(set(ids)) != 10:
            errs.append('امتحان %s فيه سؤال مكرر' % e['id'])
    words = sum(len(p.split()) for s in ex for p in s['body'])
    return errs, words


def register(lesson, subject, unit_title=None):
    if unit_title:
        UNIT_TITLES[lesson.get('unit') or lesson['id'].split('-')[0]] = unit_title
    path = os.path.join(ROOT, 'content/eg', GRADE_ID, subject, 'term1.json')
    if os.path.exists(path):
        term = json.load(open(path, encoding='utf-8'))
    else:
        term = {
            'format_version': '4.0',
            'country': {'id': 'eg', 'name': 'مصر'},
            'grade': {'name': GRADES[GRADE_ID][0], 'order': GRADES[GRADE_ID][1]},
            'subject': {'id': subject, 'name': SUBJECT_DIRS[subject]},
            'term': {'id': 'term-1', 'name': 'الفصل الدراسي الأول',
                     'book_title': '%s — %s — الفصل الدراسي الأول' % (SUBJECT_DIRS[subject], GRADES[GRADE_ID][0]),
                     'units': []},
        }
    entry = {
        'id': lesson['id'], 'order': lesson['order'], 'type': lesson['type'],
        'title': lesson['title'], 'objectives': lesson['objectives'],
        'content_ready': True, 'question_count': lesson['question_count'],
        'exam_count': lesson['exam_count'], 'file': lesson['file'],
        'page_book': lesson['page_book'], 'source_pages': lesson['source_pages'],
        'has_explanation': True,
        'levels': [{'level': e['level'], 'label': e['level_label'], 'pass_score': 50,
                    'total_score': 100, 'pass_percentage': 50,
                    'minutes': e['duration_minutes'], 'count': 10} for e in lesson['exams']],
    }
    unit_id = lesson.get('unit') or lesson['id'].split('-')[0]
    units = term['term']['units']
    unit = next((u for u in units if u['id'] == unit_id), None)
    if unit is None:
        unit = {'id': unit_id, 'order': len(units) + 1, 'title': term_unit_title(unit_id, subject), 'lessons': []}
        units.append(unit)
    unit['lessons'] = [l for l in unit['lessons'] if l['id'] != lesson['id']]
    unit['lessons'].append(entry)
    unit['lessons'].sort(key=lambda l: l['order'])
    os.makedirs(os.path.dirname(path), exist_ok=True)
    json.dump(term, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return path


UNIT_TITLES = {}


def term_unit_title(unit_id, subject):
    return UNIT_TITLES.get(unit_id, unit_id)


def main():
    global GRADE_ID
    src_path = sys.argv[1]
    src = json.load(open(src_path, encoding='utf-8'))
    GRADE_ID = src.get('grade', 'sec3')
    subject = src['subject']
    if subject not in SUBJECT_DIRS:
        raise SystemExit('مادة مش معروفة: %s' % subject)
    lesson = build(src, subject)
    errs, words = check(src, lesson)
    if errs:
        print('أخطاء:')
        for e in errs:
            print(' -', e)
        sys.exit(1)
    out = os.path.join(ROOT, 'content', lesson['file'])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    json.dump(lesson, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('كتبت %s (%d سؤال · %d امتحان · %d كلمة شرح)' % (lesson['file'], len(lesson['questions']), len(lesson['exams']), words))
    if '--no-register' not in sys.argv:
        p = register(lesson, subject, src.get('unit_title'))
        print('سجلت في %s' % os.path.relpath(p, ROOT))


if __name__ == '__main__':
    main()
