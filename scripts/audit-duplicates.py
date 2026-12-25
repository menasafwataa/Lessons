#!/usr/bin/env python3
"""بوابة تكرار الأسئلة — موقع الطالب الناجح (Lessons).

بتشتغل على مستوى واحد أو على الموقع كله، وبتخرج بكود 1 لو فيه تكرار لازم يتصلح.

الاستخدام:
  python3 scripts/audit-duplicates.py                  # كل الموقع
  python3 scripts/audit-duplicates.py --level p4       # صف واحد (مجلد الصف: kg1/p1/.../sec3)
  python3 scripts/audit-duplicates.py --level p4 --min-questions 60
  python3 scripts/audit-duplicates.py --level "الصف الرابع الابتدائي"
  python3 scripts/audit-duplicates.py --csv /tmp/dups  # يكتب type1/type2/type3 CSV

معايير البوابة:
  • نوع ١ (نفس الدرس) لازم يكون صفر.
  • نوع ٢ (نفس المادة في درس تاني) لازم يكون صفر.
  • نوع ٣ (مادة/صف تاني) للعلم — مش بيفشّل البوابة (حقائق عامة مسموحة).
  • كل درس لازم يكون فيه ٦٠ سؤال على الأقل (--min-questions، افتراضي 60).

التطبيع: تشكيل/تطويل → ا · ى→ي · ة→ه · أرقام عربية/فارسية→لاتينية · تصغير لاتيني · حذف علامات الترقيم فقط.
الرموز الرياضية بتفضل زي ما هي: + − - × ÷ = < > ≤ ≥ | ( ) [ ] / % ± √ ^
"""
import argparse, collections, csv, glob, hashlib, json, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'content')

TASH = re.compile(r'[\u064B-\u0652\u0670\u0640]')
DIG_AN = re.compile(r'[\u0660-\u0669]')
DIG_FA = re.compile(r'[\u06F0-\u06F9]')
PUNCT = re.compile(r'[«»،,:;.!؟?…"\'’‘“”]')
SYMS = '+−-×÷=<>≤≥|()[]/%±√^'

def norm(s):
    t = TASH.sub('', str(s or ''))
    t = (t.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ٱ', 'ا')
          .replace('ى', 'ي').replace('ة', 'ه'))
    t = DIG_AN.sub(lambda m: str(ord(m.group(0)) - 0x0660), t)
    t = DIG_FA.sub(lambda m: str(ord(m.group(0)) - 0x06F0), t)
    t = t.lower()
    t = re.sub(r'(?<=\d),(?=\d)', '', t)   # 1,200 = 1200
    t = PUNCT.sub(' ', t)
    t = re.sub(r'\s*([%s])\s*' % re.escape(SYMS), r'\1', t)
    return re.sub(r'\s+', ' ', t).strip()

def qhash(text, opts, answer=None, image=''):
    # النص + الخيارات + نص الإجابة + الصورة — عشان الأسئلة اللي ليها نفس الجذع بإجابات مختلفة ما تتجمعش.
    # بنستخدم نص الإجابة مش correct_index عشان ترتيب الخيارات ممكن يتغيّر والسؤال يفضل هو هو.
    key = norm(text) + '\x1f' + '\x1e'.join(sorted(norm(o) for o in opts)) + '\x1f' + norm(answer) + '\x1f' + norm(image)
    return hashlib.sha1(key.encode()).hexdigest()

def base_lesson(lf):
    return lf[:-11] + '.json' if lf.endswith('-extra.json') else lf

def grade_key(path):
    # content/eg/p4/math/term1/u1-l1.json -> ('p4', 'eg/p4/math')
    p = path.split('/')
    return (p[1] if len(p) > 1 else '', '/'.join(p[:3]))

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--level', default='', help='مجلد الصف (p4) أو اسمه العربي')
    ap.add_argument('--min-questions', type=int, default=60)
    ap.add_argument('--csv', default='')
    ap.add_argument('--quiet', action='store_true')
    a = ap.parse_args()

    idx = json.load(open(os.path.join(ROOT, 'index.json'), encoding='utf-8'))
    gname, sname, terms = {}, {}, []
    for c in idx['countries']:
        for g in c['grades']:
            for s in g['subjects']:
                for t in s['terms']:
                    p = t['file'].split('/')
                    gname[p[1]] = g['name']
                    sname[(p[1], p[2])] = s['name']
                    terms.append(t['file'])

    want = a.level.strip()
    def keep(gkey, gname_ar):
        if not want:
            return True
        return want == gkey or want == gname_ar

    occ, files, short = [], set(), []
    for tf in terms:
        p = tf.split('/')
        gkey = p[1]
        if not keep(gkey, gname.get(gkey, gkey)):
            continue
        fp = os.path.join(ROOT, tf)
        if not os.path.exists(fp):
            continue
        j = json.load(open(fp, encoding='utf-8'))
        meta = dict(grade=gname.get(p[1], p[1]), subject=sname.get((p[1], p[2]), p[2]), subj='/'.join(p[:3]))
        for u in j['term']['units']:
            for l in u['lessons']:
                for lf in (l['file'], l['file'].replace('.json', '-extra.json')):
                    fp2 = os.path.join(ROOT, lf)
                    if not os.path.exists(fp2):
                        continue
                    files.add(lf)
                    lj = json.load(open(fp2, encoding='utf-8'))
                    _ct = lj.get('content_type') or lj.get('type')
                    if _ct in ('ملخص', 'ملخص وحدة', 'مراجعة نهائية', 'بنك براجرافات'):
                        continue
                    qs = [q for q in (lj.get('questions') or []) if isinstance(q, dict)]
                    if not lf.endswith('-extra.json'):
                        total = len(qs)
                        ep = lf.replace('.json', '-extra.json')
                        if os.path.exists(os.path.join(ROOT, ep)):
                            total += len([q for q in (json.load(open(os.path.join(ROOT, ep), encoding='utf-8')).get('questions') or []) if isinstance(q, dict)])
                        if total < a.min_questions:
                            short.append((total, lf))
                    for q in qs:
                        occ.append(dict(lf=lf, kind='bank', exam='', qid=q.get('id', ''), text=q.get('question', ''),
                                        opts=[str(o) for o in (q.get('options') or [])],
                                        ans=(q.get('answer') if isinstance(q.get('answer'),str) and q.get('answer','').strip() else ((q.get('options') or [''])[q.get('correct_index')] if isinstance(q.get('correct_index'),int) and 0<=q.get('correct_index')<len(q.get('options') or []) else '')), img=q.get('image', ''), **meta))
                    for e in (lj.get('exams') or []):
                        for it in (e.get('questions') or []):
                            q = it.get('question') if isinstance(it, dict) else None
                            if isinstance(q, dict):
                                occ.append(dict(lf=lf, kind='exam', exam=e.get('id', ''), qid=it.get('question_id', ''),
                                                text=q.get('question', ''), opts=[str(o) for o in (q.get('options') or [])],
                                                ans=(q.get('answer') if isinstance(q.get('answer'),str) and q.get('answer','').strip() else ((q.get('options') or [''])[q.get('correct_index')] if isinstance(q.get('correct_index'),int) and 0<=q.get('correct_index')<len(q.get('options') or []) else '')), img=q.get('image', ''), **meta))

    groups = collections.defaultdict(list)
    for o in occ:
        groups[qhash(o['text'], o['opts'], o.get('ans'), o.get('img',''))].append(o)
    bank = {k: [o for o in v if o['kind'] == 'bank'] for k, v in groups.items()}
    exam = {k: [o for o in v if o['kind'] == 'exam'] for k, v in groups.items()}
    bank = {k: v for k, v in bank.items() if v}
    exam = {k: v for k, v in exam.items() if v}

    t1 = collections.Counter(); rows1 = []
    for src, kind in ((bank, 'bank'), (exam, 'exam')):
        for h, ol in src.items():
            by = collections.defaultdict(list)
            for o in ol:
                by[base_lesson(o['lf'])].append(o)
            for b, g in by.items():
                if len(g) < 2:
                    continue
                t1[b] += len(g) - 1
                same_exam = kind == 'exam' and len(set(o['exam'] for o in g)) < len(g)
                rows1.append(['yes' if len(set((o['text'], tuple(o['opts'])) for o in g)) == 1 else 'check',
                              kind + (' (same exam)' if same_exam else ''), g[0]['grade'], g[0]['subject'], b,
                              len(g), ' | '.join(o['lf'] + (':' + str(o['exam']) if o['exam'] else '') + ':' + str(o['qid']) for o in g),
                              ' '.join(g[0]['text'].split())[:200]])

    ls, ss = collections.defaultdict(set), collections.defaultdict(set)
    for h, ol in bank.items():
        for o in ol:
            ls[h].add(o['lf']); ss[h].add(o['subj'])
    t2 = [h for h in bank if len(ls[h]) > 1 and len(ss[h]) == 1]
    t3 = [h for h in bank if len(ss[h]) > 1]

    print(f'scope: {want or "كل الموقع"} | files: {len(files)} | bank: {sum(len(v) for v in bank.values())}')
    print(f'type1 (same lesson): {sum(t1.values())} copies in {len(t1)} lessons')
    print(f'type2 (same subject, other lesson): {len(t2)} questions / {sum(len(bank[h]) for h in t2)} copies')
    print(f'type3 (other subject/grade, info only): {len(t3)} / {sum(len(bank[h]) for h in t3)}')
    if t1:
        print('top lessons:')
        for b, n in t1.most_common(10):
            print(f'    {n:4d}  {b}')
    if short:
        print(f'lessons under {a.min_questions} questions: {len(short)}')
        for n, lf in sorted(short)[:10]:
            print(f'    {n:3d}  {lf}')

    if a.csv:
        os.makedirs(a.csv, exist_ok=True)
        with open(os.path.join(a.csv, 'type1.csv'), 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f); w.writerow(['identical', 'category', 'grade', 'subject', 'lesson_file', 'copies', 'occurrences', 'question'])
            for r in sorted(rows1, key=lambda r: (r[1], -r[5])):
                w.writerow(r)
        with open(os.path.join(a.csv, 'type2.csv'), 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f); w.writerow(['copies', 'lessons', 'grade', 'subject', 'lesson_files_sample', 'question'])
            for h in sorted(t2, key=lambda x: -len(bank[x])):
                o = bank[h]; L = sorted(ls[h])
                w.writerow([len(o), len(L), o[0]['grade'], o[0]['subject'], ' | '.join(L[:6]), o[0]['text'][:200]])
        with open(os.path.join(a.csv, 'type3.csv'), 'w', newline='', encoding='utf-8-sig') as f:
            w = csv.writer(f); w.writerow(['copies', 'lessons', 'subjects', 'question'])
            for h in sorted(t3, key=lambda x: -len(bank[x])):
                o = bank[h]
                w.writerow([len(o), len(ls[h]), ' | '.join(sorted(ss[h])), o[0]['text'][:200]])
        print(f'csv: {a.csv}')

    fail = bool(t1) or bool(t2) or bool(short)
    print('GATE:', 'FAIL' if fail else 'PASS')
    sys.exit(1 if fail else 0)

if __name__ == '__main__':
    main()
