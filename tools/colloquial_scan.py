#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""ماسح العامية المصرية: يلف على كل نصوص ملفات المحتوى ويطلع النصوص اللي فيها علامة عامية.

مش بيصلّح حاجة — بيقيس وبيطلّع قوايم.
الاستخدام:
    python3 tools/colloquial_scan.py p5            # تقرير مستوى
    python3 tools/colloquial_scan.py p5 --json out.json
"""
import glob
import json
import os
import re
import sys
from collections import Counter, defaultdict

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# علامات العامية: (النمط، اسم العلامة). النمط بيتطابق على حدود الكلمة.
MARKERS = [
    # أدوات استفهام
    (r'إيه|ايه|إية|اية', 'ايه'),
    (r'إزاي|ازاي|إزاى|ازاى', 'ازاي'),
    (r'ليه', 'ليه'),
    (r'فين', 'فين'),
    (r'مين', 'مين'),
    (r'إمتى|امتى', 'امتى'),
    (r'قد إيه|قد ايه', 'قدايه'),
    (r'كام', 'كام'),
    # نفي
    (r'مش', 'مش'),
    (r'مافيش|مفيش', 'مفيش'),
    (r'ماينفعش|مينفعش', 'ماينفعش'),
    # إشارة وربط
    (r'كده|كدا|كدة|كذة', 'كده'),
    (r'عشان|علشان', 'عشان'),
    (r'زي|زى', 'زي'),
    (r'برضه|برضو|برضة', 'برضه'),
    (r'بس', 'بس'),
    (r'لسه|لسا|لسة', 'لسه'),
    (r'دلوقتي|دلوقت', 'دلوقتي'),
    (r'بقى|بقا|بقت|بقوا|هيبقى|هيبقا|هتبقى|هتبقا', 'بقى'),
    (r'خلاص', 'خلاص'),
    (r'أوي|اوي', 'اوي'),
    (r'خالص', 'خالص'),
    (r'اللي|إللي|اللى', 'اللي'),
    (r'بتاع|بتاعة|بتاعين|بتوع|بتاعت', 'بتاع'),
    (r'حاجة|حاجه|حاجات|حاجتين', 'حاجة'),
    (r'عايز|عاوز|عايزة|عاوزة|عايزين|عاوزين', 'عايز'),
    (r'بص', 'بص'),
    (r'شوف|شوفي|شوفوا', 'شوف'),
    (r'معلش', 'معلش'),
    (r'لحد|لغاية', 'لحد'),
    (r'معايا|معاك|معاه|معاها|معانا|معاهم', 'معا-'),
    (r'ده|دي|دول|ديه', 'ده'),
    (r'النهارده|النهاردة|امبارح|بكرة|بكره', 'وقت عامي'),
    # أفعال مضارعة بالباء
    (r'بيعمل|بتعمل|بنعمل|بيعملوا|بتعملوا|بيعملو|بتعملي', 'بيعمل'),
    (r'بيحصل|بتحصل|بيحصلوا|بيحصلو', 'بيحصل'),
    (r'بيبقى|بتبقى|بيبقوا', 'بيبقى'),
    (r'بيكوّن|بتكوّن|بيكوّنوا|بيكوّن|بتكوّنوا', 'بيكوّن'),
    (r'بيستخدم|بتستخدم|بنستخدم|بيستخدموا|بتستخدموا', 'بيستخدم'),
    (r'بيتكون|بتتكون|بيتكونوا|بتتكونوا', 'بيتكون'),
    (r'بيدل|بتدل|بيدلوا', 'بيدل'),
    (r'بيتحول|بتتحول|بيتحولوا', 'بيتحول'),
    (r'بيزيد|بتزيد|بيزيدوا', 'بيزيد'),
    (r'بيقل|بتقل|بيقلوا', 'بيقل'),
    (r'بيعني|بتعني|بيعنوا', 'بيعني'),
    (r'بنقسم|بنضرب|بنجمع|بنطرح|بنكتب|بنقارن|بنحسب|بنرتب|بنسمي|بنقيس|بنحول|بنستخدم|بنعمل|بنقول|بنشوف|بناخد|بنقسم|بنعد|بنرسم', 'بن+فعل'),
    (r'بيتقاس|بتتقاس|بيتقاسوا|بيتقسم|بتتقسم|بيتقسمون', 'بيتقاس'),
    # أفعال مستقبل بالهاء
    (r'هيعمل|هتعمل|هيحصل|هتكون|هيكون|هتطلع|هيطلع|هتاخد|هياخد|هتساوي|هيساوي|هنجمع|هنجيب|هقول|هنتكلم|هتكون|هيطلع|هتفضل|هيفضل|هيبان|هتبان|هيتحسب|هتتحسب|هيتقسم|هتتقسم|هيضاف|هتضاف|هيتشال|هتتشال', 'هـ+فعل'),
    # ضمائر وصيغ
    (r'احنا|إحنا', 'احنا'),
    (r'انت|إنت|انتى|إنتي|انتوا|إنتوا', 'انت'),
    (r'بره|جوه', 'بره/جوه'),
    (r'أهو|اهو|أهي|اهي', 'أهو'),
    (r'قولي|قولّي|قولّى', 'قولي'),
    (r'وريني|ورينى|ورّيني', 'وريني'),
    (r'خد|خدي|خدوا', 'خد'),
]

LET = '\u0621-\u064A\u064B-\u0652\u0670\u0640\u0671-\u06D3'
COMPILED = [(re.compile(r'(?<![' + LET + r'])(' + p + r')(?![' + LET + r'])'), name) for p, name in MARKERS]

SKIP_KEYS = {'file', 'source', 'url', 'id', 'grade', 'subject', 'term', 'lesson', 'unit',
             'format_version', 'type', 'page_type', 'difficulty_label', 'level_label',
             'question_id', 'source_pages', 'level'}


def walk(o, path=''):
    if isinstance(o, dict):
        for k, v in o.items():
            if k in SKIP_KEYS:
                continue
            yield from walk(v, path + '.' + str(k))
    elif isinstance(o, list):
        for i, v in enumerate(o):
            yield from walk(v, path + '[%d]' % i)
    elif isinstance(o, str):
        yield path, o


def field_group(path):
    p = path
    if '.exams' in p:
        p = p.split('.exams', 1)[1]
        p = re.sub(r'\[\d+\]', '[]', p)
        return 'exam' + p
    return re.sub(r'\[\d+\]', '[]', p)


def scan_text(s):
    hits = []
    for rx, name in COMPILED:
        if rx.search(s):
            hits.append(name)
    return hits


def main():
    lvl = sys.argv[1]
    outp = None
    if '--json' in sys.argv:
        outp = sys.argv[sys.argv.index('--json') + 1]
    files = sorted(glob.glob(os.path.join(BASE, 'content', 'eg', lvl, '**', '*.json'), recursive=True))
    uniq = Counter()
    where = defaultdict(set)
    groups = Counter()
    per_file = Counter()
    for p in files:
        if p.endswith('index.json'):
            continue
        try:
            d = json.load(open(p, encoding='utf-8'))
        except Exception:
            continue
        rel = os.path.relpath(p, BASE)
        for path, s in walk(d):
            if not s.strip():
                continue
            hits = scan_text(s)
            if not hits:
                continue
            uniq[s] += 1
            where[s].add(rel + ':' + path)
            groups[field_group(path)] += 1
            per_file[rel] += 1
    print('ملفات:', len(files), '| نصوص فريدة فيها عامية:', len(uniq), '| مواضع:', sum(uniq.values()))
    print('\n-- حسب نوع الحقل --')
    for g, n in groups.most_common(30):
        print('%6d  %s' % (n, g))
    print('\n-- أعلى 60 نص متكرر --')
    for s, n in uniq.most_common(60):
        print('%5d  %s' % (n, s[:110]))
    if outp:
        rows = [{'text': s, 'count': n, 'fields': sorted(where[s])[:6]} for s, n in uniq.most_common()]
        json.dump(rows, open(outp, 'w', encoding='utf-8'), ensure_ascii=False, indent=0)
        print('\nwrote', outp)


if __name__ == '__main__':
    main()
