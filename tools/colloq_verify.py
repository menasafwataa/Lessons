#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص سلامة باتش تحويل العامية: بيقارن نسخة قبل ونسخة بعد ويتأكد إن:

1) مفيش أي تغيير في بنية الأسئلة: نفس الملفات، نفس الأسئلة، نفس correct_index،
   نفس عدد الخيارات وترتيبها، نفس النوع والدرجة.
2) كل نص اتغيّر لازم يكون موجود في خريطة التحويل (مفيش تغيير بره الخريطة).
3) الإجابة المعلَّمة فضلت مطابقة لنص الخيار الصح بعد التحويل.
4) مفيش نص فاضي ولا نص ضاع منه أكتر من نصف حروفه.

الاستخدام:
    python3 tools/colloq_verify.py p5 --before /tmp/before-p5 --map tools/colloq/p5-core.tsv
"""
import argparse
import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FORBIDDEN = {'correct_index', 'criterion', 'id', 'question_id', 'type', 'level',
             'difficulty', 'book_page', 'page_type', 'origin', 'score', 'order',
             'total_score', 'pass_score', 'pass_percentage', 'duration_minutes',
             'option_index', 'format_version'}


def load_map(paths):
    m = {}
    for p in paths:
        for line in open(p, encoding='utf-8'):
            line = line.rstrip('\n')
            if not line.strip() or line.startswith('#'):
                continue
            if ' ||| ' in line:
                a, b = line.split(' ||| ', 1)
            elif '\t' in line:
                a, b = line.split('\t', 1)
            else:
                continue
            m[a] = b
    return m


def signature(o, path=''):
    """بصمة بنيوية: كل حاجة غير النصوص المتغيرة (الأرقام، الترتيب، المعرّفات)."""
    if isinstance(o, dict):
        return {k: signature(v, path + '.' + k) for k, v in o.items() if k not in FORBIDDEN}
    if isinstance(o, list):
        return [signature(v, path + '[]') for v in o]
    return o


def strings(o, path='', out=None):
    if out is None:
        out = {}
    if isinstance(o, dict):
        for k, v in o.items():
            if k in FORBIDDEN:
                continue
            strings(v, path + '.' + k, out)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            strings(v, path + '[]', out)
    elif isinstance(o, str):
        out.setdefault(path, []).append(o)
    return out


def structural_keys(o, path='', out=None):
    """قيم المفاتيح الممنوعة: لازم تفضل زي ما هي."""
    if out is None:
        out = []
    if isinstance(o, dict):
        for k, v in o.items():
            if k in FORBIDDEN:
                out.append((path + '.' + k, json.dumps(v, ensure_ascii=False)))
            else:
                structural_keys(v, path + '.' + k, out)
    elif isinstance(o, list):
        for i, v in enumerate(o):
            structural_keys(v, path + '[%d]' % i, out)
    return out


def answer_checks(d, problems, rel, old=None):
    old_qs = {}
    if old:
        for q in old.get('questions') or []:
            if isinstance(q, dict):
                old_qs[('q', str(q.get('id')))] = q
        for ex in old.get('exams') or []:
            for item in ex.get('questions') or []:
                q = item.get('question') if isinstance(item.get('question'), dict) else item
                if isinstance(q, dict):
                    old_qs[('exam', str(item.get('question_id')))] = q

    def was_consistent(oq):
        if not isinstance(oq, dict):
            return False
        oo, oc = oq.get('options'), oq.get('correct_index')
        return (isinstance(oc, int) and isinstance(oo, list) and 0 <= oc < len(oo)
                and oq.get('answer') == oo[oc])

    def check_q(q, where, key):
        if not isinstance(q, dict):
            return
        opts = q.get('options')
        ci = q.get('correct_index')
        if isinstance(ci, int) and isinstance(opts, list) and 0 <= ci < len(opts):
            ans = q.get('answer')
            if ans is not None and ans != opts[ci] and was_consistent(old_qs.get(key)):
                problems.append('%s %s: answer كان مطابق للخيار الصح قبل التحويل وبقى مختلف بعده' % (rel, where))
        oq = old_qs.get(key)
        oopts = oq.get('options') if isinstance(oq, dict) else None
        old_wt = {}
        if isinstance(oq, dict):
            for wo in oq.get('wrong_options') or []:
                old_wt[wo.get('option_index')] = wo.get('option_text')
        for wo in q.get('wrong_options') or []:
            i = wo.get('option_index')
            t = wo.get('option_text')
            if isinstance(i, int) and isinstance(opts, list) and 0 <= i < len(opts) and t is not None:
                was_ok = isinstance(oopts, list) and 0 <= i < len(oopts) and old_wt.get(i) == oopts[i]
                if t != opts[i] and was_ok:
                    problems.append('%s %s: option_text[%s] كان مطابق قبل التحويل وبقى مختلف' % (rel, where, i))
    for q in d.get('questions') or []:
        if isinstance(q, dict):
            check_q(q, 'q:' + str(q.get('id')), ('q', str(q.get('id'))))
    for ex in d.get('exams') or []:
        for item in ex.get('questions') or []:
            q = item.get('question')
            if not isinstance(q, dict):
                q = item
            check_q(q, 'exam:%s:%s' % (ex.get('id'), item.get('question_id')), ('exam', str(item.get('question_id'))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('level')
    ap.add_argument('--before', required=True)
    ap.add_argument('--map', action='append', required=True)
    a = ap.parse_args()
    m = load_map(a.map)
    after_root = os.path.join(BASE, 'content', 'eg', a.level)
    problems = []
    changed_pairs = []
    files = 0
    for dirpath, _, fns in os.walk(after_root):
        for fn in fns:
            if not fn.endswith('.json') or fn == 'index.json':
                continue
            ap_ = os.path.join(dirpath, fn)
            rel = os.path.relpath(ap_, BASE)
            bp = os.path.join(a.before, os.path.relpath(ap_, after_root))
            if not os.path.exists(bp):
                problems.append('ملف جديد مش في نسخة قبل: ' + rel)
                continue
            files += 1
            old = json.load(open(bp, encoding='utf-8'))
            new = json.load(open(ap_, encoding='utf-8'))
            # 1) المفاتيح الممنوعة
            so, sn = structural_keys(old), structural_keys(new)
            if so != sn:
                for (ko, vo), (kn, vn) in zip(so, sn):
                    if ko != kn or vo != vn:
                        problems.append('%s: تغيير في %s (%s → %s)' % (rel, ko, vo, vn))
                        break
                if len(so) != len(sn):
                    problems.append('%s: عدد المفاتيح الممنوعة اتغير (%d → %d)' % (rel, len(so), len(sn)))
            # 2) كل تغيير نص لازم يكون في الخريطة
            o, n = strings(old), strings(new)
            for k in set(o) | set(n):
                for a_, b_ in zip(o.get(k, []), n.get(k, [])):
                    if a_ != b_:
                        if m.get(a_) != b_:
                            problems.append('%s %s: تحويل مش في الخريطة: %s → %s' % (rel, k, a_[:50], b_[:50]))
                        else:
                            changed_pairs.append((a_, b_))
                        if not b_.strip():
                            problems.append('%s %s: نص فاضي بعد التحويل' % (rel, k))
                        elif len(b_.replace(' ', '')) < len(a_.replace(' ', '')) * 0.5:
                            problems.append('%s %s: النص قصّر أوي: %s → %s' % (rel, k, a_, b_))
            # 3) الإجابة المعلَّمة
            answer_checks(new, problems, rel, old)
    print('ملفات اتفحصت:', files)
    print('تحويلات اتأكدت إنها من الخريطة:', len(set(changed_pairs)))
    if problems:
        print('\nمشاكل: %d' % len(problems))
        for p in problems[:60]:
            print(' -', p)
        return 1
    print('سليم: مفيش تغيير في correct_index/الترتيب/criterion، وكل تحويل من الخريطة، والإجابات متسقة.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
