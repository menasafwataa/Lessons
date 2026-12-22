#!/usr/bin/env python3
"""بوابة سلامة الأسئلة.

بيفحص كل ملفات المحتوى:
  1. `correct_index` موجود و`0 <= idx < len(options)` لكل سؤال اختيار/صح-وغلط.
  2. `answer` مطابق لنص الاختيار الصح.
  3. مفيش سؤال بنفس النص مرتين في نفس الملف.
  4. (تقرير) الدروس اللي ناقصها `book_page` رقم — الرابط «افتح صفحة الكتاب» بيعتمد عليه.

يرجع 0 لو نضيف، و1 لو فيه مشكلة في 1/2/3. البند 4 تقرير بس، إلا مع `--strict-book-page`.

    python3 tools/check-question-integrity.py
    python3 tools/check-question-integrity.py --strict-book-page
    python3 tools/check-question-integrity.py <files…>
"""
import glob
import json
import re
import sys
from collections import Counter, defaultdict

TF = ('tf', 'true_false', 'صح وخطأ', 'صح وغلط')


def norm(s):
    return re.sub(r'\s+', ' ', str(s or '')).strip()


def questions_of(d):
    out = [q for q in (d.get('questions') or []) if isinstance(q, dict)]
    for e in d.get('exams') or []:
        if isinstance(e, dict):
            for it in e.get('questions') or []:
                if isinstance(it, dict) and isinstance(it.get('question'), dict):
                    out.append(it['question'])
    return out


def main(argv):
    strict = '--strict-book-page' in argv
    files = [a for a in argv[1:] if not a.startswith('--')]
    if not files:
        files = [p for p in glob.glob('content/**/*.json', recursive=True)
                 if not p.endswith('index.json') and not p.endswith('_meta.json')]
    n_files = n_q = 0
    bad_idx = bad_answer = dup_q = 0
    examples = []
    missing_book = Counter()
    missing_total = 0
    for p in files:
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(d, dict) or 'questions' not in d and 'exams' not in d:
            continue
        n_files += 1
        # 4) book_page على مستوى الدرس
        bp = d.get('book_page')
        if not isinstance(bp, (int, float)) or isinstance(bp, bool):
            missing_total += 1
            parts = p.split('/')
            missing_book['/'.join(parts[2:4]) if len(parts) > 4 else p] += 1
        qs = questions_of(d)
        seen = Counter()
        for q in qs:
            n_q += 1
            t = str(q.get('type') or '')
            opts = q.get('options')
            opts = opts if isinstance(opts, list) else []
            ci = q.get('correct_index')
            needs = t in TF or (opts and t != 'open')
            if needs:
                if not isinstance(ci, int) or isinstance(ci, bool) or not (0 <= ci < len(opts)):
                    bad_idx += 1
                    if len(examples) < 12:
                        examples.append(('correct_index', p, q.get('id'), ci, len(opts)))
                else:
                    ans = norm(q.get('answer'))
                    if ans and norm(opts[ci]) != ans:
                        bad_answer += 1
                        if len(examples) < 12:
                            examples.append(('answer≠options[idx]', p, q.get('id'), ans[:30], norm(opts[ci])[:30]))
            txt = norm(q.get('question'))
            if txt:
                seen[txt] += 1
        for txt, c in seen.items():
            if c > 1:
                dup_q += c - 1
                if len(examples) < 12:
                    examples.append(('سؤال مكرر في الملف', p, txt[:40], c))
    print('الملفات: %d · الأسئلة: %d' % (n_files, n_q))
    print('correct_index غلط: %d · answer مش مطابق للاختيار: %d · أسئلة مكررة داخل الملف: %d'
          % (bad_idx, bad_answer, dup_q))
    for e in examples:
        print('   ', e)
    print('دروس من غير book_page رقم: %d' % missing_total)
    for sub, c in missing_book.most_common(12):
        print('    %s: %d' % (sub, c))
    failed = (bad_idx or bad_answer or dup_q) or (strict and missing_total)
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
