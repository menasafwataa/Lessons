#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يرتّب wrong_options في كل سؤال اختيار من متعدد بحيث كل سبب يقع على اختياره:
كل سبب مكتوب في المصدر يبدأ بنص الاختيار بين «». السكربت يطابق ويجدول.
الاستخدام: python3 tools/fix-reason-order.py [--check] [ملفات...]
"""
import glob, json, os, sys, re
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CHECK = '--check' in sys.argv
files = [a for a in sys.argv[1:] if not a.startswith('--')] or sorted(
    glob.glob(os.path.join(ROOT, 'content/eg/prep3/*/term1/*.json')))
bad = 0
for f in files:
    d = json.load(open(f, encoding='utf-8'))
    ch = 0
    for q in d.get('questions', []):
        if q.get('type') != 'mcq':
            continue
        w = q.get('wrong_options') or []
        if len(w) < 2:
            continue
        opts = q['options']
        order = []
        for o in w:
            r = o['reason'].strip()
            m = re.match(r'^«([^»]+)»', r)
            key = m.group(1).strip() if m else None
            idx = None
            if key:
                for i, t in enumerate(opts):
                    if t.strip() == key:
                        idx = i
                        break
                if idx is None:
                    cands = [i for i, t in enumerate(opts)
                             if key in t.strip() or t.strip() in key]
                    if len(cands) == 1:
                        idx = cands[0]
            if idx is None:
                order = []
                break
            order.append((idx, o))
        if not order or len({i for i, _ in order}) != len(order):
            bad += 1
            continue
        new = []
        for i, t in enumerate(opts):
            if i == q['correct_index']:
                continue
            hit = [o for j, o in order if j == i]
            if not hit:
                new = []
                break
            o = dict(hit[0])
            o['option_index'] = i
            o['option_text'] = t
            new.append(o)
        if not new:
            bad += 1
            continue
        if new != w:
            ch += 1
            if not CHECK:
                q['wrong_options'] = new
    if ch and not CHECK:
        json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('%s: %d سؤال اتظبط%s' % (os.path.relpath(f, ROOT), ch, ' (فحص)' if CHECK else ''))
print('أسئلة مش قادرة تتطابق (سبب مش مبدوء بنص اختياره): %d' % bad)
sys.exit(1 if (bad or (CHECK and ch)) else 0)
