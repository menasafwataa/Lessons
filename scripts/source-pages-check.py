#!/usr/bin/env python3
"""فحص بنيوي لأرقام الصفحات في بنود الدروس — تحذير مش رفض (إلا العلامة E).

العلامات:
  A) بند محال لآخر صفحة في المدى المعلن للدرس (كنسبة من بنود الدرس + علم ≥ FLAG_A)
  B) بند محال لأول صفحة في الدرس اللي بعده
  C) بند محال لصفحة برّه المدى المعلن
  D) المدى المعلن متداخل مع اللي بعده (صفحة مشتركة مسموحة متسجلة في المرجع متعلمش)
  R) المدى المعلن مش مطابق للمدى المتوقع من المرجع (آخر صفحة شرح، أو آخر صفحة أسئلة لو فيه أسئلة)
  E) بند بيستشهد بصفحة محرّمة أو بصفحات مش تبع أي درس (أحمر — ده غلط فعلًا)
  W) بند بيستشهد بصفحة أسئلة الكتاب (مسموح لو البند مأخوذ من سؤال الكتاب — تحذير بس)
  T) مؤشر المدى المقصوص: آخر صفحة شرح بعد المدى المعلن (تحذير)
  Z) البند مش محال لصفحة أصلًا: `source_pages` نص مش فيه رقم (اقتباس بدل صفحة)،
     أو رقم أكبر من آخر صفحة مطبوعة في الكتاب (رقم سؤال/سنة ملزوق) (تحذير)
  N) شكل `source_pages` غلط: نص بدل رقم (حتى لو فيه رقم جوّاه)، أو قايمة فيها غير رقم.
     الفحص بيمشي على كل أنواع الأسئلة (اختيار · صح/غلط · إكمال · مقالي) — أحمر.
  G) الحقل بيسمّي مدى صفحات بدل صفحة واحدة ("page 133-136"، "43-46") — أحمر داخل sec3.
  X) استثناء مقبول مسجّل بالاسم في ALLOW_OFFRANGE (بند على صفحة ملك الدرس اللي قبله) — مش خطأ.
  V) نسخة السؤال جوه الامتحان مختلفة عن بند البنك في أي حقل بيتكرر (نص السؤال، الخيارات،
     الإجابة، مؤشر الإجابة الصحيحة، الشرح، الصفحة، النوع، الصعوبة) — أحمر.
     البند بيتكرر في مكانين، فلازم يتطابقوا: لو البنك اتصلح والنسخة لأ، الامتحان بيصحّح غلط.
  H) عنوان شرح (`explanation[].page`) برّه المدى المعلن للدرس، أو صفحته مش رقم.
     صفحات «التلخيص» المشتركة بتتسجل بالاسم في `expl_allow` في المرجع (زي تلخيص
     الفصل اللي بيفتح في آخر درس فيه). تحذير باسم الدرس — مش خطأ.
  S) رقم صفحة أصغر من ٥ في مادة صفحاتها كبيرة (≥ ٥٠ صفحة) والدرس نفسه بيبدأ من ٥ أو بعدها
     = ترقيم نسبي مش صفحة كتاب (الدروس اللي بتبدأ من ص٣ زي أول درس فيزياء مش بتتعلّم) — أحمر.

الاستخدام:
  python3 scripts/source-pages-check.py content/eg/sec3/biology
  python3 scripts/source-pages-check.py            # كل المواد اللي ليها مرجع
"""
import json, glob, os, re, sys

FLAG_A = 15.0  # نسبة بنود الدرس على آخر صفحة اللي فوقها بنرفع علم

# آخر صفحة مطبوعة في كتاب كل مادة (متحقَّق منها بالعين من تذييل آخر صفحة).
# أي مادة مش مذكورة هنا بيستخدم لها حد عام 400 صفحة، وده بيمسك الأرقام الملزوقة
# (سنوات زي ١٩١٧ و١٩٦٠) من غير ما يخمّن طول الكتاب.
BOOK_LAST = {
    'chemistry': 182,   # chem3-ar.pdf: 188 صفحة PDF، إزاحة −6
    'biology': 167,     # bio3-ar.pdf: إزاحة 0
    'history': 148,     # hist3.pdf: إزاحة +4، آخر صفحة مطبوعة ١٤٨
    'physics': 194,     # phys3-ar.pdf: إزاحة +6، PDF ١٩٩ = مطبوع ١٩٣، فآخر صفحة مطبوعة ١٩٤
}
BOOK_CAP_UNKNOWN = 400

# استثناءات مقبولة لبنود إحالتها لصفحة ملك الدرس اللي قبله (أول/آخر صفحة مشتركة).
# البند نفسه مش غلط عند الطالب: الصفحة فيها اللي بيسأل عليه فعلًا، والمشكلة في توزيع
# البنود بين الدرسين مش في رقم الصفحة. الاستثناء بالاسم (qid) — أي بند جديد يقع في
# نفس الحالة بيتعلّم عادي وبيحتاج قرار، مش بيعدّي لوحده.
ALLOW_OFFRANGE = {
    'ph3ar-s4-q30':  'ص٣٤ آخر صفحة s3 (F = BIℓ sinθ) وهي اللي البند بيسأل عليها',
    'ph3ar-s11-q40': 'ص١٢٨ أول صفحة s12 وفيها أطياف الامتصاص بالحرف',
    'ph3ar-s11-q60': 'ص١٢٨ أول صفحة s12 وفيها خطوط فرونهوفر بالحرف',
}

AR = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')

def digits(s):
    return str(s).translate(AR)

def parse_range(s):
    if s is None:
        return None
    t = digits(s)
    rs = [(min(int(a), int(b)), max(int(a), int(b)))
          for a, b in re.findall(r'(\d+)\s*[-–—]\s*(\d+)', t)]
    # استبعاد السنوات (٢٠٢٦-٢٠٢٧) من المدى
    rs = [r for r in rs if r[1] < 1000]
    if rs:
        # ممكن النص فيه أكتر من مدى (زي s21: ١٣٦-١٣٧ و١٣٨-١٤٢) → نأخد الاتساع الكلي
        return (min(r[0] for r in rs), max(r[1] for r in rs))
    m = re.search(r'\d+', t)
    if m:
        v = int(m.group(0))
        return (v, v)
    return None

def pages_of(s):
    """كل أرقام الصفحات اللي الحقل بيعبّر عنها: مدى + صفحة مفردة + أكتر من جزء.

    أمثلة: "47-54" -> {47..54} · "255-258,275" -> {255..258, 275} · 275 -> {275}
    """
    if s is None:
        return None
    if isinstance(s, bool):
        return None
    if isinstance(s, int):
        return {s}
    if isinstance(s, (list, tuple)):
        acc = set()
        for x in s:
            pp = pages_of(x)
            if pp:
                acc |= pp
        return acc or None
    t = digits(str(s))
    acc = set()
    for a, b in re.findall(r'(\d+)\s*[-–—]\s*(\d+)', t):
        a, b = int(a), int(b)
        if max(a, b) >= 1000:      # سنين مش صفحات
            continue
        acc |= set(range(min(a, b), max(a, b) + 1))
    if acc:
        for m in re.finditer(r'\d+', t):
            v = int(m.group(0))
            if v < 1000:
                acc.add(v)
        return acc
    m = re.search(r'\d+', t)
    return {int(m.group(0))} if m else None

def item_page(q):
    sp = q.get('source_pages')
    if isinstance(sp, bool):
        return None
    if isinstance(sp, int):
        return sp
    if isinstance(sp, str):
        r = parse_range(sp)
        return r[0] if r else None
    if isinstance(sp, list):
        vals = []
        for x in sp:
            v = item_page({'source_pages': x})
            if v is not None:
                vals.append(v)
        return min(vals) if vals else None
    return None

def lesson_files(subj):
    out = []
    pats = [os.path.join(subj, 'term*', '*.json'), os.path.join(subj, '*.json')]
    files = []
    for pt in pats:
        files += glob.glob(pt)
    for f in sorted(set(files)):
        b = os.path.basename(f)
        if b.endswith('-extra.json') or b in ('term1.json', 'term2.json') or 'past-exams' in f:
            continue
        try:
            d = json.load(open(f, encoding='utf-8'))
        except Exception:
            continue
        if isinstance(d, dict) and d.get('questions') is not None:
            out.append((f, d))

    def okey(x):
        # الترتيب بالصفحة أولًا (داخل كل ترم)، لأن الفحص عن تغطية الصفحات:
        # أسماء الملفات زي review2 أو l5 ممكن تسبق دروسًا صفحاتها قبلها.
        d = x[1]
        rng = parse_range(d.get('source_pages'))
        term = os.path.dirname(x[0])
        if rng:
            return (term, 0, rng[0], rng[1], x[0])
        o = d.get('order')
        if isinstance(o, int):
            return (term, 1, o, o, x[0])
        m = re.search(r'(\d+)\s*$', str(d.get('id') or os.path.basename(x[0])))
        return (term, 2, int(m.group(1)) if m else 10**6, 0, x[0])
    out.sort(key=okey)
    return out

# صفحات حدود مشتركة بين درسين متجاورين — استثناءات موثقة واحدة واحدة، مش قائمة سماح عامة.
# المفتاح: (id الدرس اللي قبل، id الدرس اللي بعده) → رقم الصفحة المشتركة.
# السبب: l10 «لمسة أدبية: النثر في صدر الإسلام» بيبدأ من ص٥٠ فعلًا — بالعين على الكتاب:
# أعلى ص٥٠ «رابعًا: سمات أسلوب القرآن الكريم» بتاع l9، ونُصّها «خامسًا: لمحة أدبية: النثر في
# عصر صدر الإسلام» بتاع l10، وبعدها «أثر القرآن/الحديث في اللغة والأدب». وص٥١ هي «الأنشطة
# والتدريبات» بتاعة l9 نفسه. فبنود l9 على ص٥٠ (q61–q63) صفحتها صح، مش محالة على درس تاني.
SHARED_BOUNDARY_PAGES = {
    ("ar1-r2-l9", "ar1-r2-l10"): 50,
}

def load_ref(subj):
    base = os.path.basename(subj.rstrip('/'))
    parent = os.path.basename(os.path.dirname(subj.rstrip('/')))
    for cand in (f"{parent}-{base}", f"{base}", f"{parent}-{base}-ar", f"{base}-ar"):
        p = os.path.join('scripts', 'source-pages-ref', cand + '.json')
        if os.path.exists(p):
            return json.load(open(p, encoding='utf-8'))
    return None

def check(subj, ref):
    lessons = lesson_files(subj)
    info = [(f, d, parse_range(d.get('source_pages'))) for f, d in lessons]
    PSET = {}
    for _f, _d, _r in info:
        PSET[_f] = pages_of(_d.get('source_pages')) or pages_of(_d.get('page_book'))
    A = B = C = D = R = E = T = W = Z = N = S = G = X = V = H = Y = 0
    Nw = Sw = Gw = 0  # برّه sec3: شكل الحقل والترقيم النسبي والمدى تحذير مش خطأ
    strict = os.path.abspath(subj).startswith(os.path.abspath('content/eg/sec3'))
    hits = {k: [] for k in 'ABCDRETWZNSGXH' + 'V' + 'Y'}
    book_last = None
    for _part in reversed([x for x in os.path.abspath(subj).split(os.sep) if x]):
        if _part in BOOK_LAST:
            book_last = BOOK_LAST[_part]
            break
    book_cap = book_last if book_last else BOOK_CAP_UNKNOWN
    ref_lessons = (ref or {}).get('lessons') or {}
    forbidden = set((ref or {}).get('forbidden_pages') or [])
    orphan = [(a, b) for a, b in ((ref or {}).get('orphan_pages') or [])]
    qpages = [(a, b) for a, b in ((ref or {}).get('question_pages') or [])]
    shared = {}
    for a, b, p in ((ref or {}).get('allowed_shared') or []):
        shared[(a, b)] = p
    shared.update(SHARED_BOUNDARY_PAGES)

    for i, (f, d, rng) in enumerate(info):
        name = d.get('id') or os.path.basename(f)
        nxt = info[i + 1] if i + 1 < len(info) else None
        # المقارنة داخل نفس الترم فقط: الترم التاني في كتاب إنجليزي بيبدأ ترقيمه من ١،
        # فمقارنة آخر درس في الترم الأول بأول درس في التاني بتطلع تداخل وهمي.
        if nxt is not None and os.path.dirname(nxt[0]) != os.path.dirname(f):
            nxt = None
        # حدود الوحدة: الدرس اللي بعده في وحدة تانية ممكن يكون من كتاب تاني (قصة/نحو في نفس الترم)،
        # فأرقام صفحاته مش من نفس الكتاب — المقارنة بتطلع تداخل وهمي زي ar1-r4-l1 مع ar1-r5-l3.
        if nxt is not None and str(d.get('unit')) != str(nxt[1].get('unit')):
            nxt = None
        nrng = nxt[2] if nxt else None
        nname = (nxt[1].get('id') if nxt else None)

        # D: تداخل المدى المعلن مع اللي بعده
        _ov = ((PSET.get(f) or set()) & (PSET.get(nxt[0]) or set())) if nxt is not None else set()
        if rng and nrng and _ov:
            ok = shared.get((name, nname)) == nrng[0] == rng[1]
            if not ok:
                D += 1
                hits['D'].append(f"{name} {rng[0]}-{rng[1]} × {nname} {nrng[0]}-{nrng[1]}")

        # R + T من المرجع
        r = ref_lessons.get(name)
        if r and rng:
            qp = r.get('q_pages')
            expected = qp[1] if qp else r.get('expl_last')
            if expected is not None and rng[1] != expected:
                R += 1
                hits['R'].append(f"{name} معلن {rng[1]} ≠ متوقع {expected}")
            el = r.get('expl_last')
            if el is not None and el > rng[1]:
                T += 1
                hits['T'].append(f"{name} شرح لحد {el} والمدى ينتهي {rng[1]}")

        # V: كل حقل بيتكرر بين بند البنك ونسخة الامتحان لازم يكون متطابق
        _bank = {q.get('id'): q for q in (d.get('questions') or [])}
        for _e in (d.get('exams') or []):
            for _it in (_e.get('questions') or []):
                _q = _it.get('question') or {}
                _b = _bank.get(_q.get('id'))
                if _b is None:
                    V += 1
                    hits['V'].append(f"{_q.get('id')} ({_e.get('id') or '?'}) مش في البنك")
                    continue
                for _k in ('question', 'type', 'options', 'answers', 'answer',
                           'correct_index', 'explanation', 'source_pages', 'difficulty'):
                    if _b.get(_k) != _q.get(_k):
                        V += 1
                        hits['V'].append(f"{_q.get('id')} ({_e.get('id') or '?'}) {_k}")

        # H: كل عنوان شرح لازم يقع جوه المدى المعلن (أو يكون مسموح بالاسم في المرجع)
        _expl_allow = set(((ref or {}).get('expl_allow') or {}).get(name) or [])
        for _s in (d.get('explanation') or []):
            _p = _s.get('page')
            _h = str(_s.get('heading') or '?')[:45]
            if isinstance(_p, bool) or not isinstance(_p, int):
                H += 1
                hits['H'].append(f"{name} «{_h}» صفحة مش رقم: {_p!r}")
                continue
            if rng and _p in (PSET.get(f) or set()):
                continue
            if _p in _expl_allow:
                continue
            H += 1
            hits['H'].append(f"{name} «{_h}» ص{_p}" +
                             (f" برّه {rng[0]}-{rng[1]}" if rng else " (الدرس مش ليه مدى)"))

        for q in (d.get('questions') or []):
            p = item_page(q)
            qid = q.get('id') or '?'
            raw_sp = q.get('source_pages')
            # N: شكل الحقل لازم يكون رقم (أو قايمة أرقام) — لكل أنواع الأسئلة
            shape_ok = (isinstance(raw_sp, int) and not isinstance(raw_sp, bool)) or \
                       (isinstance(raw_sp, list) and raw_sp and
                        all(isinstance(x, int) and not isinstance(x, bool) for x in raw_sp))
            if not shape_ok and isinstance(raw_sp, str):
                # النص مقبول لو هو ترقيم صفحات نضيف (أرقام وفواصل بس)،
                # ومرفوض لو فيه كلام (اقتباس من الكتاب بدل رقم صفحة).
                t = re.sub(r'^\s*(?:pages?|pp?\.|صفحة|ص)\s*', '', digits(raw_sp), flags=re.I)
                shape_ok = bool(re.search(r'\d', t)) and not re.search(r'[^\d\s\-–—،,.:/]', t)
                if not shape_ok and re.search(r'\d', digits(raw_sp)) and \
                        re.search(r'(?:^|\s)(?:صفحة|ص|page|pp?\.)', digits(raw_sp), re.I):
                    shape_ok = True
            # G: الحقل بيسمّي مدى صفحات مش صفحة واحدة ("page 133-136" أو "43-46")
            if isinstance(raw_sp, str):
                tt = re.sub(r'^\s*(?:pages?|pp?\.|صفحة|ص)\s*', '', digits(raw_sp), flags=re.I)
                if re.fullmatch(r'\s*(?:page\s*)?\d+\s*(?:[-–—]\s*\d+)?\s*', tt, re.I) and \
                        re.search(r'\d\s*[-–—]\s*\d+', tt):
                    if strict:
                        G += 1
                        hits['G'].append(f"{qid} ({q.get('type')}) {raw_sp.strip()!r}")
                    else:
                        Gw += 1
                    shape_ok = True
            if not shape_ok:
                if strict:
                    N += 1
                    hits['N'].append(f"{qid} ({q.get('type')}) {str(raw_sp)[:40]!r}")
                else:
                    Nw += 1
            # Z1: الإحالة نص مش فيه رقم صفحة خالص (اقتباس من الكتاب بدل رقم)
            if isinstance(raw_sp, str) and not re.search(r'\d', digits(raw_sp)):
                Z += 1
                hits['Z'].append(f"{qid} «{raw_sp.strip()[:45]}» مش رقم صفحة")
                continue
            if p is None:
                continue
            # Z2: رقم أكبر من آخر صفحة في الكتاب = رقم ملزوق (سنة أو رقم سؤال)
            if p > book_cap:
                Z += 1
                hits['Z'].append(f"{qid} p{p} > آخر صفحة {book_cap}"
                                 + ("" if book_last else " (حد عام، طول الكتاب غير مسجل)"))
                continue
            # S: ترقيم نسبي (١-٤) في مادة كتابها كبير
            if p < 5 and book_cap >= 50 and (rng is None or rng[0] >= 5):
                if strict:
                    S += 1
                    hits['S'].append(f"{qid} p{p} (مدى {rng[0]}-{rng[1]})" if rng else f"{qid} p{p}")
                else:
                    Sw += 1
                continue
            if p in forbidden or any(a <= p <= b for a, b in orphan):
                E += 1
                hits['E'].append(f"{qid} p{p}")
                continue
            if any(a <= p <= b for a, b in qpages):
                W += 1
                hits['W'].append(f"{qid} p{p}")
            if not rng:
                continue
            if p not in (PSET.get(f) or set()):
                if qid in ALLOW_OFFRANGE:
                    X += 1
                    hits['X'].append(f"{qid} p{p} (مدى {rng[0]}-{rng[1]})")
                else:
                    C += 1
                    hits['C'].append(f"{qid} p{p} (مدى {rng[0]}-{rng[1]})")
            elif p == rng[1] and rng[1] > rng[0]:
                A += 1
                hits['A'].append(f"{qid} p{p}")
            if nrng and p == nrng[0] and nrng[0] != rng[0]:
                if shared.get((name, nname)) == p:
                    continue  # صفحة مشتركة مسموحة بين الدرسين
                if qid in ALLOW_OFFRANGE:
                    # لو الصفحة برّه المدى فهي اتحسبت في C فوق؛ هنا بنحسب بس اللي جوه المدى
                    if p in (PSET.get(f) or set()):
                        X += 1
                        hits['X'].append(f"{qid} p{p}")
                    continue
                B += 1
                hits['B'].append(f"{qid} p{p}")

    # Y: سلسلة المدى — درس بيبدأ قبل اللي قبله، أو فرق مش منطقي بين درس ودرس
    seq = [(d.get('id') or os.path.basename(f), rng, os.path.dirname(f))
           for f, d, rng in info if rng]
    seq.sort(key=lambda x: (x[2], x[1][0]))
    for (n1, r1, t1), (n2, r2, t2) in zip(seq, seq[1:]):
        if t1 != t2:
            continue
        gap = r2[0] - r1[1]
        u1 = str(n1).split('-')[0]
        u2 = str(n2).split('-')[0]
        limit = 2 if u1 == u2 else 6   # جوّه الوحدة ٠ أو ١ · بين وحدتين صفحة فاصلة عادية
        if r2[0] < r1[0] or gap < 0 or gap > limit:
            Y += 1
            hits['Y'].append('%s %d-%d → %s %d-%d (فرق %d)' % (n1, r1[0], r1[1], n2, r2[0], r2[1], gap))

    g_total = G + Gw
    items_with_pages = sum(1 for _f, _d, _r in info for _q in (_d.get('questions') or []) if item_page(_q) is not None)
    fmt_note = ''
    if g_total and items_with_pages and g_total >= items_with_pages:
        fmt_note = ' · صيغة المادة كلها مدى صفحات (تحذير صيغة مش خطأ)'
        G = 0
    print(f"{subj}: A(آخر صفحة)={A} B={B} C(برّه المدى)={C} D(تداخل)={D} R(مدى≠مرجع)={R} E(صفحة محرّمة/يتيمة)={E} W(صفحة أسئلة)={W} T(مدى مقصوص)={T} Z(مش رقم صفحة)={Z} N(شكل الحقل)={N} S(صفحة<٥)={S} G(مدى مش صفحة)={G} X(استثناء مقبول)={X} V(نسخة الامتحان≠البنك)={V} H(عنوان شرح برّه المدى)={H} Y(سلسلة المدى)={Y}" + (f" · تحذير برّه sec3: N={Nw} S={Sw} G={Gw}" if (Nw or Sw or Gw) else ""))

    per = []
    for f, d, rng in info:
        if not rng or rng[1] <= rng[0]:
            continue
        qs = [q for q in (d.get('questions') or []) if item_page(q) is not None]
        if not qs:
            continue
        n = sum(1 for q in qs if item_page(q) == rng[1])
        per.append((100.0 * n / len(qs), n, len(qs), d.get('id') or os.path.basename(f)))
    per.sort(reverse=True)
    flagged = [x for x in per if x[0] >= FLAG_A]
    if flagged:
        print(f"  علم A (≥{FLAG_A:.0f}% من بنود الدرس على آخر صفحة): " +
              " · ".join(f"{i} {n}/{t}={p:.0f}%" for p, n, t, i in flagged))
    rest = [x for x in per if x[0] < FLAG_A and x[1] > 0]
    if rest:
        print("  تحت العلم: " + " · ".join(f"{i} {n}/{t}" for p, n, t, i in rest[:12]))
    for k, label in (('E', 'صفحة محرّمة أو يتيمة'), ('W', 'صفحة أسئلة الكتاب'), ('D', 'تداخل مدى'), ('R', 'المدى ≠ المرجع'),
                     ('T', 'مدى مقصوص'), ('B', 'أول صفحة في الدرس اللي بعده'), ('C', 'برّه المدى'),
                     ('X', 'استثناء مقبول (مش خطأ)'),
                     ('Z', 'مش رقم صفحة سليم'), ('N', 'شكل source_pages غلط'),
                     ('S', 'ترقيم نسبي (<٥)'), ('G', 'مدى صفحات مش صفحة واحدة'),
                     ('V', 'نسخة الامتحان مختلفة عن البنك'), ('H', 'عنوان شرح برّه المدى'), ('Y', 'سلسلة المدى مش منطقية')):
        if hits[k]:
            print(f"  {label}: " + " · ".join(hits[k][:8]) + (" …" if len(hits[k]) > 8 else ""))
    return dict(A=A, B=B, C=C, D=D, R=R, E=E, W=W, T=T, Z=Z, N=N, S=S, G=G, X=X, V=V, H=H, Y=Y, Nw=Nw, Sw=Sw, Gw=Gw)

if __name__ == '__main__':
    args = sys.argv[1:]
    if not args:
        # كل مادة ليها دروس فعلية — المرجع اختياري (من غيره R/T مبيتفحصوش)
        args = sorted(d for d in glob.glob('content/eg/*/*')
                      if glob.glob(os.path.join(d, 'term*', '*.json')))
    tot = dict(A=0, B=0, C=0, D=0, R=0, E=0, W=0, T=0, Z=0, N=0, S=0, G=0, X=0, V=0, H=0, Y=0, Nw=0, Sw=0, Gw=0)
    for s in args:
        r = check(s, load_ref(s))
        for k in tot:
            tot[k] += r[k]
    if len(args) > 1:
        print("الإجمالي: " + " · ".join(f"{k}={v}" for k, v in tot.items() if k not in ('Nw','Sw','Gw')))
