#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إصلاح مواضع الإجابة الصح في أسئلة الاختيار من متعدد — حتمي وقابل للتكرار.

الاستخدام:
  python3 tools/fix-answer-positions.py content/eg/p4/ict/term1
  python3 tools/fix-answer-positions.py content/eg/p4/ict/term1 --dry
  python3 tools/fix-answer-positions.py content --dry        # كل المحتوى، بدون كتابة

بيعمل حاجتين:

١) تصحيح فهارس تفسيرات الاختيارات الغلط (wrong_options):
   بعض الأسئلة عندها option_index مش مطابق لـoption_text بعد إعادة ترتيب قديمة.
   التطبيق بيدوّر على التفسير بالفهرس، فالنتيجة إن الطالب بيشوف تفسير اختيار تاني
   أو مفيش تفسير. بنعيد ربط كل تفسير باختياره عن طريق النص (النص هو المرجع).

٢) إزاحة موضع الإجابة الصح:
   الموضع الهدف = sha256('pos:' + معرّف السؤال) % عدد الاختيارات (حتمي: نفس السؤال
   = نفس الموضع كل مرة، وإضافة أسئلة جديدة مش بتغيّر مواضع القديمة).
   الخيار الصح بيتنقل للموضع الهدف، وباقي الاختيارات بتحافظ على ترتيبها النسبي،
   وcorrect_index وanswer وwrong_options[].option_index بيتحدّثوا معاه.
   نسخة السؤال اللي جوه الامتحان بتاخد نفس الموضع (نفس المعرّف).

السؤال اللي answer مش مطابق حرفيًا لاختياره (options[correct_index]) بيتساب زي ما هو
وبيتطبع في التقرير — مش بندوّر على إجابة صح بالحدس.
"""
import glob
import hashlib
import json
import os
import sys
from collections import Counter

SKIP = {'term1.json', 'index.json', 'past-exams.json'}


def target_index(qid, n):
    h = hashlib.sha256(('pos:' + str(qid)).encode('utf-8')).hexdigest()
    return int(h[:12], 16) % n


def normalize_wrong(q, stats):
    """إعادة ربط كل تفسير باختياره عن طريق النص. بيرجّع عدد اللي اتصلّح."""
    wo = q.get('wrong_options')
    opts = q.get('options')
    if not isinstance(wo, list) or not isinstance(opts, list) or not opts:
        return 0
    free = {}
    for i, o in enumerate(opts):
        free.setdefault(o, []).append(i)
    fixed = 0
    for w in wo:
        if not isinstance(w, dict):
            continue
        txt = w.get('option_text')
        if txt in free and free[txt]:
            want = free[txt].pop(0)
            if w.get('option_index') != want:
                w['option_index'] = want
                fixed += 1
        else:
            stats['wrong_unresolved'] += 1
    return fixed


def rotate_question(q, qid, stats):
    opts = q.get('options')
    if not isinstance(opts, list) or len(opts) < 3:
        return 0
    ci = q.get('correct_index')
    if not isinstance(ci, int) or not (0 <= ci < len(opts)):
        return 0
    fixed = normalize_wrong(q, stats)
    ans = q.get('answer')
    if isinstance(ans, str) and ans != opts[ci]:
        stats['answer_mismatch'].append(qid)
        return fixed
    n = len(opts)
    t = target_index(qid, n)
    if t == ci:
        return fixed
    correct = opts[ci]
    rest = [o for i, o in enumerate(opts) if i != ci]
    new_opts = rest[:t] + [correct] + rest[t:]

    wo = q.get('wrong_options')
    if isinstance(wo, list):
        free = {}
        for i, o in enumerate(new_opts):
            free.setdefault(o, []).append(i)
        for w in wo:
            txt = w.get('option_text')
            if txt in free and free[txt]:
                w['option_index'] = free[txt].pop(0)

    q['options'] = new_opts
    q['correct_index'] = t
    q['answer'] = correct
    stats['moved'] += 1
    return fixed


def walk_file(path, stats, dry):
    with open(path, encoding='utf-8') as fh:
        raw = fh.read()
    doc = json.loads(raw)
    changed = 0
    fixed = 0
    for q in (doc.get('questions') or []):
        fixed += rotate_question(q, q.get('id'), stats)
        changed += 1
    for ex in (doc.get('exams') or []):
        for it in (ex.get('questions') or []):
            qq = it.get('question')
            if isinstance(qq, dict):
                fixed += rotate_question(qq, it.get('question_id') or qq.get('id'), stats)
    if (changed or fixed) and not dry:
        out = json.dumps(doc, ensure_ascii=False, indent=1)
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(out + ('\n' if raw.endswith('\n') else ''))
    return fixed


def collect(roots):
    paths = []
    for r in roots:
        if os.path.isdir(r):
            for dirpath, _dirs, files in os.walk(r):
                for f in files:
                    if f.endswith('.json') and f not in SKIP:
                        paths.append(os.path.join(dirpath, f))
        elif os.path.isfile(r):
            paths.append(r)
    return sorted(paths)


def distribution(paths):
    bank, exams = Counter(), Counter()
    for p in paths:
        try:
            doc = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        for q in (doc.get('questions') or []):
            if isinstance(q.get('correct_index'), int) and len(q.get('options') or []) >= 3:
                bank[q['correct_index']] += 1
        for ex in (doc.get('exams') or []):
            for it in (ex.get('questions') or []):
                qq = it.get('question') or {}
                if isinstance(qq.get('correct_index'), int) and len(qq.get('options') or []) >= 3:
                    exams[qq['correct_index']] += 1
    return bank, exams


def fmt(c):
    n = sum(c.values()) or 1
    return ' · '.join('موضع %d: %d (%.1f%%)' % (k, c.get(k, 0), 100.0 * c.get(k, 0) / n)
                      for k in sorted(set(list(c) + [0, 1, 2, 3])))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry' in sys.argv
    paths = collect(args or ['content/eg/p4/ict/term1'])
    if not paths:
        print('مفيش ملفات')
        return 1
    before = distribution(paths)
    stats = {'moved': 0, 'answer_mismatch': [], 'wrong_unresolved': 0}
    fixed_total = 0
    for p in paths:
        fixed_total += walk_file(p, stats, dry)
    after = distribution(paths)
    print('ملفات: %d%s' % (len(paths), ' — تجربة بدون كتابة' if dry else ''))
    print('البنك قبل: ' + fmt(before[0]))
    print('البنك بعد: ' + fmt(after[0]))
    print('نسخ الامتحانات قبل: ' + fmt(before[1]))
    print('نسخ الامتحانات بعد: ' + fmt(after[1]))
    print('أسئلة اتحرك موضع إجابتها: %d' % stats['moved'])
    print('تفسيرات اختيارات اتصلّح فهرسها: %d%s' % (fixed_total, (' · غير قابلة للحل: %d' % stats['wrong_unresolved']) if stats['wrong_unresolved'] else ''))
    if stats['answer_mismatch']:
        print('تحذير: %d سؤال إجابته مش مطابقة حرفيًا لاختياره (اتسابوا زي ما هم): %s'
              % (len(stats['answer_mismatch']), ', '.join(stats['answer_mismatch'][:12])))
    return 0


if __name__ == '__main__':
    sys.exit(main())
