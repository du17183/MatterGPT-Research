"""Evaluate first changed action only. No evaluation after divergence."""
import os,ast,hashlib,json,csv,torch
from types import SimpleNamespace
from pathlib import Path
from itertools import product
from collections import defaultdict,OrderedDict
import numpy as np
from torch.nn.functional import softmax
torch.set_num_threads(1)
T=Path(os.environ['T']);A=Path(os.environ['A'])
t=T/'raw/P116';f=T/'raw/frozen'
def parsed(p,names):
    m=[n for n in ast.parse(p.read_bytes()).body if getattr(n,'name',None) in names]
    assert len(m)==len(names)
    exec(compile(ast.Module(body=m,type_ignores=[]),str(p),'exec'),globals())
WINDOW=415
parsed(f/'constraints.py',{'State','normalized'})
parsed(f/'mask30.py',{'lower_bound','Masks','Prefix'})
parsed(next(A.glob('P107_*/src/request_state_manager.py')),{'stream'})
parsed(next(A.glob('P107_*/src/benchmark.py')),{'draw'})
parsed(next(A.parent.glob('p15_*/src/infer.py')),{'filtered'})
def read(p):return json.loads(p.read_bytes())
def write(p,rr):
    with open(p,'w') as fp:
        h=csv.DictWriter(fp,rr[0].keys());h.writeheader();h.writerows(rr)
v=read(next(A.glob('P100_*/manifests/vocabulary.json')))
g=SimpleNamespace(stoi=v,itos={i:s for s,i in v.items()},indices={s:int(s) for s in v if s.isdecimal()},labels=set(v)&{''.join(a) for a in product('-o+',repeat=3)},elements=set())
m=Masks(g); eos=m.eos
cases={r['target_id']:r for r in read(t/'manifests/test_targets.json')}
def start(row):
    # P116 fixed, externally validated prompt ends with first node reference 0
    r=cases[row['target_id']];n=len(r['atom_symbols'])
    assert row['prompt']==r['prompt'] and row['token_ids'][:len(row['prompt'])]==row['prompt']
    assert [g.itos[a] for a in row['prompt'][-n-1:]]==r['atom_symbols']+['0']
    s=Prefix(g);s.phase='second';s.n=n;s.u=0
    return s
def rec(s,remaining):
    # extra tokens admitted by removing one of four restrictions
    phase=s.phase;n=s.n;b=s.coverage_bits;missing=n-b.bit_count()
    assert phase in ('edge','second','image')
    legal=set(m.allowed_ids(s,remaining))
    idx=m.index_ids;partial={'edge':3,'second':2,'image':1}[phase]
    extra={'id':set(),'stop':set(),'bound':set(),'tail':set()}
    if phase=='edge' and missing:extra['stop'].add(eos)
    full=set(m.edge_ids if phase=='image' else idx[:n])
    extra['bound' if remaining>=partial else 'tail']=full-legal
    if phase!='image':
        # Out-of-range endpoint would cover no declared nodes
        new=1 if phase=='edge' else int(not (b>>s.u)&1)
        if partial+lower_bound(missing-new)<=remaining:extra['id']=set(idx[n:])
    return legal,extra
def tag(x,s,remaining):
    legal,extra=rec(s,remaining)
    if x in legal:return ''
    for k,v0 in extra.items():
        if x in v0:return k
    if s.phase!='image' and x in m.index_ids[s.n:]:return 'id_and_budget'
    return 'field'
prefix=[];alt=[];logs=[];allpairs=[]
for panel,path,ep in [('P116',t/'data/test','old'),('Phase1',T/'raw/test','new')]:
    rows={r['record_id']:r for r in read(path/'generated.json')}
    valid={r['id']:r['valid']=='True' for r in csv.DictReader(open(T/'results'/(ep+'_endpoints.csv')))}
    assert set(rows)==set(valid)
    req={k[3:]:r for k,r in rows.items() if k.startswith('C2:')}
    assert len(req)*2==len(rows)
    vec={q:stream(a) for q,a in req.items()}
    assert all(hashlib.sha256(vec[q].astype('<f8').tobytes()).hexdigest()==a['tape_sha256'] for q,a in req.items())
    def info(q):
        a=req[q];k=a['target_id']
        return dict(panel=panel,request=q,seed=a['training_seed'],target=k,cell=cases[k]['category'],n=len(a['atom_symbols']),C0=int(valid['C0:'+q]),C2=int(valid['C2:'+q]))
    for q,a in req.items():
        c=rows['C0:'+q];assert c['tape_sha256']==a['tape_sha256'] and a['prompt']==c['prompt']
        j0=len(a['prompt']); L1=a['logical_tokens'];L0=c['logical_tokens']
        div=next((j for j in range(j0,min(L0,L1)) if a['token_ids'][j]!=c['token_ids'][j]),-1)
        first='none';phase='';first_j=-1;word='';fd='same'
        for r in (c,a):
            s=start(r);events=defaultdict(int)
            for j in range(j0,r['logical_tokens']):
                x=r['token_ids'][j];legal,ex=rec(s,415-j)
                if r is c:
                    t0=tag(x,s,415-j)
                    if j==div:fd=t0 or 'legal'
                    if t0:
                        first=t0;first_j=j;phase=s.phase;word=g.itos[x]
                        assert div!=-1 and div<=j
                        break
                else:
                    for key in ex:events[key]+=int(bool(ex[key]))
                    if not legal:
                        assert x==eos
                        events['empty']+=1;break
                    assert x in legal
                s.append(g.itos[x])
        allpairs.append(info(q)|dict(first=first,phase=phase,first_j=first_j,word=word,div=div,divtype=fd,C2_terminal=a['terminal'])|{'op_'+k:events[k] for k in ['id','stop','bound','tail','empty']})
    seen=set()
    for seed in (9301,9302,9303):
        with np.load(next(path.glob(str(seed)+'_C2*.npz'))) as data:
            names=('request','position') if ep=='old' else ('req','pos')
            qs,pos,logit,y=[data[k] for k in (*names,'logits','chosen')]
        assert all(q in req and req[q]['training_seed']==seed for q in qs)
        npos=len(qs);phase={};records=[];indices=defaultdict(list)
        support=np.zeros((npos,len(v)),bool);plus={k:np.zeros_like(support) for k in ['id','stop','bound','tail']}
        for i,(q,j,chosen) in enumerate(zip(qs,pos,y)):
            a=req[q];j=int(j)
            if q not in phase:phase[q]=start(a),len(a['prompt'])
            s,at=phase[q];assert at==j and a['token_ids'][j]==chosen
            legal,ex=rec(s,415-j)
            support[i,list(legal or [eos])]=True
            for k,toks in ex.items():plus[k][i,list(toks)]=True
            records.append((s.phase,s.n-len(s.covered),not legal))
            indices[q].append(i);s.append(g.itos[chosen]);phase[q]=s,j+1
        assert not seen&set(indices);seen.update(indices)
        assert all(phase[q][1]==req[q]['logical_tokens'] for q in indices)
        scaled=torch.from_numpy(logit)/.9
        uu=torch.tensor([vec[q][j] for q,j in zip(qs,pos)],dtype=torch.float64)
        def replay(mask):
            z=scaled.masked_fill(~torch.from_numpy(mask),-torch.inf)
            probs=softmax(filtered(z,50,.9),-1)
            return draw(probs,uu).numpy()
        assert np.array_equal(replay(support),y)
        logs.append(dict(panel=panel,seed=seed,requests=len(indices),targets=len({req[q]['target_id'] for q in indices}),steps=npos,exact=npos))
        for k,added in dict(**plus,coverage=plus['stop']|plus['bound'],grammar=plus['stop']|plus['bound']|plus['id'],unmasked=~support).items():
            mask=support|added
            for idx in np.flatnonzero(added.any(1)):
                if records[idx][2]:mask[idx,eos]=added[idx,eos]
            z=replay(mask)
            for q,inds in indices.items():
                i=next((i for i in inds if z[i]!=y[i] or (records[i][2] and added[i].any())),None)
                if i is None:
                    row=dict(changed=0,position=-1,phase='',missing='',old='',new='',new_outside=0,reason='identical')
                else:
                    ph,mi,em=records[i]
                    reason=next((key for key,ar in plus.items() if ar[i,z[i]]),'field' if not support[i,z[i]] else 'legal')
                    row=dict(changed=1,position=pos[i],phase=ph,missing=mi,old=g.itos[y[i]],new=g.itos[z[i]],new_outside=int(not support[i,z[i]]),reason=reason)
                alt.append(info(q)|dict(remove=k)|row)
    print(panel,len(seen),len(req))
write('raw/c2_requests.csv',allpairs);write('raw/c2_counterfactual.csv',alt);write('raw/c2_check.csv',logs)

