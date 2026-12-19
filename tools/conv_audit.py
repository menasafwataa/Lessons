#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص تحويلات الوحدات: أي سؤال تحويل إجابته مخالفة للمعيار يطلع في التقرير.
لا يصلّح شيئًا — يبلّغ فقط.

قاعدة التصليح (اتفقنا عليها مع مينا):
- إجابة مخالفة للحساب ومعاها شرح بيقول حاجة تانية → صلّح، لأن الملف بيتناقض مع نفسه.
- إجابة مخالفة للحساب ومفيش شرح أو الشرح متوافق معاها → بلّغ، لأن ممكن تكون الأداة اللي غلط.
- ممنوع التصليح الأعمى لسؤال إحنا مش فاهمينه.
"""
import json, os, re, csv, sys

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONTENT = os.path.join(BASE, 'content')

# family -> {alias: factor to base}
UNITS = {
    'length': {'mm':1,'millimeter':1,'millimeters':1,'مم':1,'مليمتر':1,'ملليمتر':1,'مليمترات':1,
               'cm':10,'centimeter':10,'centimeters':10,'سم':10,'سنتيمتر':10,'سنتيمترات':10,
               'm':1000,'meter':1000,'meters':1000,'metre':1000,'metres':1000,'متر':1000,'أمتار':1000,'امتار':1000,
               'km':1000000,'kilometer':1000000,'kilometers':1000000,'كيلومتر':1000000,'كم':1000000},
    'mass': {'mg':1,'milligram':1,'milligrams':1,'ملليجرام':1,'مليجرام':1,
             'g':1000,'gram':1000,'grams':1000,'جرام':1000,'جم':1000,
             'kg':1000000,'kilogram':1000000,'kilograms':1000000,'كيلوجرام':1000000,'كيلو':1000000,'كجم':1000000,
             'ton':1000000000,'tonne':1000000000,'طن':1000000000},
    'volume': {'ml':1,'milliliter':1,'milliliters':1,'ملليلتر':1,'مل':1,
               'dl':100,'deciliter':100,'ديسيلتر':100,
               'l':1000,'liter':1000,'liters':1000,'litre':1000,'litres':1000,'لتر':1000},
    'time': {'second':1,'seconds':1,'sec':1,'ثانية':1,'ثواني':1,'ثوان':1,
             'minute':60,'minutes':60,'min':60,'دقيقة':60,'دقائق':60,
             'hour':3600,'hours':3600,'hr':3600,'ساعة':3600,'ساعات':3600,
             'day':86400,'days':86400,'يوم':86400,'أيام':86400},
    'money': {'piaster':1,'piasters':1,'قرش':1,'قروش':1,
              'pound':100,'pounds':100,'جنيه':100,'جنية':100,'ج.م':100},
}
ALIAS2 = {}
for fam, d in UNITS.items():
    for a, f in d.items():
        ALIAS2[a] = (fam, f)

AR_DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩٫', '0123456789.')

# كلمات أعداد مكتوبة بالحرف (نصف ساعة، ربع كيلو) — الأداة مش بتحسبها، فنتجاهل السؤال
WORD_NUMBERS = ('نصف', 'نص ', 'ربع', 'ثلث', 'ضعف', 'دوبل', 'half', 'quarter', 'double')

def norm(s):
    t = (s or '').translate(AR_DIGITS)
    # شيل التشكيل (ثوانٍ = ثوان) عشان يتطابق مع قائمة الوحدات
    t = re.sub(r'[\u064B-\u0652\u0670]', '', t)
    # شيل فواصل الآلاف (8,000 = 8000) عشان الرقم ما يتقريش غلط
    t = re.sub(r'(?<=\d)[,\u066C](?=\d{3})', '', t)
    return t

def tokenize(text):
    """يرجع [(num, unit_alias, family, factor)] و قائمة الوحدات المذكورة بدون رقم."""
    t = norm(text).lower()
    # أرقام مع وحدات
    qty = []
    target_units = []
    for m in re.finditer(r'(\d+(?:\.\d+)?)\s*([a-zA-Z\u0600-\u06FF\.]+)', t):
        num = float(m.group(1)); word = m.group(2).strip('.')
        if word in ALIAS2:
            fam, f = ALIAS2[word]
            qty.append((num, word, fam, f))
    # وحدات بدون رقم قبلها
    for word in re.findall(r'[a-zA-Z\u0600-\u06FF\.]+', t):
        w = word.strip('.')
        if w in ALIAS2:
            target_units.append((w,) + ALIAS2[w])
    return qty, target_units

def fmt(x):
    if abs(x - round(x)) < 1e-9:
        return str(int(round(x)))
    return ('%.6f' % x).rstrip('0').rstrip('.')

def as_num(s):
    s = norm(str(s)).strip().replace(',', '')
    m = re.match(r'^-?\d+(?:\.\d+)?$', s)
    return float(m.group(0)) if m else None

def scan_file(path):
    out = []
    try:
        d = json.load(open(path, encoding='utf-8'))
    except Exception:
        return out
    qs = d.get('questions')
    if not isinstance(qs, list):
        return out
    for q in qs:
        text = (q.get('question') or '')
        opts = q.get('options') or []
        low = norm(text).lower()
        if any(op in low for op in ('\u00f7', '\u00d7', '/', '\u0627\u0642\u0633\u0645', 'divide', 'multipl')):
            continue  # فيها عملية حسابية — مش تحويل مباشر
        if any(w in low for w in WORD_NUMBERS):
            continue  # كمية مكتوبة بالحرف (نصف ساعة) — مش تحويل مباشر
        qty, targets = tokenize(text)
        if len(qty) != 1:
            continue
        n, ufrom, fam, ffrom = qty[0]
        # الوحدة الهدف: نفس العائلة، مختلفة، ومذكورة في النص
        cands = [t for t in targets if t[1] == fam and t[2] != ffrom]
        if not cands:
            continue
        # استبعد لو الوحدة الهدف لها رقم قبلها (سؤال مقارنة)
        tgt = cands[0]
        expected = n * ffrom / tgt[2]
        opt_nums = [as_num(o) for o in opts]
        # هل المتوقع موجود بين الاختيارات؟
        idx_match = [i for i, v in enumerate(opt_nums) if v is not None and abs(v - expected) < 1e-6]
        if not idx_match:
            continue
        ci = q.get('correct_index')
        if isinstance(ci, int) and ci in idx_match:
            continue  # الإجابة الصح مطابقة للمعيار
        ans = as_num(q.get('answer')) if q.get('answer') is not None else None
        if ans is not None and abs(ans - expected) < 1e-6:
            continue
        out.append({
            'file': os.path.relpath(path, CONTENT),
            'qid': q.get('id', ''),
            'question': text,
            'options': ' | '.join(str(o) for o in opts),
            'answer_in_file': str(q.get('answer', opts[ci] if isinstance(ci, int) and 0 <= ci < len(opts) else '')),
            'correct': fmt(expected) + ' ' + tgt[0],
            'why': 'الإجابة المعلَّمة مش مطابقة للمعيار',
        })
    return out

def main():
    rows = []
    for root, _, files in os.walk(CONTENT):
        for fn in files:
            if not fn.endswith('.json') or fn.endswith('-extra.json'):
                continue
            if fn in ('index.json',):
                continue
            p = os.path.join(root, fn)
            if os.path.dirname(p) == CONTENT:
                continue
            rows.extend(scan_file(p))
    outp = os.path.join(os.path.dirname(BASE), 'audit', 'conv_defects.csv')
    os.makedirs(os.path.dirname(outp), exist_ok=True)
    with open(outp, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=['file','qid','question','options','answer_in_file','correct','why'])
        w.writeheader()
        for r in rows:
            w.writerow(r)
    print('conversion_defects:', len(rows))
    for r in rows[:40]:
        print('-', r['file'], r['qid'], '|', r['question'][:70], '| في الملف:', r['answer_in_file'], '| الصح:', r['correct'])
    print('wrote', outp)

if __name__ == '__main__':
    main()
