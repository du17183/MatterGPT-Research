import re,csv,hashlib,json,collections
from pathlib import Path
B=Path(__file__).resolve().parent.parent
E=B.parent;BASE=E.parent
def sha(x):return hashlib.sha256(x).hexdigest()
rx={
'multi':r'multi[-_ ]?fidelity|multi[-_ ]?accuracy|多保真|多精度.{0,5}(预测|学习)|低保真|高保真|跨精度|co[-_ ]?kriging|fidelity.aware|fidelity.transfer',
'resid':r'delta[-_ ]?(learning|regression)|Δ[-_ ]?learning|残差(学习|回归|校准)|零膨胀|hurdle[ _]model|two.part.model|零截断|截尾回归|零点原子|金属.{0,10}非金属',
'mbj':r'optb88vdw_bandgap|tb[- ]?mbj|mbj_bandgap|mBJ.{0,5}带隙',
'diel':r'epsilon_x|\bepsx\b|dielectric.{0,12}(band|gap)|介电.{0,12}带隙',
}
rx={k:re.compile(v,re.I)for k,v in rx.items()}
idx=E/'innovation2-batch16/raw/source_index.csv'
files={r['path'] for r in csv.DictReader(idx.open())}
for d in ['batch16','generalization-audit','transfer-risk','e3-certificate','hnf-audit','recovery-strain','trace-geometry','window-search','decision-learning']:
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
with open(B/'raw/history_hits.csv','w')as g:
 w=csv.DictWriter(g,rows[0]);w.writeheader();w.writerows(rows)
out=dict(scanned=n,n=len(files),index=sha(idx.read_bytes()),counts=dict(cnt),regex={k:v.pattern for k,v in rx.items()})
(B/'raw/history.json').write_text(json.dumps(out,ensure_ascii=False));print(n,cnt)
