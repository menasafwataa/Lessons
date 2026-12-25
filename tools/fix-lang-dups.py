#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""حذف النسخ المكررة عبر اللغات داخل الدرس (نفس النص ونفس معنى الإجابة).

الاستخدام:
  python3 tools/fix-lang-dups.py content/eg --dry
  python3 tools/fix-lang-dups.py content/eg

الحالة: سؤال مكرر مرتين في نفس الدرس — نسخة اختياراتها عربية (صح/غلط) ونسخة
اختياراتها إنجليزي/فرنسي (True/False · vrai/faux). النص واحد والإجابة نفس المعنى،
فدي نسخة زيادة بعد تحويل اللغة.
بنسيب النسخة اللي لغتها هي لغة الدرس الغالبة، ونشيل التانية.
أي بند امتحان مربوط بالسؤال اللي اتشال بيتبدل بسؤال من نفس البنك مش مستخدم.
"""
import copy
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

AR = re.compile(r'[\u0600-\u06FF]')
TASH = re.compile(r'[\u064B-\u0652\u0670\u0640]')
TRUEW = {'true', 'صح', 'صحيح', 'صحيحة', 'correct', 'vrai'}
FALSEW = {'false', 'غلط', 'خطأ', 'خطا', 'incorrect', 'faux'}
SKIP = {'term1.json', 'term2.json', 'index.json', 'past-exams.json', 'lessons-index.json'}


def norm(s):
    t = TASH.sub('', str(s or ''))
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ٱ', 'ا'), ('ى', 'ي'), ('ة', 'ه')):
        t = t.replace(a, b)
    t = re.sub(r'[«»،,:;.!؟?…"\'’‘“”]', ' ', t)
    return re.sub(r'\s+', ' ', t).strip().lower()


def ans_text(q):
    a = q.get('answer')
    if isinstance(a, str) and a.strip():
        return norm(a)
    o = q.get('options') or []
    ci = q.get('correct_index')
    if isinstance(ci, int) and 0 <= ci < len(o):
        return norm(o[ci])
    return ''


def canon(q):
    a = ans_text(q).rstrip('.')
    if a in TRUEW:
        return 'T'
    if a in FALSEW:
        return 'F'
    return a


def script_of(q):
    a = str(q.get('answer') or '') + ' ' + ' '.join(str(x) for x in (q.get('options') or []))
    has_ar = bool(AR.search(a))
    has_lat = bool(re.search(r'[A-Za-z]', a))
    return 'ar' if has_ar and not has_lat else ('lat' if has_lat and not has_ar else 'mixed')


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else 'content/eg'
    dry = '--dry' in sys.argv
    files = [f for f in sorted(glob.glob(os.path.join(root, '**', '*.json'), recursive=True))
             if os.path.basename(f) not in SKIP and not f.endswith('-extra.json')]
    removed = swapped = 0
    for main_path in files:
        docs = [(main_path, json.load(open(main_path, encoding='utf-8')))]
        ep = main_path[:-5] + '-extra.json'
        if os.path.exists(ep):
            docs.append((ep, json.load(open(ep, encoding='utf-8'))))
        bank = [q for _, d in docs for q in (d.get('questions') or []) if isinstance(q, dict)]
        if not bank:
            continue
        # لغة الدرس الغالبة: من نص السؤال
        langs = Counter('ar' if AR.search(str(q.get('question') or '')) else 'lat' for q in bank)
        lesson_lang = 'ar' if langs['ar'] >= langs['lat'] else 'lat'
        groups = defaultdict(list)
        for path, d in docs:
            for q in d.get('questions') or []:
                if isinstance(q, dict):
                    groups[norm(q.get('question'))].append((path, q))
        drop = set()
        for stem, items in groups.items():
            if not stem or len(items) < 2:
                continue
            if len({script_of(q) for _, q in items}) < 2:
                continue
            byans = defaultdict(list)
            for path, q in items:
                byans[canon(q)].append((path, q))
            for c, qs in byans.items():
                if len(qs) < 2 or len({script_of(q) for _, q in qs}) < 2:
                    continue
                keep = [x for x in qs if script_of(x[1]) == lesson_lang] or qs[:1]
                for path, q in qs:
                    if q is keep[0][1]:
                        continue
                    drop.add((path, q.get('id')))
                    print(f'{os.path.basename(main_path)}: بيشيل {q.get("id")} ({script_of(q)}) '
                          f'ويسيب {keep[0][1].get("id")} ({script_of(keep[0][1])})')
        if not drop:
            continue
        # لازم يكون فيه بديل لكل سؤال مربوط بامتحان، وإلا منلمسش الملف
        need = {}
        for path, d in docs:
            used = {it.get('question_id') for ex in (d.get('exams') or []) for it in (ex.get('questions') or [])}
            avail = [q for q in (d.get('questions') or []) if isinstance(q, dict) and q.get('id') not in used]
            for ex in d.get('exams') or []:
                for it in ex.get('questions') or []:
                    qid = it.get('question_id')
                    if qid in {x for _, x in drop}:
                        need.setdefault(path, []).append(qid)
        for path, qids in need.items():
            avail = len([q for q in (dict(docs)[path].get('questions') or [])
                         if isinstance(q, dict) and q.get('id') not in
                         {it.get('question_id') for ex in (dict(docs)[path].get('exams') or []) for it in (ex.get('questions') or [])}])
            if avail < len(qids):
                for qid in qids:
                    drop = {x for x in drop if x[1] != qid}
                print(f'{os.path.basename(main_path)}: متخطي {qids} — مفيش بديل كفاية في الامتحانات')
        dropped_ids = {qid for _, qid in drop}
        removed += len(dropped_ids)
        if not drop or dry:
            continue
        for path, d in docs:
            qs = d.get('questions') or []
            keep = [q for q in qs if (path, q.get('id')) not in drop]
            if len(keep) != len(qs):
                d['questions'] = keep
                if 'question_count' in d:
                    d['question_count'] = len(keep)
        for path, d in docs:
            b = [q for q in (d.get('questions') or []) if isinstance(q, dict)]
            used = {it.get('question_id') for ex in (d.get('exams') or []) for it in (ex.get('questions') or [])}
            pool = [q for q in b if q.get('id') not in used]
            for ex in d.get('exams') or []:
                for it in ex.get('questions') or []:
                    if it.get('question_id') in dropped_ids:
                        if not pool:
                            raise SystemExit('مفيش بديل لـ ' + str(it.get('question_id')))
                        rep = pool.pop(0)
                        it['question_id'] = rep.get('id')
                        it['question'] = copy.deepcopy(rep)
                        swapped += 1
        for path, d in docs:
            with open(path, 'w', encoding='utf-8') as fh:
                fh.write(json.dumps(d, ensure_ascii=False, indent=1))
    print(f'اتشال: {removed} · اتبدل في الامتحانات: {swapped}' + ('  (تجربة)' if dry else ''))


if __name__ == '__main__':
    main()
