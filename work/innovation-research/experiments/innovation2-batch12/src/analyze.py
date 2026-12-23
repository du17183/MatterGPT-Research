from pathlib import Path
from collections import defaultdict, Counter
import json,csv,math,statistics,hashlib
B=Path(__file__).resolve().parents[1];E=B.parent;P=E.parent/'archive/project/experiments'
def folder(n):return next(P.glob(f'P{n}_*'))
def read(p):return json.loads(p.read_bytes())
def rows(p):
 with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
sources={}
def original(n,s):
 p=folder(n)/s
 sources[str(p.relative_to(E.parent))]=hashlib.sha256(p.read_bytes()).hexdigest()
 return read(p) if p.suffix=='.json' else rows(p)
def save(n,v):
 (B/'raw'/n).write_text(json.dumps(v,indent=2,allow_nan=False,ensure_ascii=False)+'\n')
summary={}
out={}
for arm in ['A1','A3','B2']:
 z=original(62,'metrics/matches_'+arm+'_C2.json')
 unq=[r for r in z if r['id']==r['representative']]
 out[arm]=dict(n=len(z),reasonable=sum(r['reasonable'] for r in z),unique=len(unq),novel=sum(r['novel'] is True for r in unq))
assert out['A1']['novel']==371 and out['B2']['novel']==393
summary['P62']=out
z=original(63,'reports/P63_experiment_summary.csv')
z=[r for r in z if r['seed']==r['panel'] and r['n']=='500']
assert len(z)==42
summary['P63']={}
for dec in ['C0','C2']:
 byarm={}
 for arm in sorted(set(x['arm'] for x in z)):
  q=sorted([t for t in z if t['arm']==arm and t['decoder']==dec],key=lambda a:a['seed'])
  assert [r['seed'] for r in q]==['101','102','103']
  byarm[arm]={k:[int(r[k]) for r in q] for k in ['n','parsed','cif','reasonable','unique','novel','hit']}
 summary['P63'][dec]=byarm
m=original(63,'metrics/multiseed.json')['comparisons']
for arm in ['A0','A1','A2','A3','A4','A6']:
 for dec in ['C0','C2']:
  z=summary['P63'][dec]
  effects=[(a-b)/5 for a,b in zip(z['A5']['novel'],z[arm]['novel'])]
  assert effects==m['A5-'+arm+':'+dec]['seed_pp']
summary['P63_diff']={q:dict(avg=d['avg_pp'],seed95=d['seed_t95']) for q,d in m.items() if q.startswith('A5-') and 'seed_t95' in d}
v=original(63,'metrics/eml_training_weights_summary.json')
summary['P63_weights']={k:sum(x[k] for x in v.values()) for k in ['total_groups','exact_saturation','any_secondary_weight_gt_0_001','alt_hard_winners']}
g=original(63,'metrics/gradient_dynamics.json')
summary['P63_hard']=dict(n=len(g),minimum_cos=min(q['A3']['all']['cosine'] for q in g.values()),max_l2=max(q['A3']['all']['relative_l2'] for q in g.values()))
views=original(105,'reports/P105_view_probability_manifest.csv')
by=defaultdict(list)
for r in views:by[(r['seed'],r['arm'],r['structure_id'])].append(float(r['log_probability']))
assert len(by)==1428 and all(len(l)==2 for l in by.values())
def logZ(l):return max(l)+math.log1p(math.exp(-abs(l[0]-l[1])))
deltas=[logZ(by[s,'REVA',i])-logZ(l) for (s,a,i),l in by.items() if a=='MLE']
summary['P105_logZ_diff']=statistics.mean(deltas)
assert abs(statistics.mean(deltas)+.94764)<.00001
z=original(104,'reports/P104_generation_by_seed.csv')
u=original(104,'reports/P104_invariance_by_seed.csv')
summary['P104']={a:dict(unique_mean=statistics.mean(float(v['reasonable_unique_pct']) for v in z if v['arm']==a),gap_mean=statistics.mean(float(v['nll_gap_token']) for v in u if v['arm']==a)) for a in ('MLE','REVA')}
v=original(251,'data/eaml/training/receipt.json')['arms']
gen=original(251,'P252_eaml_training/P252_Generation_Results.csv')
pairs=original(251,'P252_eaml_training/P252_Paired_Effects.csv')
summary['P252']={}
for r in gen:
 a=r['arm']
 if a not in ('E1','E2','E3','E6','E7'):continue
 t=v[a]
 assert (t['tokens'],t['steps'],t['unique_structures'],t['params'])==(443745,192,586,318720)
 n=int(r['n']);u={k:round(float(r[k])*n) for k in ('native','reasonable','unique','novel','eform_hit','gap_hit','joint_unique')}
 summary['P252'][a]=dict(n=n,heldNLL=t['held']['mean_finite_orbit_nll'],tokens=t['tokens'],flops=t['train_flops'],**u)
assert len(set(r['flops'] for r in summary['P252'].values()))==1
for r in pairs:
 if r['metric']=='unique' and r['comparison'][3:] in summary['P252']:
  ctrl=summary['P252'][r['comparison'][3:]]
  assert abs(float(r['point'])-(summary['P252']['E3']['unique']-ctrl['unique'])/96)<1e-10
  ctrl['relative_E3_pp']=[100*float(r[k]) for k in ('point','ci_lo','ci_hi')]
save('historical.json',summary)
save('historical_input_hashes.json',sources)
print(summary['P63_weights'],summary['P63_hard'],summary['P104'],summary['P105_logZ_diff'],summary['P252'])
for dec in ('C0','C2'):
 print(dec,{a:[sum(t[k]) for k in ('parsed','reasonable','unique','novel','hit')] for a,t in summary['P63'][dec].items()})
