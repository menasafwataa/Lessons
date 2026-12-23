#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة: سبب الاختيار الغلط لازم يوصف الغلط نفسه.

بتمسك أربع حالات في wrong_options:
  ١) سبب بيقول إن الاختيار صح: «صواب» · «صح» · «صحيح» · correct · true · right.
     (ده علامة إن الأسباب اتزحزحت اختيارًا واحدًا: سبب الإجابة الصح وقع على أول اختيار غلط.)
  ٢) سبب بيقتبس نص اختيار تاني بالحرف، فبقى سبب خيار مش سبب الخيار اللي هو مكتوب عليه.
  ٣) سبب فاضي أو أقصر من ٨ حروف.
  ٤) سببان متطابقان لاختيارين مختلفين في السؤال نفسه.

الاستخدام:
  python3 check-wrong-option-reason.py --check              # كل المحتوى، بيخرج ١ لو فيه مشكلة
  python3 check-wrong-option-reason.py --check <ملف> [...]  # ملفات محددة
  python3 check-wrong-option-reason.py --stats              # عدّ بالمادة من غير خروج بخطأ
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'term1.json', 'past-exams.json'}
CORRECT_WORDS = {'صواب', 'صح', 'صحيح', 'صحيحة', 'مضبوط', 'correct', 'true', 'right', 'yes'}
MIN_LEN = 8


def norm(s):
    return re.sub(r'\s+', ' ', str(s or '')).strip()


def bare(s):
    t = norm(s).strip(' .:،؛!«»"\'()')
    return t.lower() in CORRECT_WORDS


def copies(doc):
    for q in doc.get('questions') or []:
        yield q
    for ex in doc.get('exams') or []:
        for it in ex.get('questions') or []:
            q = it.get('question')
            if isinstance(q, dict):
                yield q


def check_question(q):
    """يرجّع قائمة (كود، تفصيل) للمشاكل في سؤال اختيار من متعدد."""
    out = []
    if str(q.get('type') or '').lower() != 'mcq':
        return out
    opts = [norm(x) for x in (q.get('options') or [])]
    ci = q.get('correct_index')
    wrong = q.get('wrong_options') or []
    seen = {}
    for k, w in enumerate(wrong):
        if isinstance(w, dict):
            idx = w.get('option_index')
            reason = norm(w.get('reason'))
        else:
            idx, reason = None, norm(w)
        tag = 'خيار %s' % (idx if idx is not None else '?')
        if bare(reason):
            out.append(('١/سبب-صواب', '%s: «%s»' % (tag, reason)))
            continue
        if not reason or len(reason) < MIN_LEN:
            out.append(('٣/سبب-فاضي-أو-قصير', '%s: «%s»' % (tag, reason)))
            continue
        for j, o in enumerate(opts):
            if j == ci or not o or len(o) < 12:
                continue
            if reason == o:
                out.append(('٢/سبب-بيقتبس-اختيار-تاني', '%s: «%s»' % (tag, reason[:60])))
                break
        key = reason
        if key in seen and seen[key] != idx:
            out.append(('٤/سبب-مكرر-لاختيارين', '%s: «%s»' % (tag, reason[:60])))
        seen[key] = idx
    return out


def files(argv):
    paths = [a for a in argv if not a.startswith('--')]
    if paths:
        return paths
    return [f for f in sorted(glob.glob(os.path.join(ROOT, 'content/eg/**/term1/*.json'), recursive=True))
            if os.path.basename(f) not in SKIP]


def main():
    argv = sys.argv[1:]
    stats = '--stats' in argv
    total_q = 0
    bad_q = 0
    seen_ids = set()
    per = {}
    codes = {}
    for f in files(argv):
        doc = json.load(open(f, encoding='utf-8'))
        rel = os.path.relpath(f, ROOT)
        subj = '/'.join(rel.split('/')[2:4]) if rel.startswith('content/eg/') else rel
        for q in copies(doc):
            if str(q.get('type') or '').lower() != 'mcq':
                continue
            qid = (rel, q.get('id'))
            if qid in seen_ids:
                continue
            seen_ids.add(qid)
            total_q += 1
            probs = check_question(q)
            if probs:
                bad_q += 1
                per[subj] = per.get(subj, 0) + 1
                for c, _ in probs:
                    codes[c] = codes.get(c, 0) + 1
                if not stats and bad_q <= 15:
                    print('%s · %s · %s' % (rel, q.get('id'), ' · '.join('%s %s' % (c, d) for c, d in probs)))
    print('أسئلة الاختيار: %d · فيها سبب مش واصف للاختيار: %d' % (total_q, bad_q))
    if per:
        print('بالمادة: ' + ' · '.join('%s %d' % (k, v) for k, v in sorted(per.items(), key=lambda x: -x[1])))
    if codes:
        print('بالنوع: ' + ' · '.join('%s %d' % (k, v) for k, v in sorted(codes.items(), key=lambda x: -x[1])))
    if stats:
        return 0
    return 1 if bad_q else 0


if __name__ == '__main__':
    sys.exit(main())
