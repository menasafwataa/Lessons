#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""خلط مواضع الاختيارات في كل أسئلة MCQ في البنك (ترتيب بس — مش نص).

- لكل ورقة seed ثابت من id الورقة، فالنتيجة قابلة للتكرار.
- التوزيع متوازن لكل عدد اختيارات على حدة: الورقة اللي أسئلتها ٤ اختيارات
  بتطلع ٢٥٪ لكل موضع (أو فرق سؤال واحد بالكتير).
- سؤال فيه اختيار من نوع «كل ما سبق» / «لا شيء مما سبق» / «كلاهما» ميتخلطش.
- ممنوع يتغير نص أي اختيار أو أي إجابة؛ بيتغيّر الترتيب و correct_index بس.
  python3 tools/shuffle-answers.py [--dry]
"""
import collections
import glob
import hashlib
import json
import random
import re
import sys

DRY = "--dry" in sys.argv

META = re.compile(
    "كل ما سبق|كل ما ذكر|جميع ما سبق|لا شيء مما|لا شيء مم|أ و ب|كلاهما|الاثنان|الاثنين"
    "|all of the above|none of the above|both a and b|both of them",
    re.I,
)


def seed_for(pid):
    return int(hashlib.sha256(pid.encode("utf-8")).hexdigest()[:8], 16)


def dist(qs):
    c = collections.Counter()
    for q in qs:
        ci = q.get("correct_index")
        if ci is not None:
            c[ci] += 1
    return c


before = collections.Counter()
after = collections.Counter()
papers = 0
changed = 0
uneven = []
meta_skipped = []

for f in sorted(glob.glob("content/eg/*/*/term*/past-exams.json")):
    d = json.load(open(f, encoding="utf-8"))
    dirty = False
    for e in d.get("exams") or []:
        qs = e.get("questions") or []
        mcq = [
            q
            for q in qs
            if (q.get("options") or [])
            and q.get("correct_index") is not None
            and 0 <= q["correct_index"] < len(q["options"])
        ]
        keep = [q for q in mcq if any(META.search(str(o)) for o in q["options"])]
        mcq = [q for q in mcq if q not in keep]
        meta_skipped.extend(keep)
        if not mcq:
            continue
        papers += 1
        before.update(dist(mcq))
        rng = random.Random(seed_for(str(e.get("id") or f)))
        groups = collections.defaultdict(list)
        for q in mcq:
            groups[len(q["options"])].append(q)
        targets = {}
        for L, qlist in sorted(groups.items()):
            order = list(range(len(qlist)))
            rng.shuffle(order)
            offset = rng.randrange(L)   # إزاحة عشوائية لكل ورقة عشان الوراقي الصغيرة متكدّسش على الموضع ٠
            for pos, idx in enumerate(order):
                targets[id(qlist[idx])] = (pos + offset) % L
        for q in mcq:
            opts = q["options"]
            ci = q["correct_index"]
            if not (0 <= ci < len(opts)):
                continue
            correct = opts[ci]
            rest = [o for j, o in enumerate(opts) if j != ci]
            rng.shuffle(rest)
            target = targets[id(q)]
            q["options"] = rest[:target] + [correct] + rest[target:]
            if q["correct_index"] != target:
                changed += 1
            q["correct_index"] = target
            dirty = True
        a = dist(mcq)
        after.update(a)
        n = sum(a.values())
        lens = {len(q["options"]) for q in mcq}
        if n >= 8 and lens == {4}:
            exp = n / 4.0
            worst = max(abs(a.get(k, 0) - exp) for k in range(4))
            if worst > 0.10 * n:
                uneven.append((e.get("id"), n, dict(sorted(a.items()))))
    if dirty and not DRY:
        json.dump(d, open(f, "w", encoding="utf-8"), ensure_ascii=False, indent=1)

print("papers with MCQ:", papers, "· answers moved:", changed)
print("before:", dict(sorted(before.items())), "total", sum(before.values()))
print("after :", dict(sorted(after.items())), "total", sum(after.values()))
print("questions left unshuffled (meta option):", len(meta_skipped))
print("4-option papers outside ±10%:", len(uneven))
for u in uneven[:10]:
    print("  ", u)
