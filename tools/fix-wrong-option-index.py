#!/usr/bin/env python3
"""تصحيح option_index في wrong_options لما النص موجود في الاختيارات لكن الفهرس غلط.

بيشتغل على الحالة الآمنة بس: نص wrong_options موجود حرفيًّا في options مرة واحدة،
والفهرس المكتوب غلط → نصحّح الفهرس. أي نص مش موجود في الاختيارات، أو موجود أكتر من
مرة (غامض)، بنسيبه ونعدّه في التقرير — مفيش أي اختراع نص.

  python3 tools/fix-wrong-option-index.py --check
  python3 tools/fix-wrong-option-index.py --fix
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'term1.json', 'past-exams.json'}


def files():
    for f in sorted(glob.glob(os.path.join(ROOT, 'content/eg/**/term1/*.json'), recursive=True)):
        if os.path.basename(f) not in SKIP:
            yield f


def copies(doc):
    for q in doc.get('questions') or []:
        yield q
    for ex in doc.get('exams') or []:
        for item in ex.get('questions') or []:
            q = item.get('question')
            if isinstance(q, dict):
                yield q


def classify(q):
    """(قابل للإصلاح؟ فهرس جديد, مفيش تطابق, غامض)"""
    opts = q.get('options')
    if not isinstance(opts, list) or len(opts) < 2:
        return None
    fix = []
    absent = 0
    ambiguous = 0
    for w in q.get('wrong_options') or []:
        if not isinstance(w, dict):
            continue
        i, t = w.get('option_index'), w.get('option_text')
        if not isinstance(i, int) or not isinstance(t, str):
            continue
        if 0 <= i < len(opts) and opts[i] == t:
            continue
        hits = [k for k, o in enumerate(opts) if o == t]
        if len(hits) == 1:
            fix.append((w, hits[0]))
        elif not hits:
            absent += 1
        else:
            ambiguous += 1
    return fix, absent, ambiguous


def survey():
    stats = dict(files=0, q=0, options=0, fixable=0, absent=0, ambiguous=0, questions_touched=0)
    for path in files():
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
        stats['files'] += 1
        for q in doc.get('questions') or []:
            if isinstance(q.get('options'), list):
                stats['q'] += 1
                stats['options'] += len(q['options'])
        for q in copies(doc):
            r = classify(q)
            if not r:
                continue
            fix, absent, ambiguous = r
            stats['fixable'] += len(fix)
            stats['absent'] += absent
            stats['ambiguous'] += ambiguous
            if fix:
                stats['questions_touched'] += 1
        del doc
    return stats


def main():
    fix_mode = '--fix' in sys.argv
    before = survey()
    print('قبل: ملفات %d · أسئلة %d · اختيارات %d' % (before['files'], before['q'], before['options']))
    print('     فهارس غلط قابلة للإصلاح: %d (في %d سؤال)' % (before['fixable'], before['questions_touched']))
    print('     نص مش موجود في الاختيارات: %d · نص مكرر (غامض): %d' % (before['absent'], before['ambiguous']))

    if fix_mode:
        touched = 0
        for path in files():
            with open(path, encoding='utf-8') as fh:
                doc = json.load(fh)
            changed = False
            for q in copies(doc):
                r = classify(q)
                if not r:
                    continue
                for w, new_i in r[0]:
                    w['option_index'] = new_i
                    changed = True
            if changed:
                touched += 1
                with open(path, 'w', encoding='utf-8') as fh:
                    json.dump(doc, fh, ensure_ascii=False, indent=1)
                    fh.write('\n')
            del doc
        print('اتصلّح: %d ملف' % touched)

    after = survey()
    print('بعد: أسئلة %d · اختيارات %d · فهارس غلط قابلة للإصلاح: %d · نص مش موجود: %d · غامض: %d'
          % (after['q'], after['options'], after['fixable'], after['absent'], after['ambiguous']))
    problems = []
    if after['q'] != before['q'] or after['options'] != before['options']:
        problems.append('عدد الأسئلة أو الاختيارات اتغيّر')
    if fix_mode and after['fixable']:
        problems.append('لسه فيه %d فهرس غلط' % after['fixable'])
    if after['absent'] != before['absent'] or after['ambiguous'] != before['ambiguous']:
        problems.append('الحالات غير القابلة للإصلاح اتغيّرت')
    if problems:
        for p in problems:
            print(' -', p)
        sys.exit(1)
    print('سليم: كل فهرس بيشاور على نصه، وعدد الأسئلة والاختيارات زي ما هو.')


if __name__ == '__main__':
    main()
