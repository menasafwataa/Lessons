#!/usr/bin/env python3
"""فحص سلامة الإجابة — أهم من فحص الإحالة.

أربع فحوص بالترتيب:
  ١) الإجابة لازم تكون واحدة من الاختيارات فعلًا (رقم في المدى + نص الإجابة = نص الاختيار)  ← خطأ حاسم
  ٢) نص الإجابة لازم يظهر في نص الصفحة بنسبة ≥٨٠٪ (لو الإجابة عربية) — والصفحة اللي مش في الـOCR = متعذّر التحقق
  ٣) مفيش اختيارين متطابقين في نفس السؤال
  ٤) مفيش اختيار فاضي أو undefined أو رقم لوحده

⚠ إيجابيات كاذبة معروفة — دي مش عيوب، متصلحهاش:
  * اختيار «undefined» في الرياضة إجابة صحيحة، مش اختيار فاضي.
  * اختيار «none / none of these» في الإنجليزي إجابة صحيحة.
  * اختيارات العربي اللي بتختلف في الهمزة أو التشكيل بس (إحسانًا/أحسانًا · صار/أصبح · فِعْلَة/فَعْلَة)
    بتتحسب «تكرار» لأن السكربت بيوحّد الهمزة والتشكيل — راجعها بعينك قبل أي تعديل.
  * سؤال فيه answer و correct_answer بنفس النص بيتقرأ «نص · نص» فيبان كأنه ≠ الاختيار.
  * الإجابات اللي فيها أرقام أو لاتيني السكربت بيتخطاها في فحص ② — «مفيش عيب» هنا معناها «مش بيتحاول»، مش «سليم».

الاستخدام: python3 scripts/answer-integrity-check.py content/eg/sec3/biology [--verbose]
ملفات OCR: scripts/ocr-ref/<مادة>_<صفحات>_<hash>.jsonl — البوابة تحمّل OCR المادة اللي بتفحصها بس.
مادة مالهاش OCR = البوابة تقول «مش قادر أتحقق» وتخرج بكود ٣، ومتقارنش بكتاب تاني.
"""
import json, glob, os, re, sys

TASHKEEL = re.compile(r'[\u064B-\u0652\u0670\u0653-\u0655\u0640]')
LATIN = re.compile(r'[A-Za-z]')
DIGITS = re.compile(r'[0-9\u0660-\u0669]')
NONAR = re.compile(r'[^\u0621-\u064A\s]')
WS = re.compile(r'\s+')
BAD = {'', 'undefined', 'null', 'nan', 'none', '-', '—', '?'}

def clean(s):
    s = str(s if s is not None else '')
    s = TASHKEEL.sub('', s)
    s = s.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ٱ','ا').replace('ى','ي').replace('ة','ه')
    s = NONAR.sub(' ', s)
    return WS.sub(' ', s).strip()

def raw(s):
    return WS.sub(' ', str(s if s is not None else '')).strip()

def textnorm(s):
    """تطبيع بيحافظ على الأرقام واللاتيني — لفحص تكرار الاختيارات."""
    s = TASHKEEL.sub('', str(s if s is not None else ''))
    s = s.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ٱ','ا').replace('ى','ي').replace('ة','ه')
    return WS.sub(' ', s).strip().lower()

AR2LAT = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
UNITS = re.compile(r'(٪|%|كم|سم|ملم|كجم|جم|متر|م³|سم³|لتر|درجة|°)')


def canon(s):
    """تطبيع شكلي: أرقام هندية→لاتينية · شيل وحدات ونِسب · شيل «ال» التعريف."""
    t = str(s if s is not None else '').translate(AR2LAT)
    t = UNITS.sub(' ', t)
    t = TASHKEEL.sub('', t)
    t = t.replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ٱ','ا').replace('ى','ي').replace('ة','ه')
    t = NONAR.sub(' ', t)
    t = WS.sub(' ', t).strip()
    return strip_al(t.split())


def strip_al(tokens):
    return [t[2:] if t.startswith('ال') and len(t) > 4 else t for t in tokens]


def overlap(ans, text):
    """نسبة كلمات الإجابة اللي موجودة في النص (بعد تطبيع الأرقام والوحدات و«ال»)."""
    aw = canon(ans)
    tw = set(canon(text))
    if not aw:
        return 1.0
    return len(set(aw) & tw) / len(set(aw))


def answer_text(q):
    """كل الأسماء اللي بيستخدمها الملف للإجابة: answer · correct_answer · answers[]."""
    parts = []
    for k in ('answer', 'correct_answer', 'model_answer'):
        v = raw(q.get(k))
        if v:
            parts.append(v)
    for a in (q.get('answers') or []):
        v = raw(a)
        if v:
            parts.append(v)
    return ' · '.join(parts)


OCR_DIR = 'scripts/ocr-ref'
# أسماء مختصرة مسموحة لملفات الـOCR. المفتاح = بادئة اسم الملف، القيمة = اسم مجلد المادة.
OCR_ALIASES = {
    'bio3ar': 'biology',
}

def known_subjects():
    return {os.path.basename(p) for p in glob.glob('content/*/*/*') if os.path.isdir(p)}

def load_pages(subj):
    """صفحات الـOCR الخاصة بالمادة المطلوبة بس.

    اسم ملف الـOCR لازم يبدأ بمفتاح مادة معروفة (اسم مجلد المادة أو اسم في OCR_ALIASES).
    ملف مالوش مادة معروفة = توقف بصوت عالي. مفيش تخمين ومفيش مقارنة بكتاب مادة تانية.
    يرجّع (dict الصفحات أو None لو مفيش OCR للمادة، قائمة الملفات المستخدمة).
    """
    key = os.path.basename(os.path.normpath(subj))
    subjects = known_subjects()
    pages, used, unknown = {}, [], []
    for f in sorted(glob.glob(os.path.join(OCR_DIR, '*.jsonl'))):
        name = os.path.basename(f)
        prefix = re.split(r'[_.]', name, 1)[0]
        owner = prefix if prefix in subjects else OCR_ALIASES.get(prefix)
        if owner is None:
            unknown.append(name)
            continue
        if owner != key:
            continue
        for line in open(f, encoding='utf-8'):
            line = line.strip()
            if not line:
                continue
            o = json.loads(line)
            p = o.get('page')
            if isinstance(p, int):
                pages[p] = o.get('text') or ''
        used.append(name)
    if unknown:
        raise SystemExit(
            "\u2717 ملف OCR مش مربوط بمادة معروفة: " + ', '.join(unknown)
            + "\n  سمّي الملف بمفتاح مادة (مثال: biology_1-167_ab12cd34.jsonl) أو ضيف المفتاح في OCR_ALIASES."
            + "\n  البوابة بتقف بدل ما تخمّن أو تقارن بكتاب مادة تانية."
        )
    return (pages or None), used

def item_pages(q):
    sp = q.get('source_pages')
    out = []
    if isinstance(sp, int):
        out.append(sp)
    elif isinstance(sp, str):
        t = sp.translate(str.maketrans('٠١٢٣٤٥٦٧٨٩','0123456789'))
        for a, b in re.findall(r'(\d+)\s*[-–—]\s*(\d+)', t):
            a, b = int(a), int(b)
            if max(a, b) < 1000:
                out.extend(range(min(a, b), max(a, b) + 1))
    elif isinstance(sp, list):
        for x in sp:
            out.extend(item_pages({'source_pages': x}))
    return out

def iter_items(subj):
    for f in sorted(glob.glob(os.path.join(subj, 'term*', '*.json'))):
        b = os.path.basename(f)
        if b.endswith('-extra.json') or b in ('term1.json','term2.json') or 'past-exams' in f:
            continue
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        lid = d.get('id') or b
        for q in (d.get('questions') or []):
            yield lid, q, 'bank'
        for e in (d.get('exams') or []):
            for it in (e.get('questions') or []):
                qq = it.get('question') if isinstance(it.get('question'), dict) else it
                if isinstance(qq, dict):
                    yield lid, qq, 'exam:' + str(e.get('id'))

def check(subj, verbose=False):
    pages, ocr_files = load_pages(subj)
    ocr_key = os.path.basename(os.path.normpath(subj))
    ocr_ok = pages is not None
    if not ocr_ok:
        print(f"\u26a0 {ocr_key}: مفيش OCR للمادة دي — بوابة «الإجابة في المصدر» متعطّلة."
              " البوابة مش هتقارن بكتاب تاني، وهتقول إنها مش قادرة تتحقق.")
        pages = {}
    f1 = f2 = f3 = f4 = 0
    numeric_only = 0
    unverifiable = 0
    fq = 0
    lq = []
    origin_counts = {}
    infer = 0
    infer_list = []
    l1, l2, l3, l4 = [], [], [], []
    total = 0
    for lid, q, where in iter_items(subj):
        total += 1
        qid = q.get('id') or '?'
        org = (q.get('origin') or q.get('inference') or 'book')
        org = str(org).strip().lower()
        origin_counts[org] = origin_counts.get(org, 0) + 1
        opts = q.get('options') or []
        ci = q.get('correct_index')
        ans = q.get('answer')
        ans_s = answer_text(q)
        # ١) الإجابة من الاختيارات
        bad1 = False
        if opts:
            if not isinstance(ci, int) or not (0 <= ci < len(opts)):
                bad1 = True
                l1.append(f"{qid} [{where}] correct_index={ci} خارج مدى {len(opts)} اختيار")
            elif ans_s and clean(ans_s) and clean(ans_s) != clean(opts[ci]):
                bad1 = True
                l1.append(f"{qid} [{where}] نص الإجابة «{ans_s[:30]}» ≠ الاختيار [{ci}] «{raw(opts[ci])[:30]}»")
        else:
            answers = q.get('answers') or []
            if not answers and raw(q.get('correct_answer')):
                answers = [raw(q.get('correct_answer'))]
            answers = [raw(a) for a in answers if raw(a)]
            if q.get('type') == 'mcq' and not opts:
                bad1 = True
                l1.append(f"{qid} [{where}] سؤال اختياري بدون اختيارات")
            elif q.get('type') in ('open','fill') and not (ans_s or answers):
                bad1 = True
                l1.append(f"{qid} [{where}] سؤال {q.get('type')} بدون إجابة")
        if bad1:
            f1 += 1
        # ٣) اختيارات مكررة
        if opts:
            cs = [textnorm(o) for o in opts]
            if len(cs) != len(set(cs)):
                f3 += 1
                l3.append(f"{qid} [{where}] اختيارات مكررة: " + ' / '.join(raw(o)[:18] for o in opts))
        # ٤) اختيار فاضي/undefined/رقم لوحده
        if opts:
            badopts = [raw(o) for o in opts if raw(o).lower() in BAD]
            if badopts:
                f4 += 1
                l4.append(f"{qid} [{where}] اختيارات فاضية/undefined: {badopts}")
            if opts and all(re.fullmatch(r'[\d\u0660-\u0669.,\-]+', raw(o) or 'x') for o in opts):
                numeric_only += 1
        # ٢) نص الإجابة في المصدر
        tf_ans = clean(ans_s) in ('صح','غلط','صحيح','خطا','true','false') or q.get('type') == 'tf'
        if ans_s and not tf_ans and not LATIN.search(ans_s) and not DIGITS.search(ans_s) and len(clean(ans_s).split()) >= 2:
            # (٢أ) الاقتباس نفسه لازم يحتوي الإجابة — فشل لو مش موجود
            src = clean(q.get('source_quote') or '')
            is_infer = org in ('inference', 'استنتاج', 'استنتاجي')
            if is_infer:
                infer += 1
                infer_list.append(f"{qid} [{where}] اقتباس {'موجود' if src else 'ناقص'} · " + ' '.join(str(q.get('source_quote') or '').split()[:6]))
            elif src and q.get('type') in ('fill', 'mcq'):
                qbest = overlap(ans_s, src)
                if qbest < 0.80:
                    fq += 1
                    lq.append(f"{qid} [{where}] «{ans_s[:34]}» مش في الاقتباس ({qbest*100:.0f}٪)")
            # (٢ب) الصفحة لازم تحتوي الإجابة
            pgs = [clean(pages[p]) for p in item_pages(q) if p in pages]
            texts = pgs
            best = 0.0
            if texts:
                best = max(overlap(ans_s, t) for t in texts)
            if not texts:
                unverifiable += 1
            elif best < 0.80:
                f2 += 1
                l2.append(f"{qid} [{where}] «{ans_s[:30]}» تطابق {best*100:.0f}٪ مع المصدر")
    f2_txt = str(f2) if ocr_ok else 'غير متاح — مفيش OCR للمادة'
    ocr_txt = ', '.join(ocr_files) if ocr_files else 'مفيش'
    print(f"{subj} [النطاق: كل بنك المادة + نسخ الامتحانات]: بنود={total} · origin={origin_counts} · استنتاج={infer} · ②أ الإجابة مش في الاقتباس={fq} · ①الإجابة مش من الاختيارات={f1} · ②الإجابة مش في المصدر={f2_txt} · ③اختيارات مكررة={f3} · ④اختيار فاضي/undefined={f4} · (اختيارات كلها أرقام: {numeric_only}) · (بنود محتاجة OCR للتحقق: {unverifiable}) · (OCR: {ocr_txt})")
    print("  \u24d8 ② («الإجابة مش في المصدر») مقاس على OCR آلي: الرقم بيتضخّم بتشويه الـOCR (حروف مقلوبة/كلمات مكسّرة)، وده مش عدد عيوب محتوى. ② إشارة للمراجعة، مش بوابة تمنع الرفع.")
    for lab, lst in (('استنتاج — راجع منطق الاستنتاج', infer_list), ('①حاسم', l1), ('②أ الاقتباس', lq), ('②ب الصفحة', l2), ('③مكرر', l3), ('④فاضي', l4)):
        if lst:
            print(f"  {lab} ({len(lst)}): " + " · ".join(lst[:10]) + (" …" if len(lst) > 10 else ""))
    return f1, f2, f3, f4, fq, infer, ocr_ok

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    verbose = '--verbose' in sys.argv
    if not args:
        args = sorted(os.path.dirname(p) for p in glob.glob('content/eg/*/*/term1'))
    missing_ocr = []
    for s in args:
        res = check(s, verbose)
        if res and not res[-1]:
            missing_ocr.append(os.path.basename(os.path.normpath(s)))
    if missing_ocr:
        print("\n\u26a0 مواد من غير OCR (نتيجة ② عنها غير متاحة، مش ناجحة): " + ' · '.join(missing_ocr))
        sys.exit(3)
