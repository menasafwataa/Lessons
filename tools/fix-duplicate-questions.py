#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""حذف الأسئلة المكررة والمتضاربة من بنوك الدروس، مع إصلاح الامتحانات.

الاستخدام:
  python3 tools/fix-duplicate-questions.py content/eg/p1/arabic/term1 --dry
  python3 tools/fix-duplicate-questions.py content/eg/p1/arabic/term1

نوعان بيتشالوا:

١) «متضارب»: نفس نص السؤال ونفس الاختيارات، وإجابات صح مختلفة.
   السؤال نفسه مش قابل للإجابة (مثال: «بماذا ننطق (ت)؟» والاختيارات حركات،
   وفي نفس الدرس ٤ نسخ بـ٤ إجابات مختلفة). بيتشال **كله** — مش نسيب واحدة،
   لأن مفيش طريقة نعرف بيها مين الصح.

٢) «مكرر نوع١»: نفس النص + نفس الاختيارات + نفس الإجابة.
   بنسيب أنسب نسخة (أكتر تفسيرات، أطول شرح، فيها type) ونشيل الباقي.

الامتحانات: أي سؤال اتشال ومربوط بامتحان بيتستبدل بسؤال من نفس البنك
مش مستخدم في أي امتحان، وبنحافظ على الدرجة (١٠) وعدد الأسئلة (١٠ × ١٠ = ١٠٠).

بعد الحذف بيتحقق من: الحدود الدنيا (اختيار ≥ ٢٤ · صح/خطأ ≥ ١٢ · إكمال ≥ ١٢ · مقالي ≥ ٨)،
وكل امتحان ١٠ أسئلة × ١٠ درجات، ومفيش سؤال مشترك بين امتحانين، وكل سؤال امتحان موجود في البنك.
"""
import copy
import glob
import json
import os
import re
import sys
import unicodedata
from collections import defaultdict

SKIP = {'term1.json', 'index.json', 'past-exams.json'}
OPEN_TYPES = {'open', 'essay', 'written', 'سؤال مقالي', 'مقالي'}
TF_TYPES = {'tf', 'true_false', 'صح وخطأ', 'صح/خطأ', 'صح وغلط'}
FILL_TYPES = {'fill', 'blank', 'complete', 'fill_blank', 'إكمال', 'اكمال'}


def norm(t):
    t = unicodedata.normalize('NFKC', str(t or ''))
    t = re.sub(r'[\u064B-\u0652\u0670\u0640]', '', t)
    t = re.sub(r'[أإآٱ]', 'ا', t).replace('ى', 'ي').replace('ة', 'ه')
    return re.sub(r'\s+', ' ', t).strip()


def kind(q):
    t = str(q.get('type') or '').strip().lower()
    if t in OPEN_TYPES:
        return 'open'
    if t in TF_TYPES:
        return 'tf'
    if t in FILL_TYPES:
        return 'fill'
    opts = q.get('options') or []
    if len(opts) >= 3 and isinstance(q.get('correct_index'), int):
        return 'mcq'
    if isinstance(q.get('correct_index'), int) and len(opts) == 2:
        return 'tf'
    return 'open'


def key_of(q):
    opts = q.get('options') or []
    return (norm(q.get('question')), tuple(sorted(norm(o) for o in opts)))


def richness(q):
    return (len(q.get('wrong_options') or []), len(q.get('explanation') or ''), 1 if q.get('type') else 0)


def process(path, dry, report):
    with open(path, encoding='utf-8') as fh:
        raw = fh.read()
    doc = json.loads(raw)
    qs = doc.get('questions') or []
    if not qs:
        return False

    groups = defaultdict(list)
    for q in qs:
        if isinstance(q, dict) and (q.get('options') or []):
            groups[key_of(q)].append(q)

    drop = set()
    for key, items in groups.items():
        if len(items) < 2:
            continue
        cis = {q.get('correct_index') for q in items}
        if len(cis) > 1:
            for q in items:
                drop.add(q['id'])
            report['contradictory'] += 1
            report['dropped'] += len(items)
            report['dropped_contra'] += len(items)
        else:
            keep = sorted(items, key=richness, reverse=True)[0]
            for q in items:
                if q is keep:
                    continue
                drop.add(q['id'])
                report['duplicate'] += 1
                report['dropped'] += 1

    if not drop:
        return False

    kept = [q for q in qs if q.get('id') not in drop]

    # ١) تقليم الامتحانات الأول: عدد الأسئلة بعد الحذف بيحدد أقصى عدد امتحانات
    #    (min(10, عدد الأسئلة // 10))، وإلا هيبقى فيه سؤال مشترك أو أسئلة ناقصة.
    allowed = min(10, len(kept) // 10)
    exams = doc.get('exams') or []
    if len(exams) > allowed:
        report['exams_dropped'] += len(exams) - allowed
        for ex in exams[allowed:]:
            report['levels_lost'].append((path, ex.get('id'), ex.get('level') or ex.get('order')))
        doc['exams'] = exams[:allowed]

    # ٢) بعد التقليم: نستبدل أي سؤال اتشال ولسه مربوط بامتحان بسؤال من البنك مش مستخدم
    used = set()
    for ex in doc.get('exams') or []:
        for it in ex.get('questions') or []:
            used.add(it.get('question_id'))
    spare = [q for q in kept if q['id'] not in used]
    replaced = 0
    for ex in doc.get('exams') or []:
        for it in ex.get('questions') or []:
            if it.get('question_id') not in drop:
                continue
            pick = None
            for cand in spare:
                if cand['id'] in used:
                    continue
                if cand.get('difficulty') == (it.get('question') or {}).get('difficulty'):
                    pick = cand
                    break
            if pick is None:
                for cand in spare:
                    if cand['id'] not in used:
                        pick = cand
                        break
            if pick is None:
                report['unreplaced'] += 1
                continue
            used.add(pick['id'])
            it['question_id'] = pick['id']
            it['question'] = copy.deepcopy(pick)
            replaced += 1

    doc['questions'] = kept
    report['replaced'] += replaced
    report['files'] += 1
    report['lessons'].append((path, len(qs), len(kept)))

    # تحقق سريع
    ids = {q['id'] for q in kept}
    for ex in doc.get('exams') or []:
        tot = sum(it.get('score') or 0 for it in ex.get('questions') or [])
        if len(ex.get('questions') or []) != 10 or tot != 100:
            report['exam_shape'].append((path, ex.get('id'), len(ex.get('questions') or []), tot))
        for it in ex.get('questions') or []:
            if it.get('question_id') not in ids:
                report['exam_missing'].append((path, it.get('question_id')))
    counts = defaultdict(int)
    for q in kept:
        counts[kind(q)] += 1
    if counts['mcq'] < 24 or counts['tf'] < 12 or counts['fill'] < 12 or counts['open'] < 8:
        report['floors'].append((path, dict(counts)))

    if not dry:
        out = json.dumps(doc, ensure_ascii=False, indent=1)
        with open(path, 'w', encoding='utf-8') as fh:
            fh.write(out + ('\n' if raw.endswith('\n') else ''))
    return True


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


def verify(paths):
    """فحص مستقل للملفات كما هي على القرص."""
    problems = []
    for path in paths:
        try:
            doc = json.load(open(path, encoding='utf-8'))
        except Exception as e:
            problems.append((path, 'json: %s' % e))
            continue
        qs = doc.get('questions') or []
        if not qs:
            continue
        counts = defaultdict(int)
        for q in qs:
            counts[kind(q)] += 1
        is_extra = os.path.basename(path).endswith('-extra.json')
        if not is_extra and (counts['mcq'] < 24 or counts['tf'] < 12 or counts['fill'] < 12 or counts['open'] < 8):
            problems.append((path, 'حدود دنيا: %s' % dict(counts)))
        ids = {q['id'] for q in qs}
        groups = defaultdict(list)
        for q in qs:
            if q.get('options'):
                groups[key_of(q)].append(q)
        for key, items in groups.items():
            if len(items) > 1:
                cis = {q.get('correct_index') for q in items}
                problems.append((path, 'تكرار %s: %s' % ('متضارب' if len(cis) > 1 else 'نوع١', [q['id'] for q in items])))
        seen = set()
        exams = doc.get('exams') or []
        allowed = min(10, len(qs) // 10)
        if len(exams) > allowed:
            problems.append((path, 'عدد امتحانات %d > المسموح %d' % (len(exams), allowed)))
        for ex in exams:
            items = ex.get('questions') or []
            tot = sum(it.get('score') or 0 for it in items)
            if len(items) != 10 or tot != 100:
                problems.append((path, 'امتحان %s: %d أسئلة، مجموع %d' % (ex.get('id'), len(items), tot)))
            for it in items:
                qid = it.get('question_id')
                if qid not in ids:
                    problems.append((path, 'سؤال مش في البنك: %s' % qid))
                if qid in seen:
                    problems.append((path, 'سؤال متكرر بين امتحانات: %s' % qid))
                seen.add(qid)
    return problems


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry' in sys.argv
    paths = collect(args or ['content/eg/p1/arabic/term1'])
    if '--verify' in sys.argv:
        problems = verify(paths)
        print('فحص %d ملف — مشاكل: %d' % (len(paths), len(problems)))
        for p_, msg in problems[:40]:
            print('  %s: %s' % (p_.replace('content/', ''), msg))
        return 1 if problems else 0
    report = {'contradictory': 0, 'duplicate': 0, 'dropped': 0, 'dropped_contra': 0,
              'replaced': 0, 'unreplaced': 0, 'files': 0, 'lessons': [],
              'exam_shape': [], 'exam_missing': [], 'floors': [],
              'exams_dropped': 0, 'levels_lost': []}
    for p in paths:
        try:
            process(p, dry, report)
        except Exception as e:
            print('خطأ في %s: %s' % (p, e))
    print('ملفات: %d · اتغير فيهم: %d%s' % (len(paths), report['files'], ' — تجربة بدون كتابة' if dry else ''))
    print('مجموعات متضاربة (اتشالت كلها): %d · أسئلة اتشالت بسببها: %d' % (report['contradictory'], report['dropped_contra']))
    print('نسخ مكررة نوع١ (اتشال الزايد): %d' % report['duplicate'])
    print('إجمالي الأسئلة اللي اتشالت: %d · اتبدلوا في الامتحانات: %d%s'
          % (report['dropped'], report['replaced'], (' · فشل استبدال: %d' % report['unreplaced']) if report['unreplaced'] else ''))
    if report['lessons']:
        print('\nالدروس اللي نقصت:')
        for path, before, after in report['lessons']:
            print('  %s: %d ← %d (−%d)' % (path.replace('content/', ''), before, after, before - after))
    if report['exams_dropped']:
        print('\nامتحانات اتشالت (عدد الأسئلة بعد الحذف مش كفاية لعددها): %d' % report['exams_dropped'])
        for path, exid, lvl in report['levels_lost']:
            print('  %s: %s (مستوى %s)' % (path.replace('content/', ''), exid, lvl))
    if report['floors']:
        print('\nتحذير — دروس نزلت تحت الحد الأدنى:')
        for path, c in report['floors']:
            print('  %s: %s' % (path, c))
    if report['exam_shape']:
        print('\nتحذير — امتحانات شكلها اتكسر:')
        for row in report['exam_shape']:
            print('  %s' % (row,))
    if report['exam_missing']:
        print('\nتحذير — أسئلة امتحانات مش في البنك: %s' % (report['exam_missing'][:8],))
    if not report['floors'] and not report['exam_shape'] and not report['exam_missing']:
        print('\nالتحقق: كل الدروس فوق الحدود الدنيا · كل امتحان ١٠ × ١٠ = ١٠٠ · كل أسئلة الامتحانات في البنك.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
