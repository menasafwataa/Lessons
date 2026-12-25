#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة مراجع الملفات: أي مسار image/audio/video في المحتوى لازم يبقى له ملف فعلي.

الاستخدام: python3 tools/check-asset-refs.py [content/eg] [--quiet]
بترجع 1 لو فيه مرجع ناقص، و0 لو كله موجود.
"""
import json, os, sys, glob

FIELDS = ('image', 'audio', 'video', 'poster')
root = next((a for a in sys.argv[1:] if not a.startswith('--')), 'content/eg')
quiet = '--quiet' in sys.argv
missing = []
total = 0
for f in glob.glob(os.path.join(root, '**', '*.json'), recursive=True):
    try:
        d = json.load(open(f, encoding='utf-8'))
    except Exception:
        continue
    if not isinstance(d, dict):
        continue
    docs = [d]
    for key in ('questions', 'exams'):
        for it in (d.get(key) or []):
            if isinstance(it, dict):
                q = it.get('question')
                if isinstance(q, dict):
                    docs.append(q)
                docs.append(it)
    for doc in docs:
        for field in FIELDS:
            p = doc.get(field)
            if not isinstance(p, str) or not p.strip():
                continue
            total += 1
            path = p if p.startswith('content/') else os.path.join('content', p.lstrip('./'))
            if not os.path.isfile(path):
                missing.append((f, doc.get('id'), field, p))
if missing:
    print('مراجع ناقصة: %d من %d' % (len(missing), total))
    for f, qid, field, p in missing[:40]:
        print('  %s · %s · %s = %s' % (f.replace('content/eg/', ''), qid, field, p))
    if len(missing) > 40:
        print('  ... و%d كمان' % (len(missing) - 40))
    sys.exit(1)
if not quiet:
    print('كل مراجع الملفات موجودة (%d مرجع)' % total)
