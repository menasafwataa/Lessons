#!/usr/bin/env python3
"""يتأكد إن رسمة جدول القيمة المكانية بتطابق نص السؤال (نفس الخانات ونفس الأرقام)."""
import json, re, sys, glob, os
import xml.etree.ElementTree as ET

NS = '{http://www.w3.org/2000/svg}'
AR_DIGITS = '٠١٢٣٤٥٦٧٨٩'
PLACES = [
    'مئات الملايين', 'عشرات الملايين', 'آحاد الملايين',
    'مئات الألوف', 'عشرات الألوف', 'آحاد الألوف',
    'المئات', 'العشرات', 'الآحاد',
]

def norm_place(s):
    s = re.sub(r'\s+', ' ', s).strip()
    s = s.replace('الاحاد', 'آحاد')
    # الشكلين مقبولين: "آحاد" و"الآحاد"
    s = re.sub(r'(^|\s)ال(?=\S)', r'\1', s)
    return s

def parse_svg(path):
    root = ET.parse(path).getroot()
    texts = []
    for t in root.iter(NS + 'text'):
        txt = (t.text or '').strip()
        if not txt:
            continue
        texts.append({
            'x': float(t.get('x', 0)),
            'y': float(t.get('y', 0)),
            'size': float(t.get('font-size', 0)),
            'txt': txt,
        })
    digits = [t for t in texts if t['size'] >= 20 and len(t['txt']) == 1 and t['txt'] in AR_DIGITS]
    labels = [t for t in texts if t['size'] < 20]
    cols = {}
    for d in digits:
        same_x = [l for l in labels if abs(l['x'] - d['x']) < 2 and l['y'] < d['y']]
        same_x.sort(key=lambda l: l['y'])
        name = norm_place(' '.join(l['txt'] for l in same_x))
        cols[name] = d['txt']
    return cols

def parse_question(q):
    txt = q['question']
    pairs = re.findall(r'([٠-٩]+)\s*في\s*خانة\s*([^،.]+)', txt)
    out = {}
    for dig, place in pairs:
        out[norm_place(place)] = dig
    return out

def main(base):
    problems = []
    checked = 0
    for f in sorted(glob.glob(os.path.join(base, 'm1-l*-extra.json'))):
        data = json.load(open(f))
        qs = data['questions'] if isinstance(data, dict) else data
        for ex in (data.get('exams') or []):
            qs = list(qs) + list(ex.get('questions') or [])
        for q in qs:
            img = q.get('image')
            if not img:
                continue
            p = os.path.join('content', img)
            if not os.path.exists(p):
                problems.append((os.path.basename(f), q['id'], 'missing file', img))
                continue
            svg_cols = parse_svg(p)
            q_cols = parse_question(q)
            checked += 1
            if svg_cols != q_cols:
                problems.append((os.path.basename(f), q['id'], f'svg={svg_cols} text={q_cols}', img))
    print(f'checked={checked} problems={len(problems)}')
    for p in problems:
        print(' -', ' | '.join(str(x) for x in p))
    return 1 if problems else 0

if __name__ == '__main__':
    base = sys.argv[1] if len(sys.argv) > 1 else 'content/eg/p4/math/term1'
    sys.exit(main(base))
