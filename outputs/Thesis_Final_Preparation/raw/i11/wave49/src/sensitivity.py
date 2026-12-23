"""Descriptive checks of launch ordering, controller pauses and stage timing."""
from effects49 import *
def main():
 b=read(A/'blocks.json')
 ks=sorted(rosters());t=raw('seconds',b,ks);pos=raw('position',b,ks)
 combos=diff(t)
 clocks=list(csv.DictReader((A/'independent.csv').open()))
 table=collections.defaultdict(list)
 for r in clocks:
  if r['gap_since_prior']:table[r['block']].append(float(r['gap_since_prior']))
 # Incident tags are based on session termination logs, not response times.
 events=set()
 for entry in read(B/'config/incidents.json'):events.add(entry['block'])
 drops={k:np.array([n not in events for n in ks]) & (np.arange(12)>=0 if k=='all' else np.arange(12)>=6) for k in ('all','large')}
 res={}
 for label,m in drops.items():
  est=t[m].mean((0,1))
  res[label]=dict(kept=int(sum(m)),pct=float(frac(est)),**{q:float(v[m].mean()) for q,v in combos.items()})
 print('omit tagged',res)
 save(A/'incident_sensitivity.json',res)
 out=[]
 for i,k in enumerate(ks):
  out.append(dict(block=k,incident=k in events,max_gap_between_pipeline_clocks=max(table[k]),G1=combos['G'][i,0],G2=combos['G'][i,1],
   P1=combos['P'][i,0],P2=combos['P'][i,1],C1=combos['C'][i,0],C2=combos['C'][i,1],
   S3_before=float(combos['G'][i,pos[i,:,3]<pos[i,:,0]][0]),S3_after=float(combos['G'][i,pos[i,:,3]>pos[i,:,0]][0])))
 write('mirrors.csv',out)
 arr=[]
 for subset,m in [('all',slice(None)),('n08',slice(0,6)),('n16',slice(6,12))]:
  for i,j in [(0,3),(0,1),(2,3),(0,2),(1,3),(2,1)]:
   ma=t[m,:,i];mb=t[m,:,j];early=pos[m,:,j]<pos[m,:,i]
   assert np.all(early.sum(axis=1)==1)
   for q,sel in [('before',early),('after',~early),('both',np.ones_like(early))]:
    delta=ma[sel]-mb[sel]
    arr.append(dict(group=subset,from_arm=arms[i],to_arm=arms[j],to_arm_order=q,k=len(delta),
     mean_s=float(delta.mean()),wins=int((delta>0).sum()),pct=100*(ma[sel].sum()/mb[sel].sum()-1)))
 write('ordering.csv',arr)
 # Stage changes by switch. For each period and arm pair, sums use signed times.
 rows=[]
 logs=list(csv.DictReader((A/'stage_traces.csv').open()))
 for l in ('geom','p0','alignn'):
  for n in arms:
   part=[r for r in logs if r['stage']==l and r['arm']==n]
   assert len(part)==24
   rows.append(dict(stage=l,arm=n,plt_count=sum(r['plt']=='True' for r in part),sklearn_count=sum(r['sklearn']=='True' for r in part),
     caps_min=min(int(r['caps']) for r in part),caps_max=max(int(r['caps']) for r in part),forced=sum(int(r['forced']) for r in part),
     elapsed=st.mean(float(r['elapsed']) for r in part),compile_s=st.mean(float(r['compile_s']) for r in part) if l=='p0' else None))
 write('policy_observed.csv',rows)
 # Identify which completion was latest immediately before the last delivered pool.
 pool_evidence=[]
 for v in read(B/'config/protocol.json')['order']:
  for n in v['order']:
   d=root(v['block'],v['k'],n);s=read(d/'runtime.json')['start']
   h=read(d/'resident_workers/shared/shared-d4.json')['end']-s
   timestamps=[];waiting=0.
   for p in d.glob('pool_*'):
    z=read(p/'evaluation_runtime.json')
    if z['status']!='DELIVERED':continue
    finish=read(p/'pipeline_result.json')['pools'][0]['delivered']-s
    pv={key:z[key]['last_proxy_finished']-s for key in ['p0','alignn']}
    rv=max(read(f)['end'] for f in p.glob('draw-*.runtime.json'))-s
    assert max(h,rv,*pv.values())<=finish
    waiting+=max(0,h-(z['d4']['start']-s))
    timestamps.append(dict(delivered=finish,b3=rv,ready=h,**pv))
   latest={q:max(r[q] for r in timestamps) for q in ['b3','ready','p0','alignn']}
   T=max(r['delivered'] for r in timestamps)
   assert T==b[v['block']+':'+str(v['k'])][n]['seconds']
   pool_evidence.append(dict(block=v['block'],N=rosters()[v['block']]['count'],k=v['k'],arm=n,**latest,T=T,d4_wait=waiting,
    last_observed=max(latest,key=latest.get),unobserved=T-max(latest.values())))
 write('last_event.csv',pool_evidence)
 print('D4 wait events',sum(z['d4_wait']>0 for z in pool_evidence),'of',len(pool_evidence))
 for g in (8,16):
  for n in arms:
   print(g,n,dict(collections.Counter(r['last_observed'] for r in pool_evidence if r['N']==g and r['arm']==n)))
if __name__=='__main__':main()
