import numpy as np,pandas as pd,json,os,shutil,hashlib
from pathlib import Path as P
from collections import Counter
def rd(p):return json.load(open(p))
def save(x,p):pd.DataFrame(x).to_csv(p,index=False,float_format='%.12g')
def load(n):return pd.read_csv(n,keep_default_na=False)
U,S,E=map(P,[os.environ[k] for k in ['U','S','E']])
# Repeatable table construction
a=load('Thesis_04_C2_Reproduction.csv')
assert len(a)==576 and a.token_equal.sum()==576 and 'pair_match' in a
d=rd('raw/P116/manifests/test_targets.json');cat={x['target_id']:x['category'] for x in d}
assert len(cat)==128
m=load('results/historical_mask.csv');m['error']=np.select([m.first_outside.eq(''),m.first_outside.eq('<'),m.first_outside.str.isdigit()],['within','EOS','index'],'other')
print('mask',m.groupby(['arm','error']).size().to_dict())
save(m.groupby(['arm','phase','error']).size().rename('n').reset_index(),'results/deviations.csv')
allrows=[];eff=[]
for stage in ('old','new'):
 for layer in ('pools','selected'):
  x=load('results/'+stage+'_'+layer+'.csv')
  x['stratum']=x.target.map(cat)
  for f in (['decode'] if layer=='pools' else ['cell']):
   for arm,q in x.groupby(f):
    for name,qq in [('all',q),*q.groupby('seed'),*q.groupby('stratum')]:
     n=8 if f=='decode' else 3
     allrows.append(dict(stage=stage,layer=layer,arm=arm,group=name,slots=len(qq)*n,**{k:round(qq[k].astype(float).sum()*n) for k in ('valid','native','parsed','relax','unique_ratio','joint','eform_hit','gap_hit')},geometry=qq.geometry.astype(float).mean()))
 for v in rd('results/'+stage+'_effects.json'):
  eff.append(dict(stage=stage,layer=v['layer'],contrast=v['contrast'],metric=v['metric'],base=v['base'],delta=v['delta'],low=v['ci95'][0],high=v['ci95'][1],relative=v.get('relative'),lcb=v.get('simultaneous_lcb_8')))
save(allrows,'results/summary.csv');save(eff,'results/effects.csv')
print(pd.DataFrame(allrows).query('group=="all"').round(5).to_string(index=False))
geo=[{v['record_id']:v['geometry'] for v in rd(p/'evaluation/work/endpoint_records.json')} for p in [P('raw/P116/data/test'),P('raw/test')]]
out=[];indices=[]
for _,r in a.iterrows():
 item={'id':r.record_id,'arm':r.policy,'paired_match':r.pair_match}
 for stage,records,path in zip(['old','new'],geo,[U/'data/test',P('raw/test')]):
  g=records[r.record_id];p=path/'evaluation/work/p96/work'/g['key']/'guarded_result.json' if g.get('key') else None
  if p and p.exists():
   if stage=='old':
    h=P('raw/P116/paired_diagnostics');h.mkdir(exist_ok=True);shutil.copy(p,h/(g['key']+'.json'))
   j=rd(p);diag=j['diagnostics'];l=diag.get('L_BFGS_B') or {};t=diag.get('geometry') or {}
   item.update({stage+'_'+k:v for k,v in dict(key=g['key'],status=g['status'],input_sha=j.get('input_sha256'),graph=j.get('graph_cert_sha256'),nit=l.get('nit'),calls=l.get('funcalls'),converged=diag.get('relax_converged'),**t).items()})
 out.append(item)
z=pd.DataFrame(out);save(z,'results/paired_diagnostics.csv')
for k in ['key','input_sha','graph','calls','converged']:
 q=z.dropna(subset=['new_'+k,'old_'+k]);print(k,len(q),sum(q['old_'+k]==q['new_'+k]))
print(z[z.new_status=='GEOMETRY_REJECTED'][['old_lattice_condition','new_lattice_condition','old_calls','new_calls','old_converged','new_converged']])
x=load('raw/i11/i11-factorial.csv');x=x[x.block.str.startswith('formal')&x.k.isin([0,1])]
out=[]
for (b,k),v in x.groupby(['block','k']):
 t=v.set_index('arm');y=t.loc['auto'];f=t.loc['fixed'];s=t.loc['six']
 assert all(y[m]>=f[m] for m in ('valid','gap','eform','joint')) and y.rate/f.rate>1.10
 out.append(dict(group=b[-1].upper()+str(k+1),seed=y.seed,**{i+'_'+l:t.loc[i,l] for i in ('fixed','six','auto') for l in ('proposals','seconds','valid','unique','rate','eform','gap','joint')},gain_fixed=100*(y.rate/f.rate-1),gain_six=100*(y.rate/s.rate-1)))
assert len(out)==12
save(sorted(out,key=lambda v:v['group'][::-1]),'Thesis_05_System_Performance.csv')
sums=[]
for p,j,refs in [('formal',x,['fixed','six','auto']),('W48',load('raw/i11/wave48.csv'),['jit','auto']),('W49',load('raw/i11/wave49.csv'),['S0','S1','S2','S3'])]:
 u=j.groupby('arm')[['proposals','valid','unique','joint','seconds']].sum()
 u['rate']=60*u.unique/u.seconds
 for ref in refs:
  v=u.loc[ref];sums.append(dict(stage=p,arm=ref,cells=len(j[j.arm==ref]),**v.to_dict(),gain=100*(u.loc[refs[-1],'rate']/v.rate-1)))
save(sums,'results/system_aggregate.csv');print(pd.DataFrame(sums).round(3))
for n in ['new_match','new_perturb','new_state','historical_exact_summary','fixed_raw','W47_raw','W46_raw','by_round']:
 shutil.copy(S/'results'/(n+'.csv'),'raw/'+n+'.csv')
shutil.copy(S/'B3_05_Budget_Boundary_Tests.csv','raw/budget.csv')
x=load('raw/B3_04_Paired_Statistics.csv');save(x[x.stage.isin(['W46','W47','fixed','new'])&x.band.eq('all')],'results/b3_contrasts.csv')
z=load('raw/fixed_raw.csv');v=z[(z.arm=='B')&(z.rep==0)].sort_values('i')
i=int(v.i.min());p=next((S/'raw/history').glob('*47/raw/fixed-L'))
g,j=[np.load(p/f'{i}_{m}.npz') for m in ['B','R']]
save([dict(idx=i,case=v.iloc[0].id,step=t+1,max_obj_abs=np.max(abs(g['f'][t]-j['f'][t])),max_grad_abs=np.max(abs(g['g'][t]-j['g'][t]))) for t in range(len(g['f']))],'figure_data/fixed_trace.csv')
print('traj',v.iloc[0].id,len(g['f']))
# first eligible stable example by request identifier, no property filtering
y=a[(a.policy=='C2')&(a.pair_match=='True')].sort_values('record_id').iloc[0];h=geo[1][y.record_id]
for key in ['cif','structure_json']:shutil.copy(h[key],'figure_data/example.'+('cif' if key=='cif' else 'json'))
P('figure_data/example.txt').write_text(y.record_id+'\n'+h['cif_sha256']+'\n')
x=load('raw/context/P16_experiment_summary.csv');z=x[x.scope.eq('pooled')&x.key.eq('all')]
e=[('C1','C0',10.4,18.4,'未覆盖时禁止结束'),('N1','C0',1.7,4.3,'节点声明上限'),('N2','N1',11,19.9,'联合终止、最低余量及填充'),('C2','N2',23.8,35,'端点、词法与连续状态'),('C3','C2',1.3,4.7,'原生终止门')]
v=z.set_index('arm')
save([dict(stage='P16',test=k,base=b,n=300,test_n=v.loc[k,'reasonable'],base_n=v.loc[b,'reasonable'],delta_pp=(v.loc[k,'reasonable']-v.loc[b,'reasonable'])/3,lo_pp=l,hi_pp=h,mechanism=s) for k,b,l,h,s in e],'Thesis_02_C2_Ablation.csv')
