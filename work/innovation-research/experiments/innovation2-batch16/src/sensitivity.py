"""Post-plan sensitivity and source reconciliation, not new intervention arms."""
from common import *
from run import profile,dominates,keys,uq
import ast
F=D/'references'
def scope(file,defs,ns):
 tree=ast.parse((F/file).read_text())
 body=[q for q in tree.body if isinstance(q,ast.FunctionDef) and q.name in defs or isinstance(q,ast.Assign) and isinstance(q.targets[0],ast.Name) and q.targets[0].id in defs]
 assert len(body)==len(defs)
 exec(compile(ast.Module(body=body,type_ignores=[]),file,'exec'),ns)
env=dict(np=np,take=take,combinations=combinations)
scope('static.py',{'lex','features','CHOICES','PAIR','GATE'},env)
scope('core166.py',{'qualified'},env);scope('search_repair166.py',{'pick_metrics'},env)
choices={(r['cohort'],r['decode'],r['target'],int(r['seed']),r['method']):tuple(json.loads(r['draws'])) for r in csvs(R/'selection.csv')}
n17={(x['cohort'][:4],x['target'],int(x['seed']),x['role']):x for x in csvs(F/'N17_Per_Pool_Results.csv') if x['cohort'].startswith(('P115','P116'))}
replays=[]
for n in [115,116]:
 for p,k in pools(n):
  co=k['cohort'];dec=k['decode'];s=k['seed'];t=k['target']
  pk=(co,dec,t,s);r=p['rows'];d=p['distance']
  base=tuple(sorted(choices[pk+('A2',)]));ref=profile(base,r)
  # Reuse pure original P135 function without its file IO or model dependencies.
  z=env['features'](p|dict(target_id=t))
  cm={m:tuple(map(int,v)) for m,v in z['pick'].items()}
  assert tuple(sorted(cm['B01']))==base
  good=sorted(z['eligible']);candidates=list(combinations(good,3)) if len(good)>=3 else [base]
  rank=[a for a in candidates if dominates(profile(a,r)[:1],ref[:1])]
  rankU=[a for a in rank if uq(a,r)>=len(ref[1])]
  strong=[a for a in rankU if dominates(profile(a,r),ref)]
  for key,u in [('SlotOnly',rank),('SlotCount',rankU),('ClassThreshold',strong)]:
   cm[key]=max(u,key=lambda a:keys(a,r,d,False))
  assert cm['ClassThreshold']==tuple(sorted(choices[pk+('A5',)]))
  for m in ['A4','A4E','A4C','A5','A6']:cm[m]=choices[pk+(m,)]
  if dec=='C2':
   for mode in ['D4','D2_P0_rank','endpoint_Pareto','retrospective_oracle']:
    orig=n17.pop((co,t,p['seed'],mode));a=tuple(ast.literal_eval(orig['indices']))
    metrics0=env['pick_metrics'](r,d,a)
    assert all(abs(float(orig[metric])-v)<1e-11 for metric,v in metrics0.items())
    if mode=='D4':assert tuple(sorted(a))==base
    cm['N17_'+mode]=a
  for m,a in cm.items():
   met=env['pick_metrics'](r,d,a)
   replays.append(k|dict(method=m,draws=sorted(a),**met,minimum=min(d[i][j] for i,j in combinations(a,2)),anchor_retained=(good and z['eligible'][0] in a) or not good,distinct_constraint_active=len(rankU)-len(strong),changed_vs_A5=sorted(a)!=sorted(cm['A5'])))
assert not n17
emit(R/'sensitivity.csv',replays)
groups=defaultdict(list);res=[]
for r in replays:groups[r['cohort'],r['decode'],r['method']].append(r)
for (co,dec,m),v in groups.items():
 base=groups[co,dec,'B01']
 assert [q['target'] for q in v]==[q['target'] for q in base]
 x=dict(cohort=co,decode=dec,method=m,pools=len(v),different_from_A5=sum(a['changed_vs_A5'] for a in v),class_rule_active_pools=sum(a['distinct_constraint_active']>0 for a in v))
 for key in ['distance','minimum']:
  x[key]=mean(a[key] for a in v);x[key+'_gain']=x[key]-mean(a[key] for a in base)
 for key in ['valid','joint','eform','gap','e3','good_e3','anchor_retained']:
  x[key]=sum(a[key] for a in v)
 res.append(x)
emit(R/'sensitivity_summary.csv',res)
print('Verified 2784 N17 selections and 1392 P135 pool replays')
