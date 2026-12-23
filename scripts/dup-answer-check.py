#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
dup-answer-check.py — فحص «سؤال بإجابتين صح» + خيارات مكررة في أسئلة MCQ.

الاستخدام:
    python3 dup-answer-check.py <مجلد أو ملف json> [...]

بيطبع سطر ملخص لكل مادة، وبعده الحالات:
    HIT  = خيار غلط نصه مطابق للإجابة الصحيحة (سؤال مستحيل يتحل)
    DUP  = خيارين نصهم واحد

قاعدة مهمة (اتعلمناها بالغلط):
  * التطبيع بيحافظ على التشكيل (الحركات) — «عالَم/عالِم» و«يُدَحْرِج/يَدْحَرِج» مش تكرار،
    التشكيل هو الفرق المقصود في أسئلة الأوزان.
  * وبيحافظ على علامات + و − (Na+ / Cl- / 273 / −273).
  * بيتجاهل بس: المسافات، علامات الترقيم، علامات التنصيص، والتطويل، ويوحّد الأرقام العربية.
  * لو شلت التشكيل أو العلامات هتطلع false positives كتير (٧٠٪ منها في العربي).
"""
import json, glob, re, sys, unicodedata


def norm(s):
    if not isinstance(s, str):
        s = str(s or '')
    s = unicodedata.normalize('NFKC', s)
    s = s.replace('\u0640', '')                                  # تطويل فقط
    s = re.sub('[٠-٩]', lambda m: str(ord(m.group()) - 0x660), s)  # أرقام عربية -> لاتينية
    s = re.sub(r'[\s\u200f\u200e\u00a0]+', '', s)                 # مسافات وعلامات اتجاه
    s = re.sub(r'[.,،؛:;!؟?"\'«»*]', '', s)                       # ترقيم وتنصيص فقط
    return s


def option_texts(opts):
    out = []
    for o in opts:
        if isinstance(o, str):
            out.append(o)
        elif isinstance(o, dict):
            out.append(o.get('text') or o.get('option_text') or '')
        else:
            out.append(str(o))
    return out


def scan(path):
    files = [path] if path.endswith('.json') else sorted(glob.glob(path + '/**/*.json', recursive=True))
    mcq = 0
    hits, dups = [], []
    for f in files:
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        for q in d.get('questions', []):
            if q.get('type') != 'mcq':
                continue
            opts = q.get('options') or []
            if len(opts) < 2:
                continue
            try:
                ci = int(q.get('correct_index'))
            except Exception:
                continue
            if not (0 <= ci < len(opts)):
                continue
            mcq += 1
            texts = option_texts(opts)
            ns = [norm(t) for t in texts]
            for i, n in enumerate(ns):
                if i != ci and n == ns[ci]:
                    hits.append((q.get('id'), f, ci, i, texts[ci][:60], texts[i][:60]))
            seen = {}
            for i, n in enumerate(ns):
                if n in seen:
                    dups.append((q.get('id'), f, seen[n], i, texts[seen[n]][:40], texts[i][:40]))
                else:
                    seen[n] = i
    print('%s | mcq=%d | correct==distractor=%d | dup-option-pairs=%d'
          % (path, mcq, len(hits), len(dups)))
    for h in hits:
        print('  HIT', h)
    for h in dups:
        print('  DUP', h)
    return len(hits)


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(2)
    bad = 0
    for p in sys.argv[1:]:
        bad += scan(p)
    sys.exit(1 if bad else 0)   # exit 1 = فيه عيوب، عشان يوقف البوابة
