#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""تصليح عيوب بنية الامتحانات (بدون أي تغيير في نص أي سؤال).

بيصلّح ٣ عيوب:
  1. معرّفات امتحانات مكررة داخل الدرس  → id = <lesson>-exam-<level>
  2. مستويات مكررة أو صفر (امتحانين بنفس رقم المستوى) → ترقيم متسلسل ١..N بترتيب الامتحانات
  3. امتحان ناقص: أقل من ١٠ أسئلة أو مجموعه مش ١٠٠ → بيكمّل من بنك الدرس نفسه
     ودرجة كل سؤال ١٠، والمجموع ١٠٠، وpass_score = النسبة المئوية

  python3 tools/fix-exam-defects.py --all --dry
  python3 tools/fix-exam-defects.py --all
  python3 tools/fix-exam-defects.py --subject content/eg/p4/ict
"""
import argparse
import glob
import json
import os
import re
import sys

PER_Q = 10


def levels_for(exams):
    return [{
        'level': e.get('level'), 'label': e.get('level_label') or '',
        'pass_score': e.get('pass_score'), 'total_score': e.get('total_score'),
        'pass_percentage': e.get('pass_percentage'), 'minutes': e.get('duration_minutes'),
        'count': len(e.get('questions') or []),
    } for e in exams]


def fix_lesson(path, lesson_id, dry=False):
    d = json.load(open(path, encoding='utf-8'))
    exams = d.get('exams') or []
    if not exams:
        return None
    bank = d.get('questions') or []
    changed = {'ids': 0, 'levels': 0, 'short': 0}

    # ١) معرّفات مكررة: نسيب الأول ونعيد تسمية اللي بعده
    seen = set()
    maxn = 0
    for e in exams:
        m = re.search(r'(\d+)$', str(e.get('id') or ''))
        if m:
            maxn = max(maxn, int(m.group(1)))
    for e in exams:
        eid = str(e.get('id') or '')
        if eid and eid not in seen:
            seen.add(eid)
            continue
        maxn += 1
        e['id'] = '%s-exam-%d' % (lesson_id, maxn)
        seen.add(e['id'])
        changed['ids'] += 1

    # ٢) مستويات مكررة أو صفر: ترقيم متسلسل بترتيب الامتحانات
    lv = [e.get('level') for e in exams]
    if lv != list(range(1, len(exams) + 1)):
        for i, e in enumerate(exams):
            e['level'] = i + 1
            changed['levels'] += 1

    # ٢ب) لو كل المعرّفات بنفس الشكل <prefix>-exam-<n> نرتّبها على رقم المستوى
    pres = set()
    for e in exams:
        m = re.match(r'^(.*-exam-)(\d+)$', str(e.get('id') or ''))
        if not m:
            pres = None
            break
        pres.add(m.group(1))
    if pres and len(pres) == 1:
        pre = list(pres)[0]
        for i, e in enumerate(exams):
            want = '%s%d' % (pre, i + 1)
            if e.get('id') != want:
                e['id'] = want
                changed['ids'] += 1

    # ٣) امتحان ناقص: يكمّل من بنك الدرس لحد ١٠ أسئلة ومجموع ١٠٠
    for e in exams:
        qs = e.get('questions') or []
        if len(qs) < 10:
            have = set(x.get('question_id') for x in qs)
            for q in bank:
                if len(qs) >= 10:
                    break
                if q.get('id') in have:
                    continue
                qs.append({'question_id': q['id'], 'score': PER_Q,
                           'question': json.loads(json.dumps(q))})
                have.add(q['id'])
            e['questions'] = qs
            changed['short'] += 1
        if qs:
            total = 0
            for x in qs:
                if x.get('score') != PER_Q:
                    x['score'] = PER_Q
                total += x['score']
            if e.get('total_score') != total:
                e['total_score'] = total
            pct = e.get('pass_percentage') or 50
            if e.get('pass_score') != round(total * pct / 100):
                e['pass_score'] = round(total * pct / 100)

    if not any(changed.values()):
        return None
    if not dry:
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(d, f, ensure_ascii=False, indent=1)
            f.write('\n')
    return changed


def process_term(term_path, dry=False):
    term = json.load(open(term_path, encoding='utf-8'))
    out = []
    for u in term.get('term', {}).get('units', []):
        for l in u.get('lessons', []):
            if not l.get('content_ready') or not l.get('file'):
                continue
            path = os.path.join('content', l['file'])
            if not os.path.exists(path):
                continue
            ch = fix_lesson(path, l.get('id') or '', dry)
            if not ch:
                continue
            d = json.load(open(path, encoding='utf-8'))
            l['exam_count'] = len(d.get('exams') or [])
            l['levels'] = levels_for(d.get('exams') or [])
            out.append((l['file'], ch))
    if out and not dry:
        with open(term_path, 'w', encoding='utf-8') as f:
            json.dump(term, f, ensure_ascii=False, indent=1)
            f.write('\n')
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--subject')
    ap.add_argument('--all', action='store_true')
    ap.add_argument('--dry', action='store_true')
    a = ap.parse_args()
    terms = sorted(glob.glob('content/eg/*/*/term*.json')) if a.all else sorted(glob.glob(a.subject.rstrip('/') + '/term*.json'))
    tot = {'ids': 0, 'levels': 0, 'short': 0}
    n = 0
    for t in terms:
        res = process_term(t, a.dry)
        if res:
            n += len(res)
            for _, ch in res:
                for k in tot:
                    tot[k] += ch[k]
            print('%-45s lessons=%d ids=%d levels=%d short=%d' % (
                t, len(res), sum(c['ids'] for _, c in res), sum(c['levels'] for _, c in res), sum(c['short'] for _, c in res)))
    print('--- lessons=%d ids=%d levels=%d short=%d' % (n, tot['ids'], tot['levels'], tot['short']))
    return 0


if __name__ == '__main__':
    sys.exit(main())
