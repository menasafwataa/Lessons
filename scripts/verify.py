import json,glob,re,hashlib,collections,sys,os
LEVEL=sys.argv[1]; ROOT='content'
TASH=re.compile(r'[\u064B-\u0652\u0670\u0640]')
AR_DIGITS=str.maketrans('٠١٢٣٤٥٦٧٨٩','0123456789')
def norm(s):
    t=TASH.sub('',str(s or '')).translate(AR_DIGITS).replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ٱ','ا').replace('ى','ي').replace('ة','ه')
    t=re.sub(r'[«»،,:;.!؟?…"“”]',' ',t)  # الفاصلة العليا ' و ’ مش بتتشال: P(A'|B) ≠ P(A|B); t=re.sub(r'(?<=\d),(?=\d{3}\b)','',t)
    return re.sub(r'\s+',' ',t).strip().lower()
def ans_text(q):
    a=q.get('answer')
    if isinstance(a,str) and a.strip(): return norm(a)
    o=q.get('options') or []; ci=q.get('correct_index')
    if isinstance(ci,int) and 0<=ci<len(o): return norm(o[ci])
    return ''
def key(q):
    o=tuple(sorted(norm(str(x)) for x in (q.get('options') or [])))
    return hashlib.sha1((norm(q.get('question',''))+'\x1f'+'\u001e'.join(o)+'\x1f'+ans_text(q)+'\x1f'+str(q.get('image') or '')).encode()).hexdigest()
files=[f for f in glob.glob(f'{ROOT}/eg/{LEVEL}/*/term*/*.json') if not f.endswith('-extra.json') and 'past-exams' not in f and not f.endswith('term1.json') and not f.endswith('term2.json')]
# أنواع محتوى مش دروس: بتتفحص في التكرار، بس مش بيتطالب منها شكل الدرس
# (٦٠ سؤال + ٦ امتحانات). النوع بيتقرأ من content_type أو type جوه الملف نفسه.
NON_LESSON_TYPES = {'ملخص', 'ملخص وحدة', 'مراجعة نهائية', 'بنك براجرافات', 'بنك أسئلة', 'بنك أسئلة وأوراق'}
other_content = []
dupb=dupe=0; ident=0; bad=[]; minb=10**9; badcnt=[]; dupinfo=[]; bankdupf=[]; nullq=0; identinfo=[]
for f in files:
    j=json.load(open(f,encoding='utf-8')); ep=f.replace('.json','-extra.json')
    _ct = j.get('content_type') or j.get('type')
    _is_other = _ct in NON_LESSON_TYPES
    if _is_other: other_content.append((f, _ct))
    docs=[j]+([json.load(open(ep,encoding='utf-8'))] if os.path.exists(ep) else [])
    bank=[q for d in docs for q in (d.get('questions') or []) if isinstance(q,dict)]
    ks=[key(q) for q in bank]
    _db=len(ks)-len(set(ks))
    if _db: dupb+=_db; bankdupf.append((f,_db))
    minb=min(minb,len(ks))
    if len(ks)<60 and not _is_other: badcnt.append((f,len(ks)))
    # exam_dups: تكرار جوه الورقة الواحدة بس — الاشتراك بين الأوراق مش عيب
    paper_sigs=[]
    for d in docs:
        for e in (d.get('exams') or []):
            items=[it for it in (e.get('questions') or []) if isinstance(it,dict) and isinstance(it.get('question'),dict)]
            nullq += sum(1 for it in items if not it.get('question_id'))
            if len(items)!=10: bad.append((f,'exam items',len(items)))
            seen_e=set()
            for it in items:
                k=key(it['question'])
                if k in seen_e:
                    dupe+=1; dupinfo.append((f,e.get('id') or '?',len(items)))
                else: seen_e.add(k)
            paper_sigs.append((e.get('id') or '?', frozenset(key(it['question']) for it in items)))
    # identical_papers: ورقتين بنفس مجموعة الأسئلة بالظبط = عيب
    _seen=set()
    for _pid,_sig in paper_sigs:
        if not _sig: continue
        if _sig in _seen:
            ident+=1; identinfo.append((f,_pid))
        else:
            _seen.add(_sig)
    n_ex=sum(len(d.get('exams') or []) for d in docs)
    if n_ex<6 and not _is_other: bad.append((f,'exams<6',n_ex))

# ---------- تكرار عبر اللغات ----------
# نفس السؤال بيتكرر مرتين: نسخة عربية ونسخة إنجليزية/فرنسية في نفس الدرس
# (بعد تحويل لغة). لو النص واحد والإجابتين نفس المعنى (صح/True · غلط/False)
# يبقى ده تكرار حقيقي لازم يتشال. ولو النص واحد والإجابتين معنى مختلف،
# ده تعارض أخطر: واحد منهم غلط.
AR_RE = re.compile(r'[\u0600-\u06FF]')
LAT_RE = re.compile(r'[A-Za-z]{3,}')
TRUEW = {'true', 'صح', 'صحيح', 'صحيحة', 'correct', 'vrai', 'vrai.'}
FALSEW = {'false', 'غلط', 'خطأ', 'خطا', 'incorrect', 'faux', 'faux.'}


def canon_ans(q):
    a = ans_text(q)
    a2 = a.rstrip('.')
    if a2 in TRUEW:
        return 'T'
    if a2 in FALSEW:
        return 'F'
    return a


lang_dups = 0
lang_conflict = 0
lang_dup_files = []
lang_conflict_files = []
for f in files:
    j = json.load(open(f, encoding='utf-8'))
    ep = f.replace('.json', '-extra.json')
    docs = [j] + ([json.load(open(ep, encoding='utf-8'))] if os.path.exists(ep) else [])
    bank = [q for d in docs for q in (d.get('questions') or []) if isinstance(q, dict)]
    def script_of(q):
        a = str(q.get('question') or '')
        has_ar = bool(AR_RE.search(a))
        has_lat = bool(re.search(r'[A-Za-z]{3,}', a))
        return 'ar' if has_ar and not has_lat else ('lat' if has_lat and not has_ar else 'mixed')

    g2 = {}
    for q in bank:
        g2.setdefault(norm(q.get('question', '')), []).append(q)
    _d = 0
    _c = 0
    for stem, v in g2.items():
        if not stem or len(v) < 2:
            continue
        if len({script_of(q) for q in v}) < 2:
            continue
        byans = {}
        for q in v:
            byans.setdefault(canon_ans(q), []).append(q)
        for c, qs in byans.items():
            if len(qs) > 1 and len({script_of(q) for q in qs}) > 1:
                _d += len(qs) - 1
        if len(byans) > 1:
            _c += 1
    if _d:
        lang_dups += _d
        lang_dup_files.append((f, _d))
    if _c:
        lang_conflict += _c
        lang_conflict_files.append((f, _c))

print(f"{LEVEL}: bank_dups={dupb} exam_dups={dupe} identical_papers={ident} min_bank={minb} lessons<60={len(badcnt)} struct_issues={len(bad)} null_qid={nullq} other_content={len(other_content)} lang_dups={lang_dups} lang_conflict={lang_conflict}")
if other_content: print("  أنواع محتوى تانية (مش دروس — مش بتتحاسب على شكل الدرس):", ", ".join(f"{f.replace('content/eg/','')} ({c})" for f,c in other_content[:12]))
if bankdupf: print("  bank_dups:", ", ".join(f"{f.replace('content/eg/','')} ({n})" for f,n in bankdupf[:12]))
if identinfo: print("  identical_papers:", ", ".join(f"{f.replace('content/eg/','')} · {pid}" for f,pid in identinfo[:12]))
if dupinfo: print("  exam_dups:", ", ".join(f"{f.replace('content/eg/','')} · {eid} ({n})" for f,eid,n in dupinfo[:12]))
if lang_dup_files: print("  lang_dups:", ", ".join(f"{f.replace('content/eg/','')} ({n})" for f,n in lang_dup_files[:8]))
if lang_conflict_files: print("  lang_conflict:", ", ".join(f"{f.replace('content/eg/','')} ({n})" for f,n in lang_conflict_files[:8]))
if bad[:3]: print("  e.g.",bad[:3])
if badcnt[:3]: print("  <60:",badcnt[:3])
