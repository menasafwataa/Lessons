#!/usr/bin/env python3
"""بوابة توزيع الإجابات وتكرار نص الخيارات — تفحص الملفات اللي اتغيّرت بس.

الاستخدام: git diff --name-only ... | python3 tools/check-changed-files.py
أو:        python3 tools/check-changed-files.py content/eg/p5/arabic/term1/u1-l1-extra.json ...

بتفشل (exit 1) لو:
  1. اختيار صح واحد متكدس فوق ٧٠٪ من أسئلة الاختيار من متعدد في نفس الدرس (والدرس فيه ٤ أسئلة أو أكتر).
  2. نفس نص الخيار متكرر جوه السؤال الواحد (بعد تجاهل المسافات والتشكيل).
"""
import json
import io
import os
import re
import sys
import collections
import subprocess

CROWD_LIMIT = 0.70
MIN_MCQ = 4
AR_DIACRITICS = re.compile('[\u064B-\u0652\u0670\u0640]')


def norm(text):
    t = AR_DIACRITICS.sub('', str(text))
    return re.sub(r'\s+', ' ', t).strip()


def is_mcq(q):
    # مش بنشترط وجود id: نسخ الأسئلة جوه الامتحانات كتير منها من غير id
    return (isinstance(q, dict) and isinstance(q.get('options'), list)
            and len(q['options']) >= 3 and isinstance(q.get('correct_index'), int))



def baseline_dups(rel):
    """نصوص الخيارات المكررة الموجودة أصلاً في origin/main — مش هنعاقب عليها تغيير مش سببها."""
    try:
        out = subprocess.run(['git', 'show', 'origin/main:' + rel], capture_output=True, timeout=30)
        if out.returncode != 0:
            return set()
        doc = json.loads(out.stdout.decode('utf-8'))
    except Exception:
        return set()
    dups = set()
    if not isinstance(doc, dict):
        return dups
    for q in (doc.get('questions') or []):
        if not isinstance(q, dict) or not isinstance(q.get('options'), list):
            continue
        opts = [norm(o) for o in q['options']]
        for o, n in collections.Counter(opts).items():
            if n > 1 and o:
                dups.add((str(q.get('id')), o))
    return dups


def scan_question(rel, q, errs, base):
    opts = [norm(o) for o in q['options']]
    dup = [o for o, n in collections.Counter(opts).items() if n > 1 and o]
    for d in dup:
        if (str(q.get('id')), d) in base:
            continue  # مكرر قديم موجود في origin/main — مش من تغييري
        errs.append('%s %s: نص خيار متكرر جوه السؤال: %s' % (rel, q.get('id'), d))


def scan_file(path, errs):
    rel = path
    try:
        doc = json.load(io.open(path, encoding='utf-8'))
    except Exception as exc:
        errs.append('%s: مش JSON صالح (%s)' % (rel, exc))
        return 0
    if not isinstance(doc, dict):
        return 0
    questions = doc.get('questions') or []
    mcq = [q for q in questions if is_mcq(q)]
    base = baseline_dups(rel)
    for q in questions:
        if isinstance(q, dict) and isinstance(q.get('options'), list) and len(q['options']) >= 3:
            scan_question(rel, q, errs, base)
    scan_exams(rel, doc, errs)
    if len(mcq) >= MIN_MCQ:
        counts = collections.Counter(q['correct_index'] for q in mcq)
        idx, n = counts.most_common(1)[0]
        if n / float(len(mcq)) > CROWD_LIMIT:
            errs.append('%s: الإجابات متكدسة في الاختيار %d — %d من %d (%.0f%%)'
                        % (rel, idx, n, len(mcq), 100.0 * n / len(mcq)))
    return len(mcq)



def scan_exams(rel, doc, errs):
    """تكدس جوه الامتحان الواحد: أكتر من ٧٠٪ من إجابات الامتحان في اختيار واحد."""
    for ex in doc.get('exams') or []:
        items = [it.get('question') for it in (ex.get('questions') or [])]
        mc = [q for q in items if is_mcq(q)]
        if len(mc) < 4:
            continue
        counts = collections.Counter(q['correct_index'] for q in mc)
        idx, n = counts.most_common(1)[0]
        if n / float(len(mc)) > CROWD_LIMIT:
            errs.append('%s %s: الامتحان إجاباته متكدسة في الاختيار %d — %d من %d'
                        % (rel, ex.get('id'), idx, n, len(mc)))


def main():
    args = [a for a in sys.argv[1:] if a.strip()]
    if not args:
        args = [line.strip() for line in sys.stdin if line.strip()]
    files = [a for a in args if a.endswith('.json') and os.path.exists(a)]
    errs = []
    total = 0
    for f in files:
        total += scan_file(f, errs)
    if errs:
        print('بوابة توزيع الإجابات/تكرار الخيارات: مخالفات %d في %d ملف' % (len(errs), len(files)))
        for e in errs[:25]:
            print('  -', e)
        sys.exit(1)
    print('سليم: %d ملف متغيّر · %d سؤال اختيار من متعدد — مفيش تكدس فوق ٧٠٪ ولا نص خيار متكرر.' % (len(files), total))


if __name__ == '__main__':
    main()
