#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فحص وإصلاح مراجع الأسئلة المعلّقة في الامتحانات.

الاستخدام:
  python3 tools/fix-exam-refs.py content/eg/p1/arabic/term1            # فحص بس
  python3 tools/fix-exam-refs.py content/eg/p1/arabic/term1 --fix      # إصلاح

المشكلة: امتحان بيشاور على question_id مش موجود في بنك الدرس (ولا في ملف -extra
التابع له). التطبيق بيلاقي سؤال ناقص في الامتحان.

الحل: السؤال المعلّق بيتستبدل بسؤال من نفس البنك (الملف الأساسي أو ملف الإضافي
التابع له) مش مستخدم في أي امتحان، وبنحافظ على الدرجة. لو مفيش بديل متاح،
بيتبلّغ عنه ومش بيتغيّر حاجة.

الفحص بيتأكد كمان إن كل امتحان ١٠ أسئلة × ١٠ درجات = ١٠٠ بعد الإصلاح.
"""
import copy
import glob
import json
import os
import sys
from collections import defaultdict


def load(path):
    with open(path, encoding='utf-8') as fh:
        raw = fh.read()
    return json.loads(raw), raw


def sibling(path):
    b = os.path.basename(path)
    if b.endswith('-extra.json'):
        return os.path.join(os.path.dirname(path), b[:-len('-extra.json')] + '.json')
    return os.path.join(os.path.dirname(path), b[:-5] + '-extra.json')


def groups(paths):
    """بيجمّع الملف الأساسي وملف الإضافي في مجموعة واحدة.

    المفتاح = المسار الكامل من غير امتداد .json ومن غير لاحقة -extra.
    مهم: مش اسم الملف لوحده — أسماء الدروس بتتكرر بين الصفوف والمواد
    (u1-l1 موجودة في عربي أولى ابتدائي وعلوم سادسة إلخ)، ولو اتجمّعوا مع بعض
    بيحصل خلط بين بنوك مختلفة ويطلع نتائج غلط.
    """
    out = defaultdict(list)
    for p in paths:
        full = os.path.abspath(p)
        key = full[:-5]
        if key.endswith('-extra'):
            key = key[:-6]
        out[key].append(p)
    return out


def collect(roots):
    paths = []
    for r in roots:
        if os.path.isdir(r):
            for dp, _d, fs in os.walk(r):
                for f in fs:
                    if f.endswith('.json') and f not in ('term1.json', 'index.json', 'past-exams.json'):
                        paths.append(os.path.join(dp, f))
        elif os.path.isfile(r):
            paths.append(r)
    return sorted(paths)


def process(group_paths, fix, report):
    docs = {}
    raws = {}
    ids = set()
    for p in group_paths:
        try:
            d, raw = load(p)
        except Exception as e:
            report['errors'].append((p, str(e)[:60]))
            continue
        if not isinstance(d, dict):
            continue
        docs[p] = d
        raws[p] = raw
        for q in d.get('questions') or []:
            if isinstance(q, dict) and q.get('id'):
                ids.add(q['id'])

    used = set()
    for p, d in docs.items():
        for ex in d.get('exams') or []:
            for it in ex.get('questions') or []:
                used.add(it.get('question_id'))

    dangling = []
    for p, d in docs.items():
        for ex in d.get('exams') or []:
            for it in ex.get('questions') or []:
                qid = it.get('question_id')
                if qid not in ids:
                    dangling.append((p, ex.get('id'), it, qid))

    if not dangling:
        return False

    report['files'] = report.get('files', 0)
    for p, exid, it, qid in dangling:
        report['dangling'] += 1
        if not fix:
            report['list'].append((p, exid, qid))
            continue
        # ١) لو الامتحان شايل نسخة كاملة من السؤال، نرجّعه للبنك بنفس المعرّف
        #    (أفضل من الاستبدال: مفيش سؤال بيضيع ومفيش امتحان بيتغيّر).
        qcopy = it.get('question') or {}
        if (isinstance(qcopy.get('options'), list) and len(qcopy['options']) >= 2
                and isinstance(qcopy.get('correct_index'), int)):
            restored = copy.deepcopy(qcopy)
            restored['id'] = qid
            dup = False
            for d in docs.values():
                for q in d.get('questions') or []:
                    if q.get('id') == qid:
                        dup = True
                    elif (q.get('question') == restored.get('question')
                          and (q.get('options') or []) == (restored.get('options') or [])):
                        dup = True
            if not dup:
                docs[p].setdefault('questions', []).append(restored)
                ids.add(qid)
                report['restored'] = report.get('restored', 0) + 1
                report['list'].append((p, exid, qid + ' (ات رجّع للبنك من نسخة الامتحان)'.replace('ات رجّع', 'اترجّع')))
                continue
        pool = []
        for src, d in docs.items():
            for q in d.get('questions') or []:
                if q['id'] not in used:
                    pool.append(q)
        pick = None
        for cand in pool:
            if cand.get('difficulty') == (it.get('question') or {}).get('difficulty'):
                pick = cand
                break
        if pick is None and pool:
            pick = pool[0]
        if pick is None:
            report['unfixed'].append((p, exid, qid))
            continue
        used.add(pick['id'])
        it['question_id'] = pick['id']
        it['question'] = copy.deepcopy(pick)
        report['fixed'] += 1
        report['list'].append((p, exid, qid + ' → ' + pick['id']))

    if fix:
        for p, d in docs.items():
            if p not in raws:
                continue
            out = json.dumps(d, ensure_ascii=False, indent=1)
            with open(p, 'w', encoding='utf-8') as fh:
                fh.write(out + ('\n' if raws[p].endswith('\n') else ''))
            report['written'].add(p)
    return True


def verify(paths):
    problems = []
    for key, group_paths in groups(paths).items():
        ids = set()
        docs = []
        for p in group_paths:
            try:
                d, _ = load(p)
            except Exception as e:
                problems.append((p, 'json: %s' % e))
                continue
            if not isinstance(d, dict):
                continue
            docs.append((p, d))
            for q in d.get('questions') or []:
                if isinstance(q, dict) and q.get('id'):
                    ids.add(q['id'])
        seen = set()
        for p, d in docs:
            for ex in d.get('exams') or []:
                items = ex.get('questions') or []
                tot = sum(i.get('score') or 0 for i in items)
                if len(items) != 10 or tot != 100:
                    problems.append((p, 'امتحان %s: %d أسئلة، مجموع %d' % (ex.get('id'), len(items), tot)))
                for it in items:
                    qid = it.get('question_id')
                    if qid not in ids:
                        problems.append((p, 'مرجع معلّق: %s في %s' % (qid, ex.get('id'))))
                    if qid in seen:
                        problems.append((p, 'سؤال متكرر بين امتحانين: %s' % qid))
                    seen.add(qid)
    return problems


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    fix = '--fix' in sys.argv
    paths = collect(args or ['content'])
    if '--verify' in sys.argv:
        problems = verify(paths)
        print('فحص %d ملف — مشاكل: %d%s'
              % (len(paths), len(problems), (' (أول %d سطر بس)' % min(40, len(problems))) if len(problems) > 40 else ''))
        for p, msg in problems[:40]:
            print('  %s: %s' % (p, msg))
        return 1 if problems else 0
    report = {'dangling': 0, 'fixed': 0, 'restored': 0, 'list': [], 'unfixed': [], 'errors': [], 'written': set()}
    for key, group_paths in groups(paths).items():
        process(group_paths, fix, report)
    print('ملفات: %d · مجموعات دروس: %d%s' % (len(paths), len(groups(paths)), ' — إصلاح' if fix else ' — فحص فقط'))
    print('(المجموعة = ملف الدرس + ملف -extra في نفس المجلد — مش بالاسم لوحده)')
    print('مراجع معلّقة: %d' % report['dangling'])
    for p, exid, info in report['list'][:40]:
        print('  %s: %s — %s' % (p, exid, info))
    if fix:
        print('اترجّع للبنك: %d · اتبدل: %d · فشل (مفيش بديل): %d · ملفات اتكتبت: %d'
              % (report.get('restored', 0), report['fixed'], len(report['unfixed']), len(report['written'])))
        for row in report['unfixed'][:20]:
            print('  فشل: %s' % (row,))
    if report['errors']:
        print('أخطاء قراءة: %s' % report['errors'][:5])
    return 0


if __name__ == '__main__':
    sys.exit(main())
