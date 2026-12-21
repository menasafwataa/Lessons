#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""يوزّع إجابة الاختيار من متعدد على الاختيارات الأربعة بالتساوي.
الاستخدام: python3 tools/shuffle-prep2.py <src.json> [<src.json> ...]
بيغيّر ترتيب o ويظبط a و w مع الترتيب الجديد (تبديل موضعين بس).
"""
import json, sys


def fix(src):
    mcq_i = 0
    for q in src['questions']:
        if q['t'] != 'mcq':
            continue
        o, a, w = q['o'], q['a'], q.get('w') or []
        assert len(o) == 4, q['q']
        # العناصر: (نص، هل صح، سبب)
        items = []
        wi = 0
        for j, opt in enumerate(o):
            if j == a:
                items.append((opt, True, None))
            else:
                items.append((opt, False, w[wi] if wi < len(w) else 'الإجابة الصحيحة مختلفة'))
                wi += 1
        target = mcq_i % 4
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
        from collections import Counter
        c = Counter(q['a'] for q in src['questions'] if q['t'] == 'mcq')
        print(p, dict(sorted(c.items())), 'total', sum(c.values()))


if __name__ == '__main__':
    main()
