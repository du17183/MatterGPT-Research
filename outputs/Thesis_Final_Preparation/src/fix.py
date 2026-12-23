import os,hashlib,csv,json
from pathlib import Path
M=Path(os.environ['U'])/'manifests'
read=lambda f: json.loads((M/f).read_bytes())
lk=read("experiment_lock.json")
ts=read("test_targets.json")
jobs=read("test_requests.json")
sha=lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(M/'test_requests.json')==lk['panels']['test']['request_sha']
assert len(ts)==128 and len(jobs)==3072 and {tuple(j['condition']) for j in jobs}=={('formation_energy_per_atom',)}
keys=[]
for cat in 'AB':
 for lo,hi in ((1,6),(7,12),(13,18)):
  cases=sorted([t for t in ts if t['category']==cat and lo<=len(t['atom_symbols'])<=hi], key=lambda t:(t['target'],t['target_id']))
  assert len(cases)>=2
  keys.extend([cases[0]['target_id'],cases[-1]['target_id']])
assert len(set(keys))==12
rows=[r for r in jobs if r['target_id'] in keys]
assert len(rows)==288
for r in rows:
 t=next(t for t in ts if t['target_id']==r['target_id'])
 assert r['prompt']==t['prompt'] and r['condition']['formation_energy_per_atom']==t['target'] and r['target_system']==t['system'] and r['reconstruction_seed']==t['reconstruction_seed']
for key,x in [('targets',[t for t in ts if t['target_id'] in keys]),('jobs',rows),('lock',lk)]:
 Path('config/'+key+'.json').write_text(json.dumps(x,indent=1))
with open('config/panel.csv','w') as f:
 w=csv.writer(f);w.writerow('id,stratum,atoms,system,eform,gap_readout,comp'.split(','))
 for t in ts:
  if t['target_id'] in keys:w.writerow([t['target_id'],t['category'],len(t['atom_symbols']),t['system'],t['target'],t['reference_gap'],t['composition_formula']])
