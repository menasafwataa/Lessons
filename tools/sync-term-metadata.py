#!/usr/bin/env python3
"""مزامنة عدّ الأسئلة والامتحانات في term1.json مع ملفات الدروس.

المشكلة: term1.json فيه question_count/exam_count مكتوبين بإيد من زمن التوليد، وبعضهم
قديم أو فاضي، فالموقع بيعرض عدّ أقل من الحقيقي.

الإصلاح: العدّ يتقرأ من ملف الدرس نفسه (len(questions) و len(exams)) ويتكتب في term1.json.
مفيش أي تغيير في ملفات الدروس — ميتاداتا بس.

  python3 tools/sync-term-metadata.py --check   # بوابة: يفشل لو فيه عدّ مش مطابق
  python3 tools/sync-term-metadata.py --fix
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, 'content')


def terms():
    for f in sorted(glob.glob(os.path.join(CONTENT, 'eg/*/*/term1.json'))):
        yield f


def lesson_path(term_path, entry):
    rel = entry.get('file')
    if not rel:
        return None
    for cand in (os.path.join(CONTENT, rel),
                 os.path.join(os.path.dirname(term_path), os.path.basename(rel)),
                 os.path.join(os.path.dirname(term_path), 'term1', os.path.basename(rel))):
        if os.path.exists(cand):
            return cand
    return None


def counts(path):
    with open(path, encoding='utf-8') as fh:
        doc = json.load(fh)
    return len(doc.get('questions') or []), len(doc.get('exams') or [])


MISSING = []


def survey():
    """يرجّع (دروس، عدّ قديم للأسئلة، عدّ قديم للامتحانات، دروس مش مطابقة، ملفات ناقصة)"""
    n_lessons = old_q = old_e = mismatch = missing = 0
    MISSING.clear()
    for tp in terms():
        with open(tp, encoding='utf-8') as fh:
            doc = json.load(fh)
        for unit in doc.get('term', {}).get('units', []):
            for entry in unit.get('lessons', []):
                lp = lesson_path(tp, entry)
                if lp is None:
                    missing += 1
                    MISSING.append((tp, entry.get('id'), entry.get('file')))
                    continue
                n_lessons += 1
                q, e = counts(lp)
                oq, oe = entry.get('question_count'), entry.get('exam_count')
                old_q += oq if isinstance(oq, int) else 0
                old_e += oe if isinstance(oe, int) else 0
                if oq != q or oe != e:
                    mismatch += 1
        del doc
    return n_lessons, old_q, old_e, mismatch, missing


def main():
    fix_mode = '--fix' in sys.argv
    n_lessons, old_q, old_e, mismatch, missing = survey()
    real_q = real_e = 0
    for tp in terms():
        with open(tp, encoding='utf-8') as fh:
            doc = json.load(fh)
        for unit in doc.get('term', {}).get('units', []):
            for entry in unit.get('lessons', []):
                lp = lesson_path(tp, entry)
                if lp is None:
                    continue
                q, e = counts(lp)
                real_q += q
                real_e += e
        del doc
    print('دروس: %d · عدّ term1.json قبل: %d سؤال / %d امتحان · العدّ الحقيقي في الملفات: %d / %d'
          % (n_lessons, old_q, old_e, real_q, real_e))
    print('دروس عدّها مش مطابق: %d · دروس ملفها مش موجود: %d' % (mismatch, missing))

    if fix_mode:
        touched = fixed = 0
        for tp in terms():
            with open(tp, encoding='utf-8') as fh:
                doc = json.load(fh)
            changed = False
            for unit in doc.get('term', {}).get('units', []):
                for entry in unit.get('lessons', []):
                    lp = lesson_path(tp, entry)
                    if lp is None:
                        continue
                    q, e = counts(lp)
                    hit = False
                    if entry.get('question_count') != q:
                        entry['question_count'] = q
                        hit = True
                    if entry.get('exam_count') != e:
                        entry['exam_count'] = e
                        hit = True
                    if hit:
                        changed = True
                        fixed += 1
            if changed:
                touched += 1
                with open(tp, encoding='utf-8') as fh:
                    one_line = fh.read().count('\n') <= 1
                with open(tp, 'w', encoding='utf-8') as fh:
                    if one_line:
                        fh.write(json.dumps(doc, ensure_ascii=False, separators=(',', ':')))
                        fh.write('\n')
                    else:
                        json.dump(doc, fh, ensure_ascii=False, indent=1)
                        fh.write('\n')
            del doc
        print('اتصلّح: %d ملف' % touched)

    n2, after_q, after_e, left, missing2 = survey()
    if fix_mode:
        print('عدّ term1.json بعد: %d سؤال / %d امتحان · لسه مش مطابق: %d' % (after_q, after_e, left))
    else:
        print('(وضع الفحص: مفيش تعديل) — محتاج --fix عشان يتصلح')
    for tp, lid, rel in MISSING:
        print('ملف الدرس مش موجود: %s · الدرس %s · المسار في term1: %s'
              % (os.path.relpath(tp, ROOT), lid, rel))
    if fix_mode and (after_q != real_q or after_e != real_e):
        print('خطأ: العدّ بعد الإصلاح مش مطابق للعدّ الحقيقي في ملفات الدروس')
        sys.exit(1)
    if left:
        sys.exit(1)


if __name__ == '__main__':
    main()
