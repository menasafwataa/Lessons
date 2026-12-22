#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابات درس واحد (أو أكتر) قبل النشر — بتفشل لو أي بوابة فشلت.

الاستخدام:
  python3 tools/check-lesson-gates.py content/eg/sec3/arabic/term1/ar3-r5-l6.json [...]
  python3 tools/check-lesson-gates.py --changed     # كل ملفات content المتغيرة في git

البوابات:
  1) توزيع إجابات الاختيار من متعدد في الملف (أكتر من 70% في اختيار واحد = فشل).
  2) correct_index على الإجابة الصح، ومفيش اختيارات مكررة، وعدد الاختيارات 4.
  3) شكل الدرس: ٦٠ سؤال (٢٨/١٢/١٢/٨) و٧ أقسام شرح.
  4) شكل الامتحانات: min(10, بنك//10) امتحان · كل امتحان ١٠ أسئلة × ١٠ درجات = ١٠٠ · مفيش سؤال مشترك.
  5) تكرار حرفي بين الدروس (dedupe-cross-lessons --dry) لنفس الصف والمادة.
كل بوابة بتتطبع بنتيجتها، والسكربت بيخرج 1 لو فيه أي فشل.
"""
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKEW = 0.70
fails = []


def fail(gate, msg):
    fails.append('[%s] %s' % (gate, msg))


def changed_files():
    out = subprocess.run(['git', 'status', '--porcelain'], cwd=ROOT,
                         capture_output=True, text=True).stdout
    files = []
    for line in out.splitlines():
        if not line.strip():
            continue
        path = line[3:].strip()
        if path.startswith('content/eg/') and path.endswith('.json') and not path.endswith('index.json'):
            base = os.path.basename(path)
            if base in ('term1.json', 'past-exams.json'):
                continue
            full = os.path.join(ROOT, path)
            if os.path.exists(full):
                files.append(full)
    # مجلد جديد بالكامل بيظهر في status كسطر واحد بآخر «/»، فبنفرد اللي جواه
    untracked = subprocess.run(['git', 'ls-files', '--others', '--exclude-standard',
                                '--', 'content/eg'], cwd=ROOT,
                               capture_output=True, text=True).stdout
    for path in untracked.splitlines():
        if not path.endswith('.json'):
            continue
        base = os.path.basename(path)
        if base in ('term1.json', 'past-exams.json', 'index.json'):
            continue
        full = os.path.join(ROOT, path)
        if os.path.exists(full) and full not in files:
            files.append(full)
    return files


def gate_lesson(path):
    rel = os.path.relpath(path, ROOT)
    with open(path, encoding='utf-8') as fh:
        doc = json.load(fh)
    qs = doc.get('questions') or []
    # نفس معيار normalize-mcq: أي سؤال له اختيارات (٣ أو أكتر) و correct_index — مش شرط حقل type
    mcq = [q for q in qs if isinstance(q.get('options'), list) and len(q['options']) >= 3
           and isinstance(q.get('correct_index'), int)]

    # 1) التكدس
    if len(mcq) >= 3:
        counts = {}
        for q in mcq:
            counts[q['correct_index']] = counts.get(q['correct_index'], 0) + 1
        top = max(counts, key=counts.get)
        share = counts[top] / len(mcq)
        if share > SKEW:
            fail('spread', '%s: %d من %d إجابة في الاختيار %d (%.0f%%)'
                 % (rel, counts[top], len(mcq), top, share * 100))

    # 2) صحة الاختيارات
    for q in mcq:
        if len(q['options']) != 4:
            fail('mcq', '%s %s: عدد الاختيارات %d' % (rel, q.get('id'), len(q['options'])))
        if not (0 <= q['correct_index'] < len(q['options'])):
            fail('mcq', '%s %s: correct_index خارج المدى' % (rel, q.get('id')))
        elif q.get('answer') and q['options'][q['correct_index']] != q['answer']:
            fail('mcq', '%s %s: correct_index مش على الإجابة الصح' % (rel, q.get('id')))
        if len(set(q['options'])) != len(q['options']):
            fail('mcq', '%s %s: اختيارات مكررة' % (rel, q.get('id')))

    # 3) شكل الدرس
    types = {}
    for q in qs:
        types[q.get('type')] = types.get(q.get('type'), 0) + 1
    if len(qs) == 60:
        want = {'mcq': 28, 'tf': 12, 'fill': 12, 'open': 8}
        for k, v in want.items():
            if types.get(k, 0) != v:
                fail('shape', '%s: %s = %d بدل %d' % (rel, k, types.get(k, 0), v))
    elif len(qs) > 60:
        # الدرس اللي بيتبع قالب ٢٨/١٢/١٢/٨: أي أسئلة زيادة بتتحط في الاختيار من متعدد،
        # والباقي بيفضل على الحد الأدنى بتاعه. (الدروس بأنماط تانية زي ٢٤/١٢/١٢/١٢ مش بتتحقق هنا.)
        if (types.get('tf', 0) == 12 and types.get('fill', 0) == 12 and types.get('open', 0) == 8):
            if types.get('mcq', 0) < 28:
                fail('shape', '%s: mcq = %d بدل ٢٨ على الأقل' % (rel, types.get('mcq', 0)))
    elif len(qs) < 10:
        fail('shape', '%s: عدد أسئلة قليل (%d)' % (rel, len(qs)))
    sections = doc.get('explanation') or []
    if len(sections) != 7:
        fail('shape', '%s: أقسام الشرح %d بدل ٧' % (rel, len(sections)))

    # 4) الامتحانات
    bank_ids = {q.get('id') for q in qs}
    exams = doc.get('exams') or []
    want_exams = min(10, len(qs) // 10)
    if len(exams) != want_exams:
        fail('exams', '%s: عدد الامتحانات %d بدل %d' % (rel, len(exams), want_exams))
    seen = set()
    for ex in exams:
        eqs = ex.get('questions') or []
        if len(eqs) != 10:
            fail('exams', '%s %s: %d أسئلة' % (rel, ex.get('id'), len(eqs)))
        total = 0
        for item in eqs:
            score = item.get('score')
            if score != 10:
                fail('exams', '%s %s: درجة السؤال %s' % (rel, ex.get('id'), score))
            total += score or 0
            qid = item.get('question_id')
            if qid in seen:
                fail('exams', '%s: سؤال مكرر بين الامتحانات %s' % (rel, qid))
            seen.add(qid)
            if bank_ids and qid not in bank_ids:
                fail('exams', '%s: سؤال مش في البنك %s' % (rel, qid))
        if total != 100:
            fail('exams', '%s %s: مجموع الدرجات %d' % (rel, ex.get('id'), total))
        if ex.get('total_score') not in (None, 100):
            fail('exams', '%s %s: total_score %s' % (rel, ex.get('id'), ex.get('total_score')))
    return doc


def main():
    if '--changed' in sys.argv:
        files = changed_files()
    else:
        files = [os.path.abspath(a) for a in sys.argv[1:] if not a.startswith('--')]
    # ملفات مش دروس (أوراق تدريب/أرشيف/فهرس) مالهاش ٧ أقسام ولا بنك ٦٠ سؤالًا،
    # فبوابات الدرس مش بتتطبق عليها — نفس استثناء وضع --changed فوق.
    skipped = [f for f in files if os.path.basename(f) in ('term1.json', 'past-exams.json', 'index.json')]
    files = [f for f in files if os.path.basename(f) not in ('term1.json', 'past-exams.json', 'index.json')]
    for s in skipped:
        print('اتخطى (مش ملف درس): %s' % os.path.relpath(s, ROOT))
    if not files:
        print('مفيش ملفات للتفتيش')
        sys.exit(0)

    pairs = set()
    for path in files:
        doc = gate_lesson(path)
        grade = doc.get('grade')
        subject = doc.get('subject')
        if grade and subject:
            pairs.add((grade, subject))
        print('اتفحص: %s' % os.path.relpath(path, ROOT))

    # 5) التكرار الحرفي بين الدروس
    for grade, subject in sorted(pairs):
        proc = subprocess.run([sys.executable, os.path.join(ROOT, 'tools/dedupe-cross-lessons.py'),
                               '--grade', grade, '--subject', subject, '--dry'],
                              cwd=ROOT, capture_output=True, text=True)
        last = (proc.stdout.strip().splitlines() or [''])[-1]
        print('dedupe %s/%s: %s' % (grade, subject, last))
        if proc.returncode != 0:
            fail('dedupe', '%s/%s: السكربت فشل (%s)' % (grade, subject, last))
        if 'مكررة حرفيًا 0' not in last:
            fail('dedupe', '%s/%s: فيه أسئلة مكررة حرفيًا (%s)' % (grade, subject, last))

    if fails:
        print('\nفشل %d بوابة:' % len(fails))
        for f in fails:
            print('  - %s' % f)
        sys.exit(1)
    print('\nكل البوابات سليمة (%d ملف)' % len(files))


if __name__ == '__main__':
    main()
