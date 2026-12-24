#!/usr/bin/env python3
"""يشغّل بوابة تعارض الإجابات على شجرة الريبو نفسها.

البنك والامتحانات في نفس الملف عندنا، فالأداة دي بتفصلهم لشجرتين مؤقتتين
(بنك = questions، امتحانات = نسخ الامتحانات) وتنادي tools/check-answer-parity.py.

  python3 tools/answer-parity-repo.py content/eg/p5 [--baseline PATH] [--write-baseline PATH]
"""
import json, glob, os, sys, tempfile, subprocess

def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    subj = args[0]
    rest = [a for a in sys.argv[1:] if a.startswith('--')]
    bank, exam = {}, {}
    for f in sorted(glob.glob(os.path.join(subj, 'term*', '*.json'))):
        if f.endswith('term1.json') or f.endswith('term2.json') or 'past' in f:
            continue
        d = json.load(open(f, encoding='utf-8'))
        for q in (d.get('questions') or []):
            if isinstance(q, dict) and q.get('id'):
                bank[str(q['id'])] = q
        for e in (d.get('exams') or []):
            for it in (e.get('questions') or []):
                if not isinstance(it, dict):
                    continue
                q = it.get('question') if isinstance(it.get('question'), dict) else it
                qid = it.get('question_id') or q.get('id')
                if isinstance(q, dict) and qid:
                    exam['%s@%s' % (qid, e.get('id'))] = q
    t = tempfile.mkdtemp()
    bdir, edir = os.path.join(t, 'bank'), os.path.join(t, 'exam')
    os.makedirs(bdir); os.makedirs(edir)
    json.dump(bank, open(os.path.join(bdir, 'all.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    json.dump(exam, open(os.path.join(edir, 'all.json'), 'w', encoding='utf-8'), ensure_ascii=False)
    cmd = [sys.executable, os.path.join(os.path.dirname(__file__), 'check-answer-parity.py'),
           '--bank', bdir, '--exam', edir] + rest
    return subprocess.call(cmd)

if __name__ == '__main__':
    sys.exit(main())
