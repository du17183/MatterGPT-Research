import re,csv,hashlib,json,collections
from pathlib import Path
B=Path(__file__).resolve().parent.parent
E=B.parent;BASE=E.parent
def sha(x):return hashlib.sha256(x).hexdigest()
rx={
 'pair':r'mbj_bandgap|hse_gap|optb88vdw_bandgap|mBJ.{0,20}(gap|带隙)|TB.mBJ',
 'multifid':r'multi.?fidel|cross.?fidel|多保真|跨保真|低保真|高保真|Δ.?learning|delta.learning',
 'search':r'active.{0,4}(search|learning|screening)|主动(检索|搜索|筛选|采集|学习)|Bayesian optimi|贝叶斯优化|knowledge.gradient|value.of.information|expected number of successes',
 'verify':r'(核验|验证|评估|验证器|复核|DFT|预言机|oracle).{0,6}(预算|采集|调用|budget|acquisition)|budgeted.{0,12}(query|search|screen)|bandgap.{0,12}(screen|acquisition|search)|带隙.{0,7}(搜索|采集|验证预算|主动|筛选)|主动.{0,9}带隙'
}
rx={k:re.compile(v,re.I)for k,v in rx.items()}
idx=E/'innovation2-batch16/raw/source_index.csv'
files={r['path'] for r in csv.DictReader(idx.open())}
for d in ['batch16','generalization-audit','transfer-risk','e3-certificate','hnf-audit','recovery-strain','trace-geometry']:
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
with open(B/'raw/window_hits.csv','w')as g:
 w=csv.DictWriter(g,rows[0]);w.writeheader();w.writerows(rows)
out=dict(scanned=n,n=len(files),index=sha(idx.read_bytes()),counts=dict(cnt),regex={k:v.pattern for k,v in rx.items()})
(B/'raw/window_history.json').write_text(json.dumps(out,ensure_ascii=False));print(n,cnt)
