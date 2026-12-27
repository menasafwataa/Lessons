#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""بوابات درس واحد (أو أكتر) قبل النشر — بتفشل لو أي بوابة فشلت.

الاستخدام:
  python3 tools/check-lesson-gates.py content/eg/sec3/arabic/term1/ar3-r5-l6.json [...]
  python3 tools/check-lesson-gates.py --changed     # كل ملفات content المتغيرة في git

البوابات:
  1) توزيع إجابات الاختيار من متعدد في الملف (أكتر من 70% في اختيار واحد = فشل).
  2) correct_index على الإجابة الصح، ومفيش اختيارات مكررة، وعدد الاختيارات ٤ أو أكتر.
  3) شكل الدرس: ٦٠ سؤالًا أو أكتر بحدود دنيا (اختيار ≥ ٢٤ · صح/خطأ ≥ ١٢ ·
     إكمال ≥ ١٢ · مقالي ≥ ٨). عدد أقسام الشرح يطابق بنية الكتاب — تنبيه مش فشل.
  4) شكل الامتحانات: min(10, بنك//10) امتحان · كل امتحان ١٠ أسئلة × ١٠ درجات = ١٠٠ · مفيش سؤال مشترك.
  5) تكرار حرفي بين الدروس (dedupe-cross-lessons --dry) لنفس الصف والمادة.
  6) نسخة السؤال جوه الامتحانات مطابقة لنسخته في البنك (check-exam-bank-sync).
  6) سبب الاختيار الغلط لازم يوصف الغلط نفسه (tools/check-wrong-option-reason.py):
     ممنوع سبب بيقول «صواب» على اختيار غلط، وممنوع سبب بيقتبس اختيارًا تاني،
     وممنوع سبب فاضي أو أقصر من ٨ حروف، وممنوع سببان متطابقان لاختيارين في سؤال واحد.
كل بوابة بتتطبع بنتيجتها، والسكربت بيخرج 1 لو فيه أي فشل.
"""
import json
import re
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKEW = 0.70
TF_MIN = 0.40
TF_MAX = 0.60
fails = []
warns = []
STRICT = '--strict' in sys.argv


def warn(gate, msg):
    warns.append('[%s] %s' % (gate, msg))
    print('تحذير [%s] %s' % (gate, msg))


def fail(gate, msg):
    fails.append('[%s] %s' % (gate, msg))


def _load_wrong_reason_checker():
    """بيحمّل tools/check-wrong-option-reason.py (الاسم فيه شرطات، فمش import عادي)."""
    import importlib.util
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'check-wrong-option-reason.py')
    spec = importlib.util.spec_from_file_location('check_wrong_option_reason', p)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


WRC = _load_wrong_reason_checker()

FILL_TYPES = {'fill', 'blank', 'complete', 'fill_blank', 'إكمال', 'اكمال'}
OPEN_TYPES = {'open', 'essay', 'written', 'سؤال مقالي', 'مقالي'}
TF_TYPES = {'tf', 'true_false', 'صح وخطأ', 'صح/خطأ', 'صح وغلط'}
TF_FIRST = ('صح', 'صواب', 'true')
TF_SECOND = ('غلط', 'خطأ', 'false')


def question_type(q):
    """نوع السؤال زي ما الموقع بيعرضه (assets/js/model.js)، وبيقرا كمان التسميات
    العربي اللي بعض الدروس مستخدمها في حقل type، عشان البوابة تشوف توزيع الدرس
    الحقيقي بدل ما تعدّه صفر."""
    opts = q.get('options') if isinstance(q.get('options'), list) else []
    t = str(q.get('type') or '').strip().lower()
    ans = q.get('answers')
    has_fill = ((isinstance(ans, list) and any(str(a or '').strip() for a in ans))
                or (isinstance(ans, str) and bool(ans.strip())))
    if t in FILL_TYPES or (has_fill and not opts):
        return 'fill'
    if t in OPEN_TYPES:
        return 'open'
    if t in TF_TYPES:
        return 'tf'
    if len(opts) == 2:
        a, b = str(opts[0]).strip().lower(), str(opts[1]).strip().lower()
        if a in TF_FIRST and b in TF_SECOND:
            return 'tf'
    if len(opts) >= 3 and isinstance(q.get('correct_index'), int):
        return 'mcq'
    if not opts:
        return 'open'
    return 'mcq'


def changed_files():
    out = subprocess.run(['git', 'status', '--porcelain'], cwd=ROOT,
                         capture_output=True, text=True).stdout
    files = []
    for line in out.splitlines():
        if not line.strip():
            continue
        path = line[3:].strip()
        if path.startswith('content/eg/') and path.endswith('.json') and not path.endswith('index.json'):
            base = os.path.basename(path)
            if base in ('term1.json', 'past-exams.json'):
                continue
            full = os.path.join(ROOT, path)
            if os.path.exists(full):
                files.append(full)
    # مجلد جديد بالكامل بيظهر في status كسطر واحد بآخر «/»، فبنفرد اللي جواه
    untracked = subprocess.run(['git', 'ls-files', '--others', '--exclude-standard',
                                '--', 'content/eg'], cwd=ROOT,
                               capture_output=True, text=True).stdout
    for path in untracked.splitlines():
        if not path.endswith('.json'):
            continue
        base = os.path.basename(path)
        if base in ('term1.json', 'past-exams.json', 'index.json'):
            continue
        full = os.path.join(ROOT, path)
        if os.path.exists(full) and full not in files:
            files.append(full)
    return files


_AR_DIGITS = str.maketrans('٠١٢٣٤٥٦٧٨٩', '0123456789')


def _digits(v):
    return str(v).translate(_AR_DIGITS)


def _lesson_page_set(doc):
    """مجموعة أرقام صفحات الدرس من page_book وsource_pages (مدى + مفرد)."""
    acc = set()
    for key in ('page_book', 'source_pages'):
        raw = doc.get(key)
        if raw is None:
            continue
        t = _digits(raw)
        for a, b in re.findall(r'(\d+)\s*[-–—]\s*(\d+)', t):
            a, b = int(a), int(b)
            if max(a, b) >= 1000:
                continue
            acc |= set(range(min(a, b), max(a, b) + 1))
        for m in re.finditer(r'\d+', t):
            v = int(m.group(0))
            if v < 1000:
                acc.add(v)
    return acc


NON_LESSON_TYPES = {'ملخص', 'ملخص وحدة', 'مراجعة نهائية', 'بنك براجرافات'}
SKIPPED_TYPES = []


def gate_lesson(path):
    rel = os.path.relpath(path, ROOT)
    with open(path, encoding='utf-8') as fh:
        doc = json.load(fh)
    # أنواع محتوى تانية (ملخص · براجرافات · مراجعة نهائية): بتتفحص في التكرار
    # بين الدروس، بس مفيش عليها شكل الدرس (٦٠ سؤال + ٦ امتحانات).
    _ct = doc.get('content_type') or doc.get('type')
    if _ct in NON_LESSON_TYPES:
        SKIPPED_TYPES.append((rel, _ct))
        return doc
    qs = doc.get('questions') or []
    # نفس معيار normalize-mcq: أي سؤال له اختيارات (٣ أو أكتر) و correct_index — مش شرط حقل type
    mcq = [q for q in qs if isinstance(q.get('options'), list) and len(q['options']) >= 3
           and isinstance(q.get('correct_index'), int)]

    # 1) التكدس
    if len(mcq) >= 3:
        counts = {}
        for q in mcq:
            counts[q['correct_index']] = counts.get(q['correct_index'], 0) + 1
        top = max(counts, key=counts.get)
        share = counts[top] / len(mcq)
        if share > SKEW:
            fail('spread', '%s: %d من %d إجابة في الاختيار %d (%.0f%%)'
                 % (rel, counts[top], len(mcq), top, share * 100))

    # 1ب) توازن صح/غلط: الطالب اللي بيختار «صح» دايمًا ما ياخدش أكتر من نص الدرجة.
    # تحذير بس لحد ما المواد القديمة تتصلّح، ومحتوى جديد يتفحص بـ--strict فيفشل.
    tf = [q for q in qs if isinstance(q, dict) and len(q.get('options') or []) == 2
          and isinstance(q.get('correct_index'), int) and 0 <= q['correct_index'] < 2]
    if len(tf) >= 4:
        true_share = sum(1 for q in tf if q['correct_index'] == 0) / len(tf)
        if not (TF_MIN <= true_share <= TF_MAX):
            msg = ('%s: صح/غلط %.0f%% صح (%d من %d) — المطلوب %d–%d%%'
                   % (rel, true_share * 100, sum(1 for q in tf if q['correct_index'] == 0),
                      len(tf), TF_MIN * 100, TF_MAX * 100))
            if STRICT:
                fail('tf-balance', msg)
            else:
                warn('tf-balance', msg)

    # 2) صحة الاختيارات
    for q in mcq:
        # أربعة اختيارات هي الحد الأدنى — الخمسة والستة سليمة (وسؤال بخمسة أصعب من أربعة)
        if len(q['options']) < 4:
            fail('mcq', '%s %s: عدد الاختيارات %d (أقل من ٤)' % (rel, q.get('id'), len(q['options'])))
        if not (0 <= q['correct_index'] < len(q['options'])):
            fail('mcq', '%s %s: correct_index خارج المدى' % (rel, q.get('id')))
        elif q.get('answer') and q['options'][q['correct_index']] != q['answer']:
            fail('mcq', '%s %s: correct_index مش على الإجابة الصح' % (rel, q.get('id')))
        if len(set(q['options'])) != len(q['options']):
            fail('mcq', '%s %s: اختيارات مكررة' % (rel, q.get('id')))

    # 2ب) سبب الاختيار الغلط لازم يوصف الغلط نفسه (البوابة ٦).
    # لحد ما حملة إصلاح الأسباب القديمة تخلص، دي تحذير + عدّ في التقرير،
    # ومحتوى المادة الجديدة بيتفحص بـ--strict فبتفشل.
    wrong_hits = []
    for q in mcq:
        for code, detail in WRC.check_question(q):
            wrong_hits.append((q.get('id'), code, detail))
    if wrong_hits:
        if STRICT:
            for qid, code, detail in wrong_hits:
                fail('wrong-reason', '%s %s: %s %s' % (rel, qid, code, detail))
        else:
            warn('wrong-reason', '%s: %d سؤالًا فيهم سبب مش واصف للاختيار (أولهم %s %s)'
                 % (rel, len(wrong_hits), wrong_hits[0][0], wrong_hits[0][1]))

    # 3) شكل الدرس
    types = {}
    for q in qs:
        k = question_type(q)
        types[k] = types.get(k, 0) + 1
    # الدرس لازم ٦٠ سؤالًا على الأقل — ده شرط فشل، مش تحذير.
    # (قبل كده كان الحد الأدنى بيتطبق بس عند ٦٠+، فدروس ٣٨–٤٤ سؤال اختيار-بس كانت بتعدّي.)
    if len(qs) < 60:
        fail('shape', '%s: عدد الأسئلة %d (أقل من ٦٠)' % (rel, len(qs)))
    # الحدود الدنيا للأنواع تتطبق دايمًا، مش مشروطة بعدد الأسئلة.
    # اختيار ≥ ٢٤ · صح/خطأ ≥ ١٢ · إكمال ≥ ١٢ · مقالي ≥ ٨.
    floors = {'mcq': 24, 'tf': 12, 'fill': 12, 'open': 8}
    for k, v in floors.items():
        if types.get(k, 0) < v:
            fail('shape', '%s: %s = %d بدل %d على الأقل' % (rel, k, types.get(k, 0), v))
    sections = doc.get('explanation') or []
    # عدد أقسام الشرح لازم يطابق بنية الكتاب للدرس، مش رقم ثابت.
    # البوابة تنبّه بالعدد بس ومتفشلش — بوابة بتجبر على عدد معيّن بتولّد تأليف.
    if len(sections) < 5:
        warn('shape', '%s: أقسام الشرح %d — قليل، راجع بنية الدرس في الكتاب' % (rel, len(sections)))
    else:
        warn('shape', '%s: أقسام الشرح %d (المرجع: بنية الكتاب)' % (rel, len(sections)))

    # أرقام الصفحات المذكورة جوه الشرح/الأسباب/نص السؤال لازم تكون جوه مدى الدرس
    rng = _lesson_page_set(doc)
    if rng:
        bad = []
        def scan(text, qid, where):
            for m in re.finditer(r'(?:صفحة|صفحات|صص|ص)\s*([٠-٩0-9]+)', _digits(text)):
                v = int(m.group(1))
                if v < 1000 and v not in rng:
                    bad.append((qid or '-', where, v))
        for sec in sections:
            scan((sec.get('heading') or '') + ' ' + ' '.join(str(x) for x in (sec.get('body') or [])), '-', 'شرح')
        for q in qs:
            scan(str(q.get('question') or ''), q.get('id'), 'نص السؤال')
            scan(str(q.get('explanation') or ''), q.get('id'), 'شرح السؤال')
            for w in (q.get('wrong_options') or []):
                scan(str(w.get('reason') or ''), q.get('id'), 'سبب اختيار')
        if bad:
            warn('pages', '%s: أرقام صفحات برّه مدى الدرس — %s' % (
                rel, ' · '.join('%s (%s) ص%d' % b for b in bad[:15])))

    # 4) الامتحانات
    bank_ids = {q.get('id') for q in qs}
    exams = doc.get('exams') or []
    want_exams = min(10, len(qs) // 10)
    if len(exams) != want_exams:
        fail('exams', '%s: عدد الامتحانات %d بدل %d' % (rel, len(exams), want_exams))
    seen = set()
    for ex in exams:
        eqs = ex.get('questions') or []
        if len(eqs) != 10:
            fail('exams', '%s %s: %d أسئلة' % (rel, ex.get('id'), len(eqs)))
        total = 0
        for item in eqs:
            score = item.get('score')
            if score != 10:
                fail('exams', '%s %s: درجة السؤال %s' % (rel, ex.get('id'), score))
            total += score or 0
            qid = item.get('question_id')
            if qid in seen:
                fail('exams', '%s: سؤال مكرر بين الامتحانات %s' % (rel, qid))
            seen.add(qid)
            if bank_ids and qid not in bank_ids:
                fail('exams', '%s: سؤال مش في البنك %s' % (rel, qid))
        if total != 100:
            fail('exams', '%s %s: مجموع الدرجات %d' % (rel, ex.get('id'), total))
        if ex.get('total_score') not in (None, 100):
            fail('exams', '%s %s: total_score %s' % (rel, ex.get('id'), ex.get('total_score')))
    return doc


def main():
    if '--changed' in sys.argv:
        files = changed_files()
    else:
        files = [os.path.abspath(a) for a in sys.argv[1:] if not a.startswith('--')]
    # ملفات مش دروس (أوراق تدريب/أرشيف/فهرس) مالهاش ٧ أقسام ولا بنك ٦٠ سؤالًا،
    # فبوابات الدرس مش بتتطبق عليها — نفس استثناء وضع --changed فوق.
    skipped = [f for f in files if os.path.basename(f) in ('term1.json', 'index.json')]
    files = [f for f in files if os.path.basename(f) not in ('term1.json', 'index.json')]
    for s in skipped:
        print('اتخطى (مش ملف درس): %s' % os.path.relpath(s, ROOT))
    # أوراق الترم (past-exams.json) مش دروس: بنك امتحانات وزارية مالوش ٧ أقسام ولا بنك ٦٠ سؤالًا.
    # بتتطبع بالعدد (ورقة/ملف) عشان الاستثناء يفضل ظاهر ومحصي، مش سكوت.
    past = [f for f in files if os.path.basename(f) == 'past-exams.json']
    files = [f for f in files if os.path.basename(f) != 'past-exams.json']
    if past:
        papers = 0
        for pf in past:
            try:
                pd = json.load(open(pf, encoding='utf-8'))
            except Exception:
                continue
            if isinstance(pd, dict):
                papers += len(pd.get('exams') or pd.get('papers') or [])
        print('ورقة ترم — متخطية: %d (في %d ملف past-exams)' % (papers, len(past)))
    # بنوك الأسئلة الإضافية (*-extra.json) مش دروس: مالهاش ٧ أقسام ولا امتحانات ولا قالب ٦٠،
    # فبوابات الدرس مش بتتطبق عليها.
    extras = [f for f in files if os.path.basename(f).endswith('-extra.json')]
    files = [f for f in files if not os.path.basename(f).endswith('-extra.json')]
    for s in extras:
        print('اتخطى (بنك أسئلة إضافي): %s' % os.path.relpath(s, ROOT))
    # دروس الأرشيف (content/eg/<grade>/<subject>/archive/) مش منشورة: مش في content/index.json
    # ولا في فهرس الترم، والتطبيق بيقرأ الدرس من مسار الترم مباشرة. مستثناة من بوابات الدرس
    # بسبب مسجّل في STATUS.md، وبتتطبع بالعدد عشان الاستثناء يفضل ظاهر مش سكوت.
    arch = [f for f in files if '/archive/' in f.replace(os.sep, '/')]
    files = [f for f in files if '/archive/' not in f.replace(os.sep, '/')]
    if arch:
        print('درس أرشيفي — متخطى: %d (مش منشور، مش من الفهرس)' % len(arch))
    if not files:
        print('مفيش ملفات للتفتيش')
        sys.exit(0)


    pairs = set()
    for path in files:
        doc = gate_lesson(path)
        grade = doc.get('grade')
        subject = doc.get('subject')
        # بعض الملفات فيها subject/grade كقاموس أو فاضي — مش مفتاح صالح للتكرار بين الدروس
        if isinstance(grade, (str, int)) and isinstance(subject, (str, int)) and grade and subject:
            pairs.add((str(grade), str(subject)))
        sync = subprocess.run([sys.executable, os.path.join(ROOT, 'tools/check-exam-bank-sync.py'), path],
                              cwd=ROOT, capture_output=True, text=True)
        last_sync = (sync.stdout.strip().splitlines() or [''])[-1]
        if sync.returncode != 0:
            fail('exam-sync', '%s: نسخة الامتحان مخالفة للبنك (%s)' % (os.path.relpath(path, ROOT), last_sync))
        # كمان من مسار الملف: content/eg/<grade>/<subject>/termN/<lesson>.json
        # (دروس كتير مالهاش grade/subject جوه الملف، فبوابة التكرار كانت بتتخطاها)
        parts = os.path.relpath(path, ROOT).replace(os.sep, '/').split('/')
        if len(parts) >= 5 and parts[0] == 'content':
            pairs.add((parts[2], parts[3]))
        print('اتفحص: %s' % os.path.relpath(path, ROOT))
    if SKIPPED_TYPES:
        print('نوع محتوى تاني — متخطى: %d (%s)' % (len(SKIPPED_TYPES), ' · '.join(sorted({c for _,c in SKIPPED_TYPES}))))

    # 5) التكرار الحرفي بين الدروس
    # الصف ممكن يكون نص (p6) أو رقم (1) — الترتيب بيبقى على النص عشان ما يقعش
    for grade, subject in sorted(pairs, key=lambda x: (str(x[0]), str(x[1]))):
        proc = subprocess.run([sys.executable, os.path.join(ROOT, 'tools/dedupe-cross-lessons.py'),
                               '--grade', str(grade), '--subject', str(subject), '--dry'],
                              cwd=ROOT, capture_output=True, text=True)
        lines = proc.stdout.strip().splitlines()
        last = (lines or [''])[-1]
        print('dedupe %s/%s: %s' % (grade, subject, last))
        if proc.returncode != 0:
            fail('dedupe', '%s/%s: السكربت فشل (%s)' % (grade, subject, last))
            continue
        # التكرار اللي بيتحاسب: أي تكرار فيه ملف من الملفات اللي بتتفحص.
        # تكرار قديم بين دروس مش في الدفعة بيتطبع كتحذير ومش بيفشل الدفعة،
        # عشان درس ما يتحمّلش غلط درس تاني مالوش علاقة بالشغل الحالي.
        checked = {os.path.basename(f) for f in files}
        for line in lines:
            if not line.startswith('  - '):
                continue
            first = line[4:].split('|')[0].strip().split(' ')
            names = {t for t in first if t.endswith('.json')}
            origin = line.split('الأصل في')[-1].strip() if 'الأصل في' in line else ''
            names.add(os.path.basename(origin)) if origin else None
            if names & checked:
                fail('dedupe', '%s/%s: %s' % (grade, subject, line[4:].strip()))
            else:
                warn('dedupe', '%s/%s (درس برّه الدفعة): %s' % (grade, subject, line[4:].strip()))

    if fails:
        print('\nفشل %d بوابة:' % len(fails))
        for f in fails:
            print('  - %s' % f)
        sys.exit(1)
    if warns:
        print('\nتحذيرات %d (مش فشل، البوابة ٦ بتفشل بـ--strict):' % len(warns))
        for w in warns:
            print('  - %s' % w)
    print('\nكل البوابات سليمة (%d ملف)' % len(files))


if __name__ == '__main__':
    main()
