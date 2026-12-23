#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""إضافة أوراق حقيقية من منصة أبناؤنا في الخارج (وزارة التربية والتعليم) لبنك الامتحانات.

كل ورقة هنا اتحمّلت من رابط رسمي على moelandingstagesa.blob.core.windows.net
واتقرأ نصها من الـPDF نفسه (طبقة نص، مش تخمين): العنوان في الورقة بيقول المادة والصف.
الأسئلة منقولة كما هي، والإجابات مش منشورة من الوزارة فمحسوبة من السؤال نفسه
ومكتوب ده في answer_key_note.
"""
import json
import re

BASE = "https://moelandingstagesa.blob.core.windows.net/landingexams/"
AUTH = "وزارة التربية والتعليم والتعليم الفني — منصة الاختبارات الإلكترونية لأبنائنا في الخارج"

PAPERS = [
    {
        "id": "pe-p5-scien-arch-2026-t1",
        "title": "Science — Grade 5 — Term 1 — 2026 — منصة أبنائنا في الخارج (ورقة رسمية)",
        "year": "2025/2026",
        "source_url": BASE + "2025-12-1-5-05022-1.pdf",
        "questions": [
            ("……………..…is the main source of energy for all organisms.",
             ["Food", "Water", "The sun", "The moon"], 2,
             "الشمس هي المصدر الرئيسي للطاقة لكل الكائنات الحية (تبدأ منها كل سلاسل الغذاء)."),
            ("…..............…. can make their own food.",
             ["Plants", "Humans", "Animals", "Non-living things"], 0,
             "النباتات كائنات منتجة تصنع غذاءها بنفسها بالبناء الضوئي."),
            ("In plants, ……..…. energy is converted into …………. energy.",
             ["light – chemicals", "chemicals – light", "chemicals – potential", "potential – light"], 0,
             "في البناء الضوئي تتحول الطاقة الضوئية إلى طاقة كيميائية مخزنة في الغذاء."),
            ("All of the following are considered consumers organisms except………",
             ["Hawk", "Rabbit", "Grass", "Snake"], 2,
             "العشب منتج (كائن ذاتي التغذية) وليس مستهلكًا، والباقي مستهلكات."),
            ("The increase of water temperature causes coral reefs to turn to ….. color.",
             ["green", "red", "blue", "white"], 3,
             "ارتفاع حرارة الماء يسبب ابيضاض الشعب المرجانية (coral bleaching)."),
            ("……….. return the blood that contains carbon dioxide back to the heart.",
             ["Lungs", "Vessels of phloem", "Arteries", "Veins"], 3,
             "الأوردة (veins) هي التي تعيد الدم المحمّل بثاني أكسيد الكربون إلى القلب."),
            ("The ………………….. process by which water changes to ice.",
             ["melting", "freezing", "evaporation", "condensation"], 1,
             "تحوّل الماء إلى جليد اسمه التجمد (freezing)."),
            ("Which of the following is evidence that a chemical change has occurred?",
             ["Smoke billowing", "Cracking nuts", "Squeeze a ballon filled with air", "Melting of a piece of wax"], 0,
             "تصاعد الدخان دليل على تفاعل كيميائي وتكوّن مادة جديدة، والباقي تغيرات فيزيائية."),
            ("Which of the following are compressible?",
             ["Water vapor and oxygen only", "Oxygen and nitrogen only",
              "Water vapor and nitrogen only", "Water vapor, oxygen and nitrogen"], 3,
             "الغازات كلها قابلة للانضغاط: بخار الماء والأكسجين والنيتروجين."),
            ("Ice cubs melt when they gain…………………....energy.",
             ["electricity", "heat", "sound", "light"], 1,
             "الجليد ينصهر عند اكتسابه طاقة حرارية."),
        ],
    },
    {
        "id": "pe-p5-scien-arch-2025-t1",
        "title": "Science — Grade 5 — Term 1 — 2025 — منصة أبنائنا في الخارج (ورقة رسمية)",
        "year": "2024/2025",
        "source_url": BASE + "2024-12-1-5-05022-1.pdf",
        "questions": [
            ("……… absorbs water and nutrients from the soil",
             ["The root", "The leaves", "The stem", "The flowers"], 0,
             "الجذر هو الذي يمتص الماء والأملاح المعدنية من التربة."),
            ("In plant, …………… absorbs the energy of sunlight and gives the plantʼs leaves a green color",
             ["Stem", "Chlorophyll", "Seeds", "Roots"], 1,
             "الكلوروفيل يمتص ضوء الشمس ويكسب الأوراق لونها الأخضر."),
            ("……….. are tiny pores on the surface of leaves that allow air to move into them",
             ["Xylem", "Phloem", "Stomata", "Roots hairs"], 2,
             "الثغور (stomata) فتحات دقيقة على سطح الورقة يدخل منها الهواء."),
            ("In the following food chain the …….. is considered as predators and prey together: Plant→Mouse→Snake→Hawk",
             ["hawk", "snake", "mouse", "plant"], 1,
             "الثعبان يفترس الفأر ويُفترس بواسطة الصقر، فهو مفترس وفريسة معًا."),
            ("When the predators number increases …….…..",
             ["the preys number decreases", "the preys number increases",
              "the ecosystem is not affected", "the prey’s number is not affected"], 0,
             "زيادة المفترسات تقلّل عدد الفرائس."),
            ("Small pieces of coral reef are harvesting and nurtured in …... to grow and reproduce to make coral reef again.",
             ["river", "garden", "nursery", "forest"], 2,
             "تُربّى قطع المرجان الصغيرة في مشتل (nursery) لتنمو وتتكاثر."),
            ("water can be found in a solid state in the form of ……….",
             ["steam", "Sea water", "Boiling water", "ice"], 3,
             "الحالة الصلبة للماء هي الجليد."),
            ("Anything that has mass and occupies space is called ……..…..",
             ["energy", "force", "matter", "weight"], 2,
             "المادة (matter) هي كل ما له كتلة ويشغل حيزًا."),
            ("When a substance is heated, the substance’s ….. changed",
             ["state", "mass", "particles number", "weight"], 0,
             "التسخين يغيّر حالة المادة (من صلبة إلى سائلة مثلًا)."),
            ("The change of the substance from liquid state to solid state is known as …..",
             ["freezing", "evaporation", "condensation", "melting"], 0,
             "التحول من الحالة السائلة إلى الصلبة هو التجمد."),
        ],
    },
]


def build(p):
    qs = []
    for i, (q, opts, ci, exp) in enumerate(p["questions"], 1):
        qs.append({
            "no": i, "type": "mcq", "section": None, "question": q,
            "options": opts, "answer": opts[ci], "book_page": None,
            "explanation": exp, "correct_index": ci, "correct_answer": opts[ci],
            "page_source": "not_recorded",
        })
    return {
        "id": p["id"], "title": p["title"], "year": p["year"], "term": "الفصل الدراسي الأول",
        "grade": "الصف الخامس الابتدائي", "paper_class": "official_administered",
        "authority": AUTH, "source_url": p["source_url"], "source_url_alt": "",
        "question_count": len(qs), "total_marks": None, "official_answer_key": False,
        "answer_key_note": "الورقة الرسمية منشورة بدون مفتاح إجابة؛ الإجابات محسوبة من السؤال نفسه ومراجَعة على المنهج.",
        "questions": qs,
    }


def main():
    path = "content/eg/p5/science-en/term1/past-exams.json"
    with open(path, encoding="utf-8") as f:
        d = json.load(f)
    before = json.loads(json.dumps(d))
    have = {e.get("id") for e in d["exams"]}
    added = 0
    for p in PAPERS:
        if p["id"] in have:
            continue
        d["exams"].insert(added, build(p))
        added += 1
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


    exams = d["exams"]
    real = sum(1 for e in exams if "مولَّد" not in str(e.get("authority") or ""))
    gen = len(exams) - real
    classes = {}
    for e in exams:
        k = e.get("paper_class") or "unknown"
        classes[k] = classes.get(k, 0) + 1
    d["exam_count"] = len(exams)
    d["provenance"] = merged_provenance(d.get("provenance"),
                                        {"real_papers": real, "generated_papers": gen, "by_class": classes},
                                        exams)
    sentence = ("من %d ورقة في الملف: %d ورقة حقيقية من مصادر منشورة، و%d ورقة مولَّدة من شرح الدرس "
                "(مصنَّفة generated_practice ومش منسوبة لأي جهة رسمية)." % (len(exams), real, gen))
    d["note"] = refreshed_note(d.get("note"), sentence)
    guard(path, before, d)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
        f.write("\n")
    print("added", added, "total", len(d["exams"]), "real", real)


if __name__ == "__main__":
    main()
