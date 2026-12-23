import json,glob,re,sys,unicodedata,collections
def norm(s):
    s=unicodedata.normalize('NFKC',str(s or ''))
    s=re.sub('[٠-٩]',lambda m:str(ord(m.group())-0x660),s)
    s=re.sub(r'[\s\u200f\u200e\u00a0]+',' ',s).strip()
    return s
def texts(o): return [x if isinstance(x,str) else (x.get('text') or x.get('option_text') or '') for x in (o or [])]
tot=collections.Counter(); rows=[]
for L in ['kg1','kg2','p1','p2','p3','p4','p5','p6','prep1','prep2','prep3','sec1','sec2','sec3']:
    hit=dup=0
    for f in sorted(glob.glob(f'content/eg/{L}/*/term*/*.json')):
        if 'past-exams' in f: continue
        try: d=json.load(open(f,encoding='utf-8'))
        except Exception: continue
        subj=f.split('/')[3]
        for q in (d.get('questions') or []):
            if not isinstance(q,dict) or q.get('type')!='mcq': continue
            o=q.get('options') or []
            if len(o)<2: continue
            try: ci=int(q.get('correct_index'))
            except Exception: continue
            if not (0<=ci<len(o)): continue
            ts=texts(o); ns=[norm(t) for t in ts]
            for i,n in enumerate(ns):
                if i!=ci and n==ns[ci]:
                    hit+=1; rows.append((L,subj,f.replace('content/eg/',''),q.get('id'),ts[ci],i,ts[i]))
            seen={}
            for i,n in enumerate(ns):
                if n in seen: dup+=1
                else: seen[n]=i
    print(f"{L}: correct==distractor={hit} dup_option_pairs={dup}")
    tot['hit']+=hit; tot['dup']+=dup
print("TOTAL",dict(tot))
for r in rows[:10]: print("  HIT",r[0],r[3],repr(r[4])[:40],"vs",repr(r[6])[:40])
