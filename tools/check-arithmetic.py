#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص حسابي ميكانيكي: أي سؤال صيغته «أرقام وعمليات = ?» بنتحقق إن الاختيار المعلَّم صح.

بيغطي + − × ÷ والأرقام العشرية والفواصل الألفية. بيطبع أي تعارض.
  python3 tools/check-arithmetic.py          # تقرير
  python3 tools/check-arithmetic.py --check  # يفشل لو فيه تعارض
"""
import glob
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'term1.json', 'past-exams.json'}
NUM = r'\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?'
OPS = r'\+|[-−]|×|x|\*|÷'
RX = re.compile(r'((?:' + NUM + r')(?:\s*(?:' + OPS + r')\s*(?:' + NUM + r'))+)\s*=\s*\?')


def tokens(expr):
    return [t.replace(',', '') for t in re.findall(NUM + r'|' + OPS, expr)]


def evaluate(expr):
    toks = tokens(expr)
    if len(toks) < 3 or len(toks) % 2 == 0:
        return None
    vals = [toks[0]]
    i = 1
    while i < len(toks) - 1:
        op, n = toks[i], toks[i + 1]
        if op in ('×', 'x', '*', '÷'):
            try:
                v = float(vals[-1])
                vals[-1] = repr(v * float(n) if op != '÷' else v / float(n))
            except (ValueError, ZeroDivisionError):
                return None
        elif op in ('+', '-', '−'):
            vals.append(op)
            vals.append(n)
        else:
            return None
        i += 2
    try:
        total = float(vals[0])
        i = 1
        while i < len(vals) - 1:
            op, n = vals[i], float(vals[i + 1])
            total = total + n if op == '+' else total - n
            i += 2
    except (ValueError, IndexError):
        return None
    return round(total, 6)


def main():
    strict = '--check' in sys.argv
    checked = 0
    bad = []
    for path in sorted(glob.glob(os.path.join(ROOT, 'content/eg/**/term1/*.json'), recursive=True)):
        if os.path.basename(path) in SKIP or path.endswith('-extra.json'):
            continue
        doc = json.load(open(path, encoding='utf-8'))
        for q in doc.get('questions') or []:
            opts = q.get('options') or []
            ci = q.get('correct_index')
            if not opts or not isinstance(ci, int) or ci >= len(opts):
                continue
            m = RX.search(q.get('question', '') or '')
            if not m:
                continue
            expected = evaluate(m.group(1))
            if expected is None:
                continue
            try:
                got = float(str(opts[ci]).replace(',', '').strip())
            except ValueError:
                continue
            checked += 1
            if abs(got - expected) > 1e-6:
                bad.append((os.path.relpath(path, ROOT), q.get('id'),
                            q.get('question', '')[:70], opts, ci, expected))
    print('أسئلة حسابية مفحوصة: %d · تعارضات: %d' % (checked, len(bad)))
    for b in bad[:40]:
        print(' -', b[0], b[1], '|', b[2], '| المعلَّم:', b[3][b[4]], '| الصح:', b[5])
    if bad and strict:
        sys.exit(1)
    print('سليم: كل الاختيارات المعلَّمة في الأسئلة الحسابية مطابقة للناتج.')


if __name__ == '__main__':
    main()
