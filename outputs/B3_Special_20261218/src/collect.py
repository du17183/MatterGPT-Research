"""Copy only audit inputs for offline statistics. Never load weights or call the solver."""
import csv,os,shutil
from pathlib import Path
dst=Path('raw/history')
def copy(f,o):
 assert f.is_file(),f
 o.parent.mkdir(parents=True,exist_ok=True)
 shutil.copyfile(f,o)
for i in range(44,48):
 w=Path(os.environ['W'+str(i)]);out=dst/w.name
 def wk(f):copy(f,out/f.relative_to(w))
 for r in csv.DictReader(open('results/W%d_checks.csv'%i)):
  d=w/r['path']
  for p in ['receipt.json','structures/0000.cif','structures/0000.json']:
   if (d/p).is_file():wk(d/p)
 for pattern in ['reports/*.md','raw/'+('summary' if i<=45 else 'stats')+'/requests.csv','config/locked-inputs.json','config/plan.json','raw/*.log']+({46:['raw/serial/summary.json','raw/serial/*/native.npz'],47:['raw/fixed-?/*.npz','raw/fixed-?/*.json','raw/matched/*.json','raw/edges-?/boundary_*.json']}.get(i,[])):
  for f in w.glob(pattern):wk(f)
w=Path(os.environ['W43'])
copy(w/'src/audit_archive.py',dst/'work/innovation-research/experiments'/w.name/'src/audit_archive.py')
phase=next(Path(os.environ['ref']).glob('recovery_assets/restored/experiments/P401_P406_*'))
for pat in ['manifests/independent.json','manifests/development.json','raw/p403_witness/*/*/receipt.json','raw/p403_witness/*/*/trace_*.json.gz','raw/p402_micro_corrected/*/native_micro/micro_*.json','raw/p405_*/*/*/receipt.json','raw/p405_*/*/*/structures/*.cif']:
 for f in phase.glob(pat):
  copy(f,dst/'slices-inverse-generation/recovery_assets/restored/experiments'/phase.name/f.relative_to(phase))
ctrl=next(Path(os.environ['P']).glob('P401*/P403*/P403_Budget_Controller.py'))
copy(ctrl,dst/'P'/ctrl.relative_to(Path(os.environ['P'])))
print('files',sum(f.is_file() for f in dst.rglob('*')))
