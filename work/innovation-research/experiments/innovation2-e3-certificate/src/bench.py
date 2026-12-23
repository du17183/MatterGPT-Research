from paths import *
import gc,random
def bench(stage):
 check(C/'locked.sha256');check(C/'metric.sha256')
 assert load(R/'b14_metric_bound.json')['open']
 if stage=='b15':assert load(R/'pilot_gate.json')['open']
 core=pin();rng=random.Random(151225)
 reps=5 if stage=='b15' else 3
 expected=read(R/(stage+'_expected.csv'))
 want=[(int(z['ab']),int(z['ba']))for a0 in grouped(expected).values()for z in a0]
 jobs,pts=data(stage)
 assert [{k:str(z[k])for k in z}for z in jobs]==[{k:r[k] for k in jobs[0]} for r in expected]
 totals=[];details=[];digests=[]
 def one(mode,rep):
  jobs,pts=data(stage)
  gc.collect()
  vals,ns,meas,c=run(mode,jobs,pts)
  errs=[(i,x,y) for i,(x,y) in enumerate(zip(vals,want,strict=True))if x!=y]
  if errs:raise ValueError((stage,mode,len(errs),errs[:5]))
  print(stage,mode,rep,round(ns*1e-6,3),'ms, errors',len(errs),flush=True)
  dh=sha(bytes(v for pair in vals for v in pair));assert dh==sha(bytes(v for pair in want for v in pair))
  digests.append(dict(stage=stage,rep=rep,method=mode,core=core,rows=len(vals),directions=2*len(vals),errors=len(errs),digest=dh))
  if mode=='native':return
  totals.append(dict(stage=stage,rep=rep,method=mode,ns=ns,**{k:c[k] for k in ['coprime','order_certificate','hnf_certificate','primitive_call','delayed','recovered','size_skip','lattice_skip','oversize','native']}))
  details.extend(dict(stage=stage,rep=rep,method=mode,target=a,prep_ns=t,search_ns=q,ns=t+q)for a,(t,q)in meas.items())
 one('native',0)
 order=list('ABCDEF');rng.shuffle(order)
 for it in range(reps):
  if it%2==0:
   if it:rng.shuffle(order)
   arms=list(order)
  else:arms=list(reversed(order))
  for mode in arms:one(mode,it+1)
 emit(R/(stage+'_trials.csv'),totals);emit(R/(stage+'_per_target.csv'),details);emit(R/(stage+'_consistency.csv'),digests)
def report(stage):
 totals=read(R/(stage+'_trials.csv'));details=read(R/(stage+'_per_target.csv'))
 reps=sorted({int(z['rep'])for z in totals})
 t={m:np.array([int(z['ns'])for z in totals if z['method']==m])for m in 'ABCDEF'}
 assert all(len(a)==len(reps)for a in t.values())
 tg=sorted({r['target']for r in details});g={(z['method'],int(z['rep']),z['target']):int(z['ns'])for z in details}
 perms=np.random.default_rng(151225).multinomial(len(tg),[1/len(tg)]*len(tg),size=10000)
 sims={m:perms@np.array([[g[m,j,y]for j in reps]for y in tg]) for m in t}
 out=[]
 for ref in 'ABCDE':
  sample=np.median(100*(1-sims['F']/sims[ref]),axis=1);low,hi=np.quantile(sample,[.025,.975])
  effect=100*(1-t['F']/t[ref])
  out.append(dict(stage=stage,ref=ref,arm='F',ref_ms=float(np.median(t[ref])*1e-6),F_ms=float(np.median(t['F'])*1e-6),median_reduction_pct=float(np.median(effect)),min_reduction_pct=float(min(effect)),lo_pct=float(low),hi_pct=float(hi),win_rounds=int((effect>0).sum())))
 emit(R/(stage+'_effects.csv'),out)
 ref=min('ABCD',key=lambda k:np.median(t[k]))
 gate=all(z['min_reduction_pct']>=10 and z['lo_pct']>0 for z in out[:4])
 ans=dict(stage=stage,paired_rounds=len(reps),groups=len(tg),fastest_control=ref,open=bool(gate),primary=next(r for r in out if r['ref']==ref))
 save(R/({'b14':'pilot','q01':'sensitivity','b15':'confirmation'}[stage]+'_gate.json'),ans)
 print(ans)
if __name__=='__main__':bench(sys.argv[1]);report(sys.argv[1])
