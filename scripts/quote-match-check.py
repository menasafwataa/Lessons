#!/usr/bin/env python3
"""مطابقة الاقتباسات بنص الصفحات (OCR) — تحذير مش رفض.

القواعد:
  * التنظيف على الطرفين: شيل كل لاتيني وأرقام ورموز (′ ° % > < …)، شيل التشكيل،
    وحّد (أ إ آ ٱ ← ا · ى ← ي · ة ← ه · المسافات)، وقارن العربي بس.
  * المطابقة: نص الاقتباس المنظّف لازم يتلاقى في نص الصفحة المنظّف (سلسلة جزئية)،
    أو ≥ RATIO من كلماته موجودة بنفس الترتيب أو كتقاطع كلمات.
  * غلط أكيد: المعلنة <٧٥٪ وفيه صفحة ≥٩٠٪ والفرق ≥٢٥ نقطة.
  * اقتباس فيه لاتيني أو أرقام: مبيبقاش فشل — بيتحوّل لمراجعة بشرية (REVIEW).
  * صفحات خاصة (فاضية أو شكل): أي اقتباس بيتحل عليها = علم.
  * اقتباس أقل من 3 كلمات: تحذير خاص (مش اقتباس مسنود).

الاستخدام:
  python3 scripts/quote-match-check.py content/eg/sec3/biology [--verbose]
ملفات الـOCR: كل *.jsonl في scripts/ocr-ref/
"""
import json, glob, os, re, sys, unicodedata

RATIO = 0.80
EMPTY_PAGES = {104, 122, 142}
FIGURE_PAGES = {130}

TASHKEEL = re.compile(r'[\u064B-\u0652\u0670\u0653-\u0655\u0640]')
LATIN = re.compile(r'[A-Za-z]')
DIGITS = re.compile(r'[0-9\u0660-\u0669]')
NONAR = re.compile(r'[^\u0621-\u064A\s]')
WS = re.compile(r'\s+')

def clean(s):
    s = str(s or '')
    s = TASHKEEL.sub('', s)
    s = s.replace('أ', 'ا').replace('إ', 'ا').replace('آ', 'ا').replace('ٱ', 'ا')
    s = s.replace('ى', 'ي').replace('ة', 'ه')
    s = NONAR.sub(' ', s)          # يشيل اللاتيني والأرقام والرموز
    s = WS.sub(' ', s).strip()
    return s

def has_latin_or_digits(s):
    s = str(s or '')
    return bool(LATIN.search(s) or DIGITS.search(s))

def words(s):
    return clean(s).split()

def match_quote(qwords, ptext):
    if not qwords:
        return False
    joined = ' ' + clean(ptext) + ' '
    if (' ' + ' '.join(qwords) + ' ') in joined:
        return True
    pw = clean(ptext).split()
    if not pw:
        return False
    # نسبة الكلمات الموجودة بنفس الترتيب (LCS تقريبي بالتتابع)
    i = 0
    hit = 0
    for w in qwords:
        while i < len(pw):
            if pw[i] == w:
                hit += 1
                i += 1
                break
            i += 1
    if (hit / len(qwords)) >= RATIO:
        return True
    # ترتيب الكلمات في OCR بيتلخبط (عمودين/تشويش) → نسبة تقاطع الكلمات كمان
    qs = set(qwords)
    ps = set(pw)
    return (len(qs & ps) / len(qs)) >= RATIO

def load_pages():
    pages = {}
    for f in sorted(glob.glob('scripts/ocr-ref/*.jsonl')):
        for line in open(f, encoding='utf-8'):
            line = line.strip()
            if not line:
                continue
            o = json.loads(line)
            p = o.get('page')
            if isinstance(p, int):
                pages[p] = (o.get('text') or '')
    return pages

def item_pages(q):
    sp = q.get('source_pages')
    out = []
    if isinstance(sp, int):
        out.append(sp)
    elif isinstance(sp, str):
        for a, b in re.findall(r'(\d+)\s*[-–—]\s*(\d+)', sp.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩','0123456789'))):
            a, b = int(a), int(b)
            if max(a, b) < 1000:
                out.extend(range(min(a, b), max(a, b) + 1))
        for m in re.findall(r'\d+', sp.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩','0123456789'))):
            v = int(m)
            if v < 1000 and v not in out:
                out.append(v)
    elif isinstance(sp, list):
        for x in sp:
            out.extend(item_pages({'source_pages': x}))
    return out

def ratio(qw, ptext):
    if not qw:
        return 0.0
    pw = clean(ptext).split()
    if not pw:
        return 0.0
    ps = set(pw)
    qs = set(qw)
    return len(qs & ps) / len(qs)


def run(subj, verbose=False):
    pages = load_pages()
    if not pages:
        print("مفيش ملفات OCR في scripts/ocr-ref/")
        return
    matched = certain = eyeball = review = special = nopage = short = 0
    certain_list, eyeball_list, short_list, special_list = [], [], [], []
    matched_low = []
    matched_high = 0
    for f in sorted(glob.glob(os.path.join(subj, 'term*', '*.json'))):
        b = os.path.basename(f)
        if b.endswith('-extra.json') or b in ('term1.json', 'term2.json') or 'past-exams' in f:
            continue
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        lid = d.get('id') or b
        for q in (d.get('questions') or []):
            quote = q.get('source_quote')
            if not quote or not str(quote).strip():
                continue
            qw = words(quote)
            if len(qw) < 3:
                short += 1
                short_list.append(f"{lid} · {q.get('id')} · «" + ' '.join(str(quote).split()[:4]) + "»")
                continue
            ps = [p for p in item_pages(q) if p in pages]
            if not ps:
                nopage += 1
                continue
            if any(p in EMPTY_PAGES or p in FIGURE_PAGES for p in ps):
                special += 1
                special_list.append(f"{lid} · {q.get('id')} · p{'/'.join(map(str, ps))} · " + ' '.join(str(quote).split()[:6]))
                continue
            if has_latin_or_digits(quote):
                review += 1
                continue
            declared = max(ratio(qw, pages[p]) for p in ps)
            if declared >= RATIO:
                matched += 1
                if declared >= 0.95:
                    matched_high += 1
                else:
                    matched_low.append(f"{q.get('id')} · p{'/'.join(map(str, ps))} {declared*100:.0f}٪")
                continue
            # أعلى صفحة تانية
            others = sorted(((ratio(qw, pages[pg]), pg) for pg in pages if pg not in ps), reverse=True)
            best_r, best_p = (others[0] if others else (0.0, None))
            label = f"{lid} · {q.get('id')} · معلن p{'/'.join(map(str, ps))} تطابق {declared*100:.0f}٪"
            if best_p is not None:
                label += f" · أعلى ص{best_p} {best_r*100:.0f}٪"
            label += " · " + ' '.join(str(quote).split()[:6])
            # غلط أكيد (١): المعلنة <٧٥٪ · فيه صفحة ≥٩٠٪ · والفرق ≥٢٥ نقطة
            # غلط أكيد (٢): المعلنة <٢٠٪ — الصفحة مش فيها الاقتباس مهما كان البديل
            if declared < 0.20 or (declared < 0.75 and best_r >= 0.90 and (best_r - declared) >= 0.25):
                certain += 1
                certain_list.append(label)
            else:
                eyeball += 1
                eyeball_list.append(label)
    print(f"{subj}: غلط أكيد={certain} · راجعها بعينك={eyeball} · مش اقتباس(<٣ كلمات)={short} · "
          f"الاقتباس مطابق={matched} (منهم ≥٩٥٪: {matched_high} · ٨٠-٩٥٪: {len(matched_low)}) · "
          f"مراجعة بشرية(لاتيني/أرقام)={review} · صفحات خاصة={special} · صفحة مش في الـOCR={nopage}")
    if certain_list:
        print("  ① غلط أكيد: " + " · ".join(certain_list[:12]) + (" …" if len(certain_list) > 12 else ""))
    if eyeball_list:
        print("  ② راجعها بعينك: " + " · ".join(eyeball_list[:12]) + (" …" if len(eyeball_list) > 12 else ""))
    if short_list:
        print("  ③ مش اقتباس: " + " · ".join(short_list[:10]) + (" …" if len(short_list) > 10 else ""))
    if matched_low:
        print("  ④ الاقتباس مطابق — قريب من الحد (٨٠-٩٥٪): " + " · ".join(matched_low[:12]) + (" …" if len(matched_low) > 12 else ""))
    if special_list:
        print("  صفحات خاصة: " + " · ".join(special_list[:6]) + (" …" if len(special_list) > 6 else ""))
    return matched, certain, eyeball, review, short, special, nopage


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    verbose = '--verbose' in sys.argv
    if not args:
        args = sorted(os.path.dirname(p) for p in glob.glob('content/eg/*/*/term1'))
    for s in args:
        run(s, verbose)
