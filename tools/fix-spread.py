import json, hashlib, sys
from collections import Counter
f = sys.argv[1]
d = json.load(open(f, encoding='utf-8'))
qs = d['questions']
lid = d['id']
mcq = [(i, q) for i, q in enumerate(qs, 1) if q['t'] == 'mcq']
n = len(mcq)
targets = [i % 4 for i in range(n)]
for (pos, q), tgt in zip(mcq, targets):
    qid = '%s-q%02d' % (lid, pos)
    k = int(hashlib.sha1(qid.encode('utf-8')).hexdigest(), 16) % len(q['o'])
    a = (tgt + k) % len(q['o'])
    if a != q['a']:
        q['o'][q['a']], q['o'][a] = q['o'][a], q['o'][q['a']]
        q['a'] = a
json.dump(d, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(Counter(q['t'] for q in qs), n)
