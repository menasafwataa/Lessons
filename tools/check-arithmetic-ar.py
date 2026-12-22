#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص حسابي للأرقام العربية الهندية (٠١٢٣٤٥٦٧٨٩) — النسخة اللي بتفهم الكسور.

بتفحص الأسئلة اللي **نصها كله حساب صافي** (مفيش كلام عربي جواه): «٤ × ٥ = ......» ·
«١/٢ + ١/٤ = ٣/٤.» · «٣/٤ × ٨/٩ = ......» · «٠٫٧٥ = ٣/......».
- الحساب بالكسور بالظبط (Fraction مش float): جمع وطرح وضرب وقسمة، توحيد المقامات،
  الأعداد الكسرية «٢ ١/٢»، والكسور العشرية بتتحول لكسر عادي.
- «/» و«÷» قسمة دقيقة، والأسس (² ³) بأولوية العمليات والأقواس والضرب الضمني ٤(٣+٢).
- الفراغ ممكن يكون طرف كامل «......»، أو جوه كسر: «٣/......» (المقام هو المطلوب)
  أو «....../٤» (البسط هو المطلوب).
- الاختيار المعلَّم صح بيتقارن بالناتج · سؤال صح/غلط بيتقارن **قيمة الجملة** بمفتاحه ·
  سؤال الإكمال بإجابة رقمية بتتقارن إجابته بالناتج.
- الجبر (أي حرف لاتيني) والكلام العربي مستثنيين — الأداة محافظة عن قصد:
  أي نص مش حساب صافي بيتخطى بدل ما يخمّن.
- `--self-test`: اختبار حقن — بيولّد حالات كسور صح ويبوّظ مفتاحها ويتأكد إن الأداة مسكتها.

  python3 tools/check-arithmetic-ar.py content/eg/p6/math/term1/*.json
  python3 tools/check-arithmetic-ar.py --check content/eg/p1/math/term1/*.json
  python3 tools/check-arithmetic-ar.py --self-test
"""
import glob
import io
import json
import os
import re
import sys
from fractions import Fraction

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'term1.json', 'past-exams.json', 'index.json'}
AR = {ord(a): str(i) for i, a in enumerate('٠١٢٣٤٥٦٧٨٩')}
SUP = {'²': '^2', '³': '^3', '⁴': '^4'}
NUM = r'\d+(?:\.\d+)?'
PURE = re.compile(r'^[\s\d.+\-*/^()=؟?…]+$')
HOLE_RE = re.compile(r'^[.…؟?]{2,}$')
HOLE = r'[.…؟?]{2,}'
DEN_HOLE = re.compile(r'^\s*(' + NUM + r')\s*/\s*(' + HOLE + r')\s*$')
NUM_HOLE = re.compile(r'^\s*(' + HOLE + r')\s*/\s*(' + NUM + r')\s*$')
MIXED = re.compile(r'(\d+)\s+(\d+)\s*/\s*(\d+)')
TRUE_WORDS = {'صح', 'صواب', 'true', 'vrai', 'صحيح'}
FALSE_WORDS = {'غلط', 'خطأ', 'false', 'faux', 'خاطئ', 'غير صحيح'}


def norm(text):
    s = str(text or '').translate(AR)
    for k, v in SUP.items():
        s = s.replace(k, v)
    s = (s.replace('٬', '').replace('٫', '.').replace('−', '-')
          .replace('–', '-').replace('—', '-').replace('×', '*').replace('÷', '/'))
    # فاصل الآلاف بمسافة: «7 000» = 7000 (مش رقمين)
    s = re.sub(r'(\d)[\s\u00a0\u202f](?=\d{3}(?!\d))', r'\1', s)
    return s


def expand_mixed(expr):
    """«٢ ١/٢» → «(2+1/2)» — العدد الكسري زي ما بيتكتب في الكتاب."""
    return MIXED.sub(lambda m: '(%s+%s/%s)' % m.groups(), expr)


def group_fractions(expr):
    """«٥/٦ ÷ ١٠/٣» → «(5/6) / (10/3)»: الكسر بيتقري كوحدة واحدة مش قسمة متسلسلة."""
    return re.sub(r'(\d+)\s*/\s*(\d+)', r'(\1/\2)', expr)


def tokenize(expr):
    e = re.sub(r'(\))\s*(?=[\d(])', r'\1 * ', expr)
    e = re.sub(r'(\d)\s*(?=\()', r'\1 * ', e)
    return re.findall(NUM + r'|[+\-*/^()]', e)


def evaluate(expr):
    """ناتج تعبير حسابي كـ Fraction، أو None لو مش مفهوم."""
    toks = tokenize(group_fractions(expand_mixed(expr)))
    if not toks:
        return None
    prec = {'+': 1, '-': 1, '*': 2, '/': 2, '^': 3}
    right = {'^'}
    out, ops = [], []
    for t in toks:
        if re.match(NUM + r'$', t):
            out.append(Fraction(t))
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
        if isinstance(t, Fraction):
            st.append(t)
        else:
            if len(st) < 2:
                return None
            b = st.pop(); a = st.pop()
            if t == '+':
                st.append(a + b)
            elif t == '-':
                st.append(a - b)
            elif t == '*':
                st.append(a * b)
            elif t == '/':
                if b == 0:
                    return None
                st.append(a / b)
            elif t == '^':
                if b.denominator != 1 or abs(b.numerator) > 64:
                    return None
                st.append(a ** int(b))
    return st[0] if len(st) == 1 else None


def tf_key(opts):
    """لو الاختيارات صح/غلط بأي لغة: يرجّع (فهرس الصح، فهرس الغلط) وإلا None."""
    if not isinstance(opts, list) or len(opts) != 2:
        return None
    words = [str(o).strip().lower() for o in opts]
    ti = [i for i, w in enumerate(words) if w in TRUE_WORDS]
    fi = [i for i, w in enumerate(words) if w in FALSE_WORDS]
    if len(ti) == 1 and len(fi) == 1:
        return ti[0], fi[0]
    return None


def parse_side(seg):
    """يرجّع ('value', Fraction) أو ('hole', None) أو ('den', a) أو ('num', b) أو None."""
    s = seg.strip()
    if not s:
        return None
    if HOLE_RE.match(s):
        return ('hole', None)
    m = DEN_HOLE.match(s)
    if m:
        return ('den', Fraction(m.group(1)))
    m = NUM_HOLE.match(s)
    if m:
        return ('num', Fraction(m.group(2)))
    if re.search(HOLE, s):
        return None                     # فراغ في مكان مش معروف — نتخطى
    if not re.fullmatch(r'[\d\s.+\-*/^()]+', s):
        return None
    v = Fraction(s) if re.fullmatch(NUM, s) else evaluate(s)
    if v is None:
        return None
    return ('value', v)


def expected_from(parts):
    """يحسب قيمة الفراغ من باقي الأطراف، أو None لو مش ممكن."""
    sides = [parse_side(p) for p in parts]
    if any(s is None for s in sides):
        return None
    values = [v for kind, v in sides if kind == 'value']
    holes = [(kind, v) for kind, v in sides if kind != 'value']
    if len(holes) > 1:
        return None
    if not values:
        return None
    if not holes:
        return ('chain', all(v == values[0] for v in values[1:]))
    base = values[0]
    if any(v != base for v in values[1:]):
        return None                     # طرفين مختلفين مع فراغ — مش واضح
    kind, v = holes[0]
    if kind == 'hole':
        return ('fill', base)
    if kind == 'den':
        if base == 0:
            return None
        return ('fill', v / base)
    if kind == 'num':
        return ('fill', base * v)
    return None


def value_of(text):
    s = norm(text).strip()
    if not s:
        return None
    s = s.replace('٫', '.').strip()
    if HOLE_RE.match(s) or re.search(HOLE, s):
        return None
    if re.fullmatch(NUM, s):
        return Fraction(s)
    return evaluate(s)


def check_question(q):
    """يرجّع قائمة تعارضات (نوع، النص، المتوقع، المحسوب) للسؤال."""
    bad = []
    raw = str(q.get('question') or '')
    text = norm(raw)
    # رقم السؤال الملزوق في آخر النص زي «..... (٢)» مش جزء من الحساب
    text = re.sub(r'\s*\([\d\s٠-٩]{1,3}\)\s*[.…؟?]*\s*$', '', text)
    if not PURE.match(text) or '=' not in text:
        return bad
    exp = expected_from(text.split('='))
    if exp is None:
        return bad
    kind, expected = exp
    opts = q.get('options') or []
    key = tf_key(opts)
    if kind == 'chain':
        truth = expected
        if key:
            ti, fi = key
            ci = q.get('correct_index')
            if not isinstance(ci, int) or ci not in (ti, fi):
                return bad
            marked_true = (ci == ti)
            if marked_true != truth:
                bad.append(('صح/غلط', raw.strip(), 'صح' if truth else 'غلط',
                            'صح' if marked_true else 'غلط'))
            return bad
        if not truth:
            bad.append(('سلسلة', raw.strip(), 'متساوية', 'مختلفة'))
        return bad
    # فيه فراغ: نقارن المعلَّم صح (أو الإجابة) بالناتج
    ci = q.get('correct_index')
    if isinstance(ci, int) and 0 <= ci < len(opts):
        marked = value_of(opts[ci])
        if marked is not None and marked != expected:
            bad.append(('اختيار', raw.strip(), marked, expected))
            return bad
    answers = q.get('answers') or []
    if isinstance(answers, list) and answers:
        av = value_of(answers[0])
        if av is not None and av != expected:
            bad.append(('إجابة', raw.strip(), av, expected))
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


def self_test():
    """اختبار حقن: حالات كسور صح، ونسخة مبوّظة من كل واحدة لازم تتمسك."""
    good = [
        {'question': '١/٢ + ١/٤ = ......', 'options': ['٣/٤', '٢/٦', '١/٦', '٥/٨'], 'correct_index': 0},
        {'question': '١/٢ + ١/٣ = ٥/٦.', 'options': ['صح', 'غلط'], 'correct_index': 0},
        {'question': '٣/٤ × ٨/٩ = ......', 'options': ['٢/٣', '٣/٢', '٥/٦', '١/٢'], 'correct_index': 0},
        {'question': '٥/٦ ÷ ١٠/٣ = ......', 'options': ['١/٤', '٤', '١/٢', '٢'], 'correct_index': 0},
        {'question': '٧/٨ − ١/٨ = ......', 'options': ['٣/٤', '٥/٨', '١/٢', '١'], 'correct_index': 0},
        {'question': '٢ ١/٢ + ١/٢ = ......', 'options': ['٣', '٢', '٤', '٢ ١/٢'], 'correct_index': 0},
        {'question': '٠٫٧٥ = ٣/......', 'answers': ['٤']},
        {'question': '٣/٤ = ....../٨', 'answers': ['٦']},
        {'question': '١/٢ + ١/٤ = ......', 'answers': ['٣/٤']},
        {'question': '٢/٣ × ٣/٤ = ١/٢.', 'options': ['True', 'False'], 'correct_index': 0},
        {'question': '٥/٦ + ١/٦ = ١.', 'options': ['Vrai', 'Faux'], 'correct_index': 0},
        {'question': '٣٦ ÷ ٦ = ٧.', 'options': ['صح', 'غلط'], 'correct_index': 1},
    ]
    caught = missed = 0
    details = []
    for q in good:
        if check_question(q):
            details.append('حالة سليمة اتعلّمت غلط: %s' % q['question'])
        bad = dict(q)
        if 'options' in q:
            bad['correct_index'] = (q['correct_index'] + 1) % len(q['options'])
        else:
            bad['answers'] = ['٧/٩']
        hits = check_question(bad)
        if hits:
            caught += 1
        else:
            missed += 1
            details.append('فاتت: %s' % q['question'])
    print('اختبار الحقن (كسور): %d حالة · اتمسك %d · فات %d' % (len(good), caught, missed))
    for d in details:
        print('  - ' + d)
    return 0 if (missed == 0 and not details) else 1


def main():
    args = sys.argv[1:]
    if '--self-test' in args:
        return self_test()
    strict = '--check' in args
    files = files_from_args(args) or sorted(glob.glob(os.path.join(ROOT, 'content/eg/*/*/term1/*.json')))
    checked = frac_checked = 0
    conflicts = []
    for p in files:
        try:
            doc = json.load(io.open(p, encoding='utf-8'))
        except Exception:
            continue
        for q in doc.get('questions') or []:
            text = norm(q.get('question') or '')
            if not PURE.match(text) or '=' not in text:
                continue
            checked += 1
            if '/' in text:
                frac_checked += 1
            for kind, txt, exp, got in check_question(q):
                conflicts.append((os.path.relpath(p, ROOT), q.get('id'), kind, txt, exp, got))
    print('أسئلة حسابية اتفحصت: %d (منها كسور %d) · تعارضات: %d' % (checked, frac_checked, len(conflicts)))
    for c in conflicts[:40]:
        print('  - %s · %s · %s · «%s» · %s ↔ %s' % (c[0], c[1], c[2], str(c[3])[:70], c[4], c[5]))
    if conflicts and strict:
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
