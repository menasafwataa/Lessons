#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Author 16 questions for p4 math-fr m3-6 (Application de la mesure 1) from the lesson text and rebuild exams."""
import json

L = 'm3-6'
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
    mcq(1, "Une colonie de fourmis a 950 g de nourriture, elle consomme 25 g lundi et 37 g mardi. Combien reste-t-il ?",
        ["888 g", "898 g", "912 g", "850 g"], 0,
        "Exemple du livre : 950 - 25 - 37 = 888 g."),
    mcq(2, "Les pommes de terre d'Aya pèsent 2 kg 920 g et les oignons pèsent 1 075 g de moins. Combien pèsent les oignons ?",
        ["1 845 g", "1 945 g", "2 845 g", "1 745 g"], 0,
        "Exemple du livre : les oignons pèsent 1 845 grammes."),
    mcq(3, "Combien pèsent ensemble les pommes de terre (2 920 g) et les oignons (1 845 g) ?",
        ["4 765 g", "4 665 g", "3 765 g", "4 865 g"], 0,
        "Exemple du livre : l'ensemble pèse 4 765 grammes."),
    mcq(4, "Une fourmi pharaon devient adulte en 45 jours, une fourmi charpentière en 12 semaines. Combien de jours met la charpentière ?",
        ["84 jours", "72 jours", "57 jours", "24 jours"], 0,
        "12 semaines = 84 jours, car 1 semaine = 7 jours."),
    mcq(5, "Combien de jours de plus met la fourmi charpentière par rapport à la fourmi pharaon ?",
        ["39 jours", "29 jours", "49 jours", "33 jours"], 0,
        "Exemple du livre : la charpentière met 39 jours de plus."),
    mcq(6, "Un aquarium de 100 litres contient 20 000 millilitres. Combien de litres contient-il ?",
        ["20 litres", "2 litres", "200 litres", "2 000 litres"], 0,
        "Exemple du livre : 20 000 millilitres = 20 litres."),
    mcq(7, "Dans ce même aquarium, combien de litres manque-t-il pour le remplir ?",
        ["80 litres", "20 litres", "90 litres", "120 litres"], 0,
        "Exemple du livre : il manque 80 litres."),
    mcq(8, "Zeina achète des courses dont les masses totales font 19 kilogrammes. Cette masse s'écrit aussi :",
        ["19 000 g", "190 g", "1 900 g", "190 000 g"], 0,
        "Exemple du livre : les courses de Zeina pèsent 19 kg, soit 19 000 g."),
    mcq(9, "Taher mesure 106 cm aujourd'hui, il a grandi de 10 cm en un an. Combien mesurait-il il y a un an ?",
        ["96 cm", "116 cm", "90 cm", "100 cm"], 0,
        "Exemple du livre : Taher mesurait 96 cm il y a un an."),
    mcq(10, "La colonie A a marché 2 km et la colonie B a marché 3 km. Combien de plus a marché la colonie B ?",
        ["1 km", "5 km", "6 km", "2 km"], 0,
        "Exemple du livre : la colonie B a marché 3 km, donc 1 km de plus."),
    tf(11, "On peut additionner directement des kilogrammes et des grammes sans convertir.", 1,
       "Faux : il faut d'abord exprimer les deux mesures dans la même unité."),
    tf(12, "La réponse d'un problème de mesure doit toujours porter une unité.", 0,
       "Le livre : sans unité, la réponse ne veut rien dire."),
    tf(13, "12 semaines font 84 jours.", 0, "12 × 7 = 84 jours."),
    fill(14, "20 000 millilitres = ...... litres", ["20", "٢٠"], "Exemple du livre : 20 000 millilitres = 20 litres."),
    fill(15, "19 kilogrammes = ...... grammes", ["19 000", "19000", "١٩٠٠٠"], "1 kg = 1 000 g, donc 19 kg = 19 000 g."),
    open_q(16, "Explique pourquoi il faut convertir avant d'additionner deux mesures, puis résous : 1 kg 500 g + 750 g.",
           "Il faut convertir parce qu'on ne peut pas additionner des kilogrammes et des grammes directement. On écrit 1 kg 500 g = 1 500 g, puis 1 500 + 750 = 2 250 g, soit 2 kg 250 g.",
           [{"criterion": "ذكر ضرورة توحيد الوحدة قبل الجمع", "points": 2},
            {"criterion": "التحويل الصحيح 1 kg 500 g = 1 500 g", "points": 1},
            {"criterion": "الناتج 2 250 g أو 2 kg 250 g", "points": 2}]),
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
