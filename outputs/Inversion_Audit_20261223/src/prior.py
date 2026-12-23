import os,csv,hashlib,collections,re,json
from pathlib import Path
R,E,PRE=[Path(os.environ[k]) for k in ('R','E','PRE')]
patterns={'inversion':r'centro.?symmetr|中心对称|反演对称|inversion.symmetr|noncentro|inversion.centr|非中心对称|inversion.center|inversion.point|反演中心|反心|对称中心',
'rigidity':r'rigidity.matrix|刚性矩阵|rigidity.mode|symmetry.break|对称(?:性)?破缺|soft.mode|软模|声子|phonons?|prestress|pre.stress|预应力|orbit.rigidity|反对称模',
'net':r'systre\b|barycentric.?(?:embedding|placement)|重心嵌入|topological.symmetr|graph.automorphism|晶体图自同构|拓扑对称|净对称|net.symmetr',
'target':r'space.?group.{0,16}(?:clas|pred|learning|id)|predict.{0,24}space.?group|空间群.{0,14}(?:学习|预测|分类)|预测.{0,12}空间群|point.?group.{0,13}(?:pred|clas)|点群.{0,15}(?:预测|分类)'}
q={k:re.compile(v,re.I) for k,v in patterns.items()}
files={E.parent/r['path'] for r in csv.DictReader(open(E/'innovation2-batch16/raw/source_index.csv'))}
files|={R/r['file'] for r in csv.DictReader(open(PRE/'results/history.csv'))}
for d in ['batch16','generalization-audit','transfer-risk','e3-certificate','hnf-audit','recovery-strain','trace-geometry','window-search','decision-learning','multifidelity','evidence-synthesis','polymorph-gap','joint-preference']:
 files.update((E/('innovation2-'+d)).rglob('*'))
files.update(PRE.glob('*.md'));files.update((PRE/'src').glob('*'))
rows=[];idx=[];matches=collections.Counter()
for f in sorted(files):
 if not f.is_file() or f.suffix not in ('.md','.py','.cpp','.c','.h','.hpp','.rs','.sh','.ts','.js','.ipynb','.cu','.pyx') or set(f.parts)&{'site-packages','third_party','official_repositories','env'}:continue
 b=f.read_bytes();st=b.decode(errors='replace');name=os.path.relpath(f,R)
 idx.append([name,hashlib.sha256(b).hexdigest()])
 for k,t in q.items():
  m=t.search(st)
  if not m: continue
  matches[k]+=1;rows.append([name,k,st.count('\n',0,m.start())+1,st[max(0,m.start()-50):m.end()+76].replace('\n',' ')])
for file,head,v in [('prior','path sha',idx),('related','path key line text',rows)]:
 with open('results/'+file+'.csv','w') as g:w=csv.writer(g);w.writerow(head.split());w.writerows(v)
print(len(idx),matches)
json.dump(patterns,open('config/prior.json','w'),ensure_ascii=False,indent=1)
