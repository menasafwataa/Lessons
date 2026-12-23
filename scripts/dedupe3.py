import json,glob,os,re,hashlib,collections,copy,sys
LEVEL=sys.argv[1]; ROOT='content'
TASH=re.compile(r'[\u064B-\u0652\u0670\u0640]')
def norm(s):
    t=TASH.sub('',str(s or '')).replace('أ','ا').replace('إ','ا').replace('آ','ا').replace('ٱ','ا').replace('ى','ي').replace('ة','ه')
    t=re.sub(r'[«»،,:;.!؟?…"\'’‘“”]',' ',t)
    t=re.sub(r'(?<=\d),(?=\d{3}\b)','',t)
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
def qtype(q):
    t=str(q.get('type','')).lower()
    if t in ('fill','blank','complete','fill_blank'): return 'fill'
    if t in ('tf','true_false'): return 'tf'
    if t in ('open','essay','written'): return 'open'
    return 'mcq'
files=[f for f in glob.glob(f'{ROOT}/eg/{LEVEL}/*/term*/*.json') if not f.endswith('-extra.json') and 'past-exams' not in f and not f.endswith('term1.json') and not f.endswith('term2.json')]
st=collections.Counter()
for f in sorted(files):
    j=json.load(open(f,encoding='utf-8')); ep=f.replace('.json','-extra.json')
    ex=json.load(open(ep,encoding='utf-8')) if os.path.exists(ep) else None
    docs=[j]+([ex] if ex else [])
    qs=[(i,q,key(q)) for i,d in enumerate(docs) for q in (d.get('questions') or []) if isinstance(q,dict)]
    seen=set(); dropids=set()
    for i,q,k in qs:
        if k in seen: dropids.add(id(q))
        else: seen.add(k)
    if len(qs)-len(dropids) < 60: dropids=set()
    if dropids:
        for d in docs: d['questions']=[q for q in (d.get('questions') or []) if id(q) not in dropids]
        st['bank_removed']+=len(dropids)
    bank=[q for d in docs for q in (d.get('questions') or []) if isinstance(q,dict)]
    pool=collections.defaultdict(list)
    for q in bank: pool[qtype(q)].append(q)
    ptr=collections.defaultdict(int)
    seen=set()
    changed=False
    for d in docs:
        for e in (d.get('exams') or []):
            for it in (e.get('questions') or []):
                q=it.get('question') if isinstance(it,dict) else None
                if not isinstance(q,dict): continue
                k=key(q)
                if k in seen:
                    t=qtype(q); cand=None; L=pool[t]; p=ptr[t]
                    while p < len(L):
                        x=L[p]
                        if key(x) not in seen: cand=x; ptr[t]=p+1; break
                        p+=1
                    ptr[t]=p
                    if cand is not None:
                        it['question']=json.loads(json.dumps(cand,ensure_ascii=False)); it['question_id']=cand.get('id')
                        seen.add(key(cand)); st['exam_swapped']+=1; changed=True
                    else: st['exam_unfixable']+=1
                else: seen.add(k)
    if changed: st['files_swapped']+=1
    def wr(path,obj):
        raw=open(path,encoding='utf-8').read()
        lines=raw.split('\n')
        ind=1
        if len(lines)>1 and lines[1].startswith(' '): ind=len(lines[1])-len(lines[1].lstrip(' '))
        out=json.dumps(obj,ensure_ascii=False,indent=ind)
        if raw.endswith('\n'): out+='\n'
        if out!=raw: open(path,'w',encoding='utf-8').write(out)
    wr(f,j)
    if ex: wr(ep,ex)
print(LEVEL, dict(st), "files:",len(files))
