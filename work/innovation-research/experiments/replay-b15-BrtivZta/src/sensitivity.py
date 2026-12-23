"""Descriptive checks after lock. Does not select compositions or change thresholds."""
from common15 import *
c=list(rows(J/'calibration.csv'));names=c[0]['source'].split()
x=list(rows(B/'results/pools.csv'));rng=np.random.default_rng(15777)
sets=[sorted(k['source'].split()) for k in c if k['arm']=='A1g' and k['group']!='representative']
sets.append(sorted(set(names)-set().union(*map(set,sets))))
out={};totals=[]
for a in ['A1g','A2']:
 totals.append([])
 for selected in sets:
  v=[sum(int(z['unique']) for z in x if z['arm']==a and z['target']==n) for n in selected]
  assert len(v)==len(selected)
  totals[-1].append(v)
assert len(set(t for sel in sets for t in sel))==24
# Within each proxy class, use the same historical observations for the whole-panel and oversample terms.
sam=np.zeros((20000,2))
for j,t in enumerate(sets):
 w=rng.integers(0,len(t),(20000,len(t)))
 s=np.array([v[j] for v in totals],float).T
 sam+=s[w].mean(1)*(len(t)+[4,4,16,0][j])
for j,a in enumerate(('A1g','A2')):
 out[a]=dict(lo=float(np.quantile(sam[:,j],.025)),hi=float(np.quantile(sam[:,j],.975)))
save(J/'calibration_sensitivity.json',out)
d=list(rows(J/'degrees.csv'));gr=list(rows(J/'coverage_graphs.csv'))
diag=[];risks=[]
for a in ('A3','A2','A3m'):
 z=[r for r in d if r['arm']==a]
 for lo,hi in [(0,0),(1,1),(2,2),(3,4),(5,1000)]:
  y=[r for r in z if lo<=int(r['pre'])<=hi]
  diag.append(dict(arm=a,lo=lo,hi=hi,n=len(y),isolated=sum(r['degree']=='0' for r in y),joint=sum(float(r['joint_p0']) for r in y),product=sum(float(r['product_p0']) for r in y)))
 for target in names:
  rs=[r for r in gr if r['target']==target and r['arm']==a]
  assert len(rs)==12
  risks.append(dict(arm=a,target=target,failures=sum(int(r['missing'])>0 for r in rs),isolated=sum(int(r['missing']) for r in rs),late=sum(r['target']==target and r['arm']==a and int(r['loss_after_step'])==32 for r in rows(J/'lost_nodes.csv')),uncovered_from_initial=sum(r['target']==target and r['degree']=='0' and r['init']=='0' for r in z)))
dumpcsv(J/'final_transition.csv',diag)
dumpcsv(J/'coverage_by_composition.csv',risks)
print(out)
print('A3 by composition',[(r['target'],r['failures']) for r in risks if r['arm']=='A3' and r['failures']])
