from pathlib import Path
import os,sys,csv,json,collections,threading
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
P=Path(os.environ['P']);w=Path(os.environ['W47'])
sys.path.insert(0,str(next(P.glob("P401*/P403*"))))
from P403_Budget_Controller import BudgetController,BudgetStop
cases=[v for f in sorted((w/'raw').glob('edges-?/boundary_*.json')) for v in json.loads(f.read_text())]
assert len(cases)==2100
pd.DataFrame(cases).to_csv('results/w47_boundary_raw.csv',index=False)
bucket=collections.defaultdict(dict)
for v in cases:bucket[v['id'],v['level']][v['arm']]=v
tests=[]
def rec(case,arm,cap,q,want,charged,complete,partial,mode,ref='',note=''):
 tests.append(dict(case=case,arm=arm,cap=cap,group=q,requested_rows=want,charged=charged,commits=complete,uncommitted_or_partial=partial,excess=max(0,charged-cap),source=mode,identical_B3=ref,note=note))
for (n,l),arms in bucket.items():
 v=arms['soft'];q=v['d']+1;cap=v['cap'];total=v['physical']
 for a,system in [('soft','B0'),('W','B2-workers'),('T','B2-map'),('B','B3')]:
  u=arms[a];m=u['physical'];assert m==q*u['fg']
  equal=all(u[k]==arms['B'][k] for k in 'states objective_sha x_end final_grad f_sha physical fg denied task warn nit'.split())
  if a!='soft':assert equal and m<=cap
  rec(n+'_'+l,system,cap,q,total,m,m//q,0,'W47 real solver',int(equal))
 # charge each row only until capacity. Censor the original soft request stream; no claim for new solver trajectory
 paid=0
 for _ in range(total):
  if paid>=cap:break
  paid+=1
 rec(n+'_'+l,'B1',cap,q,total,paid,paid//q,paid%q,'prefix replay')
assert len(bucket)==420
journal={}
def finish(name,b,fg,actual):
 state=b.recover(b.events);journal[name]=dict(events=b.events,summary=state)
 assert b.used<=b.capacity and b.used==state.get('physical_scalar_evaluations',0)
 rec(name,'P403',b.capacity,37,actual,b.used,fg,b.used-fg*37,'CPU unit',note=str(state))
for k in (0,36,37,73,74,100,15000):
 b=BudgetController(k);num=0
 while True:
  try:b.reserve(37)
  except BudgetStop:break
  b.start(1);b.complete();b.start(36,batch=True,perturbation=True);b.complete();b.end(True);num+=1
 assert num==k//37
 finish('cap_'+str(k),b,num,(num+1)*37)
for mode in ('base_error','batch_exception','batch_nonfinite','crash_after_dispatch','premature_commit','concurrent_parent','early_stop'):
 b=BudgetController(74 if mode!='concurrent_parent' else 37);b.reserve(37);b.start(1)
 if mode=='base_error':b.complete(1);b.end()
 else:
  b.complete()
  if mode=='premature_commit':
   try:b.end(True)
   except ValueError:pass
   else:raise AssertionError
   b.end()
  else:
   b.start(36,batch=True,perturbation=True)
   if mode=='batch_exception':b.complete(36,uncertain=True);b.end()
   if mode=='batch_nonfinite':b.complete(1);b.end()
   if mode in ('concurrent_parent','early_stop'):
    if mode=='concurrent_parent':
     with ThreadPoolExecutor(3) as workers:assert list(workers.map(abs,range(-36,0)))==list(range(36,0,-1))
    b.complete();b.end(True)
 finish(mode,b,int(mode in ('early_stop','concurrent_parent')),37)
# Counterexample to using the sequential class as an unsynchronised multi-issuer object.
# Both capacity tests finish before either assigns reserved. Force this possible schedule with a journal observer.
b=BudgetController(37);barrier=threading.Barrier(2)
orig=b.emit
def emit(event,*args,**kwargs):
 orig(event,*args,**kwargs)
 if event=='reserved':barrier.wait(timeout=5)
b.emit=emit
with ThreadPoolExecutor(2) as executor:
 futures=[executor.submit(b.reserve,37) for i in range(2)]
 for done in futures:done.result()
assert len(b.events)==2
journal['misuse']={'events':b.events,'tickets':2,'dispatch':0,'cap':37}
rec('two_issuers','unsupported',37,37,74,0,0,0,'adversarial schedule',note='two successful grants; zero physical dispatch; no claim of measured overrun')
pd.DataFrame(tests).to_csv('B3_05_Budget_Boundary_Tests.csv',index=False)
Path('raw/budget_test.json').write_text(json.dumps(journal,indent=1))
a=pd.DataFrame(tests[:2100]);print(a.assign(over=a.excess>0,partial=a.uncommitted_or_partial>0).groupby('arm')[['charged','excess','over','partial','uncommitted_or_partial']].sum())
