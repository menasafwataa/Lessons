#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إصلاح الـrubric المقطّعة لحروف.

بعض أسئلة المقالي اتكتبت الـrubric بتاعتها حرف حرف (criterion = «ي»، «ذ»، مسافة…)
بدل معايير. السكربت بيجمع الحروف تاني لنص المعيار الأصلي، ويرجّع الـrubric
لشكلها المعتاد في المادة نفسها: معيار المحتوى (٢) + الترتيب والوضوح (١) + الصياغة (١).

  python3 tools/fix-split-rubrics.py --dry
  python3 tools/fix-split-rubrics.py
"""
import glob
import json
import sys

STYLE = [('الترتيب والوضوح في الإجابة', 1), ('الصياغة سليمة', 1)]
CONTENT_POINTS = 2


def is_split(rubric):
    if not isinstance(rubric, list) or not rubric:
        return False
    items = [i for i in rubric if isinstance(i, dict)]
    if len(items) != len(rubric):
        return False
    return all(len(str(i.get('criterion') or '').strip()) <= 1 for i in items)


def joined_text(rubric):
    return ''.join(str(i.get('criterion') or '') for i in rubric).strip()


def fix_file(path, dry=False):
    with open(path, encoding='utf-8') as f:
        d = json.load(f)
    fixed = []
    for q in d.get('questions') or []:
        r = q.get('rubric')
        if not is_split(r):
            continue
        text = joined_text(r)
        if len(text) < 5:
            continue
        q['rubric'] = ([{'criterion': text, 'points': CONTENT_POINTS}] +
                       [{'criterion': c, 'points': p} for c, p in STYLE])
        fixed.append(q.get('id'))
    if fixed and not dry:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
            f.write('\n')
    return fixed


def main():
    dry = '--dry' in sys.argv
    total = 0
    files = 0
    for path in sorted(glob.glob('content/eg/*/*/term*/*.json')):
        fixed = fix_file(path, dry=dry)
        if fixed:
            files += 1
            total += len(fixed)
            print('%s: %d' % (path, len(fixed)))
    print('rubrics fixed: %d in %d files%s' % (total, files, ' (dry)' if dry else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
