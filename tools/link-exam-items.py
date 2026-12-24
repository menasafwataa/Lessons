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
        raw = open(f, encoding='utf-8').read()
        out = raw
        for d in docs:
            for e in (d.get('exams') or []):
                for it in (e.get('questions') or []):
                    if not isinstance(it, dict):
                        continue
                    tot += 1
                    if it.get('question_id'):
                        continue
                    null += 1
                    q = it.get('question') if isinstance(it.get('question'), dict) else it
                    ids = bank.get(key(q)) if isinstance(q, dict) else None
                    if not ids:
                        unmatched += 1
                        unmatched_ids.append((os.path.basename(f), e.get('id'), (q or {}).get('question', '')[:40]))
                        continue
                    if len(set(ids)) > 1:
                        ambiguous += 1
                        continue
                    linked += 1
                    out = out.replace('"question_id": null', '"question_id": %s' % json.dumps(ids[0], ensure_ascii=False), 1)
        if write and out != raw:
            json.loads(out)
            open(f, 'w', encoding='utf-8').write(out)
    print('%s: بنود امتحانات=%d · question_id فاضي=%d · اتربط=%d · غامض=%d · مش مطابق=%d%s'
          % (subj, tot, null, linked, ambiguous, unmatched, ' · WRITE' if write else ' · DRY'))
    for u in unmatched_ids[:5]:
        print('  مش مطابق:', u[0], '·', u[1], '·', u[2])
    return 0 if not unmatched else 2


if __name__ == '__main__':
    sys.exit(main())
