"""Prespecified factorial estimates. Rows are independent panels, not individual slots."""
from metrics import *
from itertools import product
import numpy as np
import collections
arms=['S0','S1','S2','S3']
primary=['G','P','C']
def diff(t):
 a,b,c,d=[t[...,i] for i in range(4)]
 out={'G':a-d,'P':(a-b+c-d)/2,'C':(a-c+b-d)/2,'I':b+c-a-d,
   'P_ordinary':a-b,'P_auto':c-d,'C_jit':a-c,'C_freeze':b-d}
 assert np.allclose(out['P']+out['C'],out['G'],atol=1.e-9)
 assert np.allclose(out['I'],out['C_freeze']-out['C_jit'],atol=1.e-9)
 return out
def write(f,rows):
 with (A/f).open('w') as fp:
  out=csv.DictWriter(fp,fieldnames=list(rows[0]));out.writeheader();out.writerows(rows)
def raw(field,b,keys):
 return np.array([[[b[k+':'+str(h)][n][field] for n in arms] for h in range(2)] for k in keys],dtype=float)
def frac(t):return 100*(t[...,0]/t[...,3]-1)
def interval(t):
 lo,hi=np.quantile(t,[.025,.975],method='linear')
 return [float(lo),float(hi)]
def flips(x):
 v=np.array(list(product([-1.,1.],repeat=len(x))))
 s=np.abs((v*x).sum(1))
 return float(np.mean(s>=abs(x.sum())-1.e-10))
def holm(p):
 q={};cur=0.
 for i,f in enumerate(sorted(p,key=p.get)):
  cur=max(cur,min(1.,p[f]*(len(p)-i)))
  q[f]=cur
 return q
def stat(t,idx):
 means=t.mean(axis=1)
 values=diff(means);passes=diff(t);boot=diff(means[idx].mean(1))
 tests={k:flips(values[k]) for k in primary};adj=holm(tests)
 report={}
 for q,x in values.items():
  lo,hi=interval(boot[q]);byrun=passes[q].mean(0)
  stats=dict(mean=float(x.mean()),median=float(np.median(x)),lo=lo,hi=hi,positive=int((x>0).sum()),
     joint_positive=int(np.all(passes[q]>0,axis=1).sum()),round1=float(byrun[0]),round2=float(byrun[1]),
     n08=float(x[:6].mean()),n16=float(x[6:].mean()),min=float(x.min()),max=float(x.max()),
     loo_min=float((x.sum()-x.max())/11),loo_max=float((x.sum()-x.min())/11))
  if q in primary:stats.update(p=tests[q],adjusted=adj[q],criterion=bool(lo>0 and adj[q]<.05 and min(stats['n08'],stats['n16'],*byrun)>0))
  report[q]=stats
 return report
def main():
 b=read(A/'blocks.json');keys=sorted(rosters())
 assert len(keys)==12 and len(b)==24 and read(A/'differences.json')==[]
 assert [rosters()[k]['count'] for k in keys]==[8]*6+[16]*6
 identical='signature p0_hash alignn_hash model_sha valid unique reconstructed joint gap eform native proposals steps tok full'.split()
 for k in keys:
  for f in identical:
   assert len({b[k+':'+str(h)][n][f] for h in range(2) for n in arms})==1,(k,f)
 rng=np.random.default_rng(496121)
 idx=np.column_stack([rng.integers(0,6,(50000,6)),rng.integers(6,12,(50000,6))])
 t=raw('seconds',b,keys);u=raw('unique',b,keys)
 z=stat(t,idx)
 # In addition to the prespecified contrasts, report the throughput scale.
 totals=t.sum((0,1));G=frac(totals);bt=t.mean(1)[idx].sum(1)
 ci=interval(frac(bt))
 main_pass=z['G']['criterion'];c_pass=z['C']['criterion'];P_pass=z['P']['criterion']
 advance=bool(main_pass and c_pass and min(z['C_jit']['mean'],z['C_freeze']['mean'])>0)
 fac=diff(t);avg=t.mean(1)
 cells=[];panels=[]
 pos=raw('position',b,keys)
 for i,k in enumerate(keys):
  for h in [0,1]:
   x=t[i,h,:]
   cells.append(dict(block=k,k=h,N=rosters()[k]['count'],seed=rosters()[k]['seeds'][h],U=int(u[i,h,0]),
       order=' '.join(arms[j] for j in np.argsort(pos[i,h])),**dict(zip(arms,x)),pct=frac(x),**{q:float(a[i,h]) for q,a in fac.items()}))
  panels.append(dict(block=k,N=rosters()[k]['count'],seed=rosters()[k]['seeds'][0],U=int(u[i,0,0]),**dict(zip(arms,avg[i])),
   pct=frac(avg[i]),pct1=frac(t[i,0]),pct2=frac(t[i,1]),s3_first=bool(pos[i,0,3]<pos[i,0,0]),**{q:float(a[i].mean()) for q,a in fac.items()}))
 write('rounds.csv',cells);write('panels.csv',panels)
 where=pos[:,:,3]<pos[:,:,0];assert np.all(where.sum(1)==1)
 group_rows=[];group_stats={}
 for name,mask in [('overall',np.ones((12,2),bool)),('n08',np.arange(12)[:,None]+np.zeros((1,2))<6),
 ('n16',np.arange(12)[:,None]+np.zeros((1,2))>=6),('first',np.tile([True,False],(12,1))),('reverse',np.tile([False,True],(12,1))),
 ('S3_before_S0',where),('S3_after_S0',~where)]:
  ts=t[mask];total=ts.sum(0);counts=u[mask].sum(0)
  group_stats[name]=dict(blocks=len(ts),wins=int((ts[:,0]>ts[:,3]).sum()),gain=float(frac(total)),**{q:float(v[mask].mean()) for q,v in fac.items()})
  for j,n in enumerate(arms):
   v={a:int(raw(a,b,keys)[mask][:,j].sum()) for a in ['count','proposals','native','tok','steps','valid','eform','gap','joint','reconstructed','full','guard_count']}
   group_rows.append(dict(group=name,arm=n,**v,unique=int(counts[j]),seconds=total[j],rate=60*counts[j]/total[j],vs_s0_pct=100*(total[0]/total[j]-1)))
 write('totals.csv',group_rows)
 sensitivity=[]
 for i,k in enumerate(keys):
  r=np.delete(t,i,axis=0); est=r.mean((0,1))
  sensitivity.append(dict(dropped=k,pct=frac(est),**diff(est)))
 write('drop_one.csv',sensitivity)
 # Wall-clock decomposition uses measured last B3 returns and the remaining end-to-end time.
 fields='geom_s ready d4_ready p0_s compile_s alignn_s first_gpu_ready last_gpu_ready p0_service alignn_service last_b3 residual_after_b3 seconds'.split()
 stage_rows=[]
 for m in fields:
  mval=raw(m,b,keys)
  for group,span in [('overall',slice(None)),('n08',slice(0,6)),('n16',slice(6,12))]:
   y=mval[span].mean((0,1))
   stage_rows.append(dict(metric=m,load=group,**dict(zip(arms,y)),**diff(y),earlier=int((mval[span,:,3]<mval[span,:,0]).sum())))
 write('stage_effects.csv',stage_rows)
 assert np.allclose(t,raw('last_b3',b,keys)+raw('residual_after_b3',b,keys),atol=1e-8)
 # All terms from same panel and pass. The identity holds with signed terms.
 ev=raw('ready',b,keys);br=raw('last_b3',b,keys)
 items=[]
 for i,bl in enumerate(keys):
  for h in [0,1]:
   for j,n in enumerate(arms):
    items.append(dict(block=bl,k=h,arm=n,ready=ev[i,h,j],ready_to_last=br[i,h,j]-ev[i,h,j],last=br[i,h,j],after_last=t[i,h,j]-br[i,h,j],T=t[i,h,j]))
 write('windows.csv',items)
 noise={}
 for i,n in enumerate(arms):
  a=t[:,0,i];bb=t[:,1,i]
  noise[n]=dict(repeat_median_absolute=float(np.median(abs(a-bb))),repeat_mean_absolute=float(abs(a-bb).mean()),repeat_signed=float((a-bb).mean()),maximum=float(abs(a-bb).max()))
 zz=dict(contrasts=z,descriptive=group_stats,interval_gain=ci,overall_gain=float(G),time_saved=float(totals[0]-totals[3]),
         saved_fraction=float(100*(1-totals[3]/totals[0])),components={q:float(fac[q].sum()) for q in ['P','C']},
         ledger=dict(G=main_pass,P=P_pass,C=c_pass,control_followup=advance),noise=noise)
 save(A/'effects.json',zz)
 print('G',G,ci,'split',zz['components'],'diagnostic',zz['ledger'])
 for q,l in z.items():print(q,*[round(l[v],6) for v in ['mean','lo','hi','round1','round2','n08','n16']],l['positive'],l.get('adjusted'))
if __name__=='__main__':main()
