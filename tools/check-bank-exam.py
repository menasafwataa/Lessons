#!/usr/bin/env python3
"""يتأكد إن كل بند في بنك الأسئلة مطابق لمضمونه في نسخة الامتحان.
ترتيب الاختيارات ممكن يختلف بين البنك والامتحان (خلط مقصود)، فالمقارنة بالمضمون:
نص السؤال · النوع · نص الإجابة الصحيحة · مجموعة الاختيارات · الصفحة · الشرح.

تصنيفين للاختلاف:
  * «نقص حقل في البنك» — بند البنك مفيهوش الحقل خالص والامتحان فيه قيمة (مثال: type).
    ده عُرف قديم في المحتوى، بيتطبع في قسم منفصل، ومش بيوقف الرفع.
  * «اختلاف حقيقي» — أي فرق تاني (نص · خيارات · إجابة · شرح · صفحات · score · عدد أسئلة).
    ده اللي بيوقف الرفع، **بس لما يكون جديد** مقارنة بالحالة قبل الباتش.

القديم (الدَّين القائم) بيتطبع كل مرة وبيتفضل ظاهر، ومش بيوقف رفع سليم.
الاستخدام: python3 tools/check-bank-exam.py <ملفات.json> | --dir <مجلد> [--base origin/main]
"""
import json, sys, glob, os, subprocess

MISSING = 'نقص-حقل-في-البنك'
REAL = 'اختلاف-حقيقي'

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

def diffs_of(d, is_paper=False):
    """قايمة (نوع, نص) — النص ثابت عشان نقدر نقارن بالحالة القديمة.

    is_paper: ورقة ترم/نموذج استرشادي (past-exams.json). دي مش امتحان درس:
    عدد بنودها حر (١٩ بند مثلًا) وبنودها مش مربوطة بـquestion_id في البنك،
    فقواعد شكل امتحان الدرس (١٠ بنود · score=10 · كل بند في البنك) مش بتنطبق عليها.
    المقارنة بالبنك بتفضل شغالة لأي بند عنده question_id موجود فعلًا.
    """
    bank = {q['id']: q for q in d.get('questions', []) if isinstance(q, dict) and q.get('id')}
    out = []
    for ex in d.get('exams', []):
        qs = ex.get('questions', [])
        if len(qs) != 10 and not is_paper:
            out.append((REAL, '%s: عدد الأسئلة %d (لازم 10)' % (ex.get('id'), len(qs))))
        for w in qs:
            q = unwrap(w); qid = w.get('question_id') or q.get('id')
            b = bank.get(qid)
            if not b:
                # ورقة ترم ببند حر مش مربوط بالبنك: مش عيب. لكن لو فيه question_id
                # ومش موجود في البنك، ده عيب حقيقي وبيتبلّغ زي العادي.
                if is_paper and not w.get('question_id'):
                    continue
                out.append((REAL, '%s: %s مش في البنك' % (ex.get('id'), qid))); continue
            sb, se = sig(b), sig(q)
            for f in sb:
                if sb[f] != se[f]:
                    msg = '%s [%s]: %s — امتحان=%r بنك=%r' % (ex.get('id'), qid, f, str(se[f])[:70], str(sb[f])[:70])
                    # نقص حقل: البنك None والامتحان فيه قيمة
                    if sb[f] in (None, '', [], 'None') and se[f] not in (None, '', [], 'None'):
                        out.append((MISSING, msg))
                    else:
                        out.append((REAL, msg))
            if w.get('score') != 10 and not is_paper:
                out.append((REAL, '%s [%s]: score=%r (لازم 10)' % (ex.get('id'), qid, w.get('score'))))
    return out

def _is_paper(path):
    return os.path.basename(path) == 'past-exams.json'


def check(path):
    return diffs_of(json.load(open(path, encoding='utf-8')), is_paper=_is_paper(path))

def base_diffs(path, base):
    """اختلافات نفس الملف في الحالة اللي قبل الباتش. مفيش مرجع = مفيش دَين قديم."""
    if not base:
        return set()
    try:
        blob = subprocess.check_output(['git', 'show', '%s:%s' % (base, path)], stderr=subprocess.DEVNULL)
    except Exception:
        return set()
    try:
        d = json.loads(blob.decode('utf-8'))
    except Exception:
        return set()
    return set(diffs_of(d, is_paper=_is_paper(path)))

def main(argv):
    base = 'origin/main'
    if '--base' in argv:
        base = argv[argv.index('--base')+1]
    if '--no-base' in argv:
        base = None
    if '--dir' in argv:
        paths = sorted(glob.glob(os.path.join(argv[argv.index('--dir')+1], '**', '*.json'), recursive=True))
        paths = [p for p in paths if not os.path.basename(p).startswith('_')]
    else:
        skip = {'--base'}
        args = list(argv)
        for i, a in enumerate(argv):
            if a in skip: args[i] = None
            if i and argv[i-1] in skip: args[i] = None
        paths = [a for a in args if a and a.endswith('.json')]
    new_files = debt_files = 0
    new_missing = 0
    for p in paths:
        try:
            cur = check(p)
        except Exception as e:
            print('خطأ في %s: %s' % (p, e)); new_files += 1; continue
        if not cur:
            continue
        old = base_diffs(p, base)
        cur_keys = {(k, m) for k, m in cur}
        new = sorted(x for x in cur_keys if x not in old)
        debt = sorted(x for x in cur_keys if x in old)
        new_real = [x for x in new if x[0] == REAL]
        new_miss = [x for x in new if x[0] == MISSING]
        tag = []
        if new_real: tag.append('جديد حقيقي: %d' % len(new_real))
        if new_miss: tag.append('جديد نقص-حقل: %d' % len(new_miss))
        if debt: tag.append('دَين قائم: %d' % len(debt))
        print('✗ %s (%s)' % (p, ' · '.join(tag)))
        for k, m in new_real[:6]: print('    [جديد]', m)
        for k, m in new_miss[:3]: print('    [جديد-نقص-حقل]', m)
        for k, m in debt[:3]: print('    [دَين]', m)
        if len(debt) > 3: print('    … و%d دَين قائم كمان' % (len(debt)-3))
        if new_real: new_files += 1
        elif new_miss: new_missing += 1
        else: debt_files += 1
    print('اتفحص %d ملف · جديد حقيقي في %d · جديد نقص-حقل في %d · دَين قائم في %d'
          % (len(paths), new_files, new_missing, debt_files))
    if new_files:
        print('⛔ الرفع يتوقف: فيه اختلاف جديد حقيقي بين البنك ونسخة الامتحان.')
        return 1
    print('تمام: مفيش اختلاف جديد حقيقي (الدَّين القديم مسجّل فوق ومش موقف).')
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
