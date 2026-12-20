# -*- coding: utf-8 -*-
"""Site-wide question-bank audit.

Walks every term file under content/eg/, loads every lesson file it points at,
and flags the generator-defect families:

  D1 float_long      long decimal (>=7 decimals) anywhere in answer/options/explanation
  D2 dup_value       two options with the same numeric value (12 vs 12.0)
  D3 answer_missing  stored answer != options[correct_index] (or index out of range)
  D4 dup_text        two options with identical text
  D5 div_repeating   division question whose exact quotient is a repeating decimal
  D6 calc_wrong      pure-arithmetic expression whose stored answer != exact value
  D7 truncated       stored answer == integer part of a non-integer exact value

Writes a summary table (stdout), a CSV of every flagged question and a JSON
summary into $AUDIT_OUT (default /workspace/audit).
"""
import json, os, re, csv, sys
from fractions import Fraction
from decimal import Decimal, InvalidOperation

ROOT = os.environ.get('AUDIT_ROOT') or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(ROOT, 'content')
OUT = os.environ.get('AUDIT_OUT', '/workspace/audit')
AR = '٠١٢٣٤٥٦٧٨٩'
LONG_DEC = re.compile(r'\d\.\d{7,}')


def nrm(s):
    s = str(s)
    for i, c in enumerate(AR):
        s = s.replace(c, str(i))
    return (s.replace('−', '-').replace('–', '-').replace('—', '-')
             .replace('×', '*').replace('÷', '/').replace('٫', '.')
             .replace('\u00a0', ' ').replace('٬', '').strip())


def to_frac(s):
    """Best-effort numeric value of an option/answer string, else None."""
    t = nrm(s)
    if not t:
        return None
    t = t.replace(',', '').replace(' ', '')
    t = t.rstrip('%')
    if t in ('صفر', 'zero', 'none', 'لا شيء'):
        return Fraction(0)
    m = re.match(r'^(-?\d+)-(\d+)/(\d+)$', t)          # 1-1/2
    if m:
        return Fraction(int(m.group(1)), 1) + Fraction(int(m.group(2)), int(m.group(3)))
    m = re.match(r'^(-?\d+)/(\d+)$', t)                # 3/4
    if m:
        try:
            return Fraction(int(m.group(1)), int(m.group(2)))
        except ZeroDivisionError:
            return None
    if re.match(r'^-?\d+(\.\d+)?$', t):
        try:
            return Fraction(Decimal(t))
        except (InvalidOperation, ValueError):
            return None
    return None


def fstr(f):
    if f is None:
        return None
    if f.denominator == 1:
        return str(f.numerator)
    d = Decimal(f.numerator) / Decimal(f.denominator)
    return str(d)


# ---------- tiny arithmetic parser (+, -, *, /, parentheses) ----------
TOK = re.compile(r'\s*(\d+\.?\d*|\.\d+|[-+*/()])\s*')


def parse_expr(e):
    e = nrm(e).replace(',', '')
    if not re.match(r'^[\d\s\.\+\-\*/\(\)]+$', e):
        return None
    toks, i = [], 0
    while i < len(e):
        m = TOK.match(e, i)
        if not m:
            if e[i].isspace():
                i += 1
                continue
            return None
        toks.append(m.group(1))
        i = m.end()
    pos = [0]

    def peek():
        return toks[pos[0]] if pos[0] < len(toks) else None

    def eat():
        t = toks[pos[0]]
        pos[0] += 1
        return t

    def atom():
        t = peek()
        if t is None:
            raise ValueError
        if t == '(':
            eat()
            v = expr()
            if peek() != ')':
                raise ValueError
            eat()
            return v
        if t == '-':
            eat()
            return -atom()
        if t == '+':
            eat()
            return atom()
        return Fraction(Decimal(eat()))

    def term():
        v = atom()
        while peek() in ('*', '/'):
            op = eat()
            r = atom()
            if op == '*':
                v = v * r
            else:
                if r == 0:
                    raise ZeroDivisionError
                v = v / r
        return v

    def expr():
        v = term()
        while peek() in ('+', '-'):
            op = eat()
            r = term()
            v = v + r if op == '+' else v - r
        return v

    try:
        v = expr()
    except (ValueError, ZeroDivisionError, IndexError):
        return None
    return v if pos[0] == len(toks) else None


EXPR_PREFIX = re.compile(
    r'^(?:calculate|evaluate|solve|compute|find the (?:value|quotient|product|sum|difference) of'
    r'|what is the value of|what is|use the order of operations'
    r'|أوجد ناتج|اوجد ناتج|أوجد قيمة|اوجد قيمة|أوجد|اوجد|احسب ناتج|احسب قيمة|احسب|احسبي'
    r'|ما ناتج|ما قيمة|ناتج|قيمة)\s*[:\-]?\s*', re.I)
TRAIL = re.compile(r'[=\.\u2026\?\s]*$')


def as_expression(q):
    t = nrm(q)
    t = EXPR_PREFIX.sub('', t)
    t = t.replace('=', ' ')
    t = TRAIL.sub('', t).strip()
    if not re.search(r'[+\-*/]', t):
        return None
    if not re.match(r'^[\d\s\.\+\-\*/\(\)]+$', t):
        return None
    return t


def primes_non25(fr):
    """True if the reduced denominator has a prime factor other than 2 and 5."""
    d = fr.denominator
    if d == 1:
        return False
    for p in (2, 5):
        while d % p == 0:
            d //= p
    return d != 1


def audit_question(lesson_id, q):
    found = []
    ans = str(q.get('answer', ''))
    opts = [str(o) for o in (q.get('options') or [])]
    ci = q.get('correct_index')
    expl = str(q.get('explanation', '') or '')
    qtext = str(q.get('question', ''))

    # D1 long float (ignore deliberate tiny decimals below 1e-6, e.g. 0.0000008 as a distractor)
    def _keep(m):
        try:
            return '' if abs(float(m.group(0))) < 1e-6 else m.group(0)
        except ValueError:
            return m.group(0)
    blob = ' | '.join(LONG_DEC.sub(_keep, x) for x in [ans] + opts + [expl])
    if LONG_DEC.search(blob):
        found.append(('D1', 'float_long', ans))

    # D2 duplicate numeric value
    vals = [(i, to_frac(o)) for i, o in enumerate(opts)]
    seen = {}
    for i, v in vals:
        if v is None:
            continue
        if v in seen:
            found.append(('D2', 'dup_value', 'opts %d,%d = %s' % (seen[v], i, fstr(v))))
        else:
            seen[v] = i

    # D4 duplicate text
    tseen = {}
    for i, o in enumerate(opts):
        k = str(o).strip()
        if k in tseen:
            found.append(('D4', 'dup_text', 'opts %d,%d' % (tseen[k], i)))
        else:
            tseen[k] = i

    # D3 answer missing / index bad — الشرط بيختلف بنوع السؤال:
    #   fill        ⇒ لازم يكون فيه answers (وoptions فاضية زي ما الواجهة بتتوقع)
    #   open        ⇒ لازم يكون فيه correct_answer (أو answer) — الإجابة النموذجية
    #   true_false  ⇒ correct_index ٠/١ وanswer من (صح/خطأ)
    #   mcq         ⇒ زي ما هو: answer == options[correct_index]
    qtype = str(q.get('type') or '').lower()
    fill_answers = [str(a).strip() for a in (q.get('answers') or []) if str(a).strip()]
    is_fill = qtype in ('fill', 'blank', 'complete', 'fill_blank') or (bool(fill_answers) and not opts)
    is_open = (not is_fill) and (qtype in ('open', 'essay', 'written')
                                or (not opts and qtype not in ('true_false', 'tf')))
    is_tf = (not is_fill) and (not is_open) and qtype in ('true_false', 'tf')
    if is_fill:
        if not fill_answers:
            found.append(('D3', 'answer_missing', 'fill بدون answers'))
    elif is_open:
        if not (str(q.get('correct_answer') or '').strip() or ans.strip()):
            found.append(('D3', 'answer_missing', 'open بدون correct_answer'))
    elif is_tf:
        norm_ans = nrm(ans)
        tf_true = ('صح', 'صواب', 'true', 't')
        tf_false = ('خطأ', 'غلط', 'false', 'f')
        if ci not in (0, 1) or norm_ans not in tf_true + tf_false:
            found.append(('D3', 'answer_missing', 'tf ci=%r answer=%r' % (ci, ans)))
        elif (norm_ans in tf_true and ci != 0) or (norm_ans in tf_false and ci != 1):
            found.append(('D3', 'answer_missing', 'tf ci=%r answer=%r متعارضين' % (ci, ans)))
    else:
        if not isinstance(ci, int) or ci < 0 or ci >= len(opts):
            found.append(('D3', 'answer_missing', 'correct_index %r' % (ci,)))
        else:
            if nrm(ans).replace(',', '') != nrm(opts[ci]).replace(',', ''):
                found.append(('D3', 'answer_missing', 'answer=%r option=%r' % (ans, opts[ci])))

    # D5 / D6 / D7 on arithmetic expressions
    low_ans = ans.lower()
    remainderish = (('الباقي' in qtext) or ('remainder' in qtext.lower())
                    or ('الباقي' in ans) or ('remainder' in low_ans)
                    or re.search(r'\br\s*\d', low_ans) is not None)
    e = as_expression(qtext)
    if e and not remainderish:
        v = parse_expr(e)
        if v is not None:
            if primes_non25(v):
                found.append(('D5', 'div_repeating', 'exact=%s' % fstr(v)))
            stored = to_frac(ans)
            if stored is not None and stored != v:
                found.append(('D6', 'calc_wrong', 'exact=%s stored=%s' % (fstr(v), ans)))
                if stored is not None and v.denominator != 1:
                    try:
                        if stored == Fraction(int(v)):
                            found.append(('D7', 'truncated', 'exact=%s stored=%s' % (fstr(v), ans)))
                    except (ValueError, OverflowError):
                        pass
    return found


def main():
    os.makedirs(OUT, exist_ok=True)
    rows = []
    summary = []
    terms = sorted(re.findall(r'content/eg/.*/term\d\.json',
                              '\n'.join(os.path.join(dp, f) for dp, _, fs in os.walk(CONTENT) for f in fs)))
    total_q = 0
    for term_rel in terms:
        term_path = os.path.join(ROOT, term_rel)
        try:
            term = json.load(open(term_path, encoding='utf-8'))
        except Exception as ex:
            print('!! %s: %s' % (term_rel, ex))
            continue
        parts = term_rel.split('/')
        grade, subject = parts[2], parts[3]
        nq = 0
        nchecked = 0
        counts = {}
        root = term['term'] if isinstance(term.get('term'), dict) else term
        for u in root.get('units', []):
            for l in u.get('lessons', []):
                f = l.get('file')
                if not f:
                    continue
                lp = os.path.join(CONTENT, f)
                if not os.path.exists(lp):
                    continue
                try:
                    lesson = json.load(open(lp, encoding='utf-8'))
                except Exception as ex:
                    print('!! %s: %s' % (f, ex))
                    continue
                # ملف الأسئلة الإضافي جنب الدرس (-extra.json) جزء من بنك الطالب، فلازم يتفحص
                _extra = os.path.join(CONTENT, re.sub(r'\.json$', '', f) + '-extra.json')
                if os.path.exists(_extra):
                    try:
                        _ex = json.load(open(_extra, encoding='utf-8'))
                        lesson = dict(lesson)
                        lesson['questions'] = list(lesson.get('questions', [])) + list(_ex.get('questions', []))
                    except Exception as ex:
                        print('!! %s: %s' % (_extra, ex))
                for q in lesson.get('questions', []):
                    nq += 1
                    _e = as_expression(str(q.get('question', '')))
                    if _e and parse_expr(_e) is not None:
                        nchecked += 1
                    for code, name, detail in audit_question(l['id'], q):
                        counts[name] = counts.get(name, 0) + 1
                        rows.append({
                            'grade': grade, 'subject': subject, 'term': term_rel.split('/')[-1],
                            'lesson': l['id'], 'qid': q.get('id', ''), 'code': code, 'type': name,
                            'question': str(q.get('question', ''))[:160],
                            'answer': str(q.get('answer', ''))[:60], 'detail': str(detail)[:160],
                        })
        total_q += nq
        summary.append({'grade': grade, 'subject': subject, 'term': term_rel.split('/')[-1],
                        'questions': nq, 'calc_checked': nchecked, 'counts': counts,
                        'errors': sum(counts.values())})
        print('%-5s %-22s %-8s q=%-6d calc=%-5d %s' % (grade, subject, term_rel.split('/')[-1], nq, nchecked,
                                             ', '.join('%s=%d' % kv for kv in sorted(counts.items())) or '-'))

    types = ['float_long', 'dup_value', 'answer_missing', 'dup_text', 'div_repeating', 'calc_wrong', 'truncated']
    print('\n== SUMMARY (grade x subject) ==')
    hdr = 'grade  subject                term    q      calc   ' + '  '.join('%-14s' % t for t in types)
    print(hdr)
    for s in summary:
        print('%-6s %-22s %-7s %-6d %-6d ' % (s['grade'], s['subject'], s['term'], s['questions'], s['calc_checked']) +
              '  '.join('%-14d' % s['counts'].get(t, 0) for t in types))
    print('\nTOTAL questions: %d | calc-verified: %d' % (total_q, sum(x['calc_checked'] for x in summary)))
    for t in types:
        print('  %-15s %d' % (t, sum(1 for r in rows if r['type'] == t)))

    with open(os.path.join(OUT, 'site_defects.csv'), 'w', newline='', encoding='utf-8') as fh:
        w = csv.DictWriter(fh, fieldnames=['grade', 'subject', 'term', 'lesson', 'qid', 'code', 'type', 'question', 'answer', 'detail'])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    json.dump({'summary': summary, 'total_questions': total_q,
               'by_type': {t: sum(1 for r in rows if r['type'] == t) for t in types}},
              open(os.path.join(OUT, 'site_summary.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('\nwrote %s/site_defects.csv (%d rows)' % (OUT, len(rows)))


if __name__ == '__main__':
    main()
