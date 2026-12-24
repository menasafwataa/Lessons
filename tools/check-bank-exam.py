#!/usr/bin/env python3
"""يتأكد إن كل بند في بنك الأسئلة مطابق لمضمونه في نسخة الامتحان.
ترتيب الاختيارات ممكن يختلف بين البنك والامتحان (خلط مقصود)، فالمقارنة بالمضمون:
نص السؤال · النوع · نص الإجابة الصحيحة · مجموعة الاختيارات · الصفحة · الشرح.
الاستخدام: python3 tools/check-bank-exam.py <ملفات.json> | --dir <مجلد>"""
import json, sys, glob, os

def unwrap(w):
    return w.get('question') if isinstance(w.get('question'), dict) else w

def txt(v):
    return v.strip() if isinstance(v, str) else ('' if v is None else str(v))

def sig(q):
    opts = [str(o) for o in (q.get('options') or [])]
    ci = q.get('correct_index')
    chosen = opts[ci] if isinstance(ci, int) and 0 <= ci < len(opts) else None
    return {
        'type': q.get('type'),
        'question': txt(q.get('question')),
        'answer_text': chosen,
        'answer_field': txt(q.get('answer')),
        'options': sorted(opts),
        'source_pages': txt(q.get('source_pages')),
        'explanation': txt(q.get('explanation')),
        'wrong_texts': sorted(str(w.get('option_text')) for w in (q.get('wrong_options') or [])),
    }

def check(path):
    d = json.load(open(path, encoding='utf-8'))
    bank = {q['id']: q for q in d.get('questions', []) if isinstance(q, dict) and q.get('id')}
    diffs = []
    for ex in d.get('exams', []):
        qs = ex.get('questions', [])
        if len(qs) != 10:
            diffs.append('%s: عدد الأسئلة %d (لازم 10)' % (ex.get('id'), len(qs)))
        for w in qs:
            q = unwrap(w); qid = w.get('question_id') or q.get('id')
            b = bank.get(qid)
            if not b:
                diffs.append('%s: %s مش في البنك' % (ex.get('id'), qid)); continue
            sb, se = sig(b), sig(q)
            for f in sb:
                if sb[f] != se[f]:
                    diffs.append('%s [%s]: %s — امتحان=%r بنك=%r' % (ex.get('id'), qid, f, str(se[f])[:70], str(sb[f])[:70]))
            if w.get('score') != 10:
                diffs.append('%s [%s]: score=%r (لازم 10)' % (ex.get('id'), qid, w.get('score')))
    return diffs

def main(argv):
    if '--dir' in argv:
        paths = sorted(glob.glob(os.path.join(argv[argv.index('--dir')+1], '**', '*.json'), recursive=True))
        paths = [p for p in paths if not os.path.basename(p).startswith('_')]
    else:
        paths = [a for a in argv if a.endswith('.json')]
    bad = 0
    for p in paths:
        try:
            ds = check(p)
        except Exception as e:
            print('خطأ في %s: %s' % (p, e)); bad += 1; continue
        if ds:
            bad += 1
            print('✗ %s (%d اختلاف)' % (p, len(ds)))
            for x in ds[:6]: print('   ', x)
    print('اتفحص %d ملف · فيه اختلاف في %d' % (len(paths), bad))
    return 1 if bad else 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
