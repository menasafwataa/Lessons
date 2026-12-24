#!/usr/bin/env python3
"""تعبئة question_id الفاضي في بنود الامتحانات (p4/p5) بدون توليد ولا تخمين.

الترتيب:
  1. لو البند المتداخل عنده id موجود أصلاً في بنك نفس الملف → اربط بيه.
  2. وإلا لو بصمة (نص + خيارات + إجابة) مطابقة لبند بنك → اربط بيه.
  3. وإلا → انسخ بند الامتحان زي ما هو في البنك بـid جديد (نقل حرفي، بدون أي تعديل).

بند الامتحان نفسه ما بيتغيّرش غير في question_id.
"""
import json, sys, glob, os, re

TASH = re.compile(r'[\u064B-\u0652\u0670\u0640]')


def norm(s):
    t = TASH.sub('', str(s or ''))
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ٱ', 'ا'), ('ى', 'ي'), ('ة', 'ه')):
        t = t.replace(a, b)
    t = re.sub(r'[«»،,:;.!؟?…"\'’‘“”]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip().lower()


def fp(q):
    opts = q.get('options') or []
    # ترتيب الخيارات مش جزء من هوية السؤال: نفس النص ونفس مجموعة الخيارات ونفس الإجابة = نفس السؤال
    return (norm(q.get('question')), tuple(sorted(norm(o) for o in opts)), norm(q.get('answer')))


def stem(q):
    return norm(q.get('question'))


def next_id(ids):
    pats = {}
    for i in ids:
        m = re.match(r'^(.*?)(\d+)$', str(i or ''))
        if m:
            pats.setdefault(m.group(1), []).append(int(m.group(2)))
    if not pats:
        return None
    prefix = max(pats, key=lambda p: len(pats[p]))
    width = max(len(str(n)) for n in pats[prefix])
    return prefix, max(pats[prefix]) + 1, width


def main():
    write = '--write' in sys.argv
    dirs = [a for a in sys.argv[1:] if not a.startswith('--')]
    stats = {'files': 0, 'null': 0, 'by_id': 0, 'by_fp': 0, 'added': 0, 'ambiguous': 0, 'noid': 0}
    variant_report = []
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(d, '**', '*.json'), recursive=True)):
            base = os.path.basename(f)
            if base in ('past-exams.json', 'term1.json', 'term2.json'):
                continue
            try:
                doc = json.load(open(f, encoding='utf-8'))
            except Exception:
                continue
            if not isinstance(doc, dict) or 'exams' not in doc:
                continue
            bank = doc.get('questions') or []
            ids = {q.get('id') for q in bank}
            by_fp = {}
            for q in bank:
                by_fp.setdefault(fp(q), []).append(q.get('id'))
            by_stem = {}
            for q in bank:
                by_stem.setdefault(stem(q), []).append(q)
            changed = False
            stats['files'] += 1
            for e in doc.get('exams') or []:
                for it in e.get('questions') or []:
                    if it.get('question_id'):
                        continue
                    stats['null'] += 1
                    q = it.get('question')
                    if not isinstance(q, dict):
                        stats['noid'] += 1
                        continue
                    # 1) بالـid المتداخل
                    if q.get('id') and q.get('id') in ids:
                        it['question_id'] = q['id']
                        stats['by_id'] += 1
                        changed = True
                        continue
                    # 2) بالبصمة
                    hit = by_fp.get(fp(q))
                    if hit:
                        if len(hit) == 1:
                            it['question_id'] = hit[0]
                            stats['by_fp'] += 1
                        else:
                            stats['ambiguous'] += 1
                        changed = True
                        continue
                    # 3) إضافة نقل حرفي
                    nid = next_id(ids)
                    if nid is None:
                        stats['noid'] += 1
                        continue
                    prefix, num, width = nid
                    newid = f'{prefix}{num:0{width}d}'
                    while newid in ids:
                        num += 1
                        newid = f'{prefix}{num:0{width}d}'
                    copy = json.loads(json.dumps(q))
                    copy['id'] = newid
                    bank.append(copy)
                    ids.add(newid)
                    by_fp.setdefault(fp(copy), []).append(newid)
                    it['question_id'] = newid
                    stats['added'] += 1
                    changed = True
                    # تقرير الحالات اللي نصها زي بند موجود وخياراتها مختلفة
                    if stem(q) in by_stem:
                        old = by_stem[stem(q)][0]
                        variant_report.append((os.path.relpath(f), e.get('id'), newid,
                                               q.get('options'), q.get('answer'),
                                               old.get('id'), old.get('options'), old.get('answer')))
            if changed:
                doc['questions'] = bank
                if isinstance(doc.get('question_count'), int):
                    doc['question_count'] = len(bank)
                if write:
                    json.dump(doc, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(json.dumps(stats, ensure_ascii=False))
    print(f'variants (نص زي بند موجود، خيارات مختلفة): {len(variant_report)}')
    if '--variants' in sys.argv:
        for r in variant_report:
            print(' | '.join(str(x) for x in r))


if __name__ == '__main__':
    main()
