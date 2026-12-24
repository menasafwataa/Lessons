#!/usr/bin/env python3
"""بوابة إحالات الصفحات: تقارن أرقام source-pages-check.py على كل الريبو بالـbaseline.
أي زيادة عن الـbaseline = فشل. النقص يعدّي.
"""
import json, os, re, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, 'tools', 'source-pages-baseline.json')
CHECK = os.path.join(ROOT, 'scripts', 'source-pages-check.py')


def run():
    out = subprocess.run([sys.executable, CHECK], capture_output=True, text=True, cwd=ROOT).stdout
    m = re.search(r'الإجمالي:(.*)$', out, re.M)
    if not m:
        print('مش لاقي سطر الإجمالي من source-pages-check.py')
        sys.exit(2)
    return {k: int(v) for k, v in re.findall(r'([A-Z])=(\d+)', m.group(1))}


def main():
    now = run()
    if '--write-baseline' in sys.argv:
        json.dump(now, open(BASE, 'w', encoding='utf-8'), ensure_ascii=False, indent=1, sort_keys=True)
        print('baseline اتكتب:', ' · '.join(f'{k}={v}' for k, v in sorted(now.items())))
        return
    base = json.load(open(BASE, encoding='utf-8'))
    # العدادات اللي بتوقف الرفع. الباقي (A · D · W · T · R) تحذيرات توزيع، بتتطبع ومابتوقفش.
    BLOCKING = {'Z', 'N', 'C', 'B', 'G', 'S'}
    worse = {k: (base.get(k, 0), v) for k, v in now.items() if k in BLOCKING and v > base.get(k, 0)}
    warn = {k: (base.get(k, 0), v) for k, v in now.items() if k not in BLOCKING and v > base.get(k, 0)}
    better = {k: (base.get(k, 0), v) for k, v in now.items() if v < base.get(k, 0)}
    print('source-pages:', ' · '.join(f'{k}={now[k]}' for k in sorted(now)))
    for k, (b, n) in better.items():
        print(f'  تحسّن {k}: {b} -> {n}')
    for k, (b, n) in warn.items():
        print(f'  تحذير {k}: {b} -> {n} (مش موقف)')
    if worse:
        for k, (b, n) in worse.items():
            print(f'  زيادة {k}: {b} -> {n}')
        print('فشل: أرقام زادت عن الـbaseline')
        sys.exit(1)
    print('تمام: مفيش زيادة عن الـbaseline')


if __name__ == '__main__':
    main()
