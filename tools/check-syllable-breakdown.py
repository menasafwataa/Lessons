#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة صياغة تحليل المقاطع الصوتية.

الفكرة: أي سؤال بيتكلم عن مقاطع واختياراته فيها تحليل مفصول بـ«/»، لازم عدد
الأجزاء يساوي العدد المعلَّم (في نص السؤال زي «إلى ثلاثة مقاطع»، أو في أول
الاختيار زي «ثلاثة: تم – سا – ح»)، وميكنش فيه اختيار تاني بنفس العدد.

مفيش تخمين لتشكيل ولا لعدد مقاطع الكلمة نفسها — البوابة بتقارن الصياغة بالرقم
اللي مكتوب، فمبتفشلش غلط.

الاستخدام:
  python3 tools/check-syllable-breakdown.py --check   # يفشل لو فيه مخالفة
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'term1.json', 'past-exams.json'}

NUMWORDS = {
    'مقطع': 1, 'مقطعان': 2, 'مقطعين': 2, 'اثنان': 2, 'اثنين': 2, 'اثنتان': 2, 'اثنتين': 2,
    'واحد': 1, 'واحدة': 1, 'ثلاثة': 3, 'ثلاث': 3, 'أربعة': 4, 'أربع': 4,
    'خمسة': 5, 'خمس': 5, 'ستة': 6, 'ست': 6, 'سبعة': 7, 'سبع': 7,
    'ثمانية': 8, 'ثماني': 8, 'تسعة': 9, 'عشرة': 10, 'عشر': 10,
}
SEP = re.compile(r'\s*/\s*')


def number_in(text):
    """آخر رقم منطوق في النص (الرقم اللي بيخص عدد المقاطع)."""
    found = None
    for w in re.findall(r'[\u0621-\u064A]+', text or ''):
        base = w[2:] if w.startswith('ال') and w[2:] in NUMWORDS else w
        if base in NUMWORDS:
            found = NUMWORDS[base]
    return found


def parts(option):
    if '/' not in option:
        return None
    return [p for p in SEP.split(option.strip()) if p.strip()]


def check_file(path, doc):
    rel = os.path.relpath(path, ROOT)
    errs = []
    for q in doc.get('questions') or []:
        if not isinstance(q, dict):
            continue
        text = q.get('question') or ''
        opts = q.get('options') or []
        if 'مقطع' not in text and 'مقاطع' not in text:
            continue
        ci = q.get('correct_index')
        if not isinstance(ci, int) or not (0 <= ci < len(opts)):
            continue
        # الرقم المعلَّم: من نص السؤال، أو من أول الاختيار الصح
        stated = number_in(text)
        correct_parts = parts(opts[ci])
        head = opts[ci].split(':')[0] if ':' in opts[ci] else ''
        stated_opt = number_in(head) if head else None
        if stated_opt:
            stated = stated_opt
        if correct_parts and stated:
            if len(correct_parts) != stated:
                errs.append('%s %s: عدد الأجزاء %d مش مطابق للرقم المعلَّم %d (%s)'
                            % (rel, q.get('id'), len(correct_parts), stated, opts[ci]))
        if correct_parts and stated:
            same = [o for o in opts if parts(o) and len(parts(o)) == stated]
            if len(same) > 1:
                errs.append('%s %s: أكتر من اختيار بنفس عدد الأجزاء (%d): %s'
                            % (rel, q.get('id'), stated, ' | '.join(same)))
    return errs


def main():
    errs = []
    files = 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'content/eg/**/term1/*.json'), recursive=True)):
        if os.path.basename(path) in SKIP:
            continue
        files += 1
        with open(path, encoding='utf-8') as fh:
            doc = json.load(fh)
        errs.extend(check_file(path, doc))
    print('ملفات %d' % files)
    if errs:
        print('مخالفات: %d' % len(errs))
        for e in errs[:40]:
            print('  -', e)
        sys.exit(1)
    print('سليم: كل تحليل مقاطع مكتوب بعدد الأجزاء المعلَّم، ومفيش اختيارين بنفس العدد.')


if __name__ == '__main__':
    main()
