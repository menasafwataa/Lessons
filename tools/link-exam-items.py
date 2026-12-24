#!/usr/bin/env python3
"""ربط بنود الامتحانات ببنود البنك — بالـhash مش بالتخمين.

الاستخدام:
  python3 tools/link-exam-items.py content/eg/p4/science-en [--write]

لكل بند امتحان `question_id` بتاعه null:
  • لو نصّه + اختياراته + إجابته مطابقين تمامًا لبند في بنك نفس الدرس → يتربط بـid بتاعه.
  • لو مطابق لأكتر من بند → يعتبر غامض ويُبلَّغ (مش بيتربط).
  • لو مش مطابق لأي بند → يُبلَّغ بالرقم، ومفيش توليد ولا تخمين.

مفيش أي تغيير في نص أو اختيارات أو إجابة — بس تعبئة `question_id`.
"""
import json, sys, glob, os, re, hashlib, collections

TASH = re.compile(r'[\u064B-\u0652\u0670\u0640]')


def norm(s):
    t = TASH.sub('', str(s or ''))
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ٱ', 'ا'), ('ى', 'ي'), ('ة', 'ه')):
        t = t.replace(a, b)
    t = re.sub(r'[«»،,:;.!؟?…"\'’‘“”]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip().lower()


TF_TRUE = ('true', 'صح', 'صحيح', 'yes')
TF_FALSE = ('false', 'غلط', 'خطأ', 'خطا', 'no')


def ansnorm(a):
    """إجابة صح/غلط بتتكتب عربي أو إنجليزي — نفس المعنى، فبتتطابق."""
    t = norm(a)
    if t in TF_TRUE:
        return 'tf:true'
    if t in TF_FALSE:
        return 'tf:false'
    return t


def key(q):
    o = tuple(norm(str(x)) for x in (q.get('options') or []))
    return hashlib.sha1((norm(q.get('question', '')) + '\x1f' + '\u001e'.join(o) + '\x1f' + ansnorm(q.get('answer', ''))).encode()).hexdigest()


def lesson_docs(f):
    docs = [json.load(open(f, encoding='utf-8'))]
    ep = f.replace('.json', '-extra.json')
    if os.path.exists(ep):
        docs.append(json.load(open(ep, encoding='utf-8')))
    return docs


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    write = '--write' in sys.argv
    subj = args[0]
    files = sorted(f for f in glob.glob(os.path.join(subj, 'term*', '*.json'))
                   if not f.endswith('-extra.json') and 'past' not in f
                   and not f.endswith('term1.json') and not f.endswith('term2.json'))
    tot = null = linked = ambiguous = unmatched = 0
    unmatched_ids = []
    for f in files:
        docs = lesson_docs(f)
        bank = collections.defaultdict(list)
        for d in docs:
            for q in (d.get('questions') or []):
                if isinstance(q, dict) and q.get('id'):
                    bank[key(q)].append(q['id'])
        # كل ملف بيتكتب لوحده، والتعبئة بالموضع: كل `"question_id": null` في النص
        # بيتقابل بالبند بتاعه بالترتيب — مفيش إزاحة ومفيش تخمين.
        for fpath in [f] + ([f.replace('.json', '-extra.json')] if os.path.exists(f.replace('.json', '-extra.json')) else []):
            d = json.load(open(fpath, encoding='utf-8'))
            raw = open(fpath, encoding='utf-8').read()
            pos = [m.start() for m in re.finditer(r'"question_id"\s*:\s*null', raw)]
            items = []
            for e in (d.get('exams') or []):
                for it in (e.get('questions') or []):
                    if isinstance(it, dict) and not it.get('question_id'):
                        items.append((e, it))
            tot += sum(1 for e in (d.get('exams') or []) for it in (e.get('questions') or []) if isinstance(it, dict))
            null += len(items)
            if len(pos) != len(items):
                unmatched_ids.append((os.path.basename(fpath), '-', 'عدد null في النص %d ≠ عدد البنود %d' % (len(pos), len(items))))
                unmatched += len(items)
                continue
            out = raw
            for (e, it), p0 in sorted(zip(items, pos), key=lambda x: -x[1]):
                q = it.get('question') if isinstance(it.get('question'), dict) else it
                ids = bank.get(key(q)) if isinstance(q, dict) else None
                if not ids:
                    unmatched += 1
                    unmatched_ids.append((os.path.basename(fpath), e.get('id'), (q or {}).get('question', '')[:40]))
                    continue
                if len(set(ids)) > 1:
                    ambiguous += 1
                    continue
                linked += 1
                m = re.match(r'"question_id"\s*:\s*null', out[p0:])
                repl = '"question_id": %s' % json.dumps(ids[0], ensure_ascii=False)
                out = out[:p0] + repl + out[p0 + m.end():]
            if write and out != raw:
                json.loads(out)
                open(fpath, 'w', encoding='utf-8').write(out)
    print('%s: بنود امتحانات=%d · question_id فاضي=%d · اتربط=%d · غامض=%d · مش مطابق=%d%s'
          % (subj, tot, null, linked, ambiguous, unmatched, ' · WRITE' if write else ' · DRY'))
    for u in unmatched_ids[:5]:
        print('  مش مطابق:', u[0], '·', u[1], '·', u[2])
    return 0 if not unmatched else 2





def fix_links(subj, write=False):
    """يصلّح الروابط الغلط: كل بند امتحان مربوط بسؤال بنك مختلف في النص/الاختيارات/الإجابة.

    بيحاول يربطه بالمطابق الحقيقي؛ ولو مفيش مطابق → null. مفيش تخمين.
    """
    files = sorted(f for f in glob.glob(os.path.join(subj, 'term*', '*.json'))
                   if not f.endswith('-extra.json') and 'past' not in f
                   and not f.endswith('term1.json') and not f.endswith('term2.json'))
    fixed = nulled = ambiguous = ok = mismatch_before = 0
    for f in files:
        docs = lesson_docs(f)
        bank = {}
        bykey = collections.defaultdict(list)
        for d in docs:
            for q in (d.get('questions') or []):
                if isinstance(q, dict) and q.get('id'):
                    bank[q['id']] = q
                    bykey[key(q)].append(q['id'])
        for fpath in [f] + ([f.replace('.json', '-extra.json')] if os.path.exists(f.replace('.json', '-extra.json')) else []):
            d = json.load(open(fpath, encoding='utf-8'))
            raw = open(fpath, encoding='utf-8').read()
            pos = [m for m in re.finditer(r'"question_id"\s*:\s*(null|"[^"]*")', raw)]
            items = [it for e in (d.get('exams') or []) for it in (e.get('questions') or []) if isinstance(it, dict)]
            if len(pos) != len(items):
                print('  ⚠ %s: عدد question_id في النص %d ≠ عدد البنود %d — اتخطّى' % (os.path.basename(fpath), len(pos), len(items)))
                continue
            changes = []
            for it, m in zip(items, pos):
                q = it.get('question') if isinstance(it.get('question'), dict) else it
                if not isinstance(q, dict):
                    continue
                k = key(q)
                tq = norm(q.get('question', ''))
                qid = it.get('question_id')
                if qid:
                    b = bank.get(qid)
                    # الرابط سليم لو نفس السؤال (نفس النص) — اختلاف الاختيارات أو الإجابة
                    # بين البنك ونسخة الامتحان مش رابط غلط، ده تعارض محتوى بيتقرأ لوحده.
                    if b is not None and norm(b.get('question', '')) == tq:
                        ok += 1
                        continue
                    if b is not None:
                        mismatch_before += 1
                ids = bykey.get(k)
                if not ids:
                    new = None
                elif len(set(ids)) == 1:
                    new = ids[0]
                else:
                    ambiguous += 1
                    continue
                if new == qid:
                    continue
                if new is None:
                    nulled += 1
                else:
                    fixed += 1
                changes.append((m.start(), m.end(), new))
            out = raw
            for s0, e0, new in sorted(changes, reverse=True):
                repl = '"question_id": %s' % (json.dumps(new, ensure_ascii=False) if new else 'null')
                out = out[:s0] + repl + out[e0:]
            if write and out != raw:
                json.loads(out)
                open(fpath, 'w', encoding='utf-8').write(out)
    print('%s: سليم=%d · كان غلط=%d · اتصلّح=%d · راح null=%d · غامض=%d%s'
          % (subj, ok, mismatch_before, fixed, nulled, ambiguous, ' · WRITE' if write else ' · DRY'))


if __name__ == '__main__':
    if '--fix-links' in sys.argv:
        args = [a for a in sys.argv[1:] if not a.startswith('--')]
        sys.exit(fix_links(args[0], '--write' in sys.argv))
    sys.exit(main())
