#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Author 16 questions for p4 math-fr m3-4 (Les unités de temps) from the lesson text and rebuild exams."""
import json

L = 'm3-4'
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
    mcq(1, "1 minute = ?",
        ["60 secondes", "100 secondes", "24 secondes", "30 secondes"], 0,
        "Le livre : 1 minute = 60 secondes."),
    mcq(2, "1 heure = ?",
        ["100 minutes", "60 minutes", "24 minutes", "30 minutes"], 1,
        "Le livre : 1 heure = 60 minutes."),
    mcq(3, "1 jour = ?",
        ["12 heures", "60 heures", "24 heures", "7 heures"], 2,
        "Le livre : 1 jour = 24 heures."),
    mcq(4, "1 semaine = ?",
        ["7 jours", "24 jours", "10 jours", "60 jours"], 0,
        "Le livre : 1 semaine = 7 jours."),
    mcq(5, "2 heures = ? en minutes",
        ["100 minutes", "120 minutes", "60 minutes", "240 minutes"], 1,
        "Tableau du livre : 2 heures = 120 minutes."),
    mcq(6, "3 heures = ? en minutes",
        ["300 minutes", "60 minutes", "180 minutes", "240 minutes"], 2,
        "Tableau du livre : 3 heures = 180 minutes."),
    mcq(7, "10 heures 30 minutes = ? en minutes",
        ["130 minutes", "630 minutes", "1 030 minutes", "603 minutes"], 1,
        "Exemple du livre : 10 heures 30 minutes = 630 minutes."),
    mcq(8, "6 minutes 15 secondes = ? en secondes",
        ["75 secondes", "615 secondes", "375 secondes", "90 secondes"], 2,
        "Exemple du livre : 6 minutes 15 secondes = 375 secondes."),
    mcq(9, "4 jours 20 heures = ? en heures",
        ["116 heures", "24 heures", "420 heures", "96 heures"], 0,
        "Exemple du livre : 4 jours 20 heures = 116 heures."),
    mcq(10, "240 minutes de sieste font :",
        ["24 heures", "4 heures", "2 heures", "40 heures"], 1,
        "Exemple du livre : 240 minutes de sieste font 4 heures."),
    tf(11, "1 jour = 12 heures.", 1, "Faux : 1 jour = 24 heures."),
    tf(12, "Les unités de temps suivent le système décimal.", 1,
       "Faux : on ne multiplie pas par 10 ou par 100, mais par 60 ou par 24."),
    tf(13, "2 semaines = 14 jours.", 0, "Tableau du livre : 2 semaines = 14 jours."),
    fill(14, "2 jours = ...... heures", ["48", "٤٨"], "Tableau du livre : 2 jours = 48 heures."),
    fill(15, "3 heures = ...... minutes", ["180", "١٨٠"], "Tableau du livre : 3 heures = 180 minutes."),
    open_q(16, "Explique pourquoi on ne peut pas convertir les heures en minutes en multipliant par 100.",
           "Parce que les unités de temps ne suivent pas le système décimal : 1 heure = 60 minutes et non 100 minutes. On multiplie donc par 60, puis on ajoute les minutes qui accompagnent la durée.",
           [{"criterion": "ذكر أن وحدات الزمن مش عشرية", "points": 2},
            {"criterion": "ذكر أن الساعة ٦٠ دقيقة", "points": 2},
            {"criterion": "ذكر إضافة الدقائق بعد التحويل", "points": 1}]),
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
