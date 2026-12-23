from pathlib import Path
import os,hashlib,shutil,csv,re,json
E=Path(os.environ['E']);P=Path(os.environ['P']);D=Path(os.environ['D']);ref=Path(os.environ['ref']); root=Path(os.environ['root'])
targets=[P/p for p in []]+[next(P.glob('P%d_*'%i))for i in [314,338,343,348,353,358,363,387,396,401,407,411,416,438,96,65,111,110]]
targets += [Path(os.environ[f'W{k}']) for k in range(43,48)]+[E/'N14_deep_4090',E/'GPU_RECON_4090',E/'innovation2-i11-factorial']
pattern=dict(dependency=r'dependen|incidence|influence|incremental|依赖|局部重算',sparsity=r'spars|coloring|稀疏',workspace=r'workspace|分块|缓存|cach[e_]',solver=r'jacob|trust.region|automatic.diff|autodiff|trf|解析梯度',reduction=r'forward.reduce|simd|ordered|batch_reduce|保序|归约',budget=r'maxfun|budget|物理求值',reuse=r'Resident|复用|decoder')
lst=[];manifest=[]
for t in targets:
 for f in sorted(t.rglob('*')):
  if f.suffix not in {'.py','.cpp','.c','.md','.sh'} or not f.is_file() or set(f.relative_to(t).parts)&{'env','.venv','node_modules','external','vendor'} or f.stat().st_size>2e6:continue
  text=f.read_text(errors='ignore')
  row={'source':str(f.relative_to(root)),'sha256':hashlib.sha256(f.read_bytes()).hexdigest()}
  row.update({k:sum(bool(re.search(v,l,re.I)) for l in text.splitlines()) for k,v in pattern.items()});lst.append(row)
  if t in targets[:4]+targets[18:23] or str(t).startswith(str(P/'P401')) or t.name.startswith(('P416','P438','P396','P96_','P65_','P111','P110')):
   if len(f.relative_to(t).parts)<3 and 'raw' not in f.relative_to(t).parts:manifest.append(f)
for n in range(43,48):
 w=Path(os.environ[f'W{n}']);manifest.append(w/f'W{n}_SHA256SUMS')
for fname in ['_numdiff.py','_lbfgsb_py.py']:
 for env in [ref/'.venv-rebuild',Path(os.environ['W44'])/'env/E1']:
  manifest+=list(env.glob('lib/python*/site-packages/scipy/optimize/'+fname))
manifest.extend([ref/'local_runs/run-fetch-resumed/assets/SLICES-v4.0.2/src/slices/core.py',E/'N14_deep_4090/source/deep_solver.py',E/'N14_deep_4090/Final_Second_Innovation_Decision.md'])
for f in manifest:
 o=Path('raw/source')/f.relative_to(root)
 o.parent.mkdir(exist_ok=True,parents=True);shutil.copyfile(f,o)
with open('results/history_index.csv','w') as file:
 w=csv.DictWriter(file,fieldnames=lst[0]);w.writeheader();w.writerows(lst)
print(len(lst),len(manifest))
