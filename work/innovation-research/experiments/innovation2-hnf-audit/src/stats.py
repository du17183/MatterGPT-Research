from audit import *
eff=[];times=[];shares=[];steps=[];ops=[];total=collections.Counter()
sysid={v['tag']:v['system'] for v in read(D/'ext_groups.csv')}
md=np.median
def pct(a,b):return 100*(1-b/a)
def avg(x):return float(np.mean(x))
def analyze(stage,n,kind='main'):
 main=kind=='main';prefix=stage+'_'+('' if main else kind+'_')
 rows=read(R/(stage+'_'+('trials' if main else kind)+'.csv'))
 details=read(R/(prefix+'detail.csv'))
 if main:
  rows=[r for r in rows if int(r['n'])==n];details=[r for r in details if int(r['n'])==n]
 nrep=5 if stage=='b15' else 3;arms=sorted(set(t['arm']for t in rows))
 assert len(rows)==nrep*len(arms) and len(set(t['digest']for t in rows))==1
 assert all(int(t['errors'])==0 for t in rows)
 total[kind+'_trials']+=len(rows);total[kind+'_flags']+=sum(int(t['flags'])for t in rows)
 base=dict(stage=stage,n=n,kind=kind)
 by=collections.defaultdict(lambda:np.zeros((len(arms),nrep)))
 if stage=='b15':
  for t in read(D/'b15_all_targets.csv'):by[t['target']]+=0
 for r in details:
  key=sysid[r['target']] if stage=='ext' else r['target']
  by[key][arms.index(r['arm']),int(r['rep'])-1]+=int(r['total_ns'])
 if stage=='b15':assert len(by)==48
 if stage=='ext':assert len(by)==int(next(v for v in read(D/'ext_sizes.csv') if int(v['buckets'])==n)['systems'])
 x=np.array(list(by.values()));nr=len(x)
 rng=np.random.default_rng(151223);means=[];x2=x.reshape(nr,-1)
 for _ in range(40):
  w=rng.multinomial(nr,np.full(nr,1/nr),size=250)
  means.append((w@x2).reshape(250,len(arms),nrep))
 draws=np.concatenate(means)
 observed={};matched={}
 for i,arm in enumerate(arms):
  z=sorted((t for t in rows if t['arm']==arm),key=lambda t:int(t['rep']))
  v,p,s=[np.array([int(r[k])for r in z])/1e6 for k in ['total_ns','prep_ns','search_ns']]
  assert np.allclose(x[:,i,:].sum(axis=0)/1e6,p+s)
  observed[arm]=v;matched[arm]=draws[:,i,:]
  counts={k:int(z[0][k])for k in 'coprime pruned fallback shrunk built unsupported size_skip lattice_skip oversize native primitive_call hnf_certificate'.split()}
  assert all(int(r[k])==cnt for k,cnt in counts.items()for r in z)
  times.append(dict(**base,arm=arm,reps=nrep,clusters=nr,median_ms=md(v),mean_ms=avg(v),prep_ms=md(p),search_ms=md(s),**counts))
 def share(f,t):
  x0=f+'PE';end=t+'CL';y=[]
  for order in itertools.permutations(range(3)):
   a=x0;z=np.zeros((3,nrep))
   for i in order:
    b=a[:i]+end[i]+a[i+1:]
    z[i]=observed[a]-observed[b];a=b
   y.append(z)
  ys=np.mean(y,axis=0);assert np.allclose(ys.sum(axis=0),observed[x0]-observed[end])
  gains=avg(ys.sum(axis=0))
  for label,v in zip(['test','backend','assembly'],ys):
   shares.append(dict(**base,from_arm=x0,to_arm=end,factor=label,start_ms=avg(observed[x0]),end_ms=avg(observed[end]),total_saved_ms=gains,saved_ms=avg(v),points=100*avg(v)/avg(observed[x0]),pct_of_saving=100*avg(v)/gains,per_rep_ms=' '.join('%.4f'%k for k in v)))
 if main:
  contrasts=['SCL DCL','TCL DCL','SCL TCL','oldC oldD','oldD DCL','SCL oldD','TCL oldD','DCE DCL','DPL DCL','SCE SCL','SPL SCL','SPE DCL','TPE DPE']
  if 'SPE'in arms:
   for a,b in ['ST','TD','SD']:share(a,b)
 elif kind=='bypass':
  observed['NCE']=observed['NPE'];observed['NCL']=observed['NPL'];share('N','D')
  contrasts=['NPE DCL','NPL DCL','NPL SCL','NPE DPE','NPL DPL','DPE DCE','DPL DCL','DCE DCL','DPE DPL','NPE SPE','SPE DPE','SCL DCL','NPE NPL']
 else:
  contrasts=['oldC thinC','thinC forcedD','forcedD oldD','thinC oldD','oldC oldD','SCL DCL','SCL oldD','TCL DCL']
 for f in contrasts:
  a,b=f.split()
  if not (a in arms and b in arms):continue
  v=pct(observed[a],observed[b]);df=observed[a]-observed[b]
  ci=np.quantile(md(pct(matched[a],matched[b]),axis=1),[.025,.975])
  msci=np.quantile(np.mean((matched[a]-matched[b])/1e6,axis=1),[.025,.975])
  eff.append(dict(**base,control=a,new=b,median_pct=md(v),lo=ci[0],hi=ci[1],n_faster=int(sum(v>0)),reps=len(v),mean_saved_ms=avg(df),lo_ms=msci[0],hi_ms=msci[1],round_pct=' '.join('%.3f'%k for k in v)))
 if kind in ['bridge','bypass']:
  path='oldC thinC forcedD oldD'.split() if kind=='bridge' else 'NPE SPE DPE DCE DCL'.split()
  diff=avg(observed[path[0]]-observed[path[-1]])
  for a,b in zip(path,path[1:]):
   dx=avg(observed[a]-observed[b])
   steps.append(dict(**base,control=a,new=b,control_ms=avg(observed[a]),new_ms=avg(observed[b]),saved_ms=dx,pct_of_saving=100*dx/diff,total_ms=diff))
def opstats(stage):
 z=read(R/(stage+'_operations.csv'))
 total['hash_records']+=len(z)
 total['flag_positions']+=len(read(R/(stage+'_truth.csv')))*2
 for g in [0]+sorted(set(int(r['g'])for r in z)):
  sel=[r for r in z if (int(r['g'])==g if g else int(r['g']) in tables)]
  for arm in 'STD':
   vals={k:sum(int(t[arm+'_'+k])for t in sel) for k in 'possible intersection row_queries anchors leaves z_blocks y_blocks'.split()}
   ops.append(dict(stage=stage,g=g if g else 'eligible',arm=arm,count=len(sel),shrunk=sum(int(t['shrank']) for t in sel),**vals))
if __name__=='__main__':
 pin();verify()
 for stage in ('b14','q01','b15','ext'):
  opstats(stage)
  for n in ([64,256,1024,2253]if stage=='ext' else [len(grouped(load(files(stage)[0])))]):
   analyze(stage,n)
   if stage!='ext':analyze(stage,n,'bypass');analyze(stage,n,'bridge')
 for name,v in [('contrasts',eff),('timing',times),('factorial',shares),('interventions',steps),('work_units',ops)]:emit(R/(name+'.csv'),v)
 save(R/'aggregate.json',dict(total));print(total)
 for t in eff:
  if t['kind']=='main' and t['control']in ('SCL','TCL','oldC') and t['new'] in ('DCL','oldD'):
   print(t['stage'],t['n'],t['control'],'->',t['new'],'%.3f [%.3f,%.3f]'%(t['median_pct'],t['lo'],t['hi']),t['round_pct'])
