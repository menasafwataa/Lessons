#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص بنوك الأسئلة: اختيارات بنفس القيمة (مع توحيد الوحدات)، إجابة مش موجودة،
أكتر من إجابة صح، تناقض answer مع الاختيار المعلَّم. لا يصلّح."""
import json, os, re, csv
from collections import Counter

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(BASE, 'content')
AR = str.maketrans('٠١٢٣٤٥٦٧٨٩٫٬', '0123456789.,')

U = {'mm':0.001,'millimeter':0.001,'millimeters':0.001,'مم':0.001,
     'cm':0.01,'centimeter':0.01,'centimeters':0.01,'سم':0.01,
     'm':1,'meter':1,'meters':1,'متر':1,'مترا':1,'مترًا':1,
     'km':1000,'kilometer':1000,'kilometers':1000,'كيلومتر':1000,
     'mg':0.000001,'ملليجرام':0.000001,
     'g':0.001,'gram':0.001,'grams':0.001,'جرام':0.001,
     'kg':1,'kilogram':1,'kilograms':1,'كيلوجرام':1,'كجم':1,
     'ml':0.001,'milliliter':0.001,'milliliters':0.001,'مل':0.001,'ملليلتر':0.001,
     'dl':0.1,'deciliter':0.1,'ديسيلتر':0.1,
     'l':1,'liter':1,'liters':1,'لتر':1,
     's':1,'second':1,'seconds':1,'ثانية':1,'ثواني':1,
     'min':60,'minute':60,'minutes':60,'دقيقة':60,'دقائق':60,
     'h':3600,'hour':3600,'hours':3600,'ساعة':3600,'ساعات':3600,
     'day':86400,'days':86400,'يوم':86400,'أيام':86400}

DEC_COMMA = False   # في كتب فرنساوي/عربي الفاصلة العشرية هي «,» — بتتحدد لكل ملف


def norm(s):
    return str(s).translate(AR).replace('٫', '.').strip()

def value(s):
    t = norm(s)
    if not t:
        return None
    # الفاصلة: لو بعدها ٣ أرقام بالظبط يبقى فاصل آلاف، لو ١-٢ يبقى فاصلة عشرية
    # (من غير كده «٣٤,٥» و«٣٤٥» بيتشافوا نفس القيمة وده غلط)
    t2 = t.replace('٬', '')
    if DEC_COMMA:
        t2 = t2.replace(',', '.')
    else:
        t2 = re.sub(r',(\d+)(?![\d])', lambda m: ('.' if len(m.group(1)) in (1, 2) else '') + m.group(1), t2)
        t2 = t2.replace(',', '')
    # كسور: ٢/٨ = ١/٤ = 0.25 — لازم تتحول لقيمة واحدة عشان التكرار يبان
    fm = re.fullmatch(r'\s*(-?\d+)\s*/\s*(\d+)\s*', t2)
    if fm:
        den = float(fm.group(2))
        if den == 0:
            return None
        return float(fm.group(1)) / den
    m = re.search(r'-?\d+(?:\.\d+)?', t2)
    if not m:
        return None
    num = float(m.group(0))
    rest = (t2[:m.start()] + t2[m.end():]).strip().strip('.، ').lower()
    rest = re.sub(r'[%\s]', '', rest)
    if rest == '':
        return num
    if rest in U:
        return num * U[rest]
    return None

def value_unit(s):
    """(العدد بعد إزالة الوحدة، معامل الوحدة) — عشان «٨ كيلومتر» و«٨٠٠٠» ميتشافوش تكرار."""
    v = value(s)
    if v is None:
        return None
    t = norm(s)
    m = re.search(r'-?\d+(?:\.\d+)?', t)
    if not m:
        return None
    rest = (t[:m.start()] + t[m.end():]).strip().strip('.، ').lower()
    rest = re.sub(r'[%\s]', '', rest)
    f = U.get(rest, 1.0) if rest else 1.0
    if not f:
        return None
    return (round(v / f, 9), f)


UNKNOWN=[]

def _items(d, is_past):
    """يرجّع (عناصر [(qid, q)], عدد الامتحانات).
    past-exams: exams[].questions[] هي الأسئلة نفسها.
    ملفات الدروس: exams[].questions[].question (سؤال مغلَّف بـ score/question_id)."""
    items = []
    exams = 0
    if is_past:
        for e in (d.get('exams') or []):
            exams += 1
            for q in (e.get('questions') or []):
                items.append(('%s#%s' % (e.get('id'), q.get('no')), q))
        return items, exams
    for q in (d.get('questions') or []):
        items.append((q.get('id'), q))
    for e in (d.get('exams') or []):
        exams += 1
        for w in (e.get('questions') or []):
            q = w.get('question') if isinstance(w.get('question'), dict) else w
            items.append((w.get('question_id') or q.get('id'), q))
    return items, exams


def _check(path, qid, q, rows):
    for o in (q.get('options') or []):
        if isinstance(o, str) and o.strip() and value(o) is None and not re.fullmatch(r'[^\d]*', o.strip()):
            UNKNOWN.append((path, qid, o))
    qtext = (q.get('question') or '')
    if any(k in qtext for k in ['لا يساوي', 'لا تساوي', 'لا يكافئ', 'ليس من', 'does not', "doesn't", 'NOT ',
                                'أبسط صورة', 'ابسط صورة', 'simplest form', 'sous forme', 'irréductible', 'irreductible']):
        return
    opts = q.get('options') or []
    if not opts:
        return
    ci = q.get('correct_index')
    ans = q.get('answer')
    if ans is None:
        ans = q.get('correct_answer')
    if ci is not None and not (isinstance(ci, int) and 0 <= ci < len(opts)):
        rows.append((path, qid, 'index_range', qtext, ' | '.join(map(str, opts)),
                     'correct_index=' + str(ci)))
        ci = None
    txts = [str(o).strip() for o in opts]
    seen_t, dup_t = set(), set()
    for i, t in enumerate(txts):
        if t in seen_t:
            dup_t.add(i)
        seen_t.add(t)
    if dup_t:
        rows.append((path, qid, 'dup_opt', qtext, ' | '.join(txts),
                     'opts ' + ','.join(str(i + 1) for i in sorted(dup_t))))
    vals = [value_unit(o) for o in opts]
    nums = [(i, v) for i, v in enumerate(vals) if v is not None]
    seen, dup_idx = {}, set()
    for i, v in nums:
        if v in seen:
            dup_idx.add(seen[v]); dup_idx.add(i)
        else:
            seen[v] = i
    if dup_idx:
        rows.append((path, qid, 'dup_value', qtext, ' | '.join(map(str, opts)),
                     'opts ' + ','.join(str(i + 1) for i in sorted(dup_idx))))
    av = value_unit(ans) if ans is not None else None
    if av is not None and nums and all(v != av for _, v in nums):
        rows.append((path, qid, 'answer_missing', qtext, ' | '.join(map(str, opts)), 'answer=' + str(ans)))
    if av is not None:
        hits = [i for i, v in nums if v == av]
        if len(hits) > 1:
            rows.append((path, qid, 'multi_correct', qtext, ' | '.join(map(str, opts)),
                         'hits ' + ','.join(str(i + 1) for i in hits)))
    if isinstance(ci, int) and 0 <= ci < len(opts) and ans is not None:
        same_text = norm(str(ans)).strip() == norm(txts[ci])
        cv = value_unit(opts[ci])
        same_num = av is not None and cv is not None and av == cv
        if not (same_text or same_num):
            rows.append((path, qid, 'answer_mismatch', qtext, ' | '.join(map(str, opts)),
                         'marked=' + str(opts[ci]) + ' answer=' + str(ans)))


def scan(path):
    rows = []
    is_past = os.path.basename(path) == 'past-exams.json'
    stats = {'past': is_past, 'exams': 0, 'questions': 0}
    try:
        d = json.load(open(path, encoding='utf-8'))
    except Exception:
        return rows, stats
    global DEC_COMMA
    DEC_COMMA = re.search(r'\b0,\d', json.dumps(d, ensure_ascii=False)) is not None
    items, exams = _items(d, is_past)
    stats['past'] = is_past
    stats['exams'] = exams
    stats['questions'] = len(items)
    for qid, q in items:
        _check(path, qid, q, rows)
    return rows, stats


def main():
    rows = []
    per_file = []
    for root, _, files in os.walk(CONTENT):
        for fn in files:
            if not fn.endswith('.json') or fn == 'index.json':
                continue
            p = os.path.join(root, fn)
            if os.path.dirname(p) == CONTENT:
                continue
            r, st = scan(p)
            rows.extend(r)
            per_file.append((p, st, len(r)))
    outp = os.path.join(os.path.dirname(BASE), 'audit', 'bank_defects.csv')
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    with open(outp, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['file', 'qid', 'code', 'question', 'options', 'detail'])
        for r in rows:
            w.writerow([os.path.relpath(r[0], CONTENT), r[1], r[2], r[3], r[4], r[5]])
    past = [(p, st, n) for p, st, n in per_file if st['past']]
    print('bank_defects:', len(rows), dict(Counter(r[2] for r in rows)))
    per = Counter('/'.join(os.path.relpath(r[0], CONTENT).split('/')[:4]) for r in rows)
    for k, v in per.most_common(20):
        print('  ', k, v)
    for r in rows[:20]:
        print('-', os.path.relpath(r[0], CONTENT), r[1], r[2], '|', (r[3] or '')[:55], '|', r[5])
    # --- فحص ملفات بنوك الامتحانات (past-exams) — الأسئلة جوه exams[].questions
    print('past-exams: %d ملف، %d امتحانًا، %d سؤالًا، %d عيب'
          % (len(past), sum(s['exams'] for _, s, _ in past), sum(s['questions'] for _, s, _ in past),
             sum(n for _, _, n in past)))
    for p, st, n in sorted(past):
        print('  %-58s %3d امتحانًا %4d سؤالًا — %s'
              % (os.path.relpath(p, CONTENT), st['exams'], st['questions'],
                 'نظيف' if n == 0 else '%d عيب' % n))
    lesson = [(p, st, n) for p, st, n in per_file if not st['past']]
    print('ملفات الدروس: %d ملف، %d امتحانًا، %d سؤالًا، %d عيب'
          % (len(lesson), sum(s['exams'] for _, s, _ in lesson),
             sum(s['questions'] for _, s, _ in lesson), sum(n for _, _, n in lesson)))
    if UNKNOWN:
        print('unknown_value_options:', len(UNKNOWN),
              '(اختيارات فيها أرقام بوحدات/صيغ مش في خريطة U — أقل خطر من العيوب، بس راجعهم)')
        toks = Counter()
        for p, qid, o in UNKNOWN:
            t = norm(o)
            m = re.search(r'-?\d+(?:\.\d+)?', t)
            if m:
                rest = (t[:m.start()] + t[m.end():]).strip().strip('.، ').lower()
                rest = re.sub(r'[%\s]', '', rest)
                toks[rest or '(رقم مش مفهوم)'] += 1
        for k, v in toks.most_common(15):
            print('  ?', repr(k), v)
    else:
        print('unknown_value_options: 0')
    print('wrote', outp)


if __name__ == '__main__':
    main()
