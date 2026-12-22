"""بيكتب حجم كل صف (بايت) عشان التطبيق يتأكد من المساحة قبل التحميل."""
import json, os, sys

root, out = sys.argv[1], sys.argv[2]
sizes = {}
base = os.path.join(root, 'eg')
for gid in sorted(os.listdir(base)):
    d = os.path.join(base, gid)
    if not os.path.isdir(d):
        continue
    total = 0
    n = 0
    for dp, _, fns in os.walk(d):
        for fn in fns:
            total += os.path.getsize(os.path.join(dp, fn))
            n += 1
    sizes['eg/' + gid] = {'bytes': int(total * 1.03), 'files': n}
with open(out, 'w', encoding='utf-8') as f:
    json.dump(sizes, f, ensure_ascii=False)
print('   sizes.json:', len(sizes), 'grades')
