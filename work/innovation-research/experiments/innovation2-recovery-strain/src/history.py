import re,csv,hashlib,json,collections
from pathlib import Path
B=Path(__file__).resolve().parent.parent
E=B.parent;BASE=E.parent
def sha(x):return hashlib.sha256(x).hexdigest()
rx={
'project':r'symmetri[zs]e.cell|symmetry.{0,12}(?:proj|snap|restor|refine|recover|correct)|proj.{0,16}symmetr|对称.{0,9}(?:恢复|修复|投影|回正|校正|吸附|标准化)|晶胞.{0,7}对称|空间群.{0,6}(?:修复|投影|恢复)',
'tools':r'\brefine_cell\(|get_refined_structure\(|get_symmetrized_structure\(|standardize_cell\(|\bSymmCD\b|\bSymmBFN\b|\bDiffCSP\+\+',
'edge':r'graph.?(?:automorphis|stabilizer)|图自同构|self.?isomorphism|拓扑.{0,10}对称|对称.{0,10}拓扑|orbit.?projection|Wyckoff.{0,14}(?:snap|reco|proj|fit)',
'strain':r'strain.{0,10}(?:fit|correct|resid|proj)|cell.{0,10}(?:strain|correct|recalib)|晶格.{0,10}(?:应变|校正|修正|回归)|应变.{0,8}(?:拟合|约束|投影)|体积.{0,7}(?:校正|校准|重标|修正|回归)|volume.{0,7}(?:correct|calibra|rescal)',
'mechanism':r'graph.{0,10}(?:consisten|constrain).{0,16}symmetr|symmetr.{0,13}(?:stabilizer|voltage|gain graph|lift.graph|constrain.{0,8}project)|平移.{0,6}(?:对称恢复|群投影)|图自同构.{0,8}投影|图约束.{0,8}对称|位移.{0,9}群投影',
}
rx={k:re.compile(v,re.I)for k,v in rx.items()}
idx=E/'innovation2-batch16/raw/source_index.csv'
files={r['path'] for r in csv.DictReader(idx.open())}
for d in ['batch16','generalization-audit','transfer-risk','e3-certificate','hnf-audit']:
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
with open(B/'raw/hits.csv','w')as g:
 w=csv.DictWriter(g,rows[0]);w.writeheader();w.writerows(rows)
out=dict(scanned=n,n=len(files),index=sha(idx.read_bytes()),counts=dict(cnt),regex={k:v.pattern for k,v in rx.items()})
(B/'raw/history.json').write_text(json.dumps(out,ensure_ascii=False));print(n,cnt)
