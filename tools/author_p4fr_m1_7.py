#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Author 15 questions for p4 math-fr m1-7 from the lesson text and rebuild its exams."""
import json

P = 'content/eg/p4/math-fr/term1/m1-7-extra.json'
d = json.load(open(P, encoding='utf-8'))

def mcq(n, q, opts, ci, expl):
    return {"id": "m1-7-x%03d" % n, "type": "mcq", "difficulty": 1, "difficulty_label": "facile",
            "origin": "extra", "question": q, "options": opts, "correct_index": ci,
            "answer": opts[ci], "explanation": expl, "source_pages": "صفحة الدرس", "page_type": "lesson"}

def tf(n, q, ci, expl):
    o = ["vrai", "faux"]
    return {"id": "m1-7-x%03d" % n, "type": "true_false", "difficulty": 1, "difficulty_label": "facile",
            "origin": "extra", "question": q, "options": o, "correct_index": ci, "answer": o[ci],
            "explanation": expl, "source_pages": "صفحة الدرس", "page_type": "lesson"}

def fill(n, q, answers, expl):
    return {"id": "m1-7-x%03d" % n, "type": "fill", "difficulty": 2, "difficulty_label": "moyen",
            "origin": "extra", "question": q, "options": [], "answers": answers,
            "explanation": expl, "source_pages": "صفحة الدرس", "page_type": "lesson"}

def open_q(n, q, ans, rubric):
    return {"id": "m1-7-x%03d" % n, "type": "open", "difficulty": 3, "difficulty_label": "moyen",
            "origin": "extra", "question": q, "options": [], "correct_answer": ans,
            "rubric": rubric, "explanation": ans, "source_pages": "صفحة الدرس", "page_type": "lesson"}

qs = [
    mcq(1, "« L'ordre croissant » veut dire :",
        ["du plus grand au plus petit", "du plus petit au plus grand", "au hasard", "les nombres pairs d'abord"], 1,
        "Le livre : l'ordre croissant va du plus petit au plus grand."),
    mcq(2, "« L'ordre décroissant » veut dire :",
        ["du plus petit au plus grand", "les nombres pairs d'abord", "du plus grand au plus petit", "au hasard"], 2,
        "Le livre : l'ordre décroissant va du plus grand au plus petit."),
    mcq(3, "Range dans l'ordre croissant : 4 826 ; 7 315 ; 9 264.",
        ["9 264 ; 7 315 ; 4 826", "4 826 ; 7 315 ; 9 264", "7 315 ; 4 826 ; 9 264", "4 826 ; 9 264 ; 7 315"], 1,
        "L'exemple du livre : l'ordre croissant est 4 826, puis 7 315, puis 9 264."),
    mcq(4, "Range dans l'ordre décroissant : 4 826 ; 7 315 ; 9 264.",
        ["9 264 ; 7 315 ; 4 826", "4 826 ; 7 315 ; 9 264", "4 826 ; 9 264 ; 7 315", "7 315 ; 9 264 ; 4 826"], 0,
        "L'ordre décroissant est l'inverse de l'ordre croissant."),
    mcq(5, "Dans la liste 48 265 ; 51 487 ; 9 264, quel est le plus petit nombre ?",
        ["48 265", "51 487", "9 264", "ils sont égaux"], 2,
        "9 264 a quatre chiffres : c'est le plus petit, car il a le moins de chiffres."),
    mcq(6, "Quel nombre vient juste après 4 826 ?",
        ["4 826", "4 836", "4 827", "4 916"], 2,
        "Exemple du livre : après 4 826 vient 4 827."),
    mcq(7, "Quel nombre vient juste avant 7 316 ?",
        ["7 315", "7 306", "7 216", "7 317"], 0,
        "Exemple du livre : avant 7 316 vient 7 315."),
    mcq(8, "Après avoir rangé une liste de nombres, que faut-il vérifier ?",
        ["que le plus grand est écrit en premier", "que chaque nombre apparaît une seule fois et que l'ordre est respecté",
         "qu'il y a dix nombres", "que tous les nombres sont pairs"], 1,
        "L'étape 7 du livre : vérifier que chaque nombre apparaît une seule fois et que l'ordre est bon."),
    tf(9, "Croissant veut dire du plus grand au plus petit.", 1,
       "Faux : croissant veut dire du plus petit au plus grand."),
    tf(10, "Si on lit une liste croissante à l'envers, on obtient la liste décroissante des mêmes nombres.", 0,
       "L'idée essentielle : les deux ordres sont deux images inversées l'une de l'autre."),
    tf(11, "Pour comparer 48 265 et 9 264, il suffit de comparer les premiers chiffres.", 1,
       "Faux : il faut d'abord compter les chiffres, car 9 264 a moins de chiffres."),
    fill(12, "Dans l'ordre croissant, on écrit d'abord le plus ...... nombre.", ["petit"],
         "L'ordre croissant commence par le plus petit nombre."),
    fill(13, "Le nombre qui vient juste après 9 264 est ......", ["9 265", "9265"],
         "Après 9 264 vient 9 265."),
    open_q(14, "Explique avec tes mots comment ranger trois nombres dans l'ordre décroissant.",
           "On cherche le plus grand des trois nombres et on l'écrit en premier, puis on cherche le plus grand des nombres restants, et enfin on écrit le dernier nombre. On vérifie ensuite que chaque nombre n'apparaît qu'une seule fois et que chaque nombre est plus petit que celui qui le précède.",
           [{"criterion": "ذكر البحث عن الأكبر أولًا ثم الأكبر من الباقي", "points": 2},
            {"criterion": "ذكر الترتيب من الأكبر إلى الأصغر", "points": 2},
            {"criterion": "ذكر التحقق من عدم تكرار الأعداد", "points": 1}]),
    open_q(15, "Écris la liste 7 315 ; 4 826 ; 9 264 dans l'ordre croissant, puis dans l'ordre décroissant.",
           "Ordre croissant : 4 826 ; 7 315 ; 9 264. Ordre décroissant : 9 264 ; 7 315 ; 4 826.",
           [{"criterion": "الترتيب التصاعدي صحيح", "points": 2},
            {"criterion": "الترتيب التنازلي صحيح", "points": 2},
            {"criterion": "استخدام كل الأعداد مرة واحدة", "points": 1}]),
]

auto = [q for q in qs if q['type'] in ('mcq', 'true_false', 'fill')]
assert len(auto) >= 10, len(auto)
d['questions'] = qs
exams = []
for k in range(100):
    start = (k * 7) % len(auto)
    pick = [auto[(start + j * 3) % len(auto)] for j in range(10)]
    assert len({q['id'] for q in pick}) == 10, k
    exams.append({"id": "m1-7-exam-%d" % (k + 1), "order": k + 1,
                  "title": "امتحان إضافي %d — تدريب من الدرس" % (k + 1), "level": k + 1,
                  "level_label": "تدريب إضافي %d" % (k + 1), "total_score": 100, "pass_percentage": 60,
                  "pass_score": 60, "duration_minutes": 15,
                  "questions": [{"question_id": q['id'], "score": 10,
                                 "question": {kk: vv for kk, vv in q.items() if kk != 'id'}} for q in pick]})
d['exams'] = exams
d['question_count'] = len(qs)
d['exam_count'] = len(exams)
json.dump(d, open(P, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(P, 'a').write('\n')
print('questions', len(qs), 'auto', len(auto), 'exams', len(exams))
