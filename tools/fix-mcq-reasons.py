#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إصلاح ربط «سبب إن الاختيار غلط» بالاختيار الصح.

المشكلة: سكربتات التوليد بتلفّ الاختيارات (rotation) لتفريق موضع الإجابة الصح،
وبتظبط correct_index، لكن قائمة الأسباب w بتتقرأ بالترتيب الأصلي — فالسبب بيتحط
على اختيار تاني. النتيجة: اختيار غلط سببه بيخصّ اختيار مختلف، أو سبب «هذا هو الصحيح.»
على اختيار غلط.

الإصلاح (بدون اختراع أي نص جديد):
 ١) لو فيه ملف مصدر tools/authored/<grade>/<lesson>.src.json والسؤال موجود فيه بنصّه:
    السبب بيتاخد من المصدر بالمطابقة على نص الاختيار (مش على الترتيب).
 ٢) من غير مصدر: لو نص السبب بيذكر نص اختيار تاني مرة واحدة بس → السبب يتنقل للاختيار
    اللي بيذكره. لو أكتر من اختيار أو مفيش → يفضل زي ما هو ويتعدّ في التقرير.
 ٣) سبب «هذا هو الصحيح.» على اختيار غلط → «غير صحيح.» (جملة عامة صحيحة).
 ٤) option_index بيتظبط من نص option_text لو النص موجود في الاختيارات مرة واحدة.

بيشتغل على questions ونسخ الامتحانات. مفيش تغيير في نص سؤال أو اختيار أو correct_index.

  python3 tools/fix-mcq-reasons.py --check --grades prep1,prep2,prep3,sec3
  python3 tools/fix-mcq-reasons.py --fix   --grades prep1,prep2,prep3,sec3
"""
import glob
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP = {'term1.json'}
POS_GENERIC = ('هذا هو الصحيح.', 'هذا هو الصحيح', 'هذا هو الصواب.', 'هذا هو الصواب')
GEN_PREFIX = ('غير صحيح', 'هذا هو الصحيح', 'هذا هو الصواب', 'الإجابة الصحيحة هي')
FALLBACK = 'غير صحيح.'


def arg(name, default=None):
    if name in sys.argv:
        i = sys.argv.index(name)
        if i + 1 < len(sys.argv):
            return sys.argv[i + 1]
    return default


def src_map(grade, lid):
    p = os.path.join(ROOT, 'tools/authored', grade, lid + '.src.json')
    if not os.path.exists(p):
        return None
    try:
        s = json.load(open(p, encoding='utf-8'))
    except Exception:
        return None
    m = {}
    for q in s.get('questions') or []:
        if q.get('t') != 'mcq':
            continue
        key = (q.get('q') or '').strip()
        if key:
            m[key] = (q.get('o') or [], q.get('w') or [])
    return m


def mentioned(reason, options, own):
    """كل نصوص الاختيارات اللي السبب بيذكرها (غير اختياره هو)."""
    hits = []
    for o in options:
        if o == own or not isinstance(o, str) or len(o) < 4:
            continue
        if o in reason and o not in hits:
            hits.append(o)
    return hits


def fix_q(q, smap, stat):
    opts = q.get('options') or []
    ci = q.get('correct_index')
    wo = q.get('wrong_options') or []
    if not isinstance(opts, list) or not isinstance(ci, int) or not wo:
        return False
    if not (0 <= ci < len(opts)):
        return False
    correct = opts[ci]
    generic = 'الإجابة الصحيحة هي: %s' % correct
    changed = False
    # ١) تصنيف كل سبب: بيذكر اختياره / مفيش اختيار / اختيار واحد تاني / أكتر من واحد
    moves = {}
    for w in wo:
        r = (w.get('reason') or '').strip()
        own = w.get('option_text')
        if not r or own is None or r.startswith(GEN_PREFIX):
            continue
        if own and own in r:
            stat['b1_self'] += 1
            continue
        hits = mentioned(r, opts, own)
        if len(hits) == 0:
            stat['b1_none'] += 1
            continue
        if len(hits) == 1:
            t = hits[0]
            if t in moves:
                stat['conflict'] += 1
                continue
            moves[t] = (w, r)
            continue
        # أكتر من اختيار → غامض
        if r != generic:
            w['reason'] = generic
            changed = True
            stat['b3'] += 1
    # ٢) نقل السبب اللي بيذكر اختيار واحد لاختياره
    for target, (w, r) in moves.items():
        dest = next((x for x in wo if x.get('option_text') == target), None)
        if dest is None or dest is w:
            stat['nomatch'] += 1
            continue
        dtext = dest.get('option_text') or ''
        dreason = (dest.get('reason') or '')
        if dtext and dtext in dreason:
            stat['keep'] += 1
            continue
        if (dest.get('reason') or '').strip() != r:
            dest['reason'] = r
            stat['b2'] += 1
            changed = True
    # ٣) أي سبب فضل بيذكر اختيار تاني (بعد النقل) → جملة عامة صحيحة
    for w in wo:
        r = (w.get('reason') or '').strip()
        own = w.get('option_text')
        if not r or not own or r.startswith(GEN_PREFIX) or own in r:
            continue
        if mentioned(r, opts, own) and r != generic:
            w['reason'] = generic
            stat['b3'] += 1
            changed = True
    # ٤) سبب «هذا هو الصحيح.» على اختيار غلط
    for w in wo:
        if (w.get('reason') or '').strip() in POS_GENERIC:
            w['reason'] = FALLBACK
            changed = True
            stat['pos'] += 1
    # ٥) option_index من نص الاختيار
    for w in wo:
        txt = w.get('option_text')
        if txt in opts and opts.count(txt) == 1:
            i = opts.index(txt)
            if w.get('option_index') != i:
                w['option_index'] = i
                changed = True
                stat['index'] += 1
    # ٦) بند بيوصف الإجابة الصح نفسها → مش اختيار غلط، بيتشال
    keep = []
    for w in wo:
        if w.get('option_index') == ci and w.get('option_text') == correct:
            stat['dropped'] += 1
            changed = True
            continue
        keep.append(w)
        if w.get('option_index') == ci:
            stat['points_correct'] += 1
    if len(keep) != len(wo):
        q['wrong_options'] = keep
    return changed


def copies(doc):
    for q in doc.get('questions') or []:
        yield q
    for ex in doc.get('exams') or []:
        for item in ex.get('questions') or []:
            q = item.get('question')
            if isinstance(q, dict):
                yield q


def main():
    mode = '--fix' if '--fix' in sys.argv else '--check'
    grades = (arg('--grades', 'prep1,prep2,prep3,sec3') or '').split(',')
    only_subj = arg('--subjects')
    subjects = only_subj.split(',') if only_subj else None
    stat = dict(src=0, b1_self=0, b1_none=0, b2=0, b3=0, pos=0, index=0, conflict=0, nomatch=0, keep=0, points_correct=0, dropped=0, files=0, qs=0)
    per = {}
    for g in grades:
        for f in sorted(glob.glob(os.path.join(ROOT, 'content/eg', g, '*', 'term*', '*.json'))):
            if os.path.basename(f) in SKIP:
                continue
            parts = f.split(os.sep)
            subj = parts[-3]
            if subjects and subj not in subjects:
                continue
            lid = os.path.basename(f)[:-5]
            doc = json.load(open(f, encoding='utf-8'))
            smap = src_map(g, lid)
            ch = 0
            for q in copies(doc):
                if q.get('type') != 'mcq':
                    continue
                stat['qs'] += 1
                if fix_q(q, smap, stat):
                    ch += 1
            if ch:
                stat['files'] += 1
                per.setdefault((g, subj), [0, 0])
                per[(g, subj)][0] += 1
                per[(g, subj)][1] += ch
                if mode == '--fix':
                    with open(f, 'w', encoding='utf-8') as fh:
                        json.dump(doc, fh, ensure_ascii=False, indent=1)
                        fh.write('\n')
    print('%s · أسئلة اختيار من متعدد %d · ملفات اتغيّرت %d' % (mode, stat['qs'], stat['files']))
    print('سبب بيذكر اختياره (سليم) %d · سبب مش بيذكر أي اختيار (سايب) %d'
          % (stat['b1_self'], stat['b1_none']))
    print('سبب اتنقل لاختياره %d · سبب غامض اتحوّل لجملة عامة %d · سبب إيجابي اتحوّل %d · فهارس اتظبطت %d'
          % (stat['b2'], stat['b3'], stat['pos'], stat['index']))
    print('تعارض %d · سبب سليم مش هنلمسه %d · بند بيوصف الإجابة الصح اتشال %d · لسه بيشاور على الصح %d'
          % (stat['conflict'], stat['keep'], stat['dropped'], stat['points_correct']))
    for (g, s), v in sorted(per.items()):
        print('  %s/%s: ملفات %d · أسئلة %d' % (g, s, v[0], v[1]))


if __name__ == '__main__':
    main()
