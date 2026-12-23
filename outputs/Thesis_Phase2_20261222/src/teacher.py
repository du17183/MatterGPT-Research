import time,sys,os
from pathlib import Path
# Load only the helpers. No historical rescoring on import.
p=Path('src/c2.py')
exec(compile(p.read_text().split('prefix=[];alt=')[0],str(p),'exec'))
sys.path.insert(0,str(Path(os.environ['UP'])/'MatterGPT/1_train_generate'))
import model
assert hashlib.sha256(Path(model.__file__).read_bytes()).hexdigest()=='706e9651c0bf704d001d508593deec5cb0b85416605f2553738e3bf7745464cc'
V=Path(os.environ['X'])/'recovery_assets/restored/experiments'
rows={r['request_id']:r for r in read(t/'data/test/generated.json') if r['policy']=='C2'}
lookup={r['request']:r for r in csv.DictReader(open('raw/c2_requests.csv')) if r['panel']=='P116'}
assert set(lookup)==set(rows)
systems=('triclinic','monoclinic','orthorhombic','tetragonal','trigonal','hexagonal','cubic')
torch.set_num_threads(6)
def runbatch(mt,qs):
    items=[rows[q] for q in qs]
    width=max(r['logical_tokens'] for r in items)
    x=torch.tensor([([v['>']]+r['token_ids'])[:width] for r in items])
    prop=torch.tensor([[r['condition']['formation_energy_per_atom']] for r in items],dtype=torch.float32)
    sym=torch.eye(7)[[systems.index(r['target_system']) for r in items]]
    scores=mt(x,prop=prop,sym=sym)[0]
    z=[];uu=[];truth=[];idxs=[];keys=['id','stop','bound','tail'];pos=[];who=[];phases=[]
    for b,r in enumerate(items):
        q=r['request_id'];s=start(r);h=r['logical_tokens'];lo=len(r['prompt'])
        tape=stream(r);assert hashlib.sha256(tape.astype('<f8').tobytes()).hexdigest()==r['tape_sha256']
        z.append(scores[b,lo:h]);uu.extend(tape[lo:h])
        for j in range(lo,h):
            action=r['token_ids'][j];legal,extra=rec(s,415-j)
            assert legal and action in legal
            idxs.append((legal,*[extra[k] for k in keys]));truth.append(action);pos.append(j);who.append(q);phases.append(s.phase);s.append(g.itos[action])
    z=torch.cat(z);assert torch.isfinite(z).all()
    u=torch.tensor(uu,dtype=torch.float64)
    flags=np.zeros((len(z),len(v)),dtype=np.int8)
    for i,vv in enumerate(idxs):
        for a0,ids in enumerate(vv,1):
            if ids:flags[i,list(ids)]=a0
    actual=flags==1
    actions={}
    variants={'C2':[1],'id':[1,2],'stop':[1,3],'bound':[1,4],'tail':[1,5],'allbudget':[1,4,5],'static':[1,3,4,5],'unmasked':list(range(6))}
    for key,vals in variants.items():
        active=np.isin(flags,vals);out=np.array(truth)
        ix=np.arange(len(z)) if key=='C2' else np.flatnonzero((active!=actual).any(1))
        if len(ix):
            m0=z[ix]/.9
            probs=softmax(filtered(m0.masked_fill(~torch.from_numpy(active[ix]),-torch.inf),50,.9),-1)
            out[ix]=draw(probs,u[ix]).numpy()
        actions[key]=out
    pres=defaultdict(dict);code=['field','legal']+keys
    for k,o in actions.items():
        for i in np.flatnonzero(o!=truth):
            q=who[i]
            if k not in pres[q]:pres[q][k]=(pos[i],code[flags[i,o[i]]],phases[i],g.itos[truth[i]],g.itos[o[i]])
    for q in qs:
        lk=lookup[q]
        for k in variants:
            j,reason,ph,old,new=pres[q].get(k,(-1,'identical','','',''))
            yield {a:lk[a] for a in ('request','target','cell','seed','n','C0','C2','div')}|dict(remove=k,position=j,reason=reason,phase=ph,old=old,new=new,exact=int('C2' not in pres[q]),same_c0_div=int(pres[q].get('unmasked',(-1,))[0]==int(lk['div'])),steps=rows[q]['logical_tokens']-len(rows[q]['prompt']))
with torch.inference_mode(),open('raw/teacher.csv','w') as out:
    st=time.perf_counter()
    for entry in read(T/'config/lock.json')['models']:
        seed=entry['training_seed']
        w=next(V.glob('P93_*/runs/%d/training/MLE/step_2000.pt'%seed))
        assert hashlib.sha256(w.read_bytes()).hexdigest()==entry['sha256']
        ck=torch.load(w,map_location='cpu',weights_only=True)
        mt=model.MatterGPT(model.MatterGPTConfig(vocab_size=183,block_size=415,n_layer=8,n_head=8,n_embd=512,sym_dim=7,num_props=1))
        mt.load_state_dict({k[5:]:a for k,a in ck['model'].items()},strict=True);mt.eval()
        order=sorted([q for q in rows if rows[q]['training_seed']==seed],key=lambda q:rows[q]['logical_tokens'])
        assert len(order)==1024
        for b in range(0,len(order),12):
            for r in runbatch(mt,order[b:b+12]):
                if out.tell()==0:wd=csv.DictWriter(out,r.keys());wd.writeheader()
                wd.writerow(r)
            out.flush()
            if b%120==0:print(seed,b,round(time.perf_counter()-st,2),flush=True)

