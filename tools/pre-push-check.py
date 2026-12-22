#!/usr/bin/env python3
"""بوابة إجبارية قبل الدفع: الملفات اللي اتغيّرت لازم تكون سليمة.

بيفحص كل ملف `.json` متغيّر (مقارنة بـHEAD) وكل ملف متغيّر غير JSON:
  1. مش أصفار ولا فاضي (مفيش بايت NUL).
  2. JSON صالح.
  3. حجمه مش أقل من ١٠٪ من حجمه في HEAD (لو كان موجود قبل كده).
  4. أي ملف متغيّر مش مسموح يكون صفر بايت.

يرجع 1 لو فيه مشكلة (يعني الدفع يتوقف).

    python3 tools/pre-push-check.py            # الملفات المتغيّرة
    python3 tools/pre-push-check.py <files…>   # ملفات محددة
"""
import json
import os
import subprocess
import sys


def head_blob(path):
    try:
        return subprocess.check_output(['git', 'show', 'HEAD:' + path], stderr=subprocess.DEVNULL)
    except Exception:
        return None


def main(argv):
    files = [a for a in argv[1:] if not a.startswith('--')]
    if not files:
        out = subprocess.check_output(['git', 'status', '--porcelain']).decode()
        files = [l[3:].strip() for l in out.splitlines() if l.strip()]
    problems = []
    for f in files:
        if os.path.isdir(f):
            continue
        if not os.path.exists(f):
            problems.append((f, 'الملف مش موجود على القرص'))
            continue
        try:
            data = open(f, 'rb').read()
        except Exception as e:
            problems.append((f, 'مش مقروء: %s' % e))
            continue
        if not data.strip():
            problems.append((f, 'فاضي'))
            continue
        if data.count(b'\x00'):
            problems.append((f, 'فيه %d بايت NUL (ملف متلف)' % data.count(b'\x00')))
            continue
        if b'\x00' * 512 in data:
            problems.append((f, 'فيه 512 بايت أصفار متتالية'))
            continue
        if f.endswith('.json'):
            try:
                json.loads(data.decode('utf-8'))
            except Exception as e:
                problems.append((f, 'JSON غلط: %s' % str(e)[:60]))
                continue
        old = head_blob(f)
        if old and len(old) > 200 and len(data) < len(old) * 0.1:
            problems.append((f, 'الحجم نزل من %d لـ%d بايت' % (len(old), len(data))))
    print('الملفات المفحوصة: %d · مشاكل: %d' % (len(files), len(problems)))
    for f, why in problems:
        print('  %s · %s' % (f, why))
    return 1 if problems else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
