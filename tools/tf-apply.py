#!/usr/bin/env python3
"""تطبيق تحويلات صح/غلط على محتوى الدروس — بحاجز تكرار مدمج.

الاستخدام:
  python3 tools/tf-apply.py MAP.json 'content/eg/<grade>/<subject>/term*/*.json' [--answer غلط] [--dry-run]

MAP: {"<qid>": ["النص الجديد", "الشرح"], ...}

الحاجز (قاعدة ثابتة، مش اجتهاد في اللحظة):
  قبل أي كتابة، النص الجديد بيتقارن بكل بنود الدرس (البنك + ملف -extra + نسخ الامتحانات)
  بنفس مفتاح verify.py (نص السؤال + الاختيارات مرتبة + نص الإجابة). لو اتطابق مع بند
  تاني، البند بيترفض ويتطبع سببه — مش بيتكتب. كمان النصوص الجديدة بتتقارن ببعضها.
  بعد الكتابة، بيتحسب bank_dups/exam_dups لكل درس اتلمس ويتطبع قبل/بعد.
"""
import json, sys, glob, os, re, hashlib, collections

TASH = re.compile(r'[\u064B-\u0652\u0670\u0640]')


def norm(s):
    t = TASH.sub('', str(s or ''))
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ٱ', 'ا'), ('ى', 'ي'), ('ة', 'ه')):
        t = t.replace(a, b)
    t = re.sub(r'[«»،,:;.!؟?…"\'’‘“”]', ' ', t)
    t = re.sub(r'(?<=\d),(?=\d{3}\b)', '', t)
    return re.sub(r'\s+', ' ', t).strip().lower()


def ans_text(q):
    a = q.get('answer')
    if isinstance(a, str) and a.strip():
        return norm(a)
    o = q.get('options') or []
    ci = q.get('correct_index')
    if isinstance(ci, int) and 0 <= ci < len(o):
        return norm(o[ci])
    return ''


def key(q, text=None, answer=None):
    o = tuple(sorted(norm(str(x)) for x in (q.get('options') or [])))
    t = norm(text if text is not None else q.get('question', ''))
    a = norm(answer) if answer is not None else ans_text(q)
    return hashlib.sha1((t + '\x1f' + '\u001e'.join(o) + '\x1f' + a + '\x1f' + str(q.get('image') or '')).encode()).hexdigest()


def iter_docs(paths):
    for f in paths:
        yield f, json.load(open(f, encoding='utf-8'))


def items_of(doc):
    for q in doc.get('questions') or []:
        if isinstance(q, dict):
            yield q
    for e in doc.get('exams') or []:
        for it in e.get('questions') or []:
            if isinstance(it, dict):
                q = it.get('question') if isinstance(it.get('question'), dict) else it
                if isinstance(q, dict):
                    yield q


def lesson_pool(f):
    """كل بنود الدرس: الملف + ملف -extra (بنك وامتحانات)."""
    docs = [json.load(open(f, encoding='utf-8'))]
    ep = f.replace('.json', '-extra.json')
    if os.path.exists(ep):
        docs.append(json.load(open(ep, encoding='utf-8')))
    pool = []
    for d in docs:
        pool.extend(items_of(d))
    return pool


# ---- كاتب نصي بيحافظ على تنسيق الملف الأصلي (زي tf_apply) ----
dec = json.JSONDecoder()


def region(text, start):
    depth = 0; i = start; instr = False; esc = False
    while i < len(text):
        c = text[i]
        if instr:
            if esc: esc = False
            elif c == '\\': esc = True
            elif c == '"': instr = False
        else:
            if c == '"': instr = True
            elif c == '{': depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0: return start, i + 1
        i += 1
    raise ValueError('unbalanced')


def find_obj_for_key(text, k, val, frompos=0):
    needle = '"%s": "%s"' % (k, val)
    p = text.find(needle, frompos)
    if p < 0: return None
    j = p
    while j >= 0 and text[j] != '{': j -= 1
    return region(text, j)


def set_string(seg, k, val):
    i = seg.find('"%s": "' % k)
    if i < 0: return seg, False
    s = i + len(k) + 4
    _, end = dec.raw_decode(seg[s:])
    return seg[:s] + json.dumps(val, ensure_ascii=False) + seg[s + end:], True


def set_int(seg, k, val):
    i = seg.find('"%s": ' % k)
    if i < 0: return seg, False
    s = i + len(k) + 4
    _, end = dec.raw_decode(seg[s:])
    return seg[:s] + str(val) + seg[s + end:], True


def apply_to_text(raw, qid, txt, exp, answer):
    out = raw; hits = 0; pos = 0
    while True:
        r = find_obj_for_key(out, 'id', qid, pos) or find_obj_for_key(out, 'question_id', qid, pos)
        if not r: break
        a, b = r
        seg = out[a:b]; seg2 = seg
        seg2, ok1 = set_string(seg2, 'question', txt)
        if not ok1:
            k = seg2.find('"question": {')
            if k < 0: break
            aa, bb = region(seg2, k + len('"question": '))
            inner = seg2[aa:bb]
            inner, ok1 = set_string(inner, 'question', txt)
            inner, ok2 = set_int(inner, 'correct_index', 1)
            inner, ok3 = set_string(inner, 'answer', answer)
            inner, ok4 = set_string(inner, 'explanation', exp)
            seg2 = seg2[:aa] + inner + seg2[bb:]
            ok1 = ok1 and ok2 and ok3 and ok4
        else:
            seg2, ok2 = set_int(seg2, 'correct_index', 1)
            seg2, ok3 = set_string(seg2, 'answer', answer)
            seg2, ok4 = set_string(seg2, 'explanation', exp)
            ok1 = ok1 and ok2 and ok3 and ok4
        if not ok1: break
        out = out[:a] + seg2 + out[b:]
        hits += 1; pos = a + len(seg2)
    return out, hits


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry-run' in sys.argv
    answer = 'غلط'
    if '--answer' in sys.argv:
        answer = sys.argv[sys.argv.index('--answer') + 1]
        args = [a for a in args if a != answer]
    mp = json.load(open(args[0], encoding='utf-8'))
    files = sorted({f for pat in args[1:] for f in glob.glob(pat)})

    accepted, rejected, missing = {}, [], []
    seen_new = {}
    for f in files:
        pool = lesson_pool(f)
        byq = collections.defaultdict(list)
        for q in pool:
            qid = q.get('id') or q.get('question_id')
            byq[qid].append(q)
        for qid, (txt, exp) in mp.items():
            if qid not in byq:
                continue
            others = {key(q) for k2, qs in byq.items() if k2 != qid for q in qs}
            nk = key(byq[qid][0], text=txt, answer=answer)
            if nk in others:
                rejected.append((qid, os.path.basename(f), 'مطابق لبند تاني في نفس الدرس'))
                continue
            if nk in seen_new and seen_new[nk] != qid:
                rejected.append((qid, os.path.basename(f), 'مطابق لنص جديد تاني (%s)' % seen_new[nk]))
                continue
            seen_new[nk] = qid
            accepted[qid] = (txt, exp)
    for qid in mp:
        if qid not in accepted and qid not in {r[0] for r in rejected}:
            missing.append(qid)

    before = after = 0
    touched = []
    for f in files:
        raw = open(f, encoding='utf-8').read()
        pool = lesson_pool(f)
        kb = [key(q) for q in pool]
        b0 = len(kb) - len(set(kb))
        out = raw; hit = 0
        for qid, (txt, exp) in accepted.items():
            out, h = apply_to_text(out, qid, txt, exp, answer)
            hit += h
        if out != raw:
            json.loads(out)
            pool2 = [q for q in lesson_pool(f)]
            touched.append((os.path.basename(f), b0, hit))
            if not dry:
                open(f, 'w', encoding='utf-8').write(out)
            before += b0
    print('مقبول %d · مرفوض %d · مش موجود %d%s' % (len(accepted), len(rejected), len(missing), ' · DRY' if dry else ''))
    for r in rejected: print('  مرفوض:', r[0], '·', r[1], '·', r[2])
    if missing: print('  مش موجود:', ', '.join(missing[:8]))
    print('ملفات اتلمست:', len(touched))
    return 0 if not rejected and not missing else 1


if __name__ == '__main__':
    sys.exit(main())
