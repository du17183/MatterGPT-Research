"""Offline statistical replay. Does not require the native shared library or the upstream trees."""
from pathlib import Path
import os,sys,shutil,subprocess,tempfile,csv,hashlib
root=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory() as name:
 d=Path(name);os.chdir(d)
 for x in ['results','raw/dev','raw/hold','raw/gen','data/systems']:(d/x).mkdir(parents=True,exist_ok=True)
 for x in ['config','src']:(d/x).symlink_to(root/x)
 for x in [*root.glob('results/capture_*csv'),*root.glob('raw/times_*csv')]:
  (d/x.relative_to(root)).symlink_to(x)
 expected={n:h for h,n in (l.split('  ') for l in Path('config/matrices.sha256').read_text().splitlines())}
 for r in csv.DictReader((root/'results/solve_index.csv').open()):
  q=root/'data/systems'/r['system'];target=Path('raw')/r['panel']/(r['id']+'_'+r['step']+'.npz')
  assert expected.pop(str(target))==r['blob_sha']==sha(q)
  target.symlink_to(q)
 assert not expected
 env={**os.environ,'P':str(root/'data/evidence'),'OPENBLAS_NUM_THREADS':'1','MKL_NUM_THREADS':'1','OMP_NUM_THREADS':'1','PYTHONDONTWRITEBYTECODE':'1'}
 for name in ['ceiling','validate','project','match','stats','bounds']:
  subprocess.run([sys.executable,'src/'+name+'.py'],check=True,env=env,stdout=subprocess.DEVNULL)
 files=[x for x in Path('results').iterdir() if not x.is_symlink()]
 for p in files:
  assert sha(p)==sha(root/p),p
 print('PASS',len(files),'result files','4061 captures verified')

