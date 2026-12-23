"""Check the frozen policy and symbol dispatch without recomputing any structures."""
import sys,json,hashlib,builtins,math,statistics
from importer import apply,B
import plan
policy=json.loads((B/'config/policy.json').read_bytes())
out={}
old=builtins.__import__
for stage,d in policy.items():
 all_actions=plan.discover(stage)
 scores=d['scores']
 assert len(scores)==2**len(all_actions)
 for q in scores:
  t=[json.loads((B/f"raw/profile-{stage}-test{q['mask']}-{i}.json").read_bytes())['cold'] for i in range(3)]
  assert statistics.median(t)==q['median']
 top=min((q for q in scores if q['median']<=min(v['median'] for v in scores)+.060),key=lambda v:(v['size'],v['median'],v['mask']))
 assert top['mask']==d['mask']
 for mode in ['ordinary','auto']:
  ev,before=apply(stage,mode)
  try:
   assert builtins.__import__('math',{'__name__':'slices.core'}) is math
   for r in d[mode]:
    if r['op']=='cap':continue
    m=r['module'];q=builtins.__import__(m,{'__name__':r['caller']},{},r['fields'],0)
    if m=='matplotlib.pyplot':
     draw=q.pyplot.plot
     import matplotlib.pyplot as plt
     assert draw is plt.plot
    elif m=='sklearn.linear_model':assert q.Ridge(alpha=3).alpha==3
    elif m=='sklearn.metrics':assert q.mean_absolute_error([2,4],[3,5])==1.
    else:
     assert all(callable(getattr(q,x)) for x in r['fields'])
  finally:builtins.__import__=before
  assert builtins.__import__ is old
  out[stage+'-'+mode]=ev
(B/'raw/dispatch-audit.json').write_text(json.dumps(out,indent=1))
print('checked',list(out))
