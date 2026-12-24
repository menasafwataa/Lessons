#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يقيس نصوص العامية في مستوى: قبل/بعد. الاستخدام: python3 tools/colloq_measure.py <root>"""
import glob, json, os, sys, collections, importlib.util
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location('cs', os.path.join(BASE, 'tools', 'colloquial_scan.py'))
cs = importlib.util.module_from_spec(spec); spec.loader.exec_module(cs)
root = sys.argv[1]
cats = collections.defaultdict(set)
for p in glob.glob(os.path.join(root, '**', '*.json'), recursive=True):
    if p.endswith('index.json'):
        continue
    d = json.load(open(p, encoding='utf-8'))
    for path, s in cs.walk(d):
        if not s.strip() or not cs.scan_text(s):
            continue
        g = cs.field_group(path)
        if g.endswith('.question') or g.endswith('.options[]') or g.endswith('.answer') or g.endswith('.correct_answer') or g.endswith('.option_text'):
            c = 'core'
        elif g.endswith('.reason'):
            c = 'reason'
        elif g.endswith('.explanation') or g.endswith('.derived_from.sentence') or g.endswith('.derived_from.heading'):
            c = 'qexpl'
        else:
            c = 'meta'
        cats[c].add(s)
tot = 0
for c in ('core', 'qexpl', 'reason', 'meta'):
    print('%-6s %5d' % (c, len(cats[c])))
    tot += len(cats[c])
print('TOTAL  %5d' % tot)
