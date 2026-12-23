import re,csv,hashlib,json,collections
from pathlib import Path
B=Path(__file__).resolve().parent.parent
E=B.parent;BASE=E.parent
def sha(x):return hashlib.sha256(x).hexdigest()
rx={
 'joint':r'joint.{0,25}(prefer|swap|gain|rank|exchange|utility|marginal)|多属性.{0,14}(联合|替换|偏好|排序)|双命中.{0,20}(偏好|换入|增量|误换|替换)|联合偏好',
 'counterfactual':r'counterfactual.{0,24}(property|action|gain|rank|select)|反事实.{0,20}(收益|排序|替换|决策)|pairwise.{0,18}(prefer|rank|util|gain)|动作.{0,15}(收益|误换|净增)',
 'risk':r'pre.?reconstruction.{0,30}(joint|risk|prop|gain)|重构前.{0,25}(属性|风险|偏好|收益|预测)|误换|unsafe.swap|proxy.led.pref|failure.aware',
}
rx={k:re.compile(v,re.I)for k,v in rx.items()}
idx=E/'innovation2-batch16/raw/source_index.csv'
files={r['path'] for r in csv.DictReader(idx.open())}
for d in ['batch16','generalization-audit','transfer-risk','e3-certificate','hnf-audit','recovery-strain','trace-geometry','window-search','decision-learning','multifidelity','evidence-synthesis','polymorph-gap']:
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
