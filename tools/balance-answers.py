#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""موازنة توزيع إجابة الاختيار من متعدد داخل الدرس: ٧/٧/٧/٧.

بيعيد ترتيب اختيارات كل سؤال (تدوير فقط) بحيث الإجابة الصح تقع على
الموضع m % 4 لسؤال الاختيار رقم m في الدرس. مفيش سؤال بيتحذف أو بيتضاف،
ومفيش نص بيتغير: نفس الاختيارات ونفس الإجابة الصح ونفس التفسير
ونفس أسباب الاختيارات الغلط (بتتحرك مع اختياراتها).

الاستخدام:
  python3 tools/balance-answers.py content/eg/p4/theater/term1/u1-l1.json
  python3 tools/balance-answers.py --check content/eg/p4/theater/term1/u1-l1.json
"""
import json
import sys
from collections import Counter


def balance(lesson):
    qs = lesson.get('questions', [])
    m = 0
    changed = 0
    for q in qs:
        if q.get('type') != 'mcq':
            continue
        opts = q['options']
        n = len(opts)
        target = m % n
        m += 1
        cur = q['correct_index']
        if cur == target:
            continue
        rot = (target - cur) % n
        q['options'] = opts[-rot:] + opts[:-rot]
        q['correct_index'] = target
        q['answer'] = q['options'][target]
        for w in q.get('wrong_options', []):
            w['option_index'] = (w['option_index'] + rot) % n
        q['wrong_options'] = sorted(q.get('wrong_options', []),
                                    key=lambda w: w['option_index'])
        changed += 1
    return m, changed


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    check = '--check' in sys.argv[1:]
    if not args:
        print('محتاج ملف درس واحد على الأقل')
        return 2
    bad = 0
    for path in args:
        with open(path, encoding='utf-8') as f:
            lesson = json.load(f)
        m, changed = balance(lesson)
        dist = Counter(q['correct_index'] for q in lesson['questions']
                       if q.get('type') == 'mcq')
        dist = {k: dist.get(k, 0) for k in range(4)}
        ok = len(set(dist.values())) == 1 and sum(dist.values()) == m
        if check:
            status = 'سليم' if ok else 'مش موزّع'
            print('%s: اختيار من متعدد %d · توزيع %s · %s' % (path, m, dist, status))
            if not ok:
                bad += 1
        else:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(lesson, f, ensure_ascii=False, indent=1)
                f.write('\n')
            print('%s: اختيار من متعدد %d · اتغيّر ترتيب %d سؤال · توزيع %s'
                  % (path, m, changed, dist))
    if check and bad:
        print('فيه %d ملف مش موزّع ٧/٧/٧/٧' % bad)
        return 1
    if check:
        print('سليم: كل ملف الإجابة فيه موزّعة ٧/٧/٧/٧.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
