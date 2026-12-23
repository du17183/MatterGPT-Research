from common import *
from continuous import Band,norm
cpu();check('locked.sha256');check('options.sha256')
reps=[];sensitivity=[];extras=[]
for rec in load(R/'summary.json'):
 j=rec['wave']
 scores=read(R/f'W{j}_scores.csv');tar=read(R/f'W{j}_targets.csv');m=read(A/f'W{j}_manifest.csv')
 src=read(A/f'W{j}_sources.csv');feats=read(A/f'W{j}_features.csv')
 assert len(src)==3*len(tar)==3*rec['n'] and len({r['formula'] for r in m})==len(tar)
 for a,b in zip(tar,read(R/f'W{j}_blind.csv'),strict=True):assert all(a[k]==v for k,v in b.items())
 a=read(A/f'W{j}_audit.csv')
 assert [v['id']for v in a]==[v['id']for v in tar]==[v['id']for v in m]
 stats=dict(wave=j,n=len(a),fg=sum(int(v['fg'])for v in a),nit=sum(int(v['nit'])for v in a),discard=sum(int(v['discarded'])for v in a),
   projected=sum(int(v['projected'])for v in a),n_action=len(scores),fallback=sum(int(v['backoff'])for v in scores),asymmetric=sum(v['ab']!=v['ba']for v in scores))
 assert stats['fg']==stats['nit']+stats['discard']+len(a)
 data=np.load(A/f'W{j}_options.npz');names=load(A/f'W{j}_actions.json')
 rays=read(R/f'W{j}_continuous.csv')
 for i,s,t in cases(j):
  n=[r for r in src if r['id']==i]
  assert len({v['numerics']for v in n})==len({v['native']for v in n})==1 and len({v['rep']for v in n})==3
  lines=[r for r in rays if r['id']==i]
  if not lines:continue
  assert len(lines)==31
  b=Band(s,t);seq=data[i];act=names[i]
  for v in lines:
   if v['status'] not in ['witness','unresolved']:continue
   q=seq[act.index(v['ray']+'.+1.000')]
   beta=np.log(norm(q[:3])/norm(b.M));df=q[3:]-b.f
   # Continuous interpolation is supplementary. A dense miss stays UNKNOWN.
   grid=[float(v['alpha'])] if v['alpha'] else np.linspace(-1,1,513)
   vals=[]
   for alpha in grid:
    p=Structure(np.exp(beta*alpha)[:,None]*b.M,s.species,b.f+alpha*df)
    ab,ba=pair(strict(),p,t);ok=valid(p) if ab and ba else 0
    vals.append([ab,ba,ok])
   ab,ba,ok=map(int,np.sum(vals,axis=0))
   if v['status']=='witness':assert ok
   sensitivity.append(dict(**v,steps=len(grid),ab=ab,ba=ba,strict_valid=ok))
 for row in tar:
  i=row['id'];sel={r['action']:r for r in scores if r['id']==i}
  r0=sel['base'];u=sel['first.cell.+0.250'];v=sel['work.cell.+0.250']
  if int(row['native'])==0 or row['path_all_hit']!=row['native']:
   extras.append(dict(wave=j,id=i,native=row['native'],menu=row['finite'],continuous_outer=row['outer'],after_relax_back=row['reverse'],after_relax_forward=row['forward'],trace_only=row['history'],first=u['strict'],work=v['strict'],selected=row['path_all'],actual=row['path_all_hit'],failure_votes=row['path_failure_votes'],rescue_votes=row['path_recoverable_votes']))
  assert u['strict']==v['strict']
  if int(row['finite'])>int(row['native']):assert int(row['reverse'])+int(row['forward'])==1
 reps.append(stats)
emit(R/'sanity.csv',reps);emit(R/'continuous_check.csv',sensitivity);emit(R/'misses_and_losses.csv',extras)
print(reps);print(sensitivity)
