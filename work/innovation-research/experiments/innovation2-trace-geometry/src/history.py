import re,csv,hashlib,json,collections
from pathlib import Path
B=Path(__file__).resolve().parent.parent
E=B.parent;BASE=E.parent
def sha(x):return hashlib.sha256(x).hexdigest()
rx={
 'path':r'(solver|relaxation|BFGS|optim|求解|优化|弛豫).{0,10}(路径|轨迹|trajectory|trace).{0,28}(几何|校正|外推|误差|预测|direction|predict|extrapolat|correct)|trajectory.{0,8}(predict|extrapolat|learn|embedding)|轨迹.{0,14}(外推|几何校正|方向预测|误差辨识)',
 'secant':r'quasi.newton|secant|拟牛顿|割线|inverse.hess|Hessian.{0,14}(resid|corr|estimat|预|近似)',
 'repair':r'learned.{0,12}(relax|solver|optim|force|correction)|learn.{0,10}precond|几何.{0,5}(修正|残差|校正|预测)|一步.{0,7}(力|修正|优化|弛豫)|梯度.{0,7}(方向|残差|外推)|force.{0,5}(step|direction|extrapol)|预条件器|方向预测|残差校正',
 'strain':r'anisotropic strain|晶格度量.{0,6}(恢复|拟合|约束|重建)|deviatoric (strain|component)|cell.{0,6}strain|lattice.{0,6}correction',
}
rx={k:re.compile(v,re.I)for k,v in rx.items()}
idx=E/'innovation2-batch16/raw/source_index.csv'
files={r['path'] for r in csv.DictReader(idx.open())}
for d in ['batch16','generalization-audit','transfer-risk','e3-certificate','hnf-audit','recovery-strain']:
 files.update(str(f.relative_to(BASE))for f in (E/('innovation2-'+d)).rglob('*')if f.suffix in ('.py','.md','.cpp','.sh'))
rows=[];cnt=collections.Counter();n=0
for p in sorted(files):
 f=BASE/p
 if not f.is_file()or f.suffix not in ('.md','.py','.cpp','.c','.h','.rs','.sh','.ts','.js','.ipynb','.cu','.pyx')or set(f.parts)&{'site-packages','third_party','official_repositories','env'}:continue
 txt=f.read_bytes();s=txt.decode(errors='replace');n+=1
 for k,r in rx.items():
  m=r.search(s)
  if m:
   rows.append(dict(path=p,key=k,sha=sha(txt),line=s.count('\n',0,m.start())+1,context=s[max(0,m.start()-55):m.end()+65].replace('\n',' ')));cnt[k]+=1
with open(B/'raw/trace_hits.csv','w')as g:
 w=csv.DictWriter(g,rows[0]);w.writeheader();w.writerows(rows)
out=dict(scanned=n,n=len(files),index=sha(idx.read_bytes()),counts=dict(cnt),regex={k:v.pattern for k,v in rx.items()})
(B/'raw/trace_history.json').write_text(json.dumps(out,ensure_ascii=False));print(n,cnt)
