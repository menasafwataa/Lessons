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

def norm(s):
    return str(s).translate(AR).replace('٫', '.').strip()

def value(s):
    t = norm(s)
    if not t:
        return None
    # الفاصلة: لو بعدها ٣ أرقام بالظبط يبقى فاصل آلاف، لو ١-٢ يبقى فاصلة عشرية
    # (من غير كده «٣٤,٥» و«٣٤٥» بيتشافوا نفس القيمة وده غلط)
    t2 = t.replace('٬', '')
    def _comma(m):
        tail = m.group(1)
        return '.' if len(tail) in (1, 2) else ''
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

UNKNOWN=[]

def scan(path):
    rows = []
    try:
        d = json.load(open(path, encoding='utf-8'))
    except Exception:
        return rows
    qs = d.get('questions')
    if not isinstance(qs, list):
        return rows
    for q in qs:
        for o in (q.get('options') or []):
            if isinstance(o, str) and o.strip() and value(o) is None and not re.fullmatch(r'[^\d]*', o.strip()):
                UNKNOWN.append((path, q.get('id'), o))
        qtext = (q.get('question') or '')
        if any(k in qtext for k in ['لا يساوي', 'لا تساوي', 'لا يكافئ', 'ليس من', 'does not', "doesn't", 'NOT ']):
            continue
        opts = q.get('options') or []
        ci = q.get('correct_index')
        ans = q.get('answer')
        vals = [value(o) for o in opts]
        nums = [(i, v) for i, v in enumerate(vals) if v is not None]
        seen, dup_idx = {}, set()
        for i, v in nums:
            k = round(v, 9)
            if k in seen:
                dup_idx.add(seen[k]); dup_idx.add(i)
            else:
                seen[k] = i
        if dup_idx:
            rows.append((path, q.get('id'), 'dup_value', q.get('question'), ' | '.join(map(str, opts)),
                         'opts ' + ','.join(str(i + 1) for i in sorted(dup_idx))))
        av = value(ans) if ans is not None else None
        if av is not None and nums and all(abs(v - av) > 1e-9 for _, v in nums):
            rows.append((path, q.get('id'), 'answer_missing', q.get('question'), ' | '.join(map(str, opts)), 'answer=' + str(ans)))
        if av is not None:
            hits = [i for i, v in nums if abs(v - av) < 1e-9]
            if len(hits) > 1:
                rows.append((path, q.get('id'), 'multi_correct', q.get('question'), ' | '.join(map(str, opts)),
                             'hits ' + ','.join(str(i + 1) for i in hits)))
        if isinstance(ci, int) and 0 <= ci < len(opts):
            cv = value(opts[ci])
            if av is not None and cv is not None and abs(av - cv) > 1e-9:
                rows.append((path, q.get('id'), 'answer_mismatch', q.get('question'), ' | '.join(map(str, opts)),
                             'marked=' + str(opts[ci]) + ' answer=' + str(ans)))
    return rows

def main():
    rows = []
    for root, _, files in os.walk(CONTENT):
        for fn in files:
            if not fn.endswith('.json') or fn == 'index.json':
                continue
            p = os.path.join(root, fn)
            if os.path.dirname(p) == CONTENT:
                continue
            rows.extend(scan(p))
    outp = os.path.join(os.path.dirname(BASE), 'audit', 'bank_defects.csv')
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    with open(outp, 'w', newline='', encoding='utf-8') as f:
        w = csv.writer(f)
        w.writerow(['file', 'qid', 'code', 'question', 'options', 'detail'])
        for r in rows:
            w.writerow([os.path.relpath(r[0], CONTENT), r[1], r[2], r[3], r[4], r[5]])
    print('bank_defects:', len(rows), dict(Counter(r[2] for r in rows)))
    per = Counter('/'.join(os.path.relpath(r[0], CONTENT).split('/')[:4]) for r in rows)
    for k, v in per.most_common(20):
        print('  ', k, v)
    for r in rows[:20]:
        print('-', os.path.relpath(r[0], CONTENT), r[1], r[2], '|', (r[3] or '')[:55], '|', r[5])
    # تحذير: اختيارات فيها أرقام والأداة مش قادرة تفهمها — السكوت عنها أخطر من العيب نفسه
    if UNKNOWN:
        print('unknown_value_options:', len(UNKNOWN), '(الأداة مش فاهمة قيمتهم — راجعهم)')
        for u in UNKNOWN[:10]:
            print('  ?', os.path.relpath(u[0], CONTENT), u[1], repr(u[2]))
    else:
        print('unknown_value_options: 0')
    print('wrote', outp)

if __name__ == '__main__':
    main()
