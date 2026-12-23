import os,sys,csv,json,hashlib
from pathlib import Path
from pymatgen.core import Structure
ref=Path(os.environ['ref']);api=ref/'archive/project/experiments';D=Path(os.environ['D'])
sys.path[:0]=[str(next(api.glob('P%d_*/src'%k))) for k in (76,110,111)]
import alignn_eval,properties110,metrics111
base=ref/'local_runs/pipeline-clean/pool/alignn-runtime'
properties110.E=base;alignn_eval.OUT=next(base.glob('P76_*'))
properties110.setup()
def load(f):return json.loads(f.read_text())
def sha(f):return hashlib.sha256(f.read_bytes()).hexdigest()
pred={};rows=[]
W=Path(os.environ['W47'])
for name,roster,files in [('new',D/'config/roster.json',(D/'raw/trial').glob('*/receipt.json')),('W47',W/'config/locked-inputs.json',(W/'raw').glob('[LR]/*/receipt.json'))]:
 cases={r['id']:r for r in load(roster)}
 for f in sorted(files):
  r=load(f); c=cases[r['id']];u=f.parent/'structures/0000.cif';s=u.with_suffix('.json')
  signature=sha(s),sha(u)
  st=Structure.from_dict(load(s))
  ok=metrics111.same_comp(st,c['atoms']['elements']) and r['result']['status']=='UNIQUE_CIF'
  if signature not in pred:
   pred[signature]=properties110.job(dict(cif=str(u),structure_json=str(s),structure_sha256=signature[0],cif_sha256=signature[1]))
  k=pred[signature];p=k['eform'];g=k['gap']
  e=ok and p is not None and abs(p-c['property'])<=.35;h=ok and g is not None and abs(g-c['gap'])<=.50
  rows.append(dict(source=name,id=r['id'],protocol=r['protocol'],arm=r['arm'],rep=r.get('rep',0),valid=int(ok),eform_target=c['property'],gap_target=c['gap'],eform=p,gap=g,eform_hit=int(e),gap_hit=int(h),joint=int(e and h),structure_hash=signature[0],cif_hash=signature[1]))
 print(name,len(pred),flush=True)
(D/'raw/proxies.json').write_text(json.dumps(list(pred.values()),indent=2))
with (D/'results/quality.csv').open('w') as out:
 w=csv.DictWriter(out,list(rows[0]));w.writeheader();w.writerows(rows)
