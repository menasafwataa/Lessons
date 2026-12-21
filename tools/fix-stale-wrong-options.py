#!/usr/bin/env python3
"""إصلاح wrong_options البايتة (نص مش موجود في الاختيارات الحالية).

المشكلة: أسئلة اتغيّرت اختياراتها بعد التوليد، وwrong_options فضلت شايلة نصوص وأفهارس
من النسخة القديمة — فبعضها كان بيشاور على الاختيار الصح نفسه.

الإصلاح: بنشيل كل بند نصّه مش موجود في الاختيارات، وبنكمّل الأختيارات الغلط الناقصة
من الاختيارات الحالية، وسبب كل اختيار غلط بيتكتب من شرح الدرس نفسه (مش جملة عامة).
لو السؤال ملوش شرح، البند بيتشال وبنسيب الاختيار — مفيش اختراع نص.

  python3 tools/fix-stale-wrong-options.py --check
  python3 tools/fix-stale-wrong-options.py --fix
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'term1.json', 'past-exams.json'}
ARABIC = re.compile(r'[\u0600-\u06FF]')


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


def stale(q):
    """عدد البنود الخربانة: نص مش موجود في الاختيارات، أو بتشاور على الاختيار الصح، أو مكررة."""
    opts = q.get('options')
    if not isinstance(opts, list) or len(opts) < 2 or not isinstance(q.get('correct_index'), int):
        return 0
    ci = q['correct_index']
    n = 0
    seen = set()
    for w in q.get('wrong_options') or []:
        if not isinstance(w, dict):
            continue
        t = w.get('option_text')
        if not isinstance(t, str) or t not in opts:
            n += 1
            continue
        k = opts.index(t)
        if k == ci or k in seen:
            n += 1
            continue
        seen.add(k)
        r = w.get('reason')
        if not isinstance(r, str) or not r.strip():
            n += 1
    return n


def reason_for(q, opt):
    ans = str(q.get('answer') or (q['options'][q['correct_index']] if isinstance(q.get('correct_index'), int) else '')).strip()
    expl = str(q.get('explanation') or '').strip()
    if not expl:
        return None
    if not expl.endswith(('.', '!', '؟', '?')):
        expl += '.'
    text = '%s %s' % (q.get('question') or '', opt)
    if ARABIC.search(text):
        tail = '' if ans and ans in expl else (' الصواب %s.' % ans if ans else '')
        return '«%s» غلط: %s%s' % (opt, expl, tail)
    tail = '' if ans and ans in expl else (' La réponse est %s.' % ans if ans else '')
    return '«%s» est faux : %s%s' % (opt, expl, tail)


def repair(q):
    """يرجّع (عدد البنود المشالة، عدد المضافة)."""
    opts = q['options']
    ci = q['correct_index']
    kept = []
    seen = set()
    filled = 0
    for w in q.get('wrong_options') or []:
        if not isinstance(w, dict):
            continue
        i, t = w.get('option_index'), w.get('option_text')
        if not isinstance(t, str) or t not in opts:
            continue                      # بند بايت → يتشال
        k = opts.index(t)
        if k == ci or k in seen:
            continue                      # بيشاور على الصح أو مكرر
        if not isinstance(i, int) or i != k:
            w['option_index'] = k
        r = w.get('reason')
        if not isinstance(r, str) or not r.strip():
            fresh = reason_for(q, t)
            if fresh is None:
                continue                  # مفيش شرح → البند يتشال
            w['reason'] = fresh
            filled += 1
        seen.add(k)
        kept.append(w)
    added = 0
    for k, opt in enumerate(opts):
        if k == ci or k in seen:
            continue
        r = reason_for(q, opt)
        if r is None:
            continue                      # مفيش شرح → نسيب الاختيار من غير سبب
        kept.append({'option_index': k, 'option_text': opt, 'reason': r})
        seen.add(k)
        added += 1
    kept.sort(key=lambda w: w['option_index'])
    q['wrong_options'] = kept
    return added, filled


def main():
    fix_mode = '--fix' in sys.argv
    n_files = n_q = n_stale = 0
    added_total = dropped_total = filled_total = 0
    for path in files():
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
        touched = False
        for q in copies(doc):
            s = stale(q)
            if not s:
                continue
            n_q += 1
            n_stale += s
            if fix_mode:
                before = len(q.get('wrong_options') or [])
                added, filled = repair(q)
                added_total += added
                filled_total += filled
                dropped_total += before + added - len(q['wrong_options'])
                touched = True
        if touched:
            n_files += 1
            with open(path, 'w', encoding='utf-8') as fh:
                json.dump(doc, fh, ensure_ascii=False, indent=1)
                fh.write('\n')
        del doc
    print('بنود بايتة: %d في %d سؤال' % (n_stale, n_q))
    if fix_mode:
        print('اتصلّح: %d ملف · اتضاف %d سبب · اتكتب %d سبب ناقص · اتشال %d بند' % (n_files, added_total, filled_total, dropped_total))
    left = 0
    for path in files():
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
        for q in copies(doc):
            left += stale(q)
        del doc
    print('باقي بعد الإصلاح: %d' % left)
    if left:
        sys.exit(1)


if __name__ == '__main__':
    main()
