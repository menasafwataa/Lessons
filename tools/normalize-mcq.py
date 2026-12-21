#!/usr/bin/env python3
"""توحيد ترتيب اختيارات أسئلة الاختيار من متعدد.

المشكلة: دروس كثيرة الإجابة الصحيحة فيها دايمًا أول اختيار، فالطالب يجاوب من غير ما يقرأ.

الحل: في الملفات «المنحطة» فقط (أكتر من 70% من إجاباتها في اختيار واحد)، نلفّ اختيارات
كل سؤال بمقدار ثابت مشتق من hash الـ id — فالتشغيل بيدي نفس النتيجة كل مرة.
بنظبط correct_index و wrong_options.option_index. مفيش تغيير في نص أي سؤال أو إجابة.

بيشتغل ملف ملف (الذاكرة ثابتة مهما كبر المحتوى).

الاستخدام:
  python3 tools/normalize-mcq.py --check   # يفحص بس ويطبع الأرقام (يفشل لو فيه مخالفة)
  python3 tools/normalize-mcq.py --fix     # يصلّح، وبعدين يفحص من جديد
"""
import glob
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'term1.json', 'past-exams.json'}


def lesson_files():
    for f in sorted(glob.glob(os.path.join(ROOT, 'content/eg/**/term1/*.json'), recursive=True)):
        if os.path.basename(f) in SKIP:
            continue
        yield f


def is_mcq(q):
    return (isinstance(q, dict) and isinstance(q.get('options'), list)
            and len(q['options']) >= 3 and isinstance(q.get('correct_index'), int)
            and isinstance(q.get('id'), str))


def question_copies(doc):
    for q in doc.get('questions') or []:
        yield q
    for ex in doc.get('exams') or []:
        for item in ex.get('questions') or []:
            q = item.get('question')
            if isinstance(q, dict):
                yield q


def rotation(qid, n, salt=0):
    key = qid if not salt else '%s#%d' % (qid, salt)
    return int(hashlib.sha1(key.encode('utf-8')).hexdigest(), 16) % n


def rotate(q, salt=0):
    opts = q['options']
    n = len(opts)
    k = rotation(q['id'], n, salt)
    if k == 0:
        return False
    q['options'] = opts[k:] + opts[:k]
    q['correct_index'] = (q['correct_index'] - k) % n
    for w in q.get('wrong_options') or []:
        if not isinstance(w, dict):
            continue
        if isinstance(w.get('option_index'), int):
            w['option_index'] = (w['option_index'] - k) % n
    return True


SKEW = 0.7  # نسبة الإجابات المسموح بيها في أي اختيار واحد؛ فوقها الدرس بيتعاد توزيعه


def inspect(path, doc):
    """(عدد الأسئلة, عدد اختيار من متعدد, محتاج إعادة توزيع؟, أخطاء, تحذيرات)"""
    rel = os.path.relpath(path, ROOT)
    mc = [q for q in (doc.get('questions') or []) if is_mcq(q)]
    counts = {}
    for q in mc:
        counts[q['correct_index']] = counts.get(q['correct_index'], 0) + 1
    top = max(counts, key=counts.get) if counts else 0
    top_n = counts.get(top, 0)
    deg = len(mc) >= 3 and top_n / len(mc) > SKEW
    errs = []
    warns = []
    if deg:
        errs.append('الإجابات متكدسة في اختيار واحد (أكتر من %d%%): %s (%d من %d في الاختيار %d)'
                    % (int(SKEW * 100), rel, top_n, len(mc), top))
    byid = {}
    for q in mc:
        byid[q['id']] = q
        if not (0 <= q['correct_index'] < len(q['options'])):
            errs.append('correct_index خارج المدى: %s %s' % (rel, q['id']))
        elif q.get('answer') and q['options'][q['correct_index']] != q['answer']:
            errs.append('correct_index مش على الإجابة الصح: %s %s' % (rel, q['id']))
        if len(set(q['options'])) != len(q['options']):
            errs.append('اختيارات مكررة: %s %s' % (rel, q['id']))
        for w in q.get('wrong_options') or []:
            if not isinstance(w, dict):
                continue
            i = w.get('option_index')
            if isinstance(i, int) and (i < 0 or i >= len(q['options']) or q['options'][i] != w.get('option_text')):
                warns.append('wrong_options نصه مش مطابق للاختيار: %s %s' % (rel, q['id']))
    # نسخ الامتحانات ليها ترتيب مستقل بطبيعتها؛ المهم إن كل نسخة متسقة مع نفسها
    for ex in doc.get('exams') or []:
        for item in ex.get('questions') or []:
            q = item.get('question')
            if is_mcq(q):
                if not (0 <= q['correct_index'] < len(q['options'])):
                    errs.append('نسخة امتحان: correct_index خارج المدى: %s %s' % (rel, q['id']))
                elif q.get('answer') and q['options'][q['correct_index']] != q['answer']:
                    errs.append('نسخة امتحان: correct_index مش على الإجابة الصح: %s %s' % (rel, q['id']))
                if len(set(q['options'])) != len(q['options']):
                    errs.append('نسخة امتحان: اختيارات مكررة: %s %s' % (rel, q['id']))
    return len(doc.get('questions') or []), mc, deg, errs, warns


def survey():
    q_total = mcq_total = 0
    dist = {0: 0, 1: 0, 2: 0, 3: 0}
    deg_files = 0
    errs = []
    warns = 0
    files = 0
    for path in lesson_files():
        files += 1
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
        nq, mc, deg, e, w = inspect(path, doc)
        q_total += nq
        mcq_total += len(mc)
        for q in mc:
            dist[q['correct_index']] = dist.get(q['correct_index'], 0) + 1
        deg_files += 1 if deg else 0
        errs.extend(e)
        warns += len(w)
        del doc
    return dict(files=files, q=q_total, mcq=mcq_total, dist=dist, deg=deg_files, errs=errs, warns=warns)


def main():
    mode = '--fix' if '--fix' in sys.argv else '--check'
    before = survey()
    print('ملفات %d · أسئلة %d · اختيار من متعدد %d' % (before['files'], before['q'], before['mcq']))
    print('توزيع الإجابات: %s' % before['dist'])
    print('دروس فيها تكدس (أكتر من 70%% في اختيار واحد): %d' % before['deg'])
    print('تحذيرات قديمة (نص wrong_options مش مطابق للاختيار): %d' % before['warns'])

    if mode == '--fix':
        touched = rotated = 0
        for path in lesson_files():
            with open(path, encoding='utf-8') as fh:
                doc = json.load(fh)
            nq, mc, deg, e, w = inspect(path, doc)
            if deg:
                changed = False
                for q in question_copies(doc):
                    if is_mcq(q) and rotate(q):
                        changed = True
                if changed:
                    # لو التوزيع بعد اللفّ وقع كله في مكان واحد، نلفّ سؤال زيادة
                    mc2 = [q for q in (doc.get('questions') or []) if is_mcq(q)]
                    if len({q['correct_index'] for q in mc2}) == 1:
                        for q in question_copies(doc):
                            if is_mcq(q):
                                n = len(q['options'])
                                q['options'] = q['options'][1:] + q['options'][:1]
                                q['correct_index'] = (q['correct_index'] - 1) % n
                                for w in q.get('wrong_options') or []:
                                    if not isinstance(w, dict):
                                        continue
                                    if isinstance(w.get('option_index'), int):
                                        w['option_index'] = (w['option_index'] - 1) % n
                    touched += 1
                    rotated += len(mc)
                    with open(path, 'w', encoding='utf-8') as fh:
                        json.dump(doc, fh, ensure_ascii=False, indent=1)
                        fh.write('\n')
            del doc
        print('اتصلّح: %d درس · %d سؤال اتغيّر ترتيب اختياراته' % (touched, rotated))
        # ملفات قليلة ممكن يفضل فيها تكدس بسبب الصدفة؛ بندوّرها ببذرة تانية
        retried = 0
        for salt in range(1, 9):
            remaining = []
            for path in lesson_files():
                with open(path, encoding='utf-8') as fh:
                    doc = json.load(fh)
                mc = [q for q in (doc.get('questions') or []) if is_mcq(q)]
                if len(mc) >= 3:
                    c = {}
                    for q in mc:
                        c[q['correct_index']] = c.get(q['correct_index'], 0) + 1
                    if max(c.values()) / len(mc) > SKEW:
                        remaining.append(path)
                del doc
            if not remaining:
                break
            for path in remaining:
                with open(path, encoding='utf-8') as fh:
                    doc = json.load(fh)
                for q in question_copies(doc):
                    if is_mcq(q):
                        rotate(q, salt)
                with open(path, 'w', encoding='utf-8') as fh:
                    json.dump(doc, fh, ensure_ascii=False, indent=1)
                    fh.write('\n')
                retried += 1
                del doc
        print('إعادة توزيع إضافية لـ %d ملف' % retried)

    after = survey()
    shares = {i: round(100.0 * after['dist'].get(i, 0) / max(after['mcq'], 1), 1) for i in range(4)}
    print('بعد: أسئلة %d · اختيار من متعدد %d · توزيع %s · نسب %s'
          % (after['q'], after['mcq'], after['dist'], shares))
    print('دروس فيها تكدس بعد: %d' % after['deg'])
    print('تحذيرات قديمة بعد: %d' % after['warns'])

    problems = list(after['errs'])
    if max(shares.values()) > 30 or min(shares.values()) < 18:
        problems.append('توزيع الإجابات مش متقارب: %s' % shares)
    if after['q'] != before['q'] or after['mcq'] != before['mcq']:
        problems.append('عدد الأسئلة اتغيّر: قبل %d/%d بعد %d/%d'
                        % (before['q'], before['mcq'], after['q'], after['mcq']))
    if after['warns'] != before['warns']:
        problems.append('عدد تحذيرات wrong_options اتغيّر: قبل %d بعد %d'
                        % (before['warns'], after['warns']))
    if problems:
        print('مخالفات: %d' % len(problems))
        for p in problems[:20]:
            print('  -', p)
        sys.exit(1)
    print('سليم: مفيش درس فيه أكتر من 70% من الإجابات في اختيار واحد، التوزيع متقارب، كل correct_index على الإجابة الصح، وعدد الأسئلة زي ما هو.')


if __name__ == '__main__':
    main()
