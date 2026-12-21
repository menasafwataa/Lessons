#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Author 16 questions for p4 math-fr m3-7 (Application de la mesure 2) from the lesson text and rebuild exams."""
import json

L = 'm3-7'
P = 'content/eg/p4/math-fr/term1/%s-extra.json' % L
d = json.load(open(P, encoding='utf-8'))

def mcq(n, q, opts, ci, expl):
    return {"id": "%s-x%03d" % (L, n), "type": "mcq", "difficulty": 2, "difficulty_label": "moyen",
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
    mcq(1, "Ayman boit 500 millilitres d'eau quatre fois par jour. Combien boit-il par jour ?",
        ["2 000 mL", "1 500 mL", "2 500 mL", "500 mL"], 0,
        "Exemple du livre : 500 mL × 4 = 2 000 mL par jour."),
    mcq(2, "Ayman boit 2 000 millilitres par jour. Combien boit-il en une semaine ?",
        ["14 000 mL", "14 mL", "7 000 mL", "20 000 mL"], 0,
        "Exemple du livre : 2 000 × 7 = 14 000 mL."),
    mcq(3, "14 000 millilitres, c'est combien de litres ?",
        ["14 L", "140 L", "1,4 L", "1 400 L"], 0,
        "Exemple du livre : 14 000 millilitres = 14 litres."),
    mcq(4, "Ehab pèse 100 kg et prend 500 g par semaine pendant cinq semaines. Combien de grammes prend-il ?",
        ["2 500 g", "2 000 g", "500 g", "5 000 g"], 0,
        "Exemple du livre : 500 g × 5 = 2 500 g."),
    mcq(5, "2 500 grammes s'écrivent aussi :",
        ["2 kg 500 g", "25 kg", "2 kg 5 g", "250 kg"], 0,
        "Exemple du livre : 2 500 g = 2 kilogrammes 500 grammes."),
    mcq(6, "Après ces cinq semaines, quel est le poids d'Ehab ?",
        ["102 kg 500 g", "105 kg", "102 kg 5 g", "150 kg"], 0,
        "Exemple du livre : il atteint 102 kilogrammes 500 grammes."),
    mcq(7, "Amany nage une demi-heure par jour. Cela fait combien de minutes par jour ?",
        ["30 minutes", "50 minutes", "60 minutes", "15 minutes"], 0,
        "Le livre : une demi-heure, donc 30 minutes."),
    mcq(8, "Amany nage 30 minutes par jour. Combien nage-t-elle en cinq jours ?",
        ["150 minutes", "120 minutes", "300 minutes", "90 minutes"], 0,
        "Exemple du livre : 30 minutes × 5 = 150 minutes."),
    mcq(9, "Sara parcourt 5 000 mètres par jour pendant neuf jours. Combien de mètres parcourt-elle ?",
        ["45 000 m", "14 000 m", "45 900 m", "50 000 m"], 0,
        "Exemple du livre : 5 000 m × 9 = 45 000 m."),
    mcq(10, "45 000 mètres, c'est combien de kilomètres ?",
        ["45 km", "450 km", "4,5 km", "4 500 km"], 0,
        "Exemple du livre : 45 000 m = 45 km."),
    tf(11, "Une demi-heure fait 50 minutes.", 1, "Faux : une demi-heure fait 30 minutes."),
    tf(12, "La conversion change la quantité, pas seulement la façon de l'écrire.", 1,
       "Faux : la conversion ne change pas la quantité, elle change seulement l'écriture."),
    tf(13, "Pour passer des mètres aux kilomètres, on divise par 1 000.", 0,
       "Oui : 45 000 m = 45 km, on divise par 1 000 et non par 100."),
    fill(14, "250 mL × 4 = ...... mL", ["1 000", "1000", "١٠٠٠"], "Exemple du livre : 250 mL × 4 = 1 000 mL = 1 L."),
    fill(15, "45 minutes × 8 = ...... minutes", ["360", "٣٦٠"], "Exemple du livre : 45 minutes × 8 = 360 minutes = 6 heures."),
    open_q(16, "Explique les deux étapes pour résoudre un problème où une quantité se répète plusieurs jours, puis applique-les à : 250 mL d'eau quatre fois par jour pendant une semaine.",
           "La première étape consiste à multiplier la quantité par le nombre de fois dans une journée : 250 × 4 = 1 000 mL par jour. La deuxième étape consiste à multiplier par le nombre de jours et à convertir : 1 000 × 7 = 7 000 mL, soit 7 litres.",
           [{"criterion": "ذكر الضرب في عدد المرات في اليوم", "points": 2},
            {"criterion": "ذكر الضرب في عدد الأيام", "points": 2},
            {"criterion": "التحويل الصحيح إلى لتر (٧ لتر)", "points": 1}]),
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
