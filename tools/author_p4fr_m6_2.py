#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Author 16 questions for p4 math-fr m6-2 (Nombres premiers et composés) from the lesson text and rebuild exams."""
import json

L = 'm6-2'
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
    mcq(1, "Un nombre premier a exactement :",
        ["deux facteurs : 1 et lui-même", "un seul facteur", "trois facteurs", "plus de deux facteurs"], 0,
        "Le livre : un nombre premier a exactement deux facteurs, 1 et lui-même."),
    mcq(2, "Un nombre composé est un nombre qui :",
        ["n'a qu'un facteur", "a plus de deux facteurs", "est toujours impair", "finit par 0"], 1,
        "Le livre : un nombre composé a plus de deux facteurs."),
    mcq(3, "Pour tester si 3 est un facteur, on :",
        ["additionne les chiffres et on regarde si la somme est un multiple de 3", "multiplie les chiffres",
         "regarde le dernier chiffre", "divise par 2"], 0,
        "Règle du livre : si la somme des chiffres est un multiple de 3, alors 3 est un facteur."),
    mcq(4, "Pour tester si 9 est un facteur, on regarde si la somme des chiffres est un multiple de :",
        ["3", "9", "6", "2"], 1,
        "Règle du livre : pour 9, la somme des chiffres doit être un multiple de 9."),
    mcq(5, "Pour tester le facteur 6, il faut :",
        ["seulement que le nombre soit pair", "seulement que la somme des chiffres soit un multiple de 3",
         "que le nombre soit pair et que la somme des chiffres soit un multiple de 3", "que le nombre finisse par 6"], 2,
        "Règle du livre : deux conditions en même temps pour le facteur 6."),
    mcq(6, "63 a 3 comme facteur parce que :",
        ["6 + 3 = 9 et 9 est un multiple de 3", "il est impair", "il finit par 3", "6 × 3 = 18"], 0,
        "Exemple du livre : 6 + 3 = 9, multiple de 3."),
    mcq(7, "72 a 9 comme facteur parce que :",
        ["7 + 2 = 9", "il est pair", "il finit par 2", "7 × 2 = 14"], 0,
        "Exemple du livre : 7 + 2 = 9."),
    mcq(8, "36 a 6 comme facteur parce que :",
        ["il est pair et 3 + 6 = 9", "il est impair", "3 × 6 = 18", "il finit par 6"], 0,
        "Exemple du livre : 36 est pair et la somme de ses chiffres est 9."),
    mcq(9, "53 a-t-il 3 comme facteur ?",
        ["Oui, car il est impair", "Non, car 5 + 3 = 8 et 8 n'est pas un multiple de 3", "Oui, car 5 + 3 = 8",
         "Non, car il finit par 3"], 1,
        "Exemple du livre : 5 + 3 = 8, donc 3 n'est pas un facteur de 53."),
    mcq(10, "Parmi ces nombres, lequel est premier ?",
        ["31", "18", "21", "44"], 0,
        "Le livre : 31 n'a que 1 et 31 comme facteurs, donc il est premier."),
    mcq(11, "18 est un nombre :",
        ["premier", "composé", "ni premier ni composé", "impair"], 1,
        "Le livre : 18 a six facteurs, donc il est composé."),
    tf(12, "1 est un nombre premier.", 1, "Faux : 1 n'a qu'un seul facteur, il n'est pas premier."),
    tf(13, "Tous les nombres impairs sont premiers.", 1, "Faux : 21 et 9 sont impairs mais composés."),
    tf(14, "84 a 6 comme facteur.", 0, "Oui : il est pair et 8 + 4 = 12, multiple de 3."),
    fill(15, "Un nombre premier a exactement ...... facteurs.", ["2", "deux", "٢"], "1 et lui-même, donc deux facteurs."),
    open_q(16, "Explique comment tu vérifies que 6 est un facteur d'un nombre, puis applique la règle à 54.",
           "Il faut deux conditions en même temps : le nombre doit être pair, et la somme de ses chiffres doit être un multiple de 3. Pour 54 : il est pair, et 5 + 4 = 9 qui est un multiple de 3, donc 6 est un facteur de 54.",
           [{"criterion": "ذكر الشرطين معًا (زوجي + مجموع الأرقام من مضاعفات ٣)", "points": 2},
            {"criterion": "تطبيق صحيح على ٥٤: زوجي", "points": 1},
            {"criterion": "حساب 5+4=9 والنتيجة أن ٦ عامل", "points": 2}]),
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
