#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يجمع ملفات المصدر المقسّمة (meta + q1 + q2) في src.json واحد لـ gen-prep3.py
الاستخدام: python3 tools/mk-src.py tools/authored/prep3/ar-u1-l1
يقرأ  <base>.meta.json  و <base>.q1.json (mcq)  و <base>.q2.json (tf/fill/open)
"""
import json, sys, os
base = sys.argv[1]
meta = json.load(open(base + '.meta.json', encoding='utf-8'))
qs = []
for part in ('.q1.json', '.q2.json'):
    if os.path.exists(base + part):
        qs += json.load(open(base + part, encoding='utf-8'))
meta['questions'] = qs
out = base + '.src.json'
json.dump(meta, open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
from collections import Counter
print('src:', out, len(qs), dict(Counter(q['t'] for q in qs)))
