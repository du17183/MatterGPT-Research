from audit import *
import gc,random
keys='coprime pruned fallback shrunk built unsupported size_skip lattice_skip oversize native primitive_call hnf_certificate'.split()
def bench(stage):
 core=pin();rng=random.Random(151223)
 tr=[];by=[]
 ta,st=files(stage);alltasks=load(ta);raw=load(st);gold=read(R/(stage+'_truth.csv'))
 arms=smallarm(stage)+(['oldC','oldD'] if stage!='ext' else [])
 sizes=read(D/'ext_sizes.csv') if stage=='ext' else [dict(pairs=len(alltasks),buckets=len(grouped(alltasks)))]
 nr=5 if stage=='b15' else 3
 for size in sizes:
  k=int(size['pairs']);tasks=alltasks[:k];n=int(size['buckets'])
  assert n==len(grouped(tasks))
  ids,pairs=unique(tasks)
  truth=[(int(t['ab']),int(t['ba']))for batch in grouped(gold[:k]).values()for t in batch]
  if stage=='b15':zeros=[t['target'] for t in read(D/'b15_all_targets.csv')if int(t['pairs'])==0]
  else:zeros=[]
  for rep in range(1,nr+1):
   if rep%2:order=arms.copy();rng.shuffle(order)
   else:order.reverse()
   for seq,arm in enumerate(order):
    pts={i:Structure.from_dict(raw[i])for i in ids}
    gc.collect();gc.disable()
    try:ns,det,vals,c=run(arm,tasks,pts)
    finally:gc.enable()
    del pts
    assert vals==truth,(stage,n,arm,[(i,v,t)for i,(v,t)in enumerate(zip(vals,truth))if v!=t][:10])
    prefix=dict(stage=stage,n=n,arm=arm,rep=rep,seq=seq,cpu=core)
    info=dict(**prefix,total_ns=ns,prep_ns=sum(p for t,p,s in det),search_ns=sum(s for t,p,s in det),
      structures=len(ids),pairs=k,distinct_nonself=len(pairs),flags=len(vals)*2,errors=0,digest=sha(bytes(itertools.chain.from_iterable(vals))),
      **{key:c[key]for key in keys})
    tr.append(info)
    by.extend(dict(**prefix,target=tag,prep_ns=p,search_ns=s,total_ns=p+s)for tag,p,s in det+[(i,0,0) for i in zeros])
    print(stage,n,rep,arm,round(ns/1e6,3),flush=True)
   emit(R/(stage+'_trials.csv'),tr)
   emit(R/(stage+'_detail.csv'),by)
if __name__=='__main__':
 for n in ['start','collected','protocol']:check(C/(n+'.sha256'))
 verify();print('table_ns',build_ns,flush=True)
 for stage in sys.argv[1:]:bench(stage)
