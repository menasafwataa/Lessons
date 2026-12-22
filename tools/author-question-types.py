#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""توليد أسئلة صح/غلط + أكمل + مقالي من محتوى الدرس نفسه.

مفيش أي حقيقة من برّه الدرس، ومفيش جملة مصنوعة من الصفر:
- صح/غلط (صح): جملة من شرح الدرس بالنص الحرفي.
- صح/غلط (غلط): نفس الجملة بعد تبديل واحد مؤكد من نفس الدرس:
    * إجابة سؤال من بنك الدرس بتتبدّل باختيار غلط من نفس السؤال (الاختيار الغلط
      من نفس النوع، فالجملة تفضل سليمة ومعناها بيبقى غلط)، أو
    * رقم بيتغيّر لرقم تاني من الدرس، أو اسم بين «» بيتغيّر لاسم تاني، أو
    * تعريف «أ هو ب» بيتغيّر بتعريف تاني من نفس الدرس.
  والتفسير بيقول الجملة الصح كاملة.
- أكمل: جملة من الشرح وبيتشال منها المصطلح المعرَّف أو إجابة سؤال من البنك أو رقم
  أو اسم بين «» — كلهم موجودين في الجملة نفسها.
- مقالي: عنوان من عناوين شرح الدرس + إجابة نموذجية من فقرات نفس القسم + نقاط تصحيح
  من نفس الفقرات.

الأسئلة بتتضاف على البنك (ما بتتشالش أسئلة)، والامتحانات ما بتتلمسش خالص،
والأسئلة الجديدة ما بتدخلش أي امتحان.

الاستخدام:
  python3 tools/author-question-types.py content/eg/p4/science/term1/u1-l1.json
  python3 tools/author-question-types.py --dir content/eg/p4/science/term1 --limit 5
  python3 tools/author-question-types.py --dir ... --dry      (معاينة من غير كتابة)
  python3 tools/author-question-types.py --dir ... --stats    (المتاح لكل درس)
  python3 tools/author-question-types.py ... --tf 6 --fill 6 --open 5
"""
import json
import os
import re
import sys

DOTS = "......"
MAX_FILE = 400 * 1024
ARW = r"\u0600-\u06FF"

# أقسام مش مصدر لأسئلة: مقدمة الدرس وخطوات مرتبة (بتكرر فقرات الأقسام)
SKIP_HEAD = re.compile(r"هنعمل إيه|ماذا نتعلم|خطوات مرتبة|تدريبات|أهداف")
# جمل بتتكلم عن الدرس نفسه أو عن صفحة الكتاب — مش معلومة تتسأل
META = re.compile(r"صفحة|الكتاب|هنتعلم|هنعرف|هنتعرف|هنعمل|الدرس ده|النهاردة|هتشوف|هتتعلم|هنتدرب|هنتكلم|هنشوف|في أول الدرس")
AR_NUM = re.compile(r"[٠-٩]+|[0-9]+")
QUOTED = re.compile(r"«([^»]{2,40})»")
AR_DEF = re.compile(r"^(.{3,42}?)\s+(هو|هي|هما)\s+(.{10,160})$")
PREP_START = re.compile(r"^(في|من|على|عن|إلى|الى|ب|ل|ك|مع|حتى|عند|بين|زي|عشان|لأن|لان|يعني|بس|لكن|كمان|ولو|لو)\b")
# سطور مش جمل: قوايم كلمات، أمثلة أخطاء، ترجمة كلمة بكلمة
BAD_LINE = re.compile(r"[·•←]|^غلطة|^(?:تاني|تالت|رابع|خامس|سادس)?\s*خطأ|^مثلاً|^مثال|^خطأ\b|[A-Za-z]{2,}\s*=")
AR_WORD = re.compile(r"[\u0600-\u06FF]{2,}")

STOP = set("""
من في على إلى عن أن إن ما لا هو هي هم كل بعض بعد قبل مع بين حتى إذا لو لكن بس ده دي دا اللي التي الذي
كان كانت يكون تكون فيه فيها منه منها عليه عليها له لها زي كده كذلك أيضا ثم أو و
""".split())

BAD_TERMS = set("صح غلط خطأ صواب نعم لا أيوة ايوة".split())
# اختيارات مش صالحة كبديل في جملة: ضمائر وكلمات عامة
BAD_DIST = re.compile(r"^(كل|كلها|كلهم|جميع|بعض|أي|ايه|هو|هي|هم|اللي|الذي|التي|يمكن|لازم|ممكن|فيه|فيها)\b")


def clean(text):
    s = str(text or "").replace("\u200f", "").replace("\u200e", "")
    s = re.sub(r"^[\s٠-٩0-9]+[.)\-]\s*", "", s)      # ترقيم في أول الجملة
    s = re.sub(r"\s+", " ", s).strip()
    return s


def norm_key(s):
    s = clean(s)
    s = re.sub(r"[أإآ]", "ا", s).replace("ى", "ي").replace("ة", "ه")
    s = re.sub(r"[\u064B-\u0652\u0670\u0640]", "", s)
    s = re.sub(r"[^\w\u0600-\u06FF ]+", " ", s)
    return re.sub(r"\s+", " ", s).strip().lower()


def answer_variants(ans):
    """صور الكتابة المعقولة لنفس الكلمة (من غير صور مكسورة)."""
    out = []
    seen = set()

    def add(v):
        v = re.sub(r"\s+", " ", str(v or "")).strip(" .،")
        if v and len(v) <= 80 and norm_key(v) not in seen:
            seen.add(norm_key(v))
            out.append(v)

    add(ans)
    no_paren = re.sub(r"\([^)]*\)", " ", ans)
    add(no_paren)
    m = re.search(r"\(([A-Za-z0-9 .\-]+)\)", ans)
    if m:
        add(m.group(1))
    stripped = re.sub(r"^ال", "", str(ans))
    if stripped != ans:
        add(stripped)
    plain = re.sub(r"[أإآ]", "ا", str(ans)).replace("ى", "ي").replace("ة", "ه")
    add(plain)
    if stripped != ans:
        add(re.sub(r"[أإآ]", "ا", stripped).replace("ى", "ي").replace("ة", "ه"))
    return out


def lesson_sentences(d):
    out = []
    for sec in d.get("explanation") or []:
        head = clean(sec.get("heading") or "")
        if not head or SKIP_HEAD.search(head):
            continue
        for body in sec.get("body") or []:
            s = clean(body)
            if not s:
                continue
            out.append({"head": head, "page": sec.get("page"), "text": s})
    return out


def usable(s):
    t = s["text"]
    if META.search(t) or BAD_LINE.search(t):
        return False
    if len(AR_WORD.findall(t)) < 4:
        return False
    if len(t) < 30 or len(t) > 200:
        return False
    if "؟" in t:
        return False
    if len(t.split()) < 5:
        return False
    return True


def definition(s):
    m = AR_DEF.match(s["text"])
    if not m:
        return None
    subj, verb, pred = m.group(1).strip(), m.group(2), m.group(3).strip()
    if len(subj.split()) > 4 or not pred or PREP_START.match(subj):
        return None
    return {"subj": subj, "verb": verb, "pred": pred}


def numbers(sentences):
    out = []
    for s in sentences:
        for n in AR_NUM.findall(s["text"]):
            if n not in out:
                out.append(n)
    return out


def quotes(sentences):
    out = []
    for s in sentences:
        for q in QUOTED.findall(s["text"]):
            if q not in out:
                out.append(q)
    return out


def lexicon(d):
    """إجابات أسئلة البنك -> الاختيارات الغلط بتاعتها (من نفس السؤال)."""
    lex = {}
    for q in d.get("questions") or []:
        if (q.get("type") or "mcq") != "mcq":
            continue
        opts = [str(o).strip() for o in (q.get("options") or [])]
        ans = str(q.get("answer") or "").strip()
        ci = q.get("correct_index")
        if not ans and isinstance(ci, int) and 0 <= ci < len(opts):
            ans = opts[ci]
        if not ans or ans in BAD_TERMS or AR_NUM.fullmatch(ans):
            continue
        if len(ans) < 3 or len(ans) > 40 or len(ans.split()) > 4:
            continue
        if PREP_START.match(ans):
            continue
        dist = [o for o in opts if o and o != ans and 2 < len(o) <= 32 and len(o.split()) <= 4]
        if not dist:
            continue
        lex.setdefault(ans, [])
        for o in dist:
            if o not in lex[ans]:
                lex[ans].append(o)
    return lex


def term_rx(terms):
    if not terms:
        return None
    body = "|".join(re.escape(t) for t in sorted(terms, key=len, reverse=True))
    return re.compile(r"(?<![%s])(%s)(?![%s])" % (ARW, body, ARW))


def score(s):
    """جملة كويسة للسؤال: تعريف أو حقيقة واضحة، مش قايمة ولا تشبيه."""
    t = s["text"]
    sc = 0
    if definition(s):
        sc += 3
    if AR_NUM.search(t):
        sc += 1
    if 40 <= len(t) <= 130:
        sc += 1
    if ":" in t:
        sc -= 3
    if t.startswith(("زي", "فنكتب", "لو ", "يعني", "بس ", "وكمان", "بعد كده")):
        sc -= 2
    if " زي " in t or "زي ما" in t:
        sc -= 1
    if "«" in t:
        sc -= 1
    if "،" in t and len(t) > 150:
        sc -= 1
    return sc


def trim_words(text, limit):
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if " " in cut:
        cut = cut[:cut.rfind(" ")]
    return cut.rstrip(" ،,.:") + "…"


def rubric_line(sentence):
    s = clean(sentence)
    if len(s) <= 170:
        return s
    for sep in ("،", ":", "؛", " — "):
        if sep in s:
            head = s.split(sep)[0].strip()
            if 25 <= len(head) <= 170:
                return head + "."
    return trim_words(s, 150)


def clean_heading(h):
    h = clean(h)
    h = re.sub(r"^صفحة\s*[٠-٩0-9]+\s*[:：\-–—]\s*", "", h)
    h = re.sub(r"[:：\-–—]+\s*$", "", h).strip()
    h = h.rstrip("؟?!.،")
    return h.strip()


def page_of(s):
    p = s.get("page")
    if isinstance(p, int):
        return [p]
    return p if p else ""


PROMPTS = [
    "اشرح «%s» بأسلوبك في حدود ٤-٦ سطور، واذكر مثالًا من الدرس.",
    "لخّص «%s» في ٣-٤ سطور بكلامك، واذكر أهم فكرة فيه.",
    "اذكر ما تعرفه عن «%s» من الدرس، مع مثال من الشرح.",
    "وضّح «%s» في سطرين، وبيّن ليه هو مهم في الدرس.",
    "اكتب فقرة قصيرة عن «%s» توضح فيها الفكرة الأساسية بمثال من الدرس.",
]


def next_qnum(lesson_id, qs):
    best = 0
    for q in qs:
        m = re.search(r"-q(\d+)$", str(q.get("id") or ""))
        if m:
            best = max(best, int(m.group(1)))
    return best + 1


def blank_candidate(text, rx):
    """(سؤال بالفراغ، الإجابة) من جملة الدرس نفسها."""
    dm = AR_DEF.match(text)
    if dm and not PREP_START.match(dm.group(1).strip()):
        return text[:dm.start(1)] + DOTS + text[dm.end(1):], dm.group(1).strip()
    if rx:
        for mm in rx.finditer(text):
            term = mm.group(1)
            if len(term) < 4 or term in STOP or PREP_START.match(term):
                continue
            if text.count(term) != 1:
                continue
            q = text[:mm.start()] + DOTS + text[mm.end():]
            if len(q) >= 30:
                return q, term
    mm = AR_NUM.search(text)
    if mm:
        return text[:mm.start()] + DOTS + text[mm.end():], mm.group(0)
    qq = QUOTED.findall(text)
    if qq and text.count("«%s»" % qq[0]) == 1:
        return text.replace("«%s»" % qq[0], DOTS, 1), qq[0]
    return None


def false_candidate(text, rx, lex, nums, qts, defs, exclude=()):
    """(جملة غلط، الجملة الصح) — تبديل واحد مؤكد من نفس الدرس."""
    if rx:
        for mm in rx.finditer(text):
            term = mm.group(1)
            if text.count(term) != 1 or len(term) < 3 or norm_key(term) in exclude:
                continue
            if " " in term:
                continue
            def ok(o):
                return (norm_key(o) != norm_key(term) and o not in text
                        and " " not in o.strip() and not BAD_DIST.match(o)
                        and not AR_NUM.search(o))
            alts = [o for o in lex.get(term, []) if ok(o)
                    and (o.startswith("ال") == term.startswith("ال"))
                    and abs(len(o) - len(term)) <= 6]
            if not alts:
                alts = [o for o in lex.get(term, []) if ok(o)]
            if alts:
                return text[:mm.start()] + alts[0] + text[mm.end():], text
    mm = AR_NUM.search(text)
    if mm and text.count(mm.group(0)) == 1:
        original = mm.group(0)
        alts = [x for x in nums if norm_key(x) != norm_key(original) and x not in text]
        same = [x for x in alts if len(x) == len(original)
                and (x in "٠١٢٣٤٥٦٧٨٩") == (original in "٠١٢٣٤٥٦٧٨٩")]
        pick = same or alts
        if pick:
            return text[:mm.start()] + pick[0] + text[mm.end():], text
    qq = QUOTED.findall(text)
    if qq:
        alts = [a for a in qts if norm_key(a) != norm_key(qq[0])]
        if alts:
            return text.replace("«%s»" % qq[0], "«%s»" % alts[0], 1), text
    dfn = definition({"text": text})
    if dfn:
        others = [x for x in defs if norm_key(x["pred"]) != norm_key(dfn["pred"])]
        if others:
            return "%s %s %s" % (dfn["subj"], dfn["verb"], others[0]["pred"]), text
    return None


def build(d):
    """بيرجّع (أسئلة جديدة، إحصائية). مفيش كتابة هنا."""
    lesson_id = d.get("lesson") or ""
    qs = d.get("questions") or []
    sents = lesson_sentences(d)
    pool = [s for s in sents if usable(s)]
    lex = lexicon(d)
    rx = term_rx(list(lex.keys()))
    nums = numbers(sents)
    qts = quotes(sents)
    defs = [x for x in (definition(s) for s in pool) if x]

    ranked = sorted(pool, key=lambda s: -score(s))
    used = set()
    tf_true, tf_false, fills, opens = [], [], [], []

    def free(s):
        return norm_key(s["text"]) not in used

    # ١) أكمل — الأصعب في التوفّر (بيحتاج جملة فيها مصطلح/رقم)، بياخد أولوية
    for s in ranked:
        if len(fills) >= 6:
            break
        if not free(s):
            continue
        r = blank_candidate(s["text"], rx)
        if not r:
            continue
        fills.append({"s": s, "question": r[0], "answer": r[1]})
        used.add(norm_key(s["text"]))

    # ٢) غلط — جملة فيها تبديل مؤكد من نفس الدرس.
    #    الأول من الجمل اللي ما استخدمتش، وبعد كده من جمل الأكمل بكلمة تانية،
    #    عشان الدرس ما يطلعش كله «صح» والطالب يخمّن.
    fill_term = {norm_key(f["s"]["text"]): {norm_key(f["answer"])} for f in fills}
    for allow_used in (False, True):
        for s in ranked:
            if len(tf_false) >= 3:
                break
            if not allow_used and not free(s):
                continue
            if allow_used and norm_key(s["text"]) not in fill_term:
                continue
            r = false_candidate(s["text"], rx, lex, nums, qts, defs,
                                exclude=fill_term.get(norm_key(s["text"]), set()))
            if not r or norm_key(r[0]) == norm_key(s["text"]):
                continue
            if any(norm_key(x["statement"]) == norm_key(r[0]) for x in tf_false):
                continue
            tf_false.append({"s": s, "statement": r[0], "fix": r[1]})
            used.add(norm_key(s["text"]))

    # ٣) صح — أعلى الجمل تقييمًا
    for s in ranked:
        if len(tf_true) >= 3:
            break
        if not free(s) or score(s) < 0:
            continue
        tf_true.append({"s": s, "statement": s["text"]})
        used.add(norm_key(s["text"]))

    # ٤) مقالي — قسم لكل سؤال، إجابة من فقرات القسم
    secs = []
    for sec in d.get("explanation") or []:
        h = clean(sec.get("heading") or "")
        if not h or SKIP_HEAD.search(h):
            continue
        body = [clean(b) for b in sec.get("body") or []
                if clean(b) and not META.search(clean(b)) and not BAD_LINE.search(clean(b))
                and len(AR_WORD.findall(clean(b))) >= 4]
        if body:
            secs.append({"heading": clean_heading(h) or h, "page": sec.get("page"), "body": body})
    order = []
    seen_heads = set()
    for sec in secs:
        if len(order) < 5 and norm_key(sec["heading"]) not in seen_heads:
            seen_heads.add(norm_key(sec["heading"]))
            order.append((sec, 0))
    for rnd in range(1, len(PROMPTS)):
        for sec in secs:
            if len(order) < 5 and norm_key(sec["heading"]) not in seen_heads:
                seen_heads.add(norm_key(sec["heading"]))
                order.append((sec, rnd))
    for sec, rnd in order:
        model = " ".join(sec["body"][:3])[:600].strip()
        crit = [rubric_line(b) for b in sec["body"][:3]]
        crit = [c for c in crit if c]
        if not model or not crit:
            continue
        opens.append({
            "prompt": PROMPTS[rnd % len(PROMPTS)] % sec["heading"],
            "model": model,
            "rubric": [{"criterion": c, "points": 1} for c in crit[:3]],
            "page": sec["page"],
        })

    # ٥) تحويلها لأسئلة
    out = []
    n = next_qnum(lesson_id, qs)
    seq = []
    for i in range(max(len(tf_true), len(tf_false))):
        if i < len(tf_true):
            seq.append(("tf", tf_true[i]))
        if i < len(tf_false):
            seq.append(("tf", tf_false[i]))
    seq += [("fill", f) for f in fills]
    seq += [("open", o) for o in opens]

    seen = {norm_key(q.get("question")) for q in qs}
    for kind, item in seq:
        if kind == "tf":
            value = "fix" not in item
            q = {
                "id": "%s-q%02d" % (lesson_id, n),
                "type": "true_false", "difficulty": 4, "difficulty_label": "صعب", "origin": "book",
                "question": item["statement"], "options": ["صح", "غلط"],
                "correct_index": 0 if value else 1,
                "answer": "صح" if value else "خطأ",
                "explanation": ("الجملة مطابقة لنص شرح الدرس." if value
                                else "الجملة غلط — الصح: " + item["fix"]),
                "source_pages": page_of(item["s"]),
            }
        elif kind == "fill":
            variants = answer_variants(item["answer"])
            q = {
                "id": "%s-q%02d" % (lesson_id, n),
                "type": "fill", "difficulty": 5, "difficulty_label": "صعب جدًا", "origin": "book",
                "question": item["question"], "options": [], "answers": variants, "case_sensitive": False,
                "answer": variants[0] if variants else item["answer"],
                "explanation": "الإجابة من نص الدرس: " + item["answer"] + ".",
                "source_pages": page_of(item["s"]),
            }
        else:
            q = {
                "id": "%s-q%02d" % (lesson_id, n),
                "type": "open", "difficulty": 2, "difficulty_label": "سهل", "origin": "book",
                "question": item["prompt"], "options": [], "correct_answer": item["model"],
                "answer": item["model"], "explanation": "",
                "source_pages": ([item["page"]] if isinstance(item["page"], int)
                                 else ("صفحة الكتاب %s" % item["page"] if item["page"] else "")),
                "rubric": item["rubric"],
            }
        k = norm_key(q["question"])
        if k in seen:
            continue
        seen.add(k)
        n += 1
        out.append(q)
    stats = {"tf_true": len(tf_true), "tf_false": len(tf_false), "fill": len(fills), "open": len(opens)}
    return out, stats


def dump_like(path, data):
    """بيكتب بنفس تنسيق الملف الأصلي (مضغوط / مسافتين / مسافة) عشان الـpatch يفضل صغير."""
    raw = open(path, encoding="utf-8").read()
    if "\n" not in raw.strip():
        txt = json.dumps(data, ensure_ascii=False, separators=(",", ":"))
    elif raw.startswith('{\n  "'):
        txt = json.dumps(data, ensure_ascii=False, indent=2)
    else:
        txt = json.dumps(data, ensure_ascii=False, indent=1)
    if raw.endswith("\n"):
        txt += "\n"
    open(path, "w", encoding="utf-8").write(txt)


def author(path, n_tf=8, n_fill=7, n_open=5, dry=False, stats_only=False):
    d = json.load(open(path, encoding="utf-8"))
    new, stats = build(d)
    tf = [q for q in new if q["type"] == "true_false"][:n_tf]
    fl = [q for q in new if q["type"] == "fill"][:n_fill]
    op = [q for q in new if q["type"] == "open"][:n_open]
    keep = tf + fl + op
    lesson_id = d.get("lesson") or os.path.basename(path).replace(".json", "")
    base = next_qnum(lesson_id, d.get("questions") or [])
    for i, q in enumerate(keep):
        q["id"] = "%s-q%02d" % (lesson_id, base + i)
    before = len(d.get("questions") or [])
    if stats_only:
        return {"file": path, "stats": stats, "size": os.path.getsize(path),
                "kept": len(keep), "tf": len(tf), "fill": len(fl), "open": len(op),
                "before": before, "total": before}
    if not dry and keep:
        d["questions"] = (d.get("questions") or []) + keep
        dump_like(path, d)
    return {"file": path, "stats": stats, "size": os.path.getsize(path),
            "before": before, "total": before + len(keep), "kept": len(keep),
            "tf": len(tf), "fill": len(fl), "open": len(op)}


def main():
    args = sys.argv[1:]
    dry = "--dry" in args
    stats_only = "--stats" in args

    def opt(name, default):
        return int(args[args.index(name) + 1]) if name in args else default

    n_tf, n_fill, n_open = opt("--tf", 8), opt("--fill", 7), opt("--open", 5)
    files = []
    if "--dir" in args:
        folder = args[args.index("--dir") + 1]
        files = [os.path.join(folder, f) for f in sorted(os.listdir(folder))
                 if re.match(r"^(u|m|t)\d+-l\d+\.json$", f)]
        if "--limit" in args:
            files = files[:int(args[args.index("--limit") + 1])]
    else:
        skip = {"--dry", "--stats"}
        i = 0
        while i < len(args):
            a = args[i]
            if a in ("--dir", "--limit", "--tf", "--fill", "--open"):
                i += 2
                continue
            if a not in skip:
                files.append(a)
            i += 1
    if not files:
        print("مفيش ملفات. استخدم --dir <مجلد> أو مسار ملف.")
        return 1
    for f in files:
        r = author(f, n_tf, n_fill, n_open, dry, stats_only)
        flag = ""
        if r["size"] > MAX_FILE:
            flag += "  !! أكبر من ٤٠٠ كيلو"
        if r["kept"] < n_tf + n_fill + n_open:
            flag += "  (المتاح أقل من المستهدف)"
        if stats_only:
            print("%-46s متاح: صح %d · غلط %d · أكمل %d · مقالي %d%s"
                  % (os.path.basename(f), r["stats"]["tf_true"], r["stats"]["tf_false"],
                     r["stats"]["fill"], r["stats"]["open"], flag))
        else:
            print("%-46s %3d→%3d · صح/غلط %d · أكمل %d · مقالي %d%s"
                  % (os.path.basename(f), r["before"], r["total"], r["tf"], r["fill"], r["open"], flag))
    print(("(معاينة من غير كتابة) " if dry else "") + "اتعمل %d ملف" % len(files))
    return 0


if __name__ == "__main__":
    sys.exit(main())
