#!/usr/bin/env python3
"""تنضيف تكرار الأسئلة لمستوى واحد (افتراضي: p4).

القواعد:
  • الأساسي يفضل، وملف -extra هو اللي يتنضف الأول.
  • نوع ١ (نفس الدرس): البنك — أول نسخة تفضل والباقي يتشال. الامتحانات — عنصر مكرر يتستبدل بسؤال من بنك الدرس مش مستخدم في الامتحان؛ لو مفيش، يتشال والعنصر يتعاد حساب الدرجة.
  • نوع ٢ (نفس المادة، درس تاني): السؤال يفضل في أول درس بالترتيب (أو في الأساسي قبل الإضافي)، ويتشال من الباقي.
  • ممنوع أي درس ينزل تحت --min-questions (افتراضي 60): أي حذف يكسر الشرط بيتخطى ويتسجل.
  • بعد التنضيف بيتحدّث question_count/exam_count في ملف الدرس، وstats في ملف الترم و index.json.

الاستخدام:
  python3 scripts/fix-duplicates.py --level p4 --dry-run
  python3 scripts/fix-duplicates.py --level p4 --apply
"""
import argparse, collections, hashlib, json, os, re, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'content')
TASH = re.compile(r'[\u064B-\u0652\u0670\u0640]')
DIG_AN = re.compile(r'[\u0660-\u0669]'); DIG_FA = re.compile(r'[\u06F0-\u06F9]')
PUNCT = re.compile(r'[«»،,:;.!؟?…"\'’‘“”]'); SYMS = '+−-×÷=<>≤≥|()[]/%±√^'

def norm(s):
    t = TASH.sub('', str(s or '')).replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ٱ','ا').replace('ى','ي').replace('ة','ه')
    t = DIG_AN.sub(lambda m: str(ord(m.group(0)) - 0x0660), t)
    t = DIG_FA.sub(lambda m: str(ord(m.group(0)) - 0x06F0), t)
    t = t.lower(); t = PUNCT.sub(' ', t)
    t = re.sub(r'\s*([%s])\s*' % re.escape(SYMS), r'\1', t)
    return re.sub(r'\s+', ' ', t).strip()

def qh(q):
    # النص + الخيارات + نص الإجابة + الصورة
    opts=q.get('options') or []
    a=q.get('answer')
    if not (isinstance(a,str) and a.strip()):
        ci=q.get('correct_index'); a=opts[ci] if isinstance(ci,int) and 0<=ci<len(opts) else ''
    key = norm(q.get('question','')) + '\x1f' + '\x1e'.join(sorted(norm(str(o)) for o in opts)) + '\x1f' + norm(a) + '\x1f' + norm(q.get('image',''))
    return hashlib.sha1(key.encode()).hexdigest()

def load(p): return json.load(open(p, encoding='utf-8'))
def save(p, d):
    with open(p, 'w', encoding='utf-8') as f:
        f.write(json.dumps(d, ensure_ascii=False, indent=1) + '\n')

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--level', default='p4')
    ap.add_argument('--min-questions', type=int, default=60)
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--dry-run', action='store_true')
    a = ap.parse_args()
    apply = a.apply and not a.dry_run

    idxp = os.path.join(ROOT, 'index.json')
    idx = load(idxp)
    # اجمع دروس المستوى بترتيب المنهج
    order = []; terms = []
    for c in idx['countries']:
        for g in c['grades']:
            for s in g['subjects']:
                for t in s['terms']:
                    p = t['file'].split('/')
                    if p[1] != a.level: continue
                    terms.append(t)
                    tj = load(os.path.join(ROOT, t['file']))
                    for u in tj['term']['units']:
                        for l in u['lessons']:
                            order.append(l['file'])
    files = {}
    for lf in order:
        for f in (lf, lf.replace('.json', '-extra.json')):
            fp = os.path.join(ROOT, f)
            if os.path.exists(fp):
                files[f] = load(fp)
    pos = {lf: i for i, lf in enumerate(order)}
    def base(f): return f[:-11] + '.json' if f.endswith('-extra.json') else f
    def rank(f):
        b = base(f); return (pos.get(b, 10**6), 1 if f.endswith('-extra.json') else 0)

    def qcount(b):
        n = 0
        for f in (b, b.replace('.json', '-extra.json')):
            if f in files: n += len([q for q in (files[f].get('questions') or []) if isinstance(q, dict)])
        return n

    removed_t1 = 0; removed_t2 = 0; blocked = []; replaced = 0; dropped_items = 0
    # ---- نوع ١ داخل كل درس (بنك) — الأساسي والإضافي مع بعض
    for b in order:
        seen = set()
        for f in (b, b.replace('.json', '-extra.json')):
            if f not in files: continue
            keep = []
            for q in (files[f].get('questions') or []):
                if not isinstance(q, dict): continue
                h = qh(q)
                if h in seen:
                    removed_t1 += 1; continue
                seen.add(h); keep.append(q)
            files[f]['questions'] = keep
    # ---- نوع ١ داخل الامتحانات: بيتساب للسكربت اليدوي (replace) عشان ما يتعملش تكرار جديد
    seen_by_base = collections.defaultdict(set)
    SKIP_EXAM_FIX = True
    for b in ([] if SKIP_EXAM_FIX else order):
        for f in (b, b.replace('.json', '-extra.json')):
            if f not in files: continue
            lesson_qs = [q for q in (files[f].get('questions') or []) if isinstance(q, dict)]
            bank_by_h = {}
            for q in lesson_qs: bank_by_h.setdefault(qh(q), q)
            seen_h = seen_by_base[base(f)]   # على مستوى الدرس (أساسي + إضافي): السؤال ما يتكررش في امتحانين
            for e in (files[f].get('exams') or []):
                used = set(); newitems = []
                for it in (e.get('questions') or []):
                    q = it.get('question') if isinstance(it, dict) else None
                    if not isinstance(q, dict):
                        newitems.append(it); continue
                    h = qh(q); used.add(it.get('question_id'))
                    if h in seen_h:
                        # دور على سؤال من البنك مش مستخدم
                        repl = next((x for x in lesson_qs if qh(x) not in seen_h and x.get('id') not in used), None)
                        if repl is not None:
                            newitems.append({'question_id': repl.get('id'), 'score': it.get('score', 10), 'question': repl})
                            used.add(repl.get('id')); replaced += 1
                        else:
                            dropped_items += 1
                        continue
                    seen_h.add(h); newitems.append(it)
                if len(newitems) != len(e.get('questions') or []):
                    e['questions'] = newitems
                    tot = sum(i.get('score', 0) for i in newitems if isinstance(i, dict))
                    if dropped_items:
                        e['total_score'] = tot
                        e['pass_score'] = round(tot * (e.get('pass_percentage', 50) / 100))
    # ---- نوع ٢ بين الدروس
    groups = collections.defaultdict(list)
    for f in list(files.keys()):
        for qi, q in enumerate(files[f].get('questions') or []):
            if isinstance(q, dict):
                groups[qh(q)].append((rank(f), f, qi))
    to_remove = collections.defaultdict(set)
    for h, occ in groups.items():
        lessons = set(base(f) for _, f, _ in occ)
        if len(lessons) < 2: continue
        occ.sort()
        keeper = occ[0]
        keep_base = base(keeper[1])
        for r, f, qi in occ[1:]:
            b = base(f)
            if b == keep_base: continue
            if qcount(b) - len([1 for x in to_remove[b]]) <= a.min_questions:
                blocked.append((b, h)); continue
            to_remove[f].add(qi); removed_t2 += 1
    for f, idxs in to_remove.items():
        qs = files[f].get('questions') or []
        files[f]['questions'] = [q for i, q in enumerate(qs) if i not in idxs]

    print(f'level {a.level} | lessons {len(order)} | files {len(files)}')
    print(f'type1 removed: {removed_t1} | exam items replaced: {replaced} | exam items dropped: {dropped_items}')
    print(f'type2 removed: {removed_t2} | blocked by min-questions: {len(blocked)}')
    if blocked[:5]: print('   blocked sample:', blocked[:5])

    # حدّث العدادات
    if apply:
        for f, d in files.items():
            d['question_count'] = len([q for q in (d.get('questions') or []) if isinstance(q, dict)])
            d['exam_count'] = len(d.get('exams') or [])
            save(os.path.join(ROOT, f), d)
        # stats في ملفات الترم و index
        for t in terms:
            tj = load(os.path.join(ROOT, t['file']))
            tot_q = tot_ex = 0; units = 0
            for u in tj['term']['units']:
                units += 1
                for l in u['lessons']:
                    nq = 0; ne = 0
                    for f in (l['file'], l['file'].replace('.json', '-extra.json')):
                        fp = os.path.join(ROOT, f)
                        if os.path.exists(fp):
                            d = load(fp)
                            n = len([q for q in (d.get('questions') or []) if isinstance(q, dict)])
                            if f == l['file']: nq += n
                            else: nq += n
                            ne += len(d.get('exams') or [])
                    l['question_count'] = nq; l['exam_count'] = ne
                    tot_q += nq; tot_ex += ne
            tj['term']['units'] = tj['term']['units']
            save(os.path.join(ROOT, t['file']), tj)
            st = t.setdefault('stats', {})
            st['units'] = units; st['lessons'] = sum(len(u['lessons']) for u in tj['term']['units'])
            st['ready'] = st['lessons']; st['questions'] = tot_q; st['exams'] = tot_ex
        save(idxp, idx)
        print('applied + stats updated')

if __name__ == '__main__':
    main()
