#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""فصل الأوراق المولَّدة عن الأوراق الحقيقية في past-exams.json.

كل ورقة في الملفات دي لازم تكون واحدة من اتنين، ومكتوب عليها بوضوح:
  - ورقة حقيقية: لها source_url أو authority مؤسسي منشور.
  - ورقة مولَّدة من شرح الدرس: authority بيقول «مولَّد» وpaper_class = generated_practice
    وعلامة generated: true — عشان تبان في قسم لوحدها في البرنامج ومحدش يحسبها وزارة.

السكربت بيصحّح الوسم بس، ما بيمسحش أي ورقة ولا بيمس أي سؤال.
  python3 tools/relabel-generated-papers.py --dry
  python3 tools/relabel-generated-papers.py
"""
import glob
import json
import re
import sys

GENERATED_MARK = 'مولَّد'
NEW_CLASS = 'generated_practice'

WEEKLY_MARK = "-weekly-"
NOTE_RE = re.compile(r"من \d+ ورقة في الملف:[^.]*\.")


def weekly_lesson_papers(exams):
    """عدد الأوراق الأسبوعية المبنية من أسئلة الدروس (مش أوراق كتاب الأداءات)."""
    return sum(1 for e in exams
               if WEEKLY_MARK in str(e.get("id") or "")
               or (e.get("origin") or "") == "weekly")


def merged_provenance(old, computed, exams):
    """بيحدّث الأرقام في provenance ويسيب أي مفتاح موجود زي ما هو."""
    prov = dict(old or {})
    prov.update(computed)
    wk = weekly_lesson_papers(exams)
    if wk or "lesson_based_weekly_papers" in prov:
        prov["lesson_based_weekly_papers"] = wk
    return prov


def refreshed_note(old_note, sentence):
    """بيحدّث جملة الأرقام لو الـnote على القالب المعروف؛ غير كده بيسيبه زي ما هو."""
    old = str(old_note or "").strip()
    if not old:
        return sentence
    if NOTE_RE.search(old):
        return NOTE_RE.sub(sentence, old, count=1)
    return old


def guard(path, before, after):
    """قبل أي كتابة: ممنوع نفقد مفتاح provenance أو نقلّل عدد الامتحانات."""
    lost = set(before.get("provenance") or {}) - set(after.get("provenance") or {})
    if lost:
        raise SystemExit("مرفوض: %s — الكتابة كانت هتفقد مفاتيح provenance: %s"
                         % (path, ", ".join(sorted(lost))))
    if len(after.get("exams") or []) < len(before.get("exams") or []):
        raise SystemExit("مرفوض: %s — عدد الامتحانات بينقص (%d → %d)"
                         % (path, len(before.get("exams") or []), len(after.get("exams") or [])))




def is_generated(e):
    return GENERATED_MARK in str(e.get('authority') or '')


def main():
    dry = '--dry' in sys.argv
    total_gen = total_real = 0
    files = 0
    changed = 0
    for path in sorted(glob.glob('content/eg/*/*/term*/past-exams.json')):
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        before = json.loads(json.dumps(d))
        exams = d.get('exams') or []
        if not exams:
            continue
        gen = real = 0
        for e in exams:
            if is_generated(e):
                gen += 1
                if e.get('paper_class') != NEW_CLASS:
                    e['paper_class'] = NEW_CLASS
                    changed += 1
                if e.get('generated') is not True:
                    e['generated'] = True
                    changed += 1
            else:
                real += 1
                if 'generated' in e:
                    del e['generated']
                    changed += 1
        classes = {}
        for e in exams:
            k = e.get('paper_class') or 'unknown'
            classes[k] = classes.get(k, 0) + 1
        prov = merged_provenance(d.get('provenance'),
                                 {'real_papers': real, 'generated_papers': gen, 'by_class': classes}, exams)
        if d.get('provenance') != prov:
            d['provenance'] = prov
            changed += 1
        if gen:
            sentence = ('من %d ورقة في الملف: %d ورقة حقيقية من مصادر منشورة، و%d ورقة مولَّدة من شرح الدرس '
                        '(مصنَّفة generated_practice ومش منسوبة لأي جهة رسمية).' % (len(exams), real, gen))
        else:
            sentence = 'كل الأوراق في الملف (%d) حقيقية من مصادر منشورة.' % len(exams)
        new_note = refreshed_note(d.get('note'), sentence)
        if new_note != d.get('note'):
            d['note'] = new_note
            changed += 1
        total_gen += gen
        total_real += real
        files += 1
        if not dry:
            guard(path, before, d)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(d, f, ensure_ascii=False, indent=1)
                f.write('\n')
    print('files=%d real=%d generated=%d changes=%d%s' % (files, total_real, total_gen, changed, ' (dry)' if dry else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
