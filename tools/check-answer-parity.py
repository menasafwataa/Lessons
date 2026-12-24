#!/usr/bin/env python3
"""Answer-parity gate: fail the build when the bank and the exam hold two
different answers for the same question.

Pairs are matched by the question text (the two copies are the same question
by design), so no id map is needed. Exit 1 on any real mismatch.

    python3 check-answer-parity.py --bank DIR --exam DIR [--json] [--quiet]

Mismatch classes:
  conflict      the two answers mean different things -> build must fail
  missing       one side has no answer at all           -> build must fail
  options       answers agree, option lists differ      -> warning only
"""
import argparse, json, os, re, sys, unicodedata

ANSWER_KEYS = ('answer', 'answers', 'correct_answer', 'correct', 'correct_index',
               'solution', 'model_answer', 'right_answer')
OPTION_KEYS = ('options', 'choices', 'answers_options', 'options_list')

AR_DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')
TASHKEEL = re.compile(r'[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]')
TRUE_WORDS = {'true', 'صح', 'صواب', 'correct', 'نعم', 't', '1', 'yes', 'right'}
FALSE_WORDS = {'false', 'غلط', 'خطأ', 'خطا', 'incorrect', 'لا', 'f', '0', 'no', 'wrong'}


def norm(value):
    """Comparison form: no tashkeel, unified letters, unified digits,
    collapsed spaces, no punctuation, lower case. Meaning is untouched."""
    if value is None:
        return ''
    if isinstance(value, bool):
        return 'TRUE' if value else 'FALSE'
    if isinstance(value, (int, float)):
        return str(value)
    if isinstance(value, (list, tuple)):
        return ' | '.join(norm(v) for v in value)
    s = unicodedata.normalize('NFKC', str(value)).translate(AR_DIGITS).lower()
    s = TASHKEEL.sub('', s)
    for a, b in (('أ', 'ا'), ('إ', 'ا'), ('آ', 'ا'), ('ٱ', 'ا'), ('ى', 'ي'),
                 ('ئ', 'ي'), ('ؤ', 'و'), ('ة', 'ه')):
        s = s.replace(a, b)
    s = re.sub(r'[^\w\u0600-\u06FF]+', ' ', s)
    return re.sub(r'\s+', ' ', s).strip()


def canon_bool(value):
    s = norm(value)
    if s in TRUE_WORDS:
        return 'TRUE'
    if s in FALSE_WORDS:
        return 'FALSE'
    return None


def answer_signature(item):
    """Every answer-bearing field of one item, in comparison form."""
    sig = {}
    for key in ANSWER_KEYS:
        if key in item and item[key] not in (None, '', [], {}):
            val = item[key]
            if key == 'correct_index':
                sig[key] = norm(val)
                continue
            sig[key] = canon_bool(val) or norm(val)
    return sig


def option_signature(item):
    for key in OPTION_KEYS:
        val = item.get(key)
        if isinstance(val, list) and val:
            return [norm(v.get('text') if isinstance(v, dict) else v) for v in val]
    return None


def load_tree(root):
    """id -> item for every item in every .json under root."""
    items = {}
    for dirpath, _dirs, files in os.walk(root):
        for name in sorted(files):
            if not name.endswith('.json'):
                continue
            path = os.path.join(dirpath, name)
            try:
                with open(path, encoding='utf-8') as fh:
                    data = json.load(fh)
            except Exception as exc:                      # noqa: BLE001
                print(f'gate: cannot read {path}: {exc}', file=sys.stderr)
                continue
            stack = [data]
            while stack:
                node = stack.pop()
                if isinstance(node, dict):
                    if 'id' in node and any(k in node for k in ANSWER_KEYS + ('question', 'q', 'text', 'stem')):
                        items.setdefault(str(node['id']), node)
                    stack.extend(node.values())
                elif isinstance(node, list):
                    stack.extend(node)
    return items


def question_of(item):
    for key in ('question', 'q', 'stem', 'text', 'prompt'):
        val = item.get(key)
        if isinstance(val, str) and val.strip():
            return norm(val)
    return None


NEG = (' لا ', ' ليس ', ' لم ', ' لن ', ' مفيش ', ' مش ', ' غير ', ' بدون ', ' not ', ' no ')
NUMRE = re.compile(r'\d+(?:\.\d+)?')


def numbers(sig):
    out = []
    for val in sig.values():
        out.extend(NUMRE.findall(str(val)))
    return sorted(out)


def polarity(sig):
    text = ' ' + ' '.join(str(v) for v in sig.values()) + ' '
    return sum(1 for w in NEG if w in text) % 2


def similarity(a, b):
    import difflib
    return difflib.SequenceMatcher(None, a, b).ratio()


def classify(bsig, esig):
    """Hard evidence only. The gate cannot read meaning, so it fails on
    differences that are objectively different answers and warns on wording."""
    common = sorted(set(bsig) & set(esig))
    if not common:
        return 'missing', 'no shared answer field'
    bval = [bsig[k] for k in common]
    eval_ = [esig[k] for k in common]
    if bval == eval_:
        return 'same', 'identical after normalisation'
    if numbers(bsig) != numbers(esig):
        return 'conflict', 'numeric content differs'
    if polarity(bsig) != polarity(esig):
        return 'conflict', 'polarity (negation) differs'
    bbool = [canon_bool(bsig[k]) for k in common]
    ebool = [canon_bool(esig[k]) for k in common]
    if all(bbool) and all(ebool) and bbool != ebool:
        return 'conflict', 'true/false answer flipped'
    bt = ' | '.join(bval)
    et = ' | '.join(eval_)
    if similarity(bt, et) >= 0.55:
        return 'variant', 'wording/dialect differs'
    return 'variant', 'wording differs (review)'


def compare(bank, exam):
    findings = []
    exam_by_q = {}
    for item in exam.values():
        q = question_of(item)
        if q:
            exam_by_q.setdefault(q, item)
    for bid, bitem in sorted(bank.items()):
        q = question_of(bitem)
        eitem = exam_by_q.get(q) if q else None
        if eitem is None:
            continue                       # unpaired question: not this gate's job
        bsig, esig = answer_signature(bitem), answer_signature(eitem)
        base = {'bank_id': bid, 'exam_id': str(eitem.get('id'))}
        kind, detail = classify(bsig, esig)
        if kind in ('conflict', 'missing', 'variant'):
            findings.append(dict(base, kind=kind, detail=detail,
                                 bank=bsig or None, exam=esig or None))
            continue
        bopt, eopt = option_signature(bitem), option_signature(eitem)
        if bopt and eopt and bopt != eopt:
            findings.append(dict(base, kind='options',
                                 detail='answers agree, option lists differ',
                                 bank=bopt, exam=eopt))
    return findings


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--bank', required=True)
    ap.add_argument('--exam', required=True)
    ap.add_argument('--json', action='store_true')
    ap.add_argument('--quiet', action='store_true')
    ap.add_argument('--baseline', help="json file of accepted variants (freezes today's wording drift)")
    ap.add_argument('--write-baseline', help='write the current variants to this file and exit 0')
    ap.add_argument('--strict-options', action='store_true', help='option-list drift fails the build')
    args = ap.parse_args()

    findings = compare(load_tree(args.bank), load_tree(args.exam))
    accepted = set()
    if args.baseline and os.path.exists(args.baseline):
        with open(args.baseline, encoding='utf-8') as fh:
            accepted = {(v['bank_id'], v['exam_id']) for v in json.load(fh).get('variants', [])}
    if args.write_baseline:
        with open(args.write_baseline, 'w', encoding='utf-8') as fh:
            json.dump({'variants': [f for f in findings if f['kind'] == 'variant']},
                      fh, ensure_ascii=False, indent=1)
        print(f'baseline written: {args.write_baseline}')
        return 0

    groups = {k: [f for f in findings if f['kind'] == k]
              for k in ('conflict', 'missing', 'variant', 'options')}
    new_variants = [f for f in groups['variant'] if (f['bank_id'], f['exam_id']) not in accepted]

    if args.json:
        payload = {k: len(v) for k, v in groups.items()}
        payload['new_variant'] = len(new_variants)
        payload['findings'] = findings
        print(json.dumps(payload, ensure_ascii=False, indent=1))
    elif not args.quiet:
        for f in groups['conflict'] + groups['missing'] + new_variants + groups['options']:
            print(f"[{f['kind']}] {f['bank_id']} <-> {f['exam_id']}: {f['detail']}")
            print(f"   bank: {f['bank']}")
            print(f"   exam: {f['exam']}")
        print(f"conflict={len(groups['conflict'])} missing={len(groups['missing'])} "
              f"variant={len(groups['variant'])} (new={len(new_variants)}) "
              f"options={len(groups['options'])}")

    failed = bool(groups['conflict'] or groups['missing'] or new_variants
                  or (args.strict_options and groups['options']))
    sys.exit(1 if failed else 0)


if __name__ == '__main__':
    main()
