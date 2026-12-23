#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""البوابة الموحّدة قبل أي باتش — بند واحد بس: لازم تعدّي.

  python3 scripts/gate.py p4          # مستوى واحد
  python3 scripts/gate.py             # كل المستويات

بتشغّل تلات فحوص وبتفشل لو واحد فيهم فشل:
  ١) تكرار: scripts/audit-duplicates.py --level X   (نوع١ ونوع٢ لازم صفر)
  ٢) بنية:  scripts/verify.py X                     (bank_dups=0 exam_dups=0 lessons<60=0)
  ٣) إجابتين صح: scripts/dup-answer-check.py content/eg/X  (خيار غلط نصه = الإجابة الصحيحة، أو خيارين متطابقين)
"""
import subprocess, sys, os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LEVELS = ['kg1','kg2','p1','p2','p3','p4','p5','p6','prep1','prep2','prep3','sec1','sec2','sec3']

def run(cmd):
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return p.returncode, (p.stdout or '') + (p.stderr or '')

def main():
    levels = sys.argv[1:] or LEVELS
    failed = []
    for L in levels:
        r1, o1 = run([sys.executable, 'scripts/audit-duplicates.py', '--level', L, '--quiet'])
        r2, o2 = run([sys.executable, 'scripts/verify.py', L])
        r3, o3 = run([sys.executable, 'scripts/dup-answer-check.py', 'content/eg/' + L])
        line2 = next((l for l in o2.splitlines() if l.startswith(L + ':')), o2.splitlines()[0] if o2 else '')
        line3 = next((l for l in o3.splitlines() if 'correct==distractor' in l), '')
        t1 = [l for l in o1.splitlines() if l.startswith('type1')]
        ok = (r1 == 0 and r2 == 0 and r3 == 0)
        print(('[PASS] ' if ok else '[FAIL] ') + L)
        for l in t1: print('   ' + l)
        if line2: print('   ' + line2.split('|')[0].strip() + ' | ' + ' | '.join(line2.split('|')[1:]).strip())
        if line3: print('   ' + line3.split('|', 1)[-1].strip())
        if not ok: failed.append(L)
    print('\nالنتيجة: ' + ('كل المستويات عدّت' if not failed else 'فشل: ' + ', '.join(failed)))
    return 1 if failed else 0

if __name__ == '__main__':
    sys.exit(main())
