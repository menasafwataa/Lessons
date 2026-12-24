#!/usr/bin/env python3
"""مطابقة الاقتباسات بنص الصفحات (OCR) — تحذير مش رفض.

القواعد:
  * التنظيف على الطرفين: شيل كل لاتيني وأرقام ورموز (′ ° % > < …)، شيل التشكيل،
    وحّد (أ إ آ ٱ ← ا · ى ← ي · ة ← ه · المسافات)، وقارن العربي بس.
  * المطابقة: نص الاقتباس المنظّف لازم يتلاقى في نص الصفحة المنظّف (سلسلة جزئية)،
    أو ≥ RATIO من كلماته موجودة بنفس الترتيب.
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

def run(subj, verbose=False):
    pages = load_pages()
    if not pages:
        print("مفيش ملفات OCR في scripts/ocr-ref/"); return
    ok = fail = review = special = nopage = short = 0
    fails = []
    specials = []
    shorts = []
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
            ps = [p for p in item_pages(q) if p in pages]
            if not ps:
                nopage += 1
                continue
            if any(p in EMPTY_PAGES or p in FIGURE_PAGES for p in ps):
                special += 1
                specials.append(f"{lid} · {q.get('id')} · p{'/'.join(map(str, ps))} · " + ' '.join(str(quote).split()[:6]))
                continue
            if len(words(quote)) < 3:
                short += 1
                shorts.append(f"{lid} · {q.get('id')} · " + ' '.join(str(quote).split()[:4]))
            if has_latin_or_digits(quote):
                review += 1
                continue
            qw = words(quote)
            if any(match_quote(qw, pages[p]) for p in ps):
                ok += 1
                continue
            # مش على الصفحة المعلنة — ندور عليه في باقي الصفحات (عشان نميّز إحالة غلط من اقتباس مش موجود)
            elsewhere = [pg for pg in sorted(pages) if match_quote(qw, pages[pg])]
            fail += 1
            tag = ("موجود في ص" + "/".join(map(str, elsewhere[:3]))) if elsewhere else "مش موجود في أي صفحة"
            fails.append(f"{lid} · {q.get('id')} · معلن p{'/'.join(map(str, ps))} · {tag} · " + ' '.join(str(quote).split()[:6]))
    print(f"{subj}: مطابق={ok} · فشل={fail} · مراجعة بشرية(لاتيني/أرقام)={review} · صفحات خاصة={special} · اقتباس<3كلمات={short} · صفحة مش في الـOCR={nopage}")
    if shorts:
        print(f"  اقتباس قصير ({len(shorts)}): " + " · ".join(shorts[:10]) + (" …" if len(shorts) > 10 else ""))
    if specials:
        print("  صفحات خاصة: " + " · ".join(specials[:8]) + (" …" if len(specials) > 8 else ""))
    if fails:
        print(f"  فشل ({len(fails)}): " + " · ".join(fails[:12]) + (" …" if len(fails) > 12 else ""))
    return ok, fail, review, special, nopage

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    verbose = '--verbose' in sys.argv
    if not args:
        args = sorted(os.path.dirname(p) for p in glob.glob('content/eg/*/*/term1'))
    for s in args:
        run(s, verbose)
