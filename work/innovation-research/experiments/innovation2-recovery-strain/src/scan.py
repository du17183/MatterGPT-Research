import re,csv,hashlib,json,collections
from pathlib import Path
B=Path(__file__).resolve().parent.parent
E=B.parent;BASE=E.parent
def sha(x):return hashlib.sha256(x).hexdigest()
rx={
 'volume':r'DLSVolumePredictor|RLSVolumePredictor|volume.?calibr|volum(e|etric).?rescal|volume.?predict|isotropic scale|体积预测|尺度校准|各向同性缩放',
 'metric':r'ordinal (embed|metric)|order.?preserv.{0,5}(metric|shell)|shell.{0,10}(rank|order|protect|margin)|distance.?profile|pointwise distance distribution|距离序约束|近邻保序|壳层.{0,6}(排序|保护|距离)|晶格度量.{0,6}(恢复|拟合|约束|重建)|anisotropic strain',
 'full':r'周期.{0,7}近邻.{0,9}度量|相对距离.{0,6}晶胞|距离.{0,8}晶胞校准|deviatoric (strain|component)|squared distance margin|形变.{0,7}(外层|保序)|保序.{0,7}(晶格|近邻|度量)',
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
with open(B/'raw/distance_hits.csv','w')as g:
 w=csv.DictWriter(g,rows[0]);w.writeheader();w.writerows(rows)
out=dict(scanned=n,n=len(files),index=sha(idx.read_bytes()),counts=dict(cnt),regex={k:v.pattern for k,v in rx.items()})
(B/'raw/distance_history.json').write_text(json.dumps(out,ensure_ascii=False));print(n,cnt)
