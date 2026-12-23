"""Offline statistics, optional raw label and predictor replay. No B3 job."""
import os,sys,shutil,tempfile,subprocess,hashlib,json,gzip
from pathlib import Path
import pandas as pd,numpy as np
from inputs import label,parse,sha
root=Path(__file__).resolve().parents[1]
env={**os.environ,'PYTHONDONTWRITEBYTECODE':'1','OPENBLAS_NUM_THREADS':'1','OMP_NUM_THREADS':'1','MKL_NUM_THREADS':'1','PYTHONHASHSEED':'44086'}
def run(*cmd):
 subprocess.run([sys.executable,'src/'+cmd[0]+'.py',*cmd[1:]],env=env,check=True,stdout=subprocess.DEVNULL)
def same(paths):
 for p in paths:
  assert Path(p).read_bytes()==(root/p).read_bytes(),p
with tempfile.TemporaryDirectory() as tmp:
 os.chdir(tmp)
 for s in ('src','raw'):(Path(s)).symlink_to(root/s)
 for s in ('results','data'):Path(s).mkdir()
 for m in ['dev','external']:
  q=Path('results')/(m+'_all.csv');q.symlink_to(root/q)
  p=Path('data')/(m+'.csv');p.symlink_to(root/p)
  d=pd.read_csv(p,index_col=0)
  digest=set()
  with gzip.open('raw/'+m+'.jsonl.gz','rt') as f:
   for line in f:
    r=json.loads(line);uid=r['uid'];rec=d.loc[uid]
    t,g,at=parse(r['slices'])
    assert sha(r['slices'].encode())==r['input_sha256'] and sha(t.encode())==uid and t==rec.body and g==rec.chem
    assert sha(r['cif'].encode())==r['cif_sha256']==rec.cif
    digest.add(uid)
    if '--labels' in sys.argv:assert label(r['cif'],at)==[rec.y,rec.ys]
  assert set(d.index)==digest
  print('verified inputs',m,len(d),flush=True)
  if '--models' not in sys.argv:
   for p in (root/'results').glob(m+'_*_pred.csv'): (Path('results')/p.name).symlink_to(p)
  else:
   for typ in ['base','extra']:
    pre=[] if m=='dev' else ['falsify']
    if '--features' in sys.argv:
     run(*pre,'features',m,typ)
     same(['data/'+m+'_'+typ+'.csv'])
    else:
     h=Path('data')/(m+'_'+typ+'.csv');h.symlink_to(root/h)
    run(*pre,'eval',m,typ)
    same(['results/'+m+'_'+typ+p+'.csv' for p in ['_pred','_score']])
   print('models verified',m,flush=True)
 if '--models' in sys.argv:same(['results/bound.json'])
 run('pair','dev','external');run('diagnose');run('novel')
 paths=[p for p in Path('results').glob('*.csv') if not p.is_symlink()]
 same(paths)
 print('verified tables',len(paths))

