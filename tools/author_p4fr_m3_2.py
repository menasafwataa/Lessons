#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Author 16 questions for p4 math-fr m3-2 (Mesure de masse) from the lesson text and rebuild exams."""
import json

L = 'm3-2'
P = 'content/eg/p4/math-fr/term1/%s-extra.json' % L
d = json.load(open(P, encoding='utf-8'))

def mcq(n, q, opts, ci, expl):
    return {"id": "%s-x%03d" % (L, n), "type": "mcq", "difficulty": 1, "difficulty_label": "facile",
            "origin": "extra", "question": q, "options": opts, "correct_index": ci,
            "answer": opts[ci], "explanation": expl, "source_pages": "صفحة الدرس", "page_type": "lesson"}

def tf(n, q, ci, expl):
    o = ["vrai", "faux"]
    return {"id": "%s-x%03d" % (L, n), "type": "true_false", "difficulty": 1, "difficulty_label": "facile",
            "origin": "extra", "question": q, "options": o, "correct_index": ci, "answer": o[ci],
            "explanation": expl, "source_pages": "صفحة الدرس", "page_type": "lesson"}

def fill(n, q, answers, expl):
    return {"id": "%s-x%03d" % (L, n), "type": "fill", "difficulty": 2, "difficulty_label": "moyen",
            "origin": "extra", "question": q, "options": [], "answers": answers,
            "explanation": expl, "source_pages": "صفحة الدرس", "page_type": "lesson"}

def open_q(n, q, ans, rubric):
    return {"id": "%s-x%03d" % (L, n), "type": "open", "difficulty": 3, "difficulty_label": "moyen",
            "origin": "extra", "question": q, "options": [], "correct_answer": ans,
            "rubric": rubric, "explanation": ans, "source_pages": "صفحة الدرس", "page_type": "lesson"}

qs = [
    mcq(1, "La masse mesure :",
        ["la quantité de matière d'un objet", "la longueur d'un objet", "le temps", "la température"], 0,
        "Le livre : la masse mesure la quantité de matière d'un objet."),
    mcq(2, "Quelle est l'unité principale de masse ?",
        ["le mètre", "le litre", "le gramme", "la tonne"], 2,
        "L'unité principale est le gramme."),
    mcq(3, "1 kilogramme = ?",
        ["100 g", "1 000 g", "10 g", "10 000 g"], 1,
        "1 000 grammes forment 1 kilogramme."),
    mcq(4, "1 tonne = ?",
        ["100 kg", "10 kg", "1 000 kg", "1 000 g"], 2,
        "Pour les très grandes masses : 1 tonne = 1 000 kilogrammes."),
    mcq(5, "3 kg = ? en grammes",
        ["300 g", "3 000 g", "30 000 g", "3 100 g"], 1,
        "Exemple du livre : 3 kg = 3 000 g."),
    mcq(6, "5 000 g = ? en kilogrammes",
        ["500 kg", "50 kg", "5 kg", "5 000 kg"], 2,
        "Exemple du livre : 5 000 g = 5 kg."),
    mcq(7, "4 590 g s'écrit aussi :",
        ["4 kg 5 900 g", "4 kg 590 g", "45 kg 90 g", "4 kg 59 g"], 1,
        "Le livre : on sépare les milliers, 4 590 g = 4 kg 590 g."),
    mcq(8, "7 kg 414 g = ? en grammes",
        ["7 414 g", "741 g", "74 140 g", "7 041 g"], 0,
        "Exemple du livre : 7 kg 414 g = 7 414 g."),
    mcq(9, "2 tonnes 30 kg = ? en kilogrammes",
        ["230 kg", "2 030 kg", "2 300 kg", "20 030 kg"], 1,
        "Exemple du livre : 2 tonnes 30 kg = 2 030 kg."),
    mcq(10, "Une colonie de fourmis noires pèse 3 493 grammes. Cela s'écrit aussi :",
        ["3 kg 493 g", "34 kg 93 g", "3 kg 4 930 g", "349 kg 3 g"], 0,
        "Le livre : 3 493 g = 3 kg 493 g."),
    tf(11, "1 kg = 100 g.", 1, "Faux : 1 kg = 1 000 g."),
    tf(12, "Pour convertir des kilogrammes en grammes, on multiplie par 1 000.", 0,
       "C'est l'étape 4 du livre : vers une unité plus petite, on multiplie."),
    tf(13, "Après conversion, le reste en grammes peut dépasser 999.", 1,
       "Faux : le reste en grammes ne doit pas dépasser 999."),
    fill(14, "8 kg = ...... g", ["8 000", "8000"], "Exemple du livre : 8 kg = 8 000 g."),
    fill(15, "14 kg 89 g = ...... g", ["14 089", "14089"], "Le livre : 14 kilogrammes 89 grammes = 14 089 grammes."),
    open_q(16, "Écris la masse 8 400 g de deux façons différentes.",
           "8 400 g s'écrit aussi 8 kg 400 g : on sépare les milliers pour les kilogrammes et on garde le reste en grammes.",
           [{"criterion": "الكتابة بالكيلوجرام والجرام: 8 kg 400 g", "points": 2},
            {"criterion": "الاحتفاظ بالكتابة بالجرام 8 400 g", "points": 1},
            {"criterion": "عدم تجاوز الباقي ٩٩٩ جرام", "points": 1}]),
]

auto = [q for q in qs if q['type'] in ('mcq', 'true_false', 'fill')]
assert len(auto) >= 10, len(auto)
d['questions'] = qs
exams = []
for k in range(100):
    start = (k * 7) % len(auto)
    step = 4 if len(auto) % 4 else 7
    pick = [auto[(start + j * step) % len(auto)] for j in range(10)]
    assert len({q['id'] for q in pick}) == 10, k
    exams.append({"id": "%s-exam-%d" % (L, k + 1), "order": k + 1,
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
print(L, 'questions', len(qs), 'auto', len(auto), 'exams', len(exams))
