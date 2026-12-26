#!/usr/bin/env python3
"""يبني جدول مفردات (vocab) لكل درس من أسئلة الدرس نفسه — من غير أي تأليف.

القاعدة: بياخد الأسئلة اللي نصّها «ماذا معنى X؟» (أو «ما معنى X؟») وإجابتها نص،
ويحطّ word = X و meaning = الإجابة المطبوعة. مفيش مضاد ولا مفرد ولا جمع ولا نطق
من عندنا — الحقول دي تتساب فاضية لحد ما البانيه يبعتها.

الاستخدام:
  python3 tools/gen-vocab.py --dry            # عدّ بس
  python3 tools/gen-vocab.py --apply p6       # يكتب vocab في دروس صف معيّن
  python3 tools/gen-vocab.py --apply all
"""
import json, glob, re, sys, os

LEX = {}
try:
    LEX = json.load(open(os.path.join(os.path.dirname(__file__), 'vocab-lexicon.json'), encoding='utf-8'))
except Exception:
    LEX = {}
PRON = LEX.get('pron') or {}
AR = LEX.get('ar') or {}

PAT = re.compile(r'(?:ماذا|ما)\s+معنى\s+(.+?)\s*[؟?]?\s*$')

def pairs(lesson):
    out, seen = [], set()
    for q in lesson.get('questions') or []:
        m = PAT.search(str(q.get('question') or '').strip())
        if not m:
            continue
        ans = q.get('answer')
        if not isinstance(ans, str) or not ans.strip():
            continue
        word = m.group(1).strip().strip('«»"\'')
        # «كلمة (أسرة)» → «أسرة»
        w2 = re.match(r'^كلمة\s*[\(\[](.+?)[\)\]]$', word)
        if w2:
            word = w2.group(1).strip()
        if not word or len(word) > 60:
            continue
        k = word.lower()
        if k in seen:
            continue
        seen.add(k)
        row = {'word': word, 'meaning': ans.strip()}
        pr = PRON.get(word.strip().lower())
        if pr:
            row['pronunciation'] = pr
        ar = AR.get(word.strip())
        if ar:
            for f in ('singular', 'plural', 'antonym'):
                if ar.get(f):
                    row[f] = ar[f]
        out.append(row)
    return out

def main():
    args = sys.argv[1:]
    dry = '--dry' in args or '--apply' not in args
    scope = None
    if '--apply' in args:
        i = args.index('--apply')
        scope = args[i + 1] if i + 1 < len(args) else 'all'
    files = [f for f in glob.glob('content/eg/**/term*/**/*.json', recursive=True)
             if not f.endswith('-extra.json') and 'past-exams' not in f]
    touched = 0; total_pairs = 0; by_subject = {}
    for f in files:
        if scope and scope != 'all':
            parts = f.split(os.sep)
            if scope not in parts:
                continue
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(d, dict) or 'questions' not in d:
            continue
        vs = pairs(d)
        if not vs:
            continue
        touched += 1; total_pairs += len(vs)
        key = '/'.join(f.split(os.sep)[2:4])
        by_subject[key] = by_subject.get(key, 0) + len(vs)
        if not dry:
            d['vocab'] = vs
            with open(f, 'w', encoding='utf-8') as fh:
                json.dump(d, fh, ensure_ascii=False, indent=1)
                fh.write('\n')
    print(f"{'عدّ' if dry else 'كتابة'}: {touched} درس · {total_pairs} كلمة")
    for k, v in sorted(by_subject.items(), key=lambda x: -x[1])[:12]:
        print(f"   {k}: {v}")

if __name__ == '__main__':
    main()
