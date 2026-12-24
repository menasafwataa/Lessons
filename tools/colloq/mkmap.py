#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يبني سطور خريطة التحويل من قايمة مرقّمة، عشان النص الأصلي يتنقل بالحرف.

الاستخدام: python3 tools/colloq/mkmap.py <listfile> <out.tsv>  (التحويلات من stdin كـ JSON: {"index": "new"})
"""
import json, sys
lst, out = sys.argv[1], sys.argv[2]
rows = [l.rstrip('\n').split('\t', 1) for l in open(lst, encoding='utf-8')]
mp = json.load(sys.stdin)
lines = []
for k, v in mp.items():
    i = int(k)
    src = rows[i][1]
    assert '\n' not in v and ' ||| ' not in v and ' ||| ' not in src, i
    lines.append(src + ' ||| ' + v)
with open(out, 'a', encoding='utf-8') as f:
    f.write('\n'.join(lines) + '\n')
print('أضفت', len(lines), 'تحويل')
