"""Post hoc addressable overlap, no new structures generated or ranked."""
from common import *
z=defaultdict(dict);f={};outs=[];pairs=[]
for r in read(R/'per_formula.csv'):
 if r['method'] not in ['B1','B2','B3ref','U']:continue
 z['MP',r['size'],r['target']][r['method']]=(int(r['top6']),int(r['sent']))
 f['MP',r['target']]=r['formula']
for r in read(R/'transfer_per_formula.csv'):
 z['JV',r['bank'],r['target']][r['method']]=(int(r['top6']),int(r['sent']))
for t in get(D/'external_queries.json'):f['JV',t['id']]=' '.join(x+str(y) for x,y in t['formula'].items())
for (a,b,t),v in z.items():
 n=v['B1'][1];v={m:s[0] for m,s in v.items()}
 d=v['U']-v['B1']
 outs.append(dict(data=a,bank=b,target=t,formula=f[a,t],B1_sent=n,**v,delta=d,outcome={1:'GAIN',0:'TIE',-1:'LOSS'}[d],unique_U=int(v['U'] and not (v['B1'] or v['B2'] or v['B3ref'])),either=int(any(v.values()))))
emit(R/'attribution.csv',outs)
for a,b in sorted({(o['data'],o['bank']) for o in outs}):
 for name,mask in [('all',range(7)),('full',[6]),('under',range(6)),('empty',[0])]:
  subset=[o for o in outs if o['bank']==b and o['data']==a and o['B1_sent'] in mask]
  r=dict(data=a,bank=b,group=name,N=len(subset),gained=sum(o['delta']==1 for o in subset),lost=sum(o['delta']==-1 for o in subset),
         **{k:sum(o[k] for o in subset) for k in ['B1','B2','B3ref','U','unique_U','either']})
  pairs.append(r)
emit(R/'attribution_summary.csv',pairs)
print('outcome by target',len(outs),'strata',len(pairs))
