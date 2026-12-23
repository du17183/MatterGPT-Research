import re,csv,hashlib,json,collections
from pathlib import Path
B=Path(__file__).resolve().parent.parent
E=B.parent;BASE=E.parent
def sha(x):return hashlib.sha256(x).hexdigest()
rx={
'compare':r'同组成.{0,20}(差分|配对|带隙|学习|排序)|同配方.{0,16}(差分|排序|带隙)|同化学式.{0,15}(配对|学习|排序)|多晶型|polymorph.{0,16}(gap|property|order|sort|rank|prediction)|pairwise.{0,10}gap|gap.{0,10}pairwise',
'rank':r'ranknet|antisymmetric|反对称|孪生|siamese|difference[ _-]kernel|ranking[ _-]svm|pairwise[ _-](regression|ranking)|差分核|pairwise.{0,8}contrast',
'periodic':r'周期.{0,10}(闭游走|回返|网格谱|闭步)|closed[ _-]walk|return.probabilit|bloch.{0,15}(phase|graph|kernel|moment)|谱矩|周期图.{0,9}(谱|差分)',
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
