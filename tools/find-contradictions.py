# -*- coding: utf-8 -*-
"""كشف تناقض الإجابات: سؤالان عن نفس الحقيقة بإجابتين متضادتين.

الفكرة: نحوّل كل سؤال إلى «ادعاء» (claim) + قيمة صدق:
  - tf: الادعاء = نص العبارة، الصدق = (الإجابة == صح)
  - fill: الادعاء = النص بعد وضع الإجابة مكان الفراغ، الصدق = True
  - mcq: الادعاء = النص + «=» + الإجابة، الصدق = True
  - open: يُتجاهل
ثم نطبّع الادعاء (تشكيل/همزات/تاء مربوطة/ترقيم) ونجمّع. أي مجموعة فيها
ادعاء واحد بقيمتي صدق مختلفتين = تناقض.

الاستخدام:
  python3 find-contradictions.py --grade prep1 --subject islamic-religion
  python3 find-contradictions.py --grades prep1 prep2 prep3 sec2
"""
import json, glob, re, sys, collections, argparse

DIAC = re.compile(r'[\u064B-\u0652\u0670\u0640]')

def norm(s):
    s = DIAC.sub('', s or '')
    s = s.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا')
    s = s.replace('ة', 'ه').replace('ى', 'ي').replace('ئ', 'ي').replace('ؤ', 'و')
    for sym, w in (('+',' زائد '),('−',' ناقص '),('-',' ناقص '),('–',' ناقص '),('×',' ضرب '),('÷',' قسمة '),
                   ('∪',' اتحاد '),('∩',' تقاطع '),('≥',' اكبر '),('≤',' اصغر '),('≠',' لايساوي '),('=',' يساوي '),
                   ('∈',' ينتمي '),('∉',' لاينتمي '),('<',' اصغرمن '),('>',' اكبرمن '),('⁺',' موجب '),('⁻',' سالب '),('√',' جذر '),('&&',' وو '),('||',' اوو '),('[',' قوسمفتوح '),(']',' قوسمغلق '),('(',' قوسمفتوح '),(')',' قوسمغلق '),
                   ('{',' حاضنه '),('}',' حاضنه ')):
        s = s.replace(sym, w)
    s = re.sub(r'[^\w\u0600-\u06FF ]', ' ', s)
    s = re.sub(r'\s+', ' ', s).strip().lower()
    return s

def claim_of(q):
    t = q.get('type')
    txt = q.get('question') or ''
    ans = q.get('answer')
    if ans is None:
        a = q.get('answers') or []
        ans = a[0] if a else None
    if t == 'tf':
        a = str(ans).strip().lower()
        TRUE = ('صح', 'صواب', 'صحيحة', 'صحيحة', 'true', 'vrai', 'correct', 't')
        FALSE = ('خطأ', 'غلط', 'false', 'faux', 'incorrect', 'f')
        if a in TRUE: v = True
        elif a in FALSE: v = False
        else: return None, None
        return norm(txt), v
    if ans is None:
        return None, None
    if t == 'fill':
        filled = re.sub(r'(\.{2,}|…+|______+|___+)', str(ans), txt)
        return norm(filled), True
    if t == 'mcq':
        return norm(txt + ' = ' + str(ans)), True
    return None, None

def scan(files):
    idx = collections.defaultdict(list)  # claim -> [(file,id,type,truth,answer,question)]
    for f in files:
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(d, dict) or 'questions' not in d:
            continue
        for q in d['questions']:
            if not isinstance(q, dict): continue
            try:
                c, v = claim_of(q)
            except Exception:
                continue
            if not c or v is None:
                continue
            ans = q.get('answer')
            if ans is None:
                a = q.get('answers') or []
                ans = a[0] if a else None
            idx[c].append((f, q.get('id'), q.get('type'), v, str(ans), (q.get('question') or '')[:90]))
    out = []
    for c, items in idx.items():
        if len({i[3] for i in items}) > 1:
            out.append((c, items))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--grade')
    ap.add_argument('--subject')
    ap.add_argument('--grades', nargs='*')
    ap.add_argument('--json', action='store_true')
    a = ap.parse_args()
    if a.grades:
        files = []
        for g in a.grades:
            files += glob.glob('content/eg/%s/**/term*/[!_-]*.json' % g, recursive=True)
    else:
        files = glob.glob('content/eg/%s/%s/term*/*.json' % (a.grade, a.subject))
    res = scan(sorted(set(files)))
    if a.json:
        print(json.dumps([{'claim': c, 'items': [list(i) for i in items]} for c, items in res], ensure_ascii=False, indent=1))
        return
    print('ملفات: %d · تناقضات: %d' % (len(set(files)), len(res)))
    for c, items in res[:40]:
        print('##', c[:90])
        for i in items:
            print('   ', i[0].split('/')[-1], i[1], i[2], 'صدق=%s' % i[3], '| إجابة:', i[4][:40], '|', i[5][:60])

if __name__ == '__main__':
    main()
