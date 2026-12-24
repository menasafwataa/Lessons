#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يطبّق خريطة تحويل العامية → الفصحى على ملفات المحتوى.

الخريطة: ملفات TSV فيها سطرين لكل تحويل: النص الأصلي <TAB> النص الفصيح.
المبدأ: مطابقة النص بالكامل (مش استبدال جزئي)، وبس في الحقول النصية المسموح بها.
ممنوع لمس: correct_index، ترتيب الخيارات، criterion، id، وأي مفتاح مش نصي.

الاستخدام:
    python3 tools/colloq_apply.py p5 --map tools/colloq/p5-core.tsv [--dry-run] [--files a.json b.json]
"""
import argparse
import glob
import json
import os
import sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# مفاتيح ممنوع يتغيّر محتواها أبدًا
FORBIDDEN = {'correct_index', 'criterion', 'id', 'question_id', 'type', 'level',
             'difficulty', 'book_page', 'page_type', 'origin', 'score', 'order',
             'total_score', 'pass_score', 'pass_percentage', 'duration_minutes',
             'option_index', 'format_version'}


def load_map(paths):
    m = {}
    for p in paths:
        for ln, line in enumerate(open(p, encoding='utf-8'), 1):
            line = line.rstrip('\n')
            if not line.strip() or line.startswith('#'):
                continue
            if ' ||| ' not in line and '\t' not in line:
                print('!! سطر مش فاهمه في %s:%d' % (p, ln))
                continue
            a, b = line.split(' ||| ', 1) if ' ||| ' in line else line.split('\t', 1)
            if a in m and m[a] != b:
                print('!! تحويل متعارض: %s' % a[:60])
            m[a] = b
    return m


def apply_obj(o, m, stats, path=''):
    if isinstance(o, dict):
        for k, v in list(o.items()):
            if k in FORBIDDEN:
                continue
            o[k] = apply_obj(v, m, stats, path + '.' + k)
        return o
    if isinstance(o, list):
        return [apply_obj(v, m, stats, path + '[]') for v in o]
    if isinstance(o, str):
        if o in m:
            stats['changed'] += 1
            stats['by_field'][path] = stats['by_field'].get(path, 0) + 1
            return m[o]
        return o
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('level')
    ap.add_argument('--map', action='append', required=True)
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--files', nargs='*')
    a = ap.parse_args()
    m = load_map(a.map)
    files = a.files or sorted(glob.glob(os.path.join(BASE, 'content', 'eg', a.level, '**', '*.json'), recursive=True))
    tot = {'changed': 0, 'by_field': {}, 'files_touched': 0}
    for p in files:
        if p.endswith('index.json'):
            continue
        raw = open(p, encoding='utf-8').read()
        d = json.loads(raw)
        st = {'changed': 0, 'by_field': {}}
        nd = apply_obj(d, m, st, '')
        if st['changed']:
            tot['changed'] += st['changed']
            tot['files_touched'] += 1
            for k, v in st['by_field'].items():
                tot['by_field'][k] = tot['by_field'].get(k, 0) + v
            if not a.dry_run:
                open(p, 'w', encoding='utf-8').write(json.dumps(nd, ensure_ascii=False, indent=1) + '\n')
    print('تحويلات مطبقة:', tot['changed'], '| ملفات اتغيرت:', tot['files_touched'])
    for k, v in sorted(tot['by_field'].items(), key=lambda x: -x[1])[:20]:
        print('%6d %s' % (v, k))
    if a.dry_run:
        print('(dry run — مفيش كتابة)')


if __name__ == '__main__':
    main()
