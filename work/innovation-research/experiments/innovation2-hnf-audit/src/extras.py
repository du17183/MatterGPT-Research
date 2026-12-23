"""Fixed-weight bootstrap sensitivities, serial replay, cache details, stage diagnostics."""
from audit import *
import stats as f
from pathlib import Path
def serial():
 f.R=R/'serial'
 for stage,nn in [('b15',[42]),('ext',[64,256,1024,2253])]:
  for n in nn:
   f.analyze(stage,n)
   z=read(R/(stage+'_trials.csv'));s=read(f.R/(stage+'_trials.csv'))
   assert set(r['digest'] for r in z if int(r['n'])==n)==set(r['digest']for r in s if int(r['n'])==n)
 emit(f.R/'timing.csv',f.times);emit(f.R/'contrasts.csv',f.eff)
 save(f.R/'aggregate.json',dict(f.total))
 for t in f.eff:
  if t['control']=='SCL' and t['new'] in ('oldD','DCL'):
   print(t['stage'],t['n'],t['new'],'%.3f'%(t['median_pct']),t['round_pct'])
def attribution():
 out=[]
 for item in read(R/'factorial.csv'):
  st=item['stage'];k=item['kind'];rep=5 if st=='b15' else 3
  detail=read(R/(st+('_bypass' if k=='bypass' else '')+'_detail.csv'))
  tags=sorted(set(r['target'] for r in detail)) if st!='b15' else [r['target']for r in read(D/'b15_all_targets.csv')]
  d=collections.defaultdict(lambda:np.zeros(len(tags)));n=len(tags)
  for r in detail:d[r['arm']][tags.index(r['target'])]+=int(r['total_ns'])/(1e6*rep)
  if k=='bypass':d['NCE']=d['NPE'];d['NCL']=d['NPL']
  z=np.zeros((3,n))
  for order in itertools.permutations(range(3)):
   a=item['from_arm'];end=item['to_arm']
   for i in order:
    b=a[:i]+end[i]+a[i+1:];z[i]+=(d[a]-d[b])/6;a=b
  w=np.random.default_rng(151223).multinomial(n,np.full(n,1/n),size=10000)
  v=z[['test','backend','assembly'].index(item['factor'])]
  lo,hi=np.quantile(w@v,[.025,.975])
  # Driver entry/exit overhead does not carry target labels.
  assert abs(v.sum()-float(item['saved_ms']))<.1
  out.append(dict(**item,lo=lo,hi=hi,target_sum_ms=v.sum()))
 emit(R/'shapley_ci.csv',out)
def library():
 a=read(R/'timing.csv');sizes=read(D/'ext_sizes.csv')
 out=[]
 for i in sizes:
  n=i['buckets']
  for t in a:
   if t['stage']=='ext' and t['n']==n:
    ms=float(t['median_ms'])
    out.append(dict(**i,arm=t['arm'],ms=ms,ms_per_pair=ms/int(i['pairs']),ms_per_hash=ms/int(i['unique_hash']),log_slope_from_first=''if n=='64'else math.log(ms/next(q['ms']for q in out if q['buckets']=='64' and q['arm']==t['arm']))/math.log(int(i['structures'])/158)))
 emit(R/'library.csv',out)
 detail=[]
 for st in ['b15','ext']:
  rows=read(R/(st+'_detail.csv'))
  dif={r['sha'] for r in read(R/(st+'_operations.csv')) if r['S_possible']!=r['D_possible']}
  pf=collections.defaultdict(set)
  for tag,z in grouped(load(files(st)[0])).items():pf[tag]=set(unique(z)[0]) & dif
  assert set.union(*pf.values())==dif
  for case in [0,1]:
   targ={k for k,v in pf.items() if bool(v)==case}
   row=dict(stage=st,additional_native=int(case),targets=len(targ),extra_count=sum(len(pf[k])for k in targ))
   for arm in ['SCL','TCL','DCL']:
    z=[r for r in rows if r['arm']==arm and r['target']in targ and int(r['n'])==(42 if st=='b15' else 2253)]
    row[arm+'_prep_ms_avg']=sum(int(r['prep_ns']) for r in z)/(1e6*(5 if st=='b15'else 3))
   row['extra_ms']=row['DCL_prep_ms_avg']-row['SCL_prep_ms_avg'];detail.append(row)
 emit(R/'fallback_groups.csv',detail)
 ids={r['sha']:r['jid']for r in read(D/'ext_sources.csv')}
 emit(R/'warm_deltas.csv',[dict(jid=ids[t['sha']],**t)for t in read(R/'ext_operations.csv') if t['warm_identical']=='0'])
if __name__=='__main__':
 pin();attribution();library()
 if 'serial'in sys.argv[1:]:serial()
