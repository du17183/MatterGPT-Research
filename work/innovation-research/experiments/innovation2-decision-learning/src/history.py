import re,csv,hashlib,json,collections
from pathlib import Path
B=Path(__file__).resolve().parent.parent
E=B.parent;BASE=E.parent
def sha(x):return hashlib.sha256(x).hexdigest()
rx={
 'dfl':r'decision[ -_]?focus|decision.aware (learn|loss|predict)|predict.{0,7}(then.{0,5})?optimi[sz]|smart predict|\bSPO[+＋]|SPOPlus|pyepo|blackbox.{0,12}differentiation|perturbed optim|面向决策|决策聚焦|决策感知|预测再优化|预测后优化|优化导向学习|面向.{0,5}组合决策',
 'struct':r'structured (hinge|SVM|support vector|loss)|fenchel.young|structured.margin|differentiable.{0,16}(matching|assignment|optimization|solver|ranking|sorting)|梯度穿过|可微.{0,10}(排序|指派|匹配|优化层)|结构化.{0,5}(间隔|损失|风险)|loss.augmented|regret.{0,9}(learning|loss|surrogate|matching)|遗憾.{0,8}(损失|学习)',
 'assign':r'sinkhorn|linear_sum_assignment|min.cost.flow|bipartite.matching|匈牙利算法|最小费用流|二[分部]图匹配|组合优化.{0,9}学习|learning.to.optimi|optNet\b|\bSPO\b',
}
rx={k:re.compile(v,re.I)for k,v in rx.items()}
idx=E/'innovation2-batch16/raw/source_index.csv'
files={r['path'] for r in csv.DictReader(idx.open())}
for d in ['batch16','generalization-audit','transfer-risk','e3-certificate','hnf-audit','recovery-strain','trace-geometry','window-search']:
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
