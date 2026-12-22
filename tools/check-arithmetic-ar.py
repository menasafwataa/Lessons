#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص حسابي للأرقام العربية الهندية (٠١٢٣٤٥٦٧٨٩) — نسخة أولى محافظة.

بتفحص الأسئلة اللي **نصها كله حساب صافي** (مفيش كلام عربي جواه): «٤ × ٥ = ......» ·
«٢+٣×٤ = ٢٠.» · «٣٧ + ٦٣ = ٦٣ + ٣٧.»
- بتحسب بـ + − × ÷ والأسس (² ³) بأولوية العمليات والأقواس والضرب الضمني ٤(٣+٢).
- الكسور (أي «/» في النص) والجبر (أي حرف) مستثنيين في النسخة دي.
- بتقارن الاختيار المعلَّم صح مع ناتج الطرف الشمال، أو أطراف سلسلة المساواة مع بعض.

  python3 tools/check-arithmetic-ar.py content/eg/p1/math/term1/*.json
  python3 tools/check-arithmetic-ar.py --check content/eg/p1/math/term1/*.json
"""
import glob
import io
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'term1.json', 'past-exams.json', 'index.json'}
AR = {ord(a): str(i) for i, a in enumerate('٠١٢٣٤٥٦٧٨٩')}
SUP = {'²': '^2', '³': '^3', '⁴': '^4'}
NUM = r'\d+(?:\.\d+)?'
PURE = re.compile(r'^[\s\d.+\-*^()=؟?…]*$')


def norm(text):
    s = str(text or '').translate(AR)
    for k, v in SUP.items():
        s = s.replace(k, v)
    s = (s.replace('٬', '').replace('٫', '.').replace('−', '-')
          .replace('–', '-').replace('—', '-').replace('×', '*').replace('÷', '/'))
    return s


def tokenize(expr):
    e = re.sub(r'(\))\s*(?=[\d(])', r'\1 * ', expr)
    e = re.sub(r'(\d)\s*(?=\()', r'\1 * ', e)
    return re.findall(NUM + r'|[+\-*/^()]', e)


def evaluate(expr):
    toks = tokenize(expr)
    if not toks:
        return None
    prec = {'+': 1, '-': 1, '*': 2, '/': 2, '^': 3}
    right = {'^'}
    out, ops = [], []
    for t in toks:
        if re.match(NUM + r'$', t):
            out.append(float(t))
        elif t == '(':
            ops.append(t)
        elif t == ')':
            while ops and ops[-1] != '(':
                out.append(ops.pop())
            if not ops:
                return None
            ops.pop()
        else:
            while (ops and ops[-1] != '(' and
                   (prec[ops[-1]] > prec[t] or (prec[ops[-1]] == prec[t] and t not in right))):
                out.append(ops.pop())
            ops.append(t)
    while ops:
        if ops[-1] == '(':
            return None
        out.append(ops.pop())
    st = []
    for t in out:
        if isinstance(t, float):
            st.append(t)
        else:
            if len(st) < 2:
                return None
            b = st.pop(); a = st.pop()
            if t == '+': st.append(a + b)
            elif t == '-': st.append(a - b)
            elif t == '*': st.append(a * b)
            elif t == '/':
                if b == 0:
                    return None
                st.append(a / b)
            elif t == '^': st.append(a ** b)
    return st[0] if len(st) == 1 else None


def is_tf(opts):
    return (isinstance(opts, list) and len(opts) == 2 and
            (str(opts[0]).strip(), str(opts[1]).strip()) in
            (('صح', 'غلط'), ('صواب', 'خطأ'), ('true', 'false'), ('True', 'False')))


def check_question(q):
    """يرجّع قائمة تعارضات (نوع، النص، المتوقع، المحسوب) للسؤال."""
    bad = []
    raw = str(q.get('question') or '')
    text = norm(raw)
    # رقم السؤال الملزوق في آخر النص زي «..... (٢)» مش جزء من الحساب
    text = re.sub(r'\s*\([\d\s٠-٩]{1,3}\)\s*[.…؟?]*\s*$', '', text)
    if not PURE.match(text):
        return bad
    if '/' in text:
        return bad                     # كسور مستثناة في النسخة دي
    if '=' not in text:
        return bad
    parts = text.split('=')
    sides = []
    hole = False
    for seg in parts:
        s = seg.strip()
        if not s or re.fullmatch(r'[.…؟?]+', s):
            hole = True
            continue
        if not re.fullmatch(r'[\d\s.+\-*^()]+', s):
            return bad                 # مقطع مش حساب صافي
        v = float(s) if re.fullmatch(NUM, s) else evaluate(s)
        if v is None:
            return bad
        sides.append(v)
    if len(sides) < 1:
        return bad
    opts = q.get('options') or []
    ci = q.get('correct_index')
    # سؤال صح/خطأ: الجملة ممكن تكون غلط عن قصد، فمفيش حكم من السلسلة لوحدها
    if is_tf(opts):
        return bad
    # سلسلة مساواة كاملة: كل الأطراف لازم تتساوى
    if not hole and len(sides) >= 2:
        if any(abs(sides[0] - v) > 1e-9 for v in sides[1:]):
            bad.append(('سلسلة', raw.strip(), sides[0], sides[1:]))
        return bad
    if hole:
        if is_tf(opts):
            return bad
        if not (isinstance(ci, int) and 0 <= ci < len(opts)):
            return bad
        try:
            marked = float(norm(opts[ci]).strip())
        except Exception:
            return bad
        if abs(marked - sides[0]) > 1e-9:
            bad.append(('اختيار', raw.strip(), marked, sides[0]))
    return bad


def files_from_args(args):
    out = []
    for a in args:
        if a.startswith('--'):
            continue
        if any(ch in a for ch in '*?['):
            out.extend(sorted(glob.glob(a, recursive=True)))
        else:
            out.append(a)
    return [f for f in out if os.path.basename(f) not in SKIP]


def main():
    args = sys.argv[1:]
    strict = '--check' in args
    files = files_from_args(args) or sorted(glob.glob(os.path.join(ROOT, 'content/eg/*/*/term1/*.json')))
    checked = 0
    conflicts = []
    for p in files:
        try:
            doc = json.load(io.open(p, encoding='utf-8'))
        except Exception:
            continue
        for q in doc.get('questions') or []:
            text = norm(q.get('question') or '')
            if not PURE.match(text) or '/' in text or '=' not in text:
                continue
            checked += 1
            for kind, txt, exp, got in check_question(q):
                conflicts.append((os.path.relpath(p, ROOT), q.get('id'), kind, txt, exp, got))
    print('أسئلة حسابية اتفحصت: %d · تعارضات: %d' % (checked, len(conflicts)))
    for c in conflicts[:40]:
        print('  - %s · %s · %s · «%s» · %s ↔ %s' % (c[0], c[1], c[2], str(c[3])[:70], c[4], c[5]))
    if conflicts and strict:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
