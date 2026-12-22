#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إزالة الأسئلة المكررة حرفيًا بين دروس نفس المادة في نفس الصف.

القاعدة (قرار المالك): النسخة المكررة حرفيًا تتشال من الدرس اللاحق،
والنسخة الأولى (الأقدم) تفضل. الأسئلة العامة الضعيفة («أي جملة صحيحة؟»،
«عنوان تمثيل الدرس») بتتسجل في التقرير لإعادة الصياغة، مش بتتشال لوحدها.

الأمان:
  * مبيتلمسش أي درس في p1..p6 أو kg1/kg2.
  * لو شيل السؤال يخلي الدرس أقل من ٤ امتحانات كاملة، السؤال يفضل والدرس يتسجل في التقرير.
  * بيشيل من الامتحانات أي بند بيرجع لسؤال اتشال، وأي امتحان يقل عن ١٠ أسئلة بيتشال.
  * بيحدّث question_count وexam_count في ملف الدرس وterm1.json.

  python3 tools/dedupe-cross-lessons.py --grade prep2 --subject arabic --dry
  python3 tools/dedupe-cross-lessons.py --grade prep2 --subject arabic
"""
import argparse
import glob
import json
import os
import re

PER_EXAM = 10
MIN_EXAMS = 4
VAGUE = ['أي جملة صحيحة', 'عنوان تمثيل الدرس', 'أي كلمة لامها', 'اختر الإجابة الصحيحة']


def norm(s):
    s = re.sub(r'[\u064B-\u0652\u0670\u0640]', '', s or '')
    # رموز العمليات بتتشال مع الترقيم، فـ«٥٧ × ١٠» و«٥٧ ÷ ١٠» كانوا بيتطابقوا غلط
    # ويتحسبوا تكرار حرفي وهما سؤالين مختلفين. بنحوّل الرمز لكلمة قبل شيل غير الحروف.
    for sym, word in (('×', ' ضرب '), ('÷', ' قسمة '), ('+', ' زائد '),
                      ('−', ' ناقص '), ('-', ' ناقص ')):
        s = s.replace(sym, word)
    s = re.sub(r'[^\w\u0600-\u06FF ]', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def rebuild_exams(d, removed_ids):
    exams = d.get('exams') or []
    new = []
    for e in exams:
        items = [it for it in e.get('questions', []) if it.get('question_id') not in removed_ids]
        if len(items) < PER_EXAM:
            continue
        ex = {k: v for k, v in e.items() if k != 'questions'}
        ex['questions'] = items
        ex['total_score'] = PER_EXAM * 10
        new.append(ex)
    if len(new) < MIN_EXAMS:
        return None
    return new


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--grade', required=True)
    ap.add_argument('--subject', required=True)
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    if a.grade in ('p1', 'p2', 'p3', 'p4', 'p5', 'p6', 'kg1', 'kg2'):
        print('ممنوع: الابتدائي/كي جي مش من نطاقي')
        return
    files = sorted(f for f in glob.glob('content/eg/%s/%s/term1/*.json' % (a.grade, a.subject))
                   if 'past-exams' not in f)
    seen = {}
    removed_total = 0
    vague = {}
    report = []
    for f in files:
        d = json.load(open(f, encoding='utf-8'))
        qs = d.get('questions') or []
        keep, drop = [], set()
        for q in qs:
            k = norm(q.get('question'))
            if not k:
                keep.append(q)
                continue
            if k in seen:
                drop.add(q.get('id'))
                report.append((os.path.basename(f), q.get('id'), k[:50], seen[k]))
            else:
                seen[k] = os.path.basename(f)
                keep.append(q)
                if any(v in (q.get('question') or '') for v in VAGUE):
                    vague[k] = vague.get(k, 0) + 1
        if not drop:
            continue
        exams = rebuild_exams(d, drop)
        if exams is None:
            print('SKIP (هيقل عن ٤ امتحانات):', os.path.basename(f), 'مرشح للحذف', len(drop))
            continue
        removed_total += len(drop)
        if not a.dry:
            d['questions'] = keep
            d['question_count'] = len(keep)
            d['exams'] = exams
            d['exam_count'] = len(exams)
            json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%s/%s: أسئلة مكررة حرفيًا %d | ملفات فيها تكرار %d' % (a.grade, a.subject, removed_total, len(set(r[0] for r in report))))
    for r in report[:15]:
        print('  -', r[0], r[1], '|', r[2], '| الأصل في', r[3])
    if vague:
        print('أسئلة عامة متكررة (تحتاج إعادة صياغة):')
        for k, c in sorted(vague.items(), key=lambda x: -x[1])[:10]:
            print('  *', c, k[:60])


if __name__ == '__main__':
    main()
