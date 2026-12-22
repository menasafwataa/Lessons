#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تزويد الدرس بامتحانات من بنك أسئلته نفسه، من غير أي سؤال جديد.

ما بيولّدش أي سؤال جديد: كل امتحان ١٠ أسئلة × ١٠ درجات = ١٠٠ من أسئلة الدرس الموجودة،
وكل سؤال بيدخل امتحان واحد بس. سقف الامتحانات = الأسئلة ÷ ١٠ (وبحد أقصى --min-exams)،
فمستحيل يتكرر سؤال عشان نوصل لرقم. قبل أي كتابة الأداة بتفحص التكرار بنفسها وترفض
الكتابة لو لقت سؤال في امتحانين أو امتحان مش ١٠ أسئلة.

  python3 tools/topup-exams.py --all            كل المواد
  python3 tools/topup-exams.py --subject content/eg/p1/math
  python3 tools/topup-exams.py --subject content/eg/p1/math --dry
"""
import argparse
import glob
import json
import os
import random
import sys

LEVEL_LABELS = {1: 'سهل جدًا', 2: 'سهل', 3: 'متوسط', 4: 'صعب', 5: 'صعب جدًا'}
EXAM_LEVELS = [
    ('سهل جدًا', 50, 10), ('سهل', 55, 10), ('متوسط', 60, 15), ('صعب', 65, 15),
    ('صعب جدًا', 70, 20), ('مراجعة مختلطة', 65, 20), ('الاختبار النهائي', 75, 25),
]


def qkind(q):
    """نوع السؤال زي ما الموقع بيعرضه — عشان كل امتحان ياخد تشكيلة من كل الأنواع."""
    opts = q.get('options') if isinstance(q.get('options'), list) else []
    ans = q.get('answers')
    has_fill = ((isinstance(ans, list) and any(str(a or '').strip() for a in ans))
                or (isinstance(ans, str) and bool(ans.strip())))
    t = str(q.get('type') or '').strip().lower()
    if t in ('tf', 'true_false', 'صح وخطأ', 'صح/خطأ'):
        return 'tf'
    if t in ('fill', 'blank', 'complete', 'fill_blank', 'إكمال'):
        return 'fill'
    if t in ('open', 'essay', 'written', 'سؤال مقالي'):
        return 'open'
    if has_fill and not opts:
        return 'fill'
    if len(opts) >= 3 and isinstance(q.get('correct_index'), int):
        return 'mcq'
    return 'open' if not opts else 'mcq'


def mixed_order(questions):
    """ترتيب بيخلط الأنواع بالتبادل، فكل شريحة من القائمة فيها اختيار وصح/خطأ وإكمال ومقالي."""
    groups = {}
    for q in questions:
        groups.setdefault(qkind(q), []).append(q)
    order = ['mcq', 'tf', 'fill', 'open']
    out = []
    i = 0
    while True:
        added = False
        for k in order:
            g = groups.get(k) or []
            if i < len(g):
                out.append(g[i])
                added = True
        if not added:
            break
        i += 1
    return out


def used_question_ids(exams):
    used = set()
    for e in exams or []:
        for it in e.get('questions') or []:
            qid = it.get('question_id')
            if qid:
                used.add(qid)
    return used


def validate_exams(lesson_id, new_exams, all_exams, questions):
    """فحص التكرار والسلامة قبل أي كتابة: بيرجّع قائمة مشاكل، وفاضية معناها سليم.

    التكرار بيتفحص على كل امتحانات الملف (القديمة والجديدة)، لكن مطابقة الإجابة
    بتتفحص على الامتحانات الجديدة بس — الامتحانات القديمة ممكن تكون اختياراتها متبعترة.
    """
    problems = []
    bank = {q.get('id'): q for q in questions or []}
    seen = {}
    for e in all_exams or []:
        for it in e.get('questions') or []:
            qid = it.get('question_id')
            if qid:
                if qid in seen:
                    problems.append('%s %s: سؤال مكرر بين امتحانين %s' % (lesson_id, e.get('id'), qid))
                seen[qid] = e.get('id')
    for e in new_exams or []:
        items = e.get('questions') or []
        if len(items) != 10:
            problems.append('%s %s: عدد أسئلة الامتحان %d بدل ١٠' % (lesson_id, e.get('id'), len(items)))
        local = set()
        total = 0
        for it in items:
            qid = it.get('question_id')
            total += it.get('score') or 0
            if qid in local:
                problems.append('%s %s: سؤال مكرر جوه الامتحان %s' % (lesson_id, e.get('id'), qid))
            local.add(qid)
            src = bank.get(qid)
            if src is None:
                problems.append('%s %s: سؤال مش في بنك الدرس %s' % (lesson_id, e.get('id'), qid))
                continue
            emb = it.get('question') or {}
            for field in ('answer', 'correct_index'):
                if field in src and emb.get(field) != src.get(field):
                    problems.append('%s %s: %s مش مطابق لبنك الدرس في %s' % (lesson_id, e.get('id'), field, qid))
        if total != 100:
            problems.append('%s %s: مجموع الدرجات %d بدل ١٠٠' % (lesson_id, e.get('id'), total))
    return problems


def build_exams(lesson, lesson_id, need):
    exams = lesson.get('exams') or []
    questions = lesson.get('questions') or []
    if need <= 0 or len(questions) < 10:
        return []
    # مجموعة used_ids واحدة على مستوى الملف: كل سؤال بيدخل امتحان واحد بس،
    # والسؤال اللي دخل امتحان موجود أصلاً مش بنستخدمه تاني.
    used_ids_q = used_question_ids(exams)
    pool = [q for q in questions if q.get('id') not in used_ids_q]
    need = min(need, len(pool) // 10)
    if need <= 0:
        return []
    # ترتيب عشوائي ببذرة ثابتة من اسم الدرس: نفس النتيجة كل تشغيل، وتشكيلة تلف على الأنواع
    rng = random.Random(str(lesson_id))
    groups = {}
    for q in pool:
        groups.setdefault(qkind(q), []).append(q)
    for g in groups.values():
        rng.shuffle(g)
    out = []
    used_ids = {e.get('id') for e in exams}
    base = max([e.get('level') or 0 for e in exams] or [0])
    for k in range(need):
        level = base + k + 1
        if level <= len(EXAM_LEVELS):
            label, pass_pct, minutes = EXAM_LEVELS[level - 1]
        else:
            label, pass_pct, minutes = ('تدريب إضافي %s' % str(level - len(EXAM_LEVELS)).translate(str.maketrans('0123456789', '٠١٢٣٤٥٦٧٨٩')), 60, 15)
        # كل امتحان بياخد من كل نوع بالتبادل لحد ١٠، والأسئلة بتتشال من المجموعة
        # فمستحيل يتكرر سؤال في امتحانين في نفس الملف.
        pick = []
        while len(pick) < 10:
            progressed = False
            for kind in ('mcq', 'tf', 'fill', 'open'):
                if len(pick) >= 10:
                    break
                g = groups.get(kind) or []
                if g:
                    pick.append(g.pop(0))
                    used_ids_q.add(pick[-1].get('id'))
                    progressed = True
            if not progressed:
                break
        if len(pick) < 10:
            break
        n = level
        while '%s-exam-%d' % (lesson_id, n) in used_ids:
            n += 1
        new_id = '%s-exam-%d' % (lesson_id, n)
        used_ids.add(new_id)
        out.append({
            'id': new_id,
            'order': level, 'title': 'امتحان المستوى %d — %s' % (level, label),
            'level': level, 'level_label': label, 'total_score': 100,
            'pass_percentage': pass_pct, 'pass_score': pass_pct, 'duration_minutes': minutes,
            'questions': [{'question_id': q['id'], 'score': 10, 'question': json.loads(json.dumps(q))}
                          for q in pick[:10]],
        })
    return out


def effective_exams(path, d):
    n = len(d.get('exams') or [])
    extra = path.replace('.json', '-extra.json')
    if os.path.exists(extra):
        try:
            n += len(json.load(open(extra, encoding='utf-8')).get('exams') or [])
        except Exception:
            pass
    return n


def levels_for(exams):
    return [{
        'level': e.get('level'), 'label': e.get('level_label') or '',
        'pass_score': e.get('pass_score'), 'total_score': e.get('total_score'),
        'pass_percentage': e.get('pass_percentage'), 'minutes': e.get('duration_minutes'),
        'count': len(e.get('questions') or []),
    } for e in exams]


def process_subject(term_path, min_exams=10, dry=False):
    term = json.load(open(term_path, encoding='utf-8'))
    added = 0
    touched = 0
    refused = []
    for u in term.get('term', {}).get('units', []):
        for l in u.get('lessons', []):
            if not l.get('content_ready') or not l.get('file'):
                continue
            path = os.path.join('content', l['file'])
            if not os.path.exists(path):
                continue
            d = json.load(open(path, encoding='utf-8'))
            # عدد امتحانات ملف الدرس نفسه — نفس اللي بوابة الشكل بتعدّه (امتحان -extra ملف تاني)
            have = len(d.get('exams') or [])
            # سقف الامتحانات = الأسئلة ÷ ١٠ (وبحد أقصى min_exams) — مش رقم ثابت يفرض تكرار
            cap = min(min_exams, len(d.get('questions') or []) // 10)
            need = cap - have
            if need <= 0:
                continue
            new = build_exams(d, d.get('id') or l['id'], need)
            if not new:
                continue
            merged = (d.get('exams') or []) + new
            problems = validate_exams(d.get('id') or l['id'], new, merged, d.get('questions') or [])
            if problems:
                # مفيش كتابة لو فيه تكرار أو امتحان ناقص — الأداة ترفض بدل ما تلوّث الملف
                print('مرفوض: %s' % path)
                for pr in problems[:5]:
                    print('  - %s' % pr)
                refused.append(path)
                continue
            touched += 1
            added += len(new)
            if not dry:
                d['exams'] = (d.get('exams') or []) + new
                d['exam_count'] = len(d['exams'])
                with open(path, 'w', encoding='utf-8') as f:
                    json.dump(d, f, ensure_ascii=False, indent=1)
                    f.write('\n')
                l['exam_count'] = len(d['exams'])
                l['levels'] = levels_for(d['exams'])
    if touched and not dry:
        with open(term_path, 'w', encoding='utf-8') as f:
            json.dump(term, f, ensure_ascii=False, indent=1)
            f.write('\n')
    return {'term': term_path, 'lessons': touched, 'exams': added, 'refused': refused}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--subject')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--min-exams', type=int, default=10)
    a = ap.parse_args()
    terms = []
    if a.all:
        terms = sorted(glob.glob('content/eg/*/*/term*.json'))
    elif a.subject:
        terms = sorted(glob.glob(a.subject.rstrip('/') + '/term*.json'))
    if not terms:
        print('مفيش ملفات ترم')
        return 1
    tot_l = tot_e = 0
    tot_r = 0
    for t in terms:
        r = process_subject(t, a.min_exams, a.dry)
        tot_l += r['lessons']
        tot_e += r['exams']
        tot_r += len(r.get('refused') or [])
        if r['lessons'] or r.get('refused'):
            print('%-45s lessons=%3d exams=+%d refused=%d' % (t, r['lessons'], r['exams'], len(r.get('refused') or [])))
    print('--- total lessons=%d exams=+%d refused=%d' % (tot_l, tot_e, tot_r))
    return 1 if tot_r else 0


if __name__ == '__main__':
    sys.exit(main())
