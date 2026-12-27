#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة: نسخة السؤال جوه ورقة الامتحان لازم تطابق نسخته في البنك.

العيب اللي البوابة دي بتمنعه: البنك بيتصلّح (نص السؤال · الاختيارات · correct_index ·
answer · wrong_options) والنسخة المدمجة في الامتحانات بتفضل قديمة، فالطالب بيتصحّح
على مفتاح غلط أو على نص مش موجود في البنك.

الاستخدام:
  python3 tools/check-exam-bank-sync.py                     # كل ملفات الدروس
  python3 tools/check-exam-bank-sync.py <ملف> [...]         # ملفات محددة
  python3 tools/check-exam-bank-sync.py --changed           # ملفات content المتغيرة في git
  python3 tools/check-exam-bank-sync.py --json              # خرج للقراءة الآلية

بيخرج 0 لو كل النسخ مطابقة، و1 لو فيه أي اختلاف أو سؤال في ورقة مش موجود في البنك.
"""
import glob
import json
import os
import re
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'term1.json', 'past-exams.json', 'index.json'}
FIELDS = ('question', 'options', 'correct_index', 'answer', 'wrong_options')


def norm(value):
    return re.sub(r'\s+', ' ', str(value or '')).strip()


def norm_opts(options):
    return [norm(o) for o in options or []]


def norm_wrong(wrong):
    return [(w.get('option_index'), norm(w.get('reason'))) for w in wrong or []]


def differences(paper, bank):
    """أسماء الحقول اللي ورقة الامتحان بتخالف فيها البنك."""
    out = []
    if norm(paper.get('question')) != norm(bank.get('question')):
        out.append('question')
    if norm_opts(paper.get('options')) != norm_opts(bank.get('options')):
        out.append('options')
    if paper.get('correct_index') != bank.get('correct_index'):
        out.append('correct_index')
    if norm(paper.get('answer')) != norm(bank.get('answer')):
        out.append('answer')
    if norm_wrong(paper.get('wrong_options')) != norm_wrong(bank.get('wrong_options')):
        out.append('wrong_options')
    return out


def check_file(path):
    """بيرجع ليستة مشاكل (سؤال مش في البنك أو نسخة مخالفة) للملف الواحد."""
    doc = json.load(open(path, encoding='utf-8'))
    if not isinstance(doc, dict) or ('questions' not in doc and 'exams' not in doc):
        return []
    bank = {q.get('id'): q for q in doc.get('questions') or [] if q.get('id')}
    problems = []
    for exam in doc.get('exams') or []:
        for item in exam.get('questions') or []:
            qid = item.get('question_id') or (item.get('question') or {}).get('id')
            paper = item.get('question') or {}
            source = bank.get(qid)
            if source is None:
                problems.append((exam.get('id'), qid, ['not_in_bank']))
                continue
            diff = differences(paper, source)
            if diff:
                problems.append((exam.get('id'), qid, diff))
    return problems


def content_files():
    return sorted(glob.glob(os.path.join(ROOT, 'content', '**', '*.json'), recursive=True))


def changed_files():
    out = subprocess.run(['git', 'status', '--porcelain'], cwd=ROOT,
                         capture_output=True, text=True).stdout
    files = []
    for line in out.splitlines():
        path = line[3:].strip()
        if not path.startswith('content/') or not path.endswith('.json'):
            continue
        if os.path.basename(path) in SKIP:
            continue
        full = os.path.join(ROOT, path)
        if os.path.exists(full):
            files.append(full)
    return files


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--changed' in sys.argv:
        files = changed_files()
    elif args:
        files = [os.path.abspath(a) for a in args]
    else:
        files = content_files()

    lessons = [f for f in files if os.path.basename(f) not in SKIP]
    total = 0
    report = []
    for path in lessons:
        problems = check_file(path)
        if problems:
            total += len(problems)
            for exam_id, qid, diff in problems:
                report.append({'file': os.path.relpath(path, ROOT), 'exam': exam_id,
                               'question_id': qid, 'fields': diff})
    if '--json' in sys.argv:
        print(json.dumps({'checked_files': len(lessons), 'mismatches': total,
                          'details': report}, ensure_ascii=False, indent=1))
    else:
        for row in report:
            print('%s · %s · %s · %s' % (row['file'], row['exam'], row['question_id'],
                                         ','.join(row['fields'])))
        print('ملفات مفحوصة: %d · نسخ امتحان مخالفة للبنك: %d' % (len(lessons), total))
    sys.exit(1 if total else 0)


if __name__ == '__main__':
    main()
