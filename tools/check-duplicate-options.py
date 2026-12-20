#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فاحص الاختيارات المكررة المعنى في بنوك الأسئلة.

ليه الفاحص ده متشدد عن قصد — اقرأ ده قبل أي «تحسين»:

النسخة المتساهلة من الفحص (بتشيل التشكيل والحركات وعلامات الترقيم و«ال» التعريف
وإشارة السالب، وبتقارن الكلمات كمجموعة مش بترتيب) طلعت ١٢٬٨١٧ «تكرار» في المستودع،
وكلها تقريبًا كانت فروق مقصودة:
  - أسئلة الترقيم في عربي رابعة: الاختيارات بتختلف في (.) و(؟) و(!) بس، والفرق ده هو السؤال.
  - أسئلة الإملاء والنحو: «التعاون/تعاون» و«معلم/المعلم» و«الحان/حان» — «ال» هي نقطة السؤال.
  - كي جي ٢ عربي: اختيارات زي (خَ) و(خُ) و(خِ) — الحركة هي الإجابة.
  - رياضيات: (٢) و(-٢)، أو (٥) و(٥ + ٢).
لو رجع حد للنسخة المتساهلة، الفاحص هيطلب تعديل مئات الأسئلة السليمة وهيبوّظ المحتوى.

عشان كده القاعدة هنا ضيقة: بنقارن نص الاختيار زي ما هو مكتوب (بعد توحيد المسافات بس)،
وبنعتبر علامات الترقيم والحركات و«ال» وإشارة السالب كلها فروق حقيقية. بنبلّغ عن شكلين فقط:
  1. identical    : الاختيارين نصهم واحد بالحرف.
  2. filler-only  : الاختيارين متطابقين بعد شيل كلمات حشو فقط
                    (فقط، تعالى، سبحانه، عز، وجل).
والشكلين دول هما اللي معناهم إن السؤال له إجابتين صح، وده عيب لازم يتصلح.

ملحوظة: فروق «ال» التعريف مش بتتبلّغ هنا. بتتراجع بالعين لأنها أحيانًا عيب
(زي «الثواب من الله» و«ثواب من الله» في سؤال معنى كلمة) وأحيانًا هي السؤال نفسه.

الاستخدام:
  python3 tools/check-duplicate-options.py            # ملخص لكل مادة
  python3 tools/check-duplicate-options.py --json     # تفاصيل كل تكرار
  python3 tools/check-duplicate-options.py --al-only  # يعرض فروق «ال» للمراجعة اليدوية
"""
import argparse
import collections
import json
import os
import sys

FILLER = {'فقط', 'تعالى', 'سبحانه', 'عز', 'وجل'}
ROOT = 'content/eg'


def raw(text):
    return ' '.join(str(text or '').split())


def core(text):
    return ' '.join(t for t in raw(text).split() if t not in FILLER)


def strip_al(text):
    out = []
    for t in raw(text).split():
        if t not in FILLER and len(t) > 3 and t.startswith('ال'):
            t = t[2:]
        out.append(t)
    return ' '.join(out)


def scan_question(q):
    found = []
    opts = [str(o) for o in (q.get('options') or [])]
    for i in range(len(opts)):
        for j in range(i + 1, len(opts)):
            a, b = raw(opts[i]), raw(opts[j])
            if not a or not b:
                continue
            if a == b:
                found.append(('identical', i, j, opts[i], opts[j]))
            elif core(a) == core(b):
                found.append(('filler-only', i, j, opts[i], opts[j]))
    return found


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--al-only', action='store_true')
    args = ap.parse_args()

    counts = collections.Counter()
    details = []
    for dirpath, _dirnames, filenames in os.walk(ROOT):
        for fn in sorted(filenames):
            if not fn.endswith('.json') or fn == 'past-exams.json':
                continue
            fp = os.path.join(dirpath, fn)
            parts = fp.split(os.sep)
            if len(parts) < 4:
                continue
            try:
                data = json.load(open(fp, encoding='utf-8'))
            except Exception:
                continue
            for q in data.get('questions') or []:
                if args.al_only:
                    opts = [str(o) for o in (q.get('options') or [])]
                    for i in range(len(opts)):
                        for j in range(i + 1, len(opts)):
                            a, b = raw(opts[i]), raw(opts[j])
                            if a and b and a != b and strip_al(a) == strip_al(b):
                                counts[(parts[2], parts[3])] += 1
                                details.append({'file': fp, 'id': q.get('id'), 'kind': 'al-only',
                                                'a': opts[i], 'b': opts[j], 'question': q.get('question')})
                    continue
                for kind, i, j, a, b in scan_question(q):
                    counts[(parts[2], parts[3])] += 1
                    details.append({'file': fp, 'id': q.get('id'), 'kind': kind,
                                    'a': a, 'b': b, 'question': q.get('question')})

    if args.json:
        print(json.dumps(details, ensure_ascii=False, indent=1))
        return 0
    for (grade, subject), n in sorted(counts.items()):
        print('%-5s %-22s %d' % (grade, subject, n))
    print('TOTAL', sum(counts.values()))
    return 0


if __name__ == '__main__':
    sys.exit(main())
