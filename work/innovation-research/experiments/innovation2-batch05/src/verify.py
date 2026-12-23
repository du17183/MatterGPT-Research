"""Reconcile paired inputs, exact physical identity, timing and design-level decisions."""
from assess import *
from speedproof import canonical
from itertools import product
import collections
def traces(t,k):
 if isinstance(t,list):
  for x in t:yield from traces(x,k)
 if isinstance(t,dict):
  for a,b in t.items():
   if a==k:yield b
   else:yield from traces(b,k)
def signal(p,i):
 return read(p/f'pool_{i:03d}'/'queue.json')
def allrows(p,i):
 if p.name.endswith('-fixed'):return signal(p,i)
 return read(p.with_name(p.name+'-generate')/f'proposal-ledger/{i:03d}.json')['proposals']
def point(p,i):
 z=p/f'pool_{i:03d}'
 a=[]
 for j in range(3):
  f=z/f'draw-{j:03d}/receipt.json'
  if not f.exists():a.append(None);continue
  d=read(f);assert d['arm']=='b3'
  a.append({k:list(traces(d,k)) for k in ['input_sha256','cif_sha256','trace_sha','point_trace_sha','grad_trace_sha','objectives_sha','final_parameters_sha256']})
 return a
def analyse():
 plan=read(B/'config/selected.json')
 table=audit();proof=[];data=[]
 for key,panel in table.items():
  group,k=key.split(':');k=int(k)
  baseline=root(group,k,'six')
  for n,d in panel.items():
   path=root(group,k,n);runtime=read(path/'runtime.json')
   isexact=n in ['I11','I12','rawsix','S2','six']
   times=[];tapes=match=qq=physical=cifs=rec=series=0
   for i in range(8):
    v=allrows(path,i);refv=allrows(baseline,i)[:len(v)]
    for u,o in zip(v,refv,strict=True):
     assert all(u[j]==o[j] for j in ('target_id','seed','tape_sha','condition','sampling_seed','reconstruction_seed'))
     tapes+=1;match+=int(u['slices']==o['slices'])
    qq+=int(ref.compact_trace(signal(path,i))==ref.compact_trace(signal(baseline,i)))
    pool=path/f'pool_{i:03d}';other=baseline/pool.name
    physical+=int(canonical(pool)==canonical(other))
    gen=read(pool/'generation_runtime.json');ts=[read(p) for p in pool.glob('draw-*.runtime.json')]
    times.append((gen,min(r['start'] for r in ts),max(r['end'] for r in ts)))
    if isexact:
     a,b=point(path,i),point(baseline,i)
     assert a==b,(key,n,i)
     for v in a:
      if v:
       rec+=1;cifs+=int(any(v['cif_sha256']));series+=int(any(v['trace_sha']))
   if isexact:assert match==48 and qq==physical==8
   proof.append(dict(panel=key,arm=n,tapes=tapes,identical_text=match,identical_queue=qq,equal_physical=physical,checked_receipts=rec,nonempty_CIF=cifs,nonempty_trace=series))
   start=runtime['start'];finish=start+d['seconds']
   data.append(dict(panel=key,arm=n,**d,first_worker=min(r[1] for r in times)-start,last_gen=max(r[0]['end'] for r in times)-start,
       last_b3=max(r[2] for r in times)-start,tail=finish-max(r[2] for r in times),caps=','.join(map(str,times[-1][0].get('caps',[])))))
 for f,rows in (('proof',proof),('performance',data)):
  with (A/(f+'.csv')).open('w') as fp:
   w=csv.DictWriter(fp,fieldnames=rows[0]);w.writeheader();w.writerows(rows)
 out={}
 for phase in ['dev','confirm','formal']:
  keys=[k for k in table if k.startswith(phase+'-')]
  if not keys:continue
  assert len(keys)==(6 if phase=='formal' else 4)
  arms=sorted(table[keys[0]]);assert all(sorted(table[k])==arms for k in keys)
  sums={n:total(table,phase,n) for n in arms};effects={}
  for n in arms:
   effects[n]={}
   for m in plan['controls']:
    ratio=lambda a,b:100*(a/b-1)
    paired=[ratio(table[k][n]['rate'],table[k][m]['rate']) for k in keys]
    def value(l,arm):return sum(table[k][arm]['unique'] for k in l)/sum(table[k][arm]['seconds'] for k in l)
    ci=sorted(ratio(value(c,n),value(c,m)) for c in product(keys,repeat=len(keys)))
    effects[n][m]=dict(gain=ratio(sums[n]['rate'],sums[m]['rate']),panels=paired,median=st.median(paired),
        resampling95=[ci[int(len(ci)*q)] for q in [.025,.975]],wins=sum(v>0 for v in paired))
  result={n:check(table,phase,n) for n in plan['full'] if n in sums}
  out[phase]=dict(keys=keys,totals=sums,effects=effects,decisions=result)
  for n,t in sums.items():print(phase,n,t['unique'],round(t['seconds'],4),round(t['rate'],3),[round(effects[n][m]['gain'],3) for m in ['fixed','rawsix','six','S2']],result.get(n))
 save(A/'effects.json',out)
if __name__=='__main__':analyse()
