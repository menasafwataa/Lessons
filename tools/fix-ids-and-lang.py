#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إصلاحان في محتوى الدروس — حتميان، بدون حذف أسئلة.

الاستخدام:
  python3 tools/fix-ids-and-lang.py content --scan          # فحص بس، بيطبع الأرقام
  python3 tools/fix-ids-and-lang.py content/eg/p4/ict/term1 --fix

١) معرّفات مكررة بين ملف الدرس وملف -extra التابع له:
   بعض أسئلة «التدريب الإضافي» بتشيل نفس معرّف سؤال في بنك الدرس. النص والاختيارات
   والإجابة متطابقين، والفرق الوحيد إن حقل type ناقص في نسخة الإضافي. النتيجة إن
   questionsById بيعمل override لنسخة بنسخة، والسؤال الواحد بيظهر في امتحانين.
   الإصلاح: معرّف نسخة الإضافي بيبقى <id>-e، ومراجع امتحانات الإضافي بتتحدّث معاه.
   مفيش سؤال بيتشال ومفيش امتحان بيتغيّر (١٠ أسئلة × ١٠ درجات زي ما هو).

٢) لغة سؤال صح/خطأ:
   سؤال إنجليزي باختيارات [صح, غلط] أو إجابة عربية، أو سؤال عربي باختيارات [True, False].
   القاعدة: لغة السؤال = لغة الاختيارات = لغة الإجابة. بنحوّل الاختيارات والإجابة
   للغة نص السؤال، والمفتاح (correct_index) مش بيتغيّر — القيمة هي هي.
"""
import copy
import glob
import json
import os
import re
import sys

SKIP = {'term1.json', 'term2.json', 'term3.json', 'index.json', 'past-exams.json'}
TF_TRUE_EN = {'true', 'true.', 't', 'vrai', 'vrai.'}
TF_FALSE_EN = {'false', 'false.', 'f', 'faux', 'faux.'}
TF_TRUE_AR = {'صح', 'صح.', 'صواب', 'صحيح'}
TF_FALSE_AR = {'غلط', 'غلط.', 'خطأ', 'خاطئ'}
TF_TRUE = TF_TRUE_EN | TF_TRUE_AR
TF_FALSE = TF_FALSE_EN | TF_FALSE_AR
AR_RE = re.compile(r'[\u0600-\u06FF]')


def is_arabic(t):
    return bool(AR_RE.search(str(t or '')))


def tf_kind(q):
    opts = q.get('options') or []
    if len(opts) != 2:
        return None
    lo = [str(o).strip().lower() for o in opts]
    if (lo[0] in TF_TRUE_EN and lo[1] in TF_FALSE_EN) or (lo[0] in TF_FALSE_EN and lo[1] in TF_TRUE_EN):
        return 'en'
    if (lo[0] in TF_TRUE_AR and lo[1] in TF_FALSE_AR) or (lo[0] in TF_FALSE_AR and lo[1] in TF_TRUE_AR):
        return 'ar'
    return None


def subject_lang(path):
    """لغة المادة من المسار: فرنساوي / إنجليزي. العربي معروف من نص السؤال نفسه."""
    p = path.replace(os.sep, '/')
    if 'math-fr' in p or 'french' in p or '/fr/' in p:
        return 'fr'
    return 'en'


def is_tf_type(t):
    t = str(t or '').lower().replace(' ', '')
    return t in ('tf', 'true_false') or t in ('صحوخطأ', 'صحوخطا', 'صحأوخطأ', 'صح', 'خطأ', 'خطا')


def fix_tf_lang(q, stats, lang='en'):
    """بيوحّد لغة اختيارات صح/خطأ والإجابة مع لغة نص السؤال (أو لغة المادة)."""
    kind = tf_kind(q)
    if not kind:
        return False
    want = 'ar' if is_arabic(q.get('question')) else lang
    if kind == want:
        return False
    opts = q['options']
    ci = q.get('correct_index')
    if not isinstance(ci, int) or not (0 <= ci < 2):
        return False
    truth = str(opts[ci]).strip().lower() in TF_TRUE
    if want == 'fr':
        new_opts = ['Vrai', 'Faux']
        q['answer'] = 'Vrai' if truth else 'Faux'
    elif want == 'en':
        new_opts = ['True', 'False']
        q['answer'] = 'True' if truth else 'False'
    else:
        new_opts = ['صح', 'غلط']
        q['answer'] = 'صح' if truth else 'غلط'
    q['correct_index'] = 0 if truth else 1
    q['options'] = new_opts
    # ضمانة: لو النوع مش مكتوب، بنكتبه tf — لأن التطبيق بيعرف «صح/خطأ» من النوع
    # أو من نص الاختيارات، و«Vrai/Faux» مش مطابقة لأي نمط عربي/إنجليزي.
    if not is_tf_type(q.get('type')):
        q['type'] = 'tf'
    stats['tf_fixed'] += 1
    return True


def groups(paths):
    out = {}
    for p in paths:
        full = os.path.abspath(p)
        key = full[:-5]
        if key.endswith('-extra'):
            key = key[:-6]
        out.setdefault(key, []).append(p)
    return out


def collect(roots):
    paths = []
    for r in roots:
        if os.path.isdir(r):
            for dp, _d, fs in os.walk(r):
                for f in fs:
                    if f.endswith('.json') and f not in SKIP:
                        paths.append(os.path.join(dp, f))
        elif os.path.isfile(r):
            paths.append(r)
    return sorted(paths)


def process_group(group_paths, fix, stats):
    docs = {}
    raws = {}
    for p in group_paths:
        try:
            with open(p, encoding='utf-8') as fh:
                raw = fh.read()
            d = json.loads(raw)
        except Exception as e:
            stats['errors'].append((p, str(e)[:50]))
            continue
        if not isinstance(d, dict):
            continue
        docs[p] = d
        raws[p] = raw

    # ٢) لغة صح/خطأ
    for p, d in docs.items():
        lang = subject_lang(p)
        for q in d.get('questions') or []:
            if isinstance(q, dict):
                fix_tf_lang(q, stats, lang)
        for ex in d.get('exams') or []:
            for it in ex.get('questions') or []:
                qq = it.get('question')
                if isinstance(qq, dict):
                    fix_tf_lang(qq, stats, lang)

    # ١) معرّفات مكررة بين الدرس والإضافي
    if len(docs) == 2:
        main = [p for p in docs if not p.endswith('-extra.json')]
        extra = [p for p in docs if p.endswith('-extra.json')]
        if main and extra:
            m, e = main[0], extra[0]
            bank_ids = {q.get('id') for q in docs[m].get('questions') or []}
            rename = {}
            for q in docs[e].get('questions') or []:
                qid = q.get('id')
                if qid and qid in bank_ids:
                    new_id = qid + '-e'
                    n = 2
                    while new_id in bank_ids or any(x.get('id') == new_id for x in docs[e].get('questions') or []):
                        new_id = '%s-e%d' % (qid, n)
                        n += 1
                    rename[qid] = new_id
                    stats['ids_renamed'] += 1
            if rename:
                stats['files_with_dup_ids'] += 1
                for q in docs[e].get('questions') or []:
                    if q.get('id') in rename:
                        q['id'] = rename[q['id']]
                for ex in docs[e].get('exams') or []:
                    for it in ex.get('questions') or []:
                        if it.get('question_id') in rename:
                            it['question_id'] = rename[it['question_id']]

    if fix:
        for p, d in docs.items():
            out = json.dumps(d, ensure_ascii=False, indent=1)
            if out + ('\n' if raws[p].endswith('\n') else '') != raws[p]:
                with open(p, 'w', encoding='utf-8') as fh:
                    fh.write(out + ('\n' if raws[p].endswith('\n') else ''))
                stats['written'].add(p)


def verify(paths):
    problems = []
    for key, gp in groups(paths).items():
        ids_by_file = {}
        docs = {}
        for p in gp:
            try:
                with open(p, encoding='utf-8') as fh:
                    d = json.load(fh)
            except Exception as e:
                problems.append((p, 'json: %s' % e))
                continue
            docs[p] = d
            ids_by_file[p] = {q.get('id') for q in d.get('questions') or [] if isinstance(q, dict)}
        if len(docs) == 2:
            a, b = list(docs)
            inter = ids_by_file[a] & ids_by_file[b]
            if inter:
                problems.append((a, 'معرّفات مكررة بين الملفين: %s' % sorted(inter)[:5]))
        for p, d in docs.items():
            ids = ids_by_file[p]
            for ex in d.get('exams') or []:
                items = ex.get('questions') or []
                if len(items) != 10 or sum(i.get('score') or 0 for i in items) != 100:
                    problems.append((p, 'امتحان %s: %d أسئلة' % (ex.get('id'), len(items))))
                for it in items:
                    if it.get('question_id') not in ids:
                        problems.append((p, 'مرجع مش في البنك: %s' % it.get('question_id')))
            for q in d.get('questions') or []:
                if not isinstance(q, dict):
                    continue
                kind = tf_kind(q)
                if kind:
                    want = 'ar' if is_arabic(q.get('question')) else subject_lang(p)
                    if kind != want:
                        problems.append((p, 'لغة صح/خطأ: %s' % q.get('id')))
    return problems


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    fix = '--fix' in sys.argv
    paths = collect(args or ['content'])
    if '--verify' in sys.argv:
        problems = verify(paths)
        print('فحص %d ملف — مشاكل: %d%s' % (len(paths), len(problems),
              (' (أول ٤٠ سطر بس)' % min(40, len(problems))) if len(problems) > 40 else ''))
        for p, msg in problems[:40]:
            print('  %s: %s' % (p, msg))
        return 1 if problems else 0
    stats = {'ids_renamed': 0, 'files_with_dup_ids': 0, 'tf_fixed': 0, 'errors': [], 'written': set()}
    for key, gp in groups(paths).items():
        process_group(gp, fix, stats)
    print('ملفات: %d · مجموعات: %d%s' % (len(paths), len(groups(paths)), ' — إصلاح' if fix else ' — فحص فقط'))
    print('معرّفات مكررة اترقّمت: %d (في %d ملف -extra)' % (stats['ids_renamed'], stats['files_with_dup_ids']))
    print('أسئلة صح/خطأ اتحوّلت للغة السؤال: %d' % stats['tf_fixed'])
    if fix:
        print('ملفات اتكتبت: %d' % len(stats['written']))
    if stats['errors']:
        print('أخطاء قراءة: %d — %s' % (len(stats['errors']), stats['errors'][:3]))
    return 0


if __name__ == '__main__':
    sys.exit(main())
