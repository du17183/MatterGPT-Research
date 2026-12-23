"""Run after sourcing scripts/inputs.sh from the R5 project in outputs."""
import csv,json,os,collections,hashlib
from pathlib import Path as P
T=P(os.environ['T']);H=T.parent/'Thesis_R3';L=next(P(os.environ['V']).glob('P407*'))
F=T/'raw/P116/data/test'
inputs={}
def load(p):
 inputs[str(p.relative_to(T.parent.parent))]=hashlib.sha256(p.read_bytes()).hexdigest()
 return json.loads(p.read_text()) if p.suffix=='.json' else list(csv.DictReader(open(p,encoding='utf-8-sig')))
def save(p,a):P(p).write_text(json.dumps(a,ensure_ascii=False,indent=2))
r=load(F/'pools.json')
def count(a):
 return [len(a)]+[sum(bool(q[k]) for q in a) for k in ('native','valid','eform_hit','gap_hit','joint')]
v={}
for pol in ('C0','C2'):
 pools=[p for p in r if p['policy']==pol]
 assert len(pools)==384
 a=[q for p in pools for q in p['rows']]
 v[pol]=count(a)
 print(pol,v[pol],collections.Counter(q['geometry_status'] for q in a if q['native'] and not q['valid']))
 assert v[pol]==({'C0':[3072,2149,2130,2006,2063,1954],'C2':[3072,3004,2765,2615,2687,2553]})[pol]
 print('joint',*[round(v[pol][-1]/n*100,4) for n in (3072,v[pol][2])])
ids={q['id']:q for p in r for q in p['rows']}
led=load(F/'selection_ledger.csv')
for cell in ('C','D'):
 sel=[ids[x['id']] for x in led if x['cell']==cell and x['selected']=='True']
 v[cell]=count(sel)
 print(cell,v[cell])
 assert len(sel)==1152
v['quality_lcb']={r['metric']:r['simultaneous_lcb_8'] for r in load(F/'effects.json')['all'] if r['contrast']=='D−C' and len(r['seed_ids'])==3 and r['metric'] in ('valid','eform_hit','gap_hit','joint')}
print(v['quality_lcb'])
a=load(H/'results/ablation_requests.csv')
for k in ['A00','A10','A01','A11']:
 b=[i for i in a if i['arm']==k]
 v[k]=[sum(int(i[col]) for i in b)for col in ['invalid_end','premature','limit','native','valid','joint']]
 print(k,v[k])
x=load(L/'manifests/formal_jobs.json')
y=[j for j in load(next(L.glob('P410*/P410_Numerical*.csv'))) if j['phase']=='formal']
assert {i['id']for i in x if i['terminal']=='EOS_FINISHED' and i['readout']=='OK' and i['raw']}=={i['record_id']for i in y}
assert all(z['exact_pair']=='True' for z in y)
v['replay']=[len(x),len(y),sum(i['terminal']=='TOKEN_LIMIT' and not i['eligible'] for i in x),sum(j['both_cif']=='True' for j in y)]
assert v['replay']==[1536,1525,11,1180]
print(v['replay'])
for a in ['C0','C2']:
 z=[i for i in y if i['decode']==a];print(a,len(z),sum(int(i['solver_calls_left'])>0 for i in z),sum(i['both_cif']=='True' for i in z),100*(1-sum(float(i['b3_wall_s'])for i in z)/sum(float(i['d01_wall_s'])for i in z)))
for arm in ['fixed','six','auto']:
 w=load(P.cwd()/'figure_data/system.csv');u=sum(int(q[arm+'_unique'])for q in w);t=sum(float(q[arm+'_seconds'])for q in w)
 v[arm]=[u,t,60*u/t];print(arm,v[arm])
for arm in ('fixed','six'):print(arm,100*(v['auto'][2]/v[arm][2]-1))
key,h=P('figure_data/example.txt').read_text().split()
rec=next(j for j in load(T/'raw/test/generated.json') if j['record_id']==key)
pair=next(j for j in load(H/'results/migration576.csv') if j['record_id']==key)
assert pair['new_cif']==h and rec['reference_gap']==0 and h==hashlib.sha256(P('figure_data/example.cif').read_bytes()).hexdigest()
s=rec['slices'].split();s=s[s.index('0'):][:12];assert ' '.join(s)=='0 16 ooo 0 17 oo+ 0 14 ooo 0 8 ooo'
v['case']={'request':key,'sha256':h,'elements':rec['atom_symbols'],'start':s,'reference':rec['reference_gap'],'y':rec['condition'],'gap':pair['new_gap'],'formation':pair['new_eform']}
print(v['case'])
save('figure_data/checked.json',v);save('docs/inputs.json',inputs)
