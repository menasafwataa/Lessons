#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تجميع نصوص العامية في قوالب: الأرقام والكلمات اللاتينية والنصوص المقتبسة بتتحول لعلامات،
عشان النصوص اللي بتختلف في رقم أو كلمة واحدة تتحول قالب واحد.

الاستخدام:
    python3 tools/colloq_templates.py p5 --json /tmp/p5_templates.json
"""
import json
import os
import re
import sys
from collections import Counter, defaultdict

AR_DIG = '٠١٢٣٤٥٦٧٨٩'
DIGITS = re.compile('[' + AR_DIG + '0-9]+(?:[.,٫][0-9' + AR_DIG + ']+)?')
LATIN = re.compile(r'[A-Za-z][A-Za-z\-\.\']*')
QUOTED = re.compile(r'«[^»]*»|"[^"]*"|\u201c[^\u201d]*\u201d')
BRACKET = re.compile(r'\([^)]{1,40}\)')


def template(s):
    t = QUOTED.sub('⟦Q⟧', s)
    t = LATIN.sub('⟦L⟧', t)
    t = DIGITS.sub('⟦N⟧', t)
    return t


def main():
    lvl = sys.argv[1]
    src = '/tmp/%s_scan.json' % lvl
    if '--scan' in sys.argv:
        src = sys.argv[sys.argv.index('--scan') + 1]
    rows = json.load(open(src, encoding='utf-8'))
    groups = defaultdict(lambda: {'count': 0, 'variants': [], 'texts': []})
    for r in rows:
        t = template(r['text'])
        g = groups[t]
        g['count'] += r['count']
        if len(g['texts']) < 4:
            g['texts'].append(r['text'])
    out = [{'template': t, 'count': g['count'], 'samples': g['texts']} for t, g in groups.items()]
    out.sort(key=lambda x: -x['count'])
    print('نصوص فريدة:', len(rows), '| قوالب:', len(out))
    for r in out[:25]:
        print(r['count'], '|', r['template'])
    outp = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else '/tmp/%s_templates.json' % lvl
    json.dump(out, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
    print('wrote', outp)


if __name__ == '__main__':
    main()
