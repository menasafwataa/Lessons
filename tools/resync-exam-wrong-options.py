#!/usr/bin/env python3
"""يعيد بناء wrong_options في نسخ الامتحانات من البنك، بمطابقة نص الاختيار.
البنك هو المرجع في أسباب الاختيارات الغلط؛ الامتحان ممكن يكون مرتّب الاختيارات بشكل مختلف.
الاستخدام: python3 tools/resync-exam-wrong-options.py [--write] <ملفات.json>..."""
import json, sys

def unwrap(w):
    return w.get('question') if isinstance(w.get('question'), dict) else w

def run(path, write):
    d = json.load(open(path, encoding='utf-8'))
    bank = {q['id']: q for q in d.get('questions', []) if isinstance(q, dict) and q.get('id')}
    fixed = 0; unresolved = []
    for ex in d.get('exams', []):
        for w in ex.get('questions', []):
            q = unwrap(w); qid = w.get('question_id') or q.get('id')
            b = bank.get(qid)
            if not b or q.get('type') != 'mcq':
                continue
            reasons = {str(x.get('option_text')): x.get('reason') for x in (b.get('wrong_options') or [])}
            opts = q.get('options') or []
            ci = q.get('correct_index')
            new = []
            for i, o in enumerate(opts):
                if i == ci:
                    continue
                r = reasons.get(str(o))
                if r is None:
                    unresolved.append('%s [%s]: مفيش سبب للاختيار %r' % (ex.get('id'), qid, o))
                    r = ''
                new.append({'option_index': i, 'option_text': str(o), 'reason': r})
            if new != (q.get('wrong_options') or []):
                fixed += 1
                if write:
                    q['wrong_options'] = new
    if write and fixed:
        json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    return fixed, unresolved

def main(argv):
    write = '--write' in argv
    paths = [a for a in argv if a.endswith('.json')]
    tot = 0; unres = []
    for p in paths:
        f, u = run(p, write)
        tot += f; unres += u
        if f:
            print('%s %s: %d سؤال' % ('✎' if write else '·', p, f))
    for u in unres[:10]:
        print('  !', u)
    print('اتصلّح %d سؤال%s · مش لاقي سبب %d' % (tot, '' if write else ' (تجربة بدون --write)', len(unres)))
    return 0

if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
