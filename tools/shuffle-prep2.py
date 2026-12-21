#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يوزّع إجابة الاختيار من متعدد على الاختيارات الأربعة بالتساوي، مع مراعاة
إن gen-prep2.py بيلفّ الاختيارات بترتيب مشتق من hash الـ qid.
الاستخدام: python3 tools/shuffle-prep2.py <src.json> [<src.json> ...]
"""
import json, sys, hashlib
from collections import Counter


def fix(src):
    lid = src['id']
    mcq_i = 0
    for pos, q in enumerate(src['questions'], 1):
        if q['t'] != 'mcq':
            continue
        o, a, w = q['o'], q['a'], q.get('w') or []
        assert len(o) == 4, q['q']
        items = []
        wi = 0
        for j, opt in enumerate(o):
            if j == a:
                items.append((opt, True, None))
            else:
                items.append((opt, False, w[wi] if wi < len(w) else 'الإجابة الصحيحة مختلفة'))
                wi += 1
        # gen بيلفّ الاختيارات: final = (a_src - k) % 4
        qid = '%s-q%02d' % (lid, pos)
        k = int(hashlib.sha1(qid.encode('utf-8')).hexdigest(), 16) % 4
        want_final = mcq_i % 4
        target = (want_final + k) % 4
        ci = next(i for i, it in enumerate(items) if it[1])
        if ci != target:
            items[ci], items[target] = items[target], items[ci]
        q['o'] = [it[0] for it in items]
        q['a'] = next(i for i, it in enumerate(items) if it[1])
        q['w'] = [it[2] for it in items if not it[1]]
        mcq_i += 1
    return src


def main():
    for p in sys.argv[1:]:
        src = json.load(open(p, encoding='utf-8'))
        src = fix(src)
        json.dump(src, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        c = Counter(q['a'] for q in src['questions'] if q['t'] == 'mcq')
        print(p, dict(sorted(c.items())), 'total', sum(c.values()))


if __name__ == '__main__':
    main()
