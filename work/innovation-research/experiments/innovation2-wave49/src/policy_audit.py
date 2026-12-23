"""Historical calibration only, replay original records and inspect the deployed action sets."""
from metrics import *
from collections import Counter
import itertools
H=E/'innovation2-i11-rescue'
policy=read(B/'config/policy.json')
menu=read(H/'config/menu.json')
res={}
for stage in ['geom','p0','alignn']:
 actions=menu[stage]['all'];scores=[]
 for key,steps in menu[stage].items():
  if not key.isdigit():continue
  obs=[read(H/f'raw/profile-{stage}-test{key}-{j}.json') for j in range(3)]
  costs=[r['cold'] for r in obs]
  scores.append(dict(mask=key,t=costs,median=st.median(costs),size=len(steps),loaded=obs[0]['loaded']))
 assert scores==policy[stage]['scores']
 def pick(s):
  lim=min(x['median'] for x in s)+.060
  return min((x for x in s if x['median']<=lim),key=lambda x:(x['size'],x['median'],x['mask']))['mask']
 omit=[]
 for j in range(3):
  alt=[dict(s,median=st.median(x for i,x in enumerate(s['t']) if i!=j)) for s in scores]
  omit.append(pick(alt))
 auto=pick(scores)
 ordinary=next(k for k,v in menu[stage].items() if k.isdigit() and v==policy[stage]['ordinary'])
 allkeys=str(len(scores)-1)
 assert menu[stage][auto]==policy[stage]['auto'] and auto==policy[stage]['mask']
 def summary(q):
  r=next(a for a in scores if a['mask']==q)
  return dict(mask=q,calibration_median=r['median'],t=r['t'],modules=r['loaded'],ops=[x['op']+':'+x.get('module','torchmetrics plotting') for x in menu[stage][q]])
 res[stage]=dict(auto=summary(auto),ordinary=summary(ordinary),all_actions=summary(allkeys),omit_one=omit,n=3*len(scores))
assert sum(x['n'] for x in res.values())==54
save(A/'policy_audit.json',res)
for a,v in res.items():print(a,'O+A+Full',*[v[f]['mask'] for f in ['ordinary','auto','all_actions']],'omit1',v['omit_one'])
R=E/'innovation2-wave48/raw'
def csvd(f):return list(csv.DictReader(f.open()))
old=csvd(R/'paths.csv');c=csvd(R/'timing.csv')
def reduction(table,field):
 t={x['arm']:sum(float(v[field]) for v in table if v['arm']==x['arm']) for x in table}
 return t['jit']-t['auto']
stats={k:reduction(c,k) for k in ('seconds','ready','last_b3','residual_after_b3')}
assert abs(stats['seconds']-stats['last_b3']-stats['residual_after_b3'])<1e-7
assert abs(stats['seconds']-reduction(old,'T'))<1e-7
print('prior time changes',stats)
save(A/'W48_recomputed.json',stats)
