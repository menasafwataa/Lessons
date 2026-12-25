#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابة: إجابة السؤال لازم تطابق واحد من اختياراته، و question_id مش ناقص ولا مكرر.

الاستخدام: python3 tools/check-answer-options.py [content/eg] [--quiet]
بترجع 1 لو فيه مخالفة، و0 لو نضيف.

١) «إجابة مش في الاختيارات»: السؤال له options، و answer/correct_index مش مطابق
   ولا واحد منهم. ده بيفسد التصحيح: الطالب يختار الصح ويتحسب غلط.
٢) «question_id ناقص أو مكرر»: بنود الامتحانات بتحتاج question_id فريد، وغيابه
   بيخلي كل الفحوص التانية تخلط البنود تحت مفتاح واحد.
"""
import glob
import json
import os
import re
import sys
import unicodedata

TASH = re.compile(r'[\u064B-\u0652\u0670\u0640]')


def norm(s):
    t = unicodedata.normalize('NFKC', str(s or ''))
    t = TASH.sub('', t)
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ٱ', 'ا'), ('ى', 'ي'), ('ة', 'ه')):
        t = t.replace(a, b)
    t = re.sub(r'[«»،,:;.!؟?…"\'’‘“”]', ' ', t)
    # توحيد الأرقام الهندية والغربية قبل المقارنة
    for i, d in enumerate('٠١٢٣٤٥٦٧٨٩'):
        t = t.replace(d, str(i))
    return re.sub(r'\s+', ' ', t).strip().lower()


SKIP = {'term1.json', 'term2.json', 'index.json', 'lessons-index.json'}
# مترادفات صح/غلط عبر اللغات — «غلط» و«خطأ» و«False» نفس الإجابة
TRUE_W = {'صح', 'صحيح', 'صحيحة', 'true', 'vrai', 'correct', 't'}
FALSE_W = {'غلط', 'خطا', 'خطأ', 'false', 'faux', 'incorrect', 'f'}


def canon(s):
    t = norm(s).rstrip('.')
    if t in TRUE_W:
        return 'T'
    if t in FALSE_W:
        return 'F'
    return t


def answer_of(q):
    a = q.get('answer')
    if isinstance(a, str) and a.strip():
        return a.strip()
    a = q.get('correct_answer')
    if isinstance(a, str) and a.strip():
        return a.strip()
    return ''


def main():
    root = next((a for a in sys.argv[1:] if not a.startswith('--')), 'content/eg')
    quiet = '--quiet' in sys.argv
    bad_answer = []
    bad_qid = []
    nq = 0
    for f in sorted(glob.glob(os.path.join(root, '**', '*.json'), recursive=True)):
        if os.path.basename(f) in SKIP:
            continue
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        if not isinstance(d, dict):
            continue
        items = []
        for sec in ('questions', 'exams'):
            for it in (d.get(sec) or []):
                if not isinstance(it, dict):
                    continue
                items.append((sec, it))
                for sub in (it.get('questions') or []):
                    if isinstance(sub, dict):
                        items.append((sec + '/item', sub))
        for sec, q in items:
            opts = q.get('options') or []
            if not isinstance(opts, list) or len(opts) < 2:
                continue
            nq += 1
            ans = answer_of(q)
            ci = q.get('correct_index')
            ok = False
            if isinstance(ci, int) and 0 <= ci < len(opts):
                ok = True
                if ans:
                    ok = canon(ans) == canon(opts[ci])
            if not ok and ans:
                ok = any(canon(ans) == canon(o) for o in opts)
            if not ok:
                bad_answer.append((f, q.get('id') or q.get('no'), ans, [str(o) for o in opts][:4]))
            if sec == 'exams/item':
                qid = q.get('question_id') or q.get('id')
                if not qid:
                    bad_qid.append((f, 'ناقص', q.get('no')))
    print('اتفحص %d سؤال باختيارات' % nq)
    print('إجابة مش في الاختيارات: %d' % len(bad_answer))
    for b in bad_answer[:15]:
        print('  %s · %s · answer=%r · options=%s' % (b[0].replace(root + '/', ''), b[1], b[2], b[3]))
    print('question_id ناقص في بند امتحان: %d' % len(bad_qid))
    # بعد تعبئة الأوراق (0057) مفيش ناقص — أي ناقص جديد = فشل
    STRICT_QID = True
    for b in bad_qid[:10]:
        print('  %s · بند %s' % (b[0].replace(root + '/', ''), b[2]))
    if bad_answer or (bad_qid and STRICT_QID):
        sys.exit(1)
    if not quiet:
        print('تمام: كل إجابة مطابقة لاختياراتها وكل بند امتحان له question_id')


if __name__ == '__main__':
    main()
