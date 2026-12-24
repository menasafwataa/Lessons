#!/usr/bin/env python3
"""فحص بنيوي لأرقام الصفحات في بنود الدروس — تحذير مش رفض.

أربع علامات:
  A) بند محال لآخر صفحة في مدى الدرس (السند غالبًا كمل على الصفحة اللي بعدها)
  B) بند محال لأول صفحة في مدى الدرس اللي بعده (السند مكانه في الدرس التالي)
  C) بند محال لصفحة برّه مدى الدرس
  D) مدى الدرس متداخل مع مدى الدرس اللي بعده
الاستخدام: python3 scripts/source-pages-check.py <subject_dir>   مثال: content/eg/sec3/biology
"""
import json, glob, os, re, sys

FLAG_A = 15.0  # نسبة بنود الدرس على آخر صفحة اللي فوقها بنرفع علم

AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')

def digits(s):
    return s.translate(AR)

def parse_range(s):
    if s is None:
        return None
    t = digits(str(s))
    m = re.search(r'(\d+)\s*[-–—]\s*(\d+)', t)
    if m:
        a, b = int(m.group(1)), int(m.group(2))
        return (min(a, b), max(a, b))
    m = re.search(r'\d+', t)
    if m:
        v = int(m.group(0))
        return (v, v)
    return None

def item_page(q):
    sp = q.get('source_pages')
    if isinstance(sp, int):
        return sp
    if isinstance(sp, str):
        r = parse_range(sp)
        return r[0] if r else None
    return None

def lesson_files(subj):
    out = []
    for f in glob.glob(os.path.join(subj, 'term*', '*.json')):
        b = os.path.basename(f)
        if b.endswith('-extra.json') or b in ('term1.json', 'term2.json') or 'past-exams' in f:
            continue
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        if isinstance(d, dict) and d.get('questions') is not None:
            out.append((f, d))
    def okey(x):
        d = x[1]
        o = d.get('order')
        if isinstance(o, int):
            return (0, o, x[0])
        m = re.search(r'(\d+)\s*$', str(d.get('id') or os.path.basename(x[0])))
        return (1, int(m.group(1)) if m else 10**6, x[0])
    out.sort(key=okey)
    return out

def check(subj):
    lessons = lesson_files(subj)
    info = []
    for f, d in lessons:
        rng = parse_range(d.get('source_pages'))
        info.append((f, d, rng))
    A = B = C = D = 0
    hits = {'A': [], 'B': [], 'C': [], 'D': []}
    for i, (f, d, rng) in enumerate(info):
        name = d.get('id') or os.path.basename(f)
        nxt = info[i + 1][2] if i + 1 < len(info) else None
        if rng and nxt and rng[1] >= nxt[0]:
            D += 1
            hits['D'].append(f"{name} {rng[0]}-{rng[1]} × {info[i+1][1].get('id')} {nxt[0]}-{nxt[1]}")
        for q in (d.get('questions') or []):
            p = item_page(q)
            if p is None or not rng:
                continue
            qid = q.get('id') or '?'
            if p < rng[0] or p > rng[1]:
                C += 1
                hits['C'].append(f"{qid} p{p} (مدى {rng[0]}-{rng[1]})")
            elif p == rng[1] and rng[1] > rng[0]:
                A += 1
                hits['A'].append(f"{qid} p{p}")
            if nxt and p == nxt[0] and nxt[0] != rng[0]:
                B += 1
                hits['B'].append(f"{qid} p{p}")
    print(f"{subj}: A(آخر صفحة)={A} B(أول صفحة في الدرس اللي بعده)={B} C(برّه المدى)={C} D(تداخل مدى)={D}")
    # A كنسبة من بنود الدرس + علم على الدروس اللي نسبتها عالية (FLAG_A)
    per = []
    for f, d, rng in info:
        if not rng or rng[1] <= rng[0]:
            continue
        qs = [q for q in (d.get('questions') or []) if q.get('source_pages') is not None]
        if not qs:
            continue
        n = sum(1 for q in qs if item_page(q) == rng[1])
        pct = 100.0 * n / len(qs)
        per.append((pct, n, len(qs), d.get('id') or os.path.basename(f), rng))
    per.sort(reverse=True)
    flagged = [x for x in per if x[0] >= FLAG_A]
    if flagged:
        print(f"  علم A (≥{FLAG_A:.0f}% من بنود الدرس على آخر صفحة): " +
              " · ".join(f"{i} {n}/{t}={p:.0f}%" for p, n, t, i, _ in flagged))
    rest = [x for x in per if x[0] < FLAG_A and x[1] > 0]
    if rest:
        print("  تحت العلم: " + " · ".join(f"{i} {n}/{t}" for p, n, t, i, _ in rest[:12]))
    for k, label in (('B', 'أول صفحة في الدرس اللي بعده'), ('C', 'برّه المدى'), ('D', 'تداخل مدى')):
        if hits[k]:
            print(f"  {label}: " + " · ".join(hits[k][:8]) + (" …" if len(hits[k]) > 8 else ""))
    return A, B, C, D

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args:
        args = sorted(os.path.dirname(p) for p in glob.glob('content/eg/*/*/term1'))
    tot = [0, 0, 0, 0]
    for s in args:
        r = check(s)
        tot = [a + b for a, b in zip(tot, r)]
    if len(args) > 1:
        print(f"الإجمالي: A={tot[0]} B={tot[1]} C={tot[2]} D={tot[3]}")
