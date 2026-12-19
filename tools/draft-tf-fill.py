#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""مسودة صح/غلط + أكمل من شرح الدرس نفسه — للمراجعة باليد قبل أي رفع.
   الاستخدام: python3 tools/draft-tf-fill.py content/eg/p4/ict/term1/u1-l1.json
   بيكتب <الملف>-draft.json ومش بيلمس ملف الدرس."""
import json, re, sys, os

STOP = ('هل ', 'يعني', 'النهاردة', 'هنعمل', 'هنشوف', 'هنعرف', 'تعالى', 'خلينا', 'إيه رأيك', '؟')

def clean(s):
    s = re.sub(r'\s+', ' ', str(s)).strip()
    return s

def sentences(lesson):
    out = []
    for sec in lesson.get('explanation') or []:
        h = clean(sec.get('heading') or '')
        for b in sec.get('body') or []:
            for part in re.split(r'(?<=[.!؟])\s+', clean(b)):
                p = part.strip()
                if not p or p.endswith('؟') or p.endswith('?'): continue
                if any(p.startswith(x) or x in p[:14] for x in STOP): continue
                w = len(p.split())
                if 6 <= w <= 22:
                    out.append({'text': p, 'section': h})
    return out

def key_terms(lesson, sents):
    """مصطلحات مرشّحة للفراغ: لاتينية بين قوسين، أو أطول كلمة في الجملة."""
    terms = set()
    for s in sents:
        for m in re.findall(r'\(([A-Za-z][A-Za-z0-9 .\-]{2,})\)', s['text']):
            terms.add(m.strip())
    return terms

def main(path):
    L = json.load(open(path, encoding='utf-8'))
    sents = sentences(L)
    tf, fill = [], []
    for s in sents:
        tf.append({'statement': s['text'], 'value': True, 'section': s['section'], 'note': 'جملة الكتاب زي ما هي'})
    # أكمل: بنفرّغ مصطلح من الجملة نفسها (شيل كلمة ما بيكسرش الجملة، عكس التبديل)
    heads = ' '.join((sec.get('heading') or '') for sec in (L.get('explanation') or []))
    for s in sents:
        cand = []
        for m in re.finditer(r'\(([A-Za-z][A-Za-z0-9 .\-]{2,})\)', s['text']):
            cand.append(m.group(1).strip())
        # كلمات مميّزة: موجودة في عنوان القسم نفسه، ومش متكررة كتير في الدرس
        sec_head = s['section'] or ''
        freq = {}
        for t in sents:
            for w in re.findall(r'[\u0621-\u064A]{4,}', t['text']):
                freq[w] = freq.get(w, 0) + 1
        for w in re.findall(r'[\u0621-\u064A]{4,}', s['text']):
            if w in sec_head and freq.get(w, 0) <= 3 and w not in ('التي', 'الذي', 'اللي', 'عشان', 'وبعد', 'على', 'عندما'):
                cand.append(w)
        if cand:
            term = max(cand, key=len)
            q = s['text'].replace(term, '......', 1)
            if '......' in q and q != s['text']:
                fill.append({'question': q, 'answer': term, 'variants': [term], 'section': s['section'], 'note': 'المصطلح من الجملة نفسها'})
            continue
    for s in []:
        m = re.search(r'\(([A-Za-z][A-Za-z0-9 .\-]{2,})\)', s['text'])
        if m:
            term = m.group(1).strip()
            q = s['text'].replace(m.group(0), '( ...... )')
            fill.append({'question': q, 'answer': term, 'variants': [term], 'section': s['section']})
            continue
        num = re.search(r'(\d+[\d.,]*)', s['text'])
        if num and len(s['text'].split()) <= 16:
            q = s['text'].replace(num.group(1), '......', 1)
            fill.append({'question': q, 'answer': num.group(1), 'variants': [num.group(1)], 'section': s['section']})
    seen=set(); tf2=[]
    for t in tf:
        k=t['statement']
        if k in seen: continue
        seen.add(k); tf2.append(t)
    tf=tf2
    seen=set(); fill2=[]
    for f in fill:
        k=f['question']
        if k in seen: continue
        seen.add(k); fill2.append(f)
    fill=fill2
    out = {
        'lesson': L.get('title'),
        'source_file': path,
        'tf_candidates': tf[:20],
        'fill_candidates': fill[:20],
        'needs': {'tf': 8, 'fill': 7, 'note': 'المراجعة باليد: كل جملة صح من الكتاب بالحرف، والغلط بيتغيّر فيه كلمة واحدة بس. مفيش تأليف من برّه الشرح.'}
    }
    dst = re.sub(r'\.json$', '', path) + '-draft.json'
    json.dump(out, open(dst, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f"{os.path.basename(path)}: {len(sents)} جملة صالحة · tf مرشّح {len(tf)} · أكمل مرشّح {len(fill)} · كتبت {os.path.basename(dst)}")

if __name__ == '__main__':
    for p in sys.argv[1:]:
        main(p)
