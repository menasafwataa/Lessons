#!/usr/bin/env python3
"""إعادة ترتيب الاختيارات جوه الامتحان بس — عشان مفيش امتحان إجاباته متكدسة في اختيار واحد.

مش بيغيّر أي سؤال ولا أي إجابة ولا أي شرح؛ بس ترتيب الاختيارات جوه نسخة الامتحان،
مع تصحيح correct_index و wrong_options.option_index.

الاستخدام:
  python3 tools/fix-exam-crowding.py --dry   [--only content/eg/p1/]
  python3 tools/fix-exam-crowding.py --apply [--only content/eg/p1/]
"""
import json
import io
import os
import re
import sys
import glob
import collections

LIMIT = 0.70
MIN_ITEMS = 4
# إشارة لمكان الاختيار بس — «مثال (١) رقم ٢» مش إشارة لمكان اختيار، فمش داخلة
POS_REF = re.compile(
    r'الاختيار\s+(الأول|الثاني|الثالث|الرابع|الأخير)'
    r'|الخيار\s+(الأول|الثاني|الثالث|الرابع)'
    r'|الاختيار\s*[أ-د]'
    r'|الاختيار\s+رقم'
    r'|الخيار\s+رقم')


def is_mcq(q):
    return (isinstance(q, dict) and isinstance(q.get('options'), list)
            and len(q['options']) >= 3 and isinstance(q.get('correct_index'), int))


def rotate_item(item, target):
    q = item['question']
    opts = list(q['options'])
    n = len(opts)
    target = min(target, n - 1)
    ci = q['correct_index']
    if ci == target:
        return False
    ans = opts[ci]
    others = [o for i, o in enumerate(opts) if i != ci]
    new = list(others)
    new.insert(target, ans)
    mapping = {}
    j = 0
    for i in range(n):
        if i == ci:
            mapping[i] = target
        else:
            mapping[i] = j if j < target else j + 1
            j += 1
    q['options'] = new
    q['correct_index'] = target
    q['answer'] = new[target]
    for w in q.get('wrong_options') or []:
        if isinstance(w, dict) and isinstance(w.get('option_index'), int):
            w['option_index'] = mapping[w['option_index']]
            w['option_text'] = new[w['option_index']]
    return True


def collect(doc):
    bad = []
    for ex in doc.get('exams') or []:
        items = [it for it in (ex.get('questions') or []) if is_mcq(it.get('question'))]
        if len(items) < MIN_ITEMS:
            continue
        counts = collections.Counter(it['question']['correct_index'] for it in items)
        idx, n = counts.most_common(1)[0]
        if n / float(len(items)) > LIMIT:
            bad.append((ex, items, idx, n))
    return bad


def has_pos_ref(items):
    for it in items:
        q = it['question']
        for field in ('explanation', 'question'):
            if POS_REF.search(q.get(field) or ''):
                return True
    return False


def main():
    apply = '--apply' in sys.argv
    only = 'content/eg/'
    for i, a in enumerate(sys.argv):
        if a == '--only' and i + 1 < len(sys.argv):
            only = sys.argv[i + 1]
    files = sorted(glob.glob(only + '**/*.json', recursive=True))
    fixed = 0
    touched = []
    skipped = []
    samples = []
    for path in files:
        try:
            doc = json.load(io.open(path, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(doc, dict) or not doc.get('exams'):
            continue
        bad = collect(doc)
        if not bad:
            continue
        changed = False
        for ex, items, idx, n in bad:
            if has_pos_ref(items):
                skipped.append((path, ex.get('id')))
                continue
            before = collections.Counter(it['question']['correct_index'] for it in items)
            for k, it in enumerate(items):
                rotate_item(it, k % 4)
            after = collections.Counter(it['question']['correct_index'] for it in items)
            fixed += 1
            changed = True
            if len(samples) < 8:
                samples.append((path, ex.get('id'), dict(sorted(before.items())), dict(sorted(after.items()))))
        if changed:
            touched.append(path)
            if apply:
                io.open(path, 'w', encoding='utf-8').write(
                    json.dumps(doc, ensure_ascii=False, indent=1) + '\n')
    print('%s: امتحانات %d · ملفات %d · متخطّى (شرح بيشاور على مكان) %d'
          % ('APPLIED' if apply else 'DRY', fixed, len(touched), len(skipped)))
    for s in samples:
        print('  ', os.path.relpath(s[0]), s[1], 'قبل', s[2], 'بعد', s[3])
    for s in skipped[:10]:
        print('  SKIP', os.path.relpath(s[0]), s[1])


if __name__ == '__main__':
    main()
