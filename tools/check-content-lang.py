#!/usr/bin/env python3
"""يفحص إن علامات الترقيم تتبع لغة النص.

قاعدة: أي نص لاتيني بحت (مفيش فيه حروف عربية) ما ينفعش فيه «؟» أو «،» أو «؛».
العلامات دي عربية، وبتظهر مقلوبة/غريبة جوه سطر إنجليزي أو فرنسي أو معادلة.

الاستخدام:
    python3 tools/check-content-lang.py            # يفحص كل المحتوى
    python3 tools/check-content-lang.py <files…>   # يفحص ملفات محددة
"""
import glob
import json
import re
import sys

AR_LETTER = re.compile(r'[\u0621-\u064A\u0660-\u0669\u066E-\u06D3]')
AR_PUNCT = ('؟', '،', '؛')


def walk(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            yield from walk(v, path + '.' + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, path + '[%d]' % i)
    elif isinstance(o, str):
        yield path, o


def main(argv):
    files = argv[1:] or [p for p in glob.glob('content/eg/**/*.json', recursive=True)
                         if not p.endswith('index.json')]
    bad = []
    for p in files:
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception as e:
            bad.append((p, '?', 'ملف مش مقروء: %s' % e))
            continue
        for path, s in walk(d):
            if not s.strip() or AR_LETTER.search(s):
                continue
            if any(ch in s for ch in AR_PUNCT):
                bad.append((p, path, s[:90]))
    if not bad:
        print('كل النصوص سليمة: علامات الترقيم بتتبع لغة النص (%d ملف)' % len(files))
        return 0
    print('فيه %d نص لاتيني بعلامة ترقيم عربية:' % len(bad))
    for p, path, s in bad[:80]:
        print('  %s · %s · %s' % (p, path, s))
    return 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
