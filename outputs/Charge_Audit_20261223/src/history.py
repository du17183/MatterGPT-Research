from pathlib import Path
import pandas as pd,os,hashlib,re
R=Path(os.environ['R'])
idx=pd.read_csv(Path(os.environ['P'])/'results/source_index.csv')
files={R/q.path:q.sha for q in idx.itertuples()}
for dr in ['P','G','OLD','LAST']:
 d=Path(os.environ[dr])
 for f in [*d.glob('*.md'),*d.glob('src/*'),*d.glob('config/*.md')]:
  if f.is_file():files[f]=None
pats=dict(charge=r'\bEEQ\b|QEq\b|goedeckera|[电荷]{2}均衡|电荷[平约求]|dsytr[fs]|charg[e].{0,6}equil',reduction=r'equitable partition|均衡划分|等价分划|fragment charge|片段电荷|constrained sparse|秩一校正|商矩阵|色细化|color refinement|charge constraint|电荷守恒|电荷平衡|带边框|S[cp]hur补|Schur complement',other=r'gfn.ff|gfnff|nbf\b')
rows=[];snip=[]
for f,sha in files.items():
 b=f.read_bytes();h=hashlib.sha256(b).hexdigest()
 if sha:assert h==sha
 st=b.decode(errors='replace')
 path=str(f.relative_to(R));c=[]
 for key,v in pats.items():
  ms=list(re.finditer(v,st,re.I));c.append(len(ms))
  if key!='other':
   for m in ms[:15]:snip.append([path,key,st.count('\n',0,m.start())+1, st[max(0,m.start()-82):m.end()+91].replace('\n',' ')])
 rows.append([path,h,*c])
q=pd.DataFrame(rows,columns=['file','sha',*pats]);q.to_csv('results/history.csv',index=False)
pd.DataFrame(snip,columns=['file','type','line','text']).to_csv('results/near.csv',index=False)
print(len(idx),len(q),q.iloc[:,2:].gt(0).sum())

