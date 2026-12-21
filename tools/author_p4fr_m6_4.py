#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Author 16 questions for p4 math-fr m6-4 (Identifier les multiples) from the lesson text and rebuild exams."""
import json

L = 'm6-4'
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
    mcq(1, "Un multiple d'un nombre s'obtient en :",
        ["multipliant ce nombre par un nombre entier", "ajoutant 1 à ce nombre", "divisant ce nombre par 2",
         "soustrayant ce nombre"], 0,
        "Le livre : un multiple s'obtient en multipliant le nombre par 1, 2, 3, et ainsi de suite."),
    mcq(2, "Les multiples de 6 sont :",
        ["6, 12, 18, 24, 30", "6, 7, 8, 9, 10", "1, 2, 3, 6", "6, 16, 26, 36"], 0,
        "Le livre : les multiples de 6 sont 6, 12, 18, 24, 30 ; on avance de 6 à chaque fois."),
    mcq(3, "Le 4e multiple de 6 est :",
        ["24", "18", "30", "10"], 0,
        "Exemple du livre : le 4e multiple de 6 est 24."),
    mcq(4, "Le 5e multiple de 7 est :",
        ["35", "30", "42", "28"], 0,
        "Exemple du livre : le 5e multiple de 7 est 35."),
    mcq(5, "24 est-il un multiple de 6 ?",
        ["Oui, car 24 ÷ 6 = 4 sans reste", "Non, car 24 est plus grand que 6", "Oui, car 24 est pair",
         "Non, car 24 n'est pas dans la table de 6"], 0,
        "Le livre : 24 est un multiple de 6, car 24 ÷ 6 = 4."),
    mcq(6, "25 est-il un multiple de 6 ?",
        ["Oui", "Non, car la division laisse un reste", "Oui, car il est impair", "Non, car il est plus grand que 24"], 1,
        "Exemple du livre : 25 n'est pas un multiple de 6."),
    mcq(7, "28 est un multiple de :",
        ["4", "6", "5", "9"], 0,
        "Exemple du livre : 28 est un multiple de 4."),
    mcq(8, "Après 20, le multiple de 5 suivant est :",
        ["25", "21", "30", "24"], 0,
        "Exemple du livre : après 20, le multiple de 5 suivant est 25."),
    mcq(9, "Pour vérifier qu'un nombre est un multiple d'un autre, on :",
        ["divise et on regarde si le reste est zéro", "additionne les chiffres", "multiplie par 10",
         "regarde le dernier chiffre"], 0,
        "Étape 5 et 6 du livre : on divise ; si le reste est zéro, c'est un multiple."),
    mcq(10, "Quelle est la différence entre les facteurs et les multiples d'un nombre ?",
        ["les facteurs sont plus petits que le nombre, les multiples sont plus grands",
         "les facteurs sont plus grands, les multiples plus petits", "il n'y a aucune différence",
         "les deux sont toujours égaux"], 0,
        "Le livre : les facteurs d'un nombre sont plus petits que lui, ses multiples sont plus grands."),
    tf(11, "Zéro est un multiple de tout nombre.", 0, "Le livre : 0 = 0 × 7, donc zéro est un multiple de 7."),
    tf(12, "Tout nombre plus grand qu'un autre est forcément son multiple.", 1,
       "Faux : 25 est plus grand que 6 mais n'est pas un multiple de 6."),
    tf(13, "Compter par sauts sur une droite numérique revient à lister les multiples.", 0,
       "C'est l'idée essentielle du livre."),
    fill(14, "Les multiples de 3 jusqu'à 12 sont : 3, 6, 9, ......", ["12", "١٢"], "On avance de 3 à chaque fois."),
    fill(15, "24 ÷ 6 = ......", ["4", "٤"], "24 est un multiple de 6 car 24 ÷ 6 = 4 sans reste."),
    open_q(16, "Écris les cinq premiers multiples de 8, puis explique comment tu vérifies que 40 est un multiple de 8.",
           "Les cinq premiers multiples de 8 sont 8, 16, 24, 32 et 40. Pour vérifier que 40 est un multiple de 8, on divise 40 par 8 : 40 ÷ 8 = 5, et le reste est zéro, donc 40 est bien un multiple de 8.",
           [{"criterion": "كتابة المضاعفات الخمسة الأولى صحيحة (٨، ١٦، ٢٤، ٣٢، ٤٠)", "points": 2},
            {"criterion": "ذكر القسمة للتحقق", "points": 2},
            {"criterion": "ذكر أن الباقي صفر", "points": 1}]),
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
