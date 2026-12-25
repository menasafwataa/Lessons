#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""حذف النسخ المكررة المتبقية (نفس النص + نفس الاختيارات + نفس الإجابة) عبر ملفَي الدرس.

الاستخدام:
  python3 tools/fix-residual-dups.py content/eg/p4/science-en/term1 --dry
  python3 tools/fix-residual-dups.py content/eg/p4/science-en/term1

- بيدوّر في (الملف الأساسي + -extra) بنفس مفتاح verify.py بالظبط
  (نص + اختيارات مرتّبة + إجابة + صورة)، فبيمسك الفروق اللي مش غير علامات ترقيم.
- بيسيب أنسب نسخة (اللي لها type، وبعدين اللي لها شرح أطول) ويشيل الباقي.
- أي سؤال اتشال ومربوط ببند امتحان: البند بيتبدل بسؤال من نفس البنك
  مش مستخدم في أي امتحان، والامتحان بيفضل ١٠ أسئلة × ١٠ درجات.
"""
import copy
import glob
import hashlib
import json
import os
import re
import sys

TASH = re.compile(r'[\u064B-\u0652\u0670\u0640]')


def norm(s):
    t = TASH.sub('', str(s or ''))
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ٱ', 'ا'), ('ى', 'ي'), ('ة', 'ه')):
        t = t.replace(a, b)
    t = re.sub(r'[«»،,:;.!؟?…"\'’‘“”]', ' ', t)
    t = re.sub(r'(?<=\d),(?=\d{3}\b)', '', t)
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


def key(q):
    o = tuple(sorted(norm(str(x)) for x in (q.get('options') or [])))
    return hashlib.sha1((norm(q.get('question', '')) + '\x1f' + '\u001e'.join(o) + '\x1f'
                         + ans_text(q) + '\x1f' + str(q.get('image') or '')).encode()).hexdigest()


def score(q):
    """أعلى = نسخة أفضل نسيبها."""
    s = 0
    if q.get('type'):
        s += 100
    if q.get('explanation'):
        s += 10 + min(20, len(str(q.get('explanation'))) // 40)
    if q.get('wrong_options'):
        s += 5
    if q.get('question_id'):
        s += 1
    return s


def load_pair(base):
    docs = []
    main = base + '.json'
    if os.path.exists(main):
        docs.append((main, json.load(open(main, encoding='utf-8'))))
    extra = base + '-extra.json'
    if os.path.exists(extra):
        docs.append((extra, json.load(open(extra, encoding='utf-8'))))
    return docs


def write(path, d):
    with open(path, 'w', encoding='utf-8') as fh:
        fh.write(json.dumps(d, ensure_ascii=False, indent=1))


def main():
    folder = sys.argv[1]
    dry = '--dry' in sys.argv
    files = sorted(f for f in glob.glob(os.path.join(folder, '*.json'))
                   if not f.endswith(('-extra.json', 'term1.json', 'term2.json',
                                      'index.json', 'past-exams.json')))
    removed_total = swapped_total = 0
    for main_path in files:
        base = main_path[:-5]
        docs = load_pair(base)
        if not docs:
            continue
        groups = {}
        for path, d in docs:
            for idx, q in enumerate(d.get('questions') or []):
                if isinstance(q, dict):
                    groups.setdefault(key(q), []).append((path, idx, q))
        drop = set()
        for k, items in groups.items():
            if len(items) < 2:
                continue
            items.sort(key=lambda t: (-score(t[2]), t[0] != main_path))
            for path, idx, q in items[1:]:
                drop.add((path, q.get('id')))
        if not drop:
            continue
        # لو سؤال مربوط بامتحان ومفيش بديل متاح، بنسيبه (التكرار أهون من امتحان مكسور)
        dropped_ids = {qid for _, qid in drop}
        for path, d in docs:
            used = {it.get('question_id') for ex in (d.get('exams') or []) for it in (ex.get('questions') or [])}
            avail = len([q for q in (d.get('questions') or [])
                         if isinstance(q, dict) and q.get('id') not in used and (path, q.get('id')) not in drop])
            for ex in d.get('exams') or []:
                for it in (ex.get('questions') or []):
                    qid = it.get('question_id')
                    if qid in dropped_ids and avail <= 0:
                        drop = {x for x in drop if x[1] != qid}
                        dropped_ids.discard(qid)
                        print('   متخطي', qid, '— مفيش بديل في الامتحانات')
        if not drop:
            continue
        removed_total += len(dropped_ids)
        print(f'{os.path.basename(base)}: بيشيل {len(dropped_ids)} — {sorted(dropped_ids)}')
        if dry:
            continue
        for path, d in docs:
            qs = d.get('questions') or []
            keep = [q for q in qs if (path, q.get('id')) not in drop]
            if len(keep) != len(qs):
                d['questions'] = keep
                if 'question_count' in d:
                    d['question_count'] = len(keep)
        # بدائل في الامتحانات
        for path, d in docs:
            bank = [q for q in (d.get('questions') or []) if isinstance(q, dict)]
            used = set()
            for ex in d.get('exams') or []:
                for it in ex.get('questions') or []:
                    used.add(it.get('question_id'))
            pool = [q for q in bank if q.get('id') not in used]
            for ex in d.get('exams') or []:
                for it in ex.get('questions') or []:
                    if it.get('question_id') in dropped_ids:
                        if not pool:
                            raise SystemExit('مفيش بديل متاح لـ ' + str(it.get('question_id')))
                        rep = pool.pop(0)
                        it['question_id'] = rep.get('id')
                        it['question'] = copy.deepcopy(rep)
                        swapped_total += 1
                        print('   بديل في', ex.get('id'), '→', rep.get('id'))
        for path, d in docs:
            write(path, d)
    print(f'إجمالي اللي اتشال: {removed_total} · اتبدلوا في الامتحانات: {swapped_total}'
          + ('  (تجربة بدون كتابة)' if dry else ''))


if __name__ == '__main__':
    main()
