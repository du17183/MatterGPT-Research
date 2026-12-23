from pathlib import Path
import pandas as pd,os,hashlib,re
R,A,E,OLD=[Path(os.environ[k]) for k in ('R','A','E','OLD')]
index=[]
for f in pd.read_csv(OLD/'results/search.csv').itertuples():
 p=R/f.path
 if p.is_file():index.append(p)
index.extend(p for base in [OLD/'src',OLD] for p in base.iterdir() if p.suffix in ('.py','.c','.md'))
pats=[r'getring36|chkrng|nbrngs|cring\(|sring\(',r'环枚举|短环|小环|枚举.{0,3}环|闭路枚举|有界环|bounded.{0,13}cycle|ring.{0,16}(enumer|search|prun|dedup)|simple.cycles',r'GFN|nbf\b',r'NequIP|ExpCell|ASE.BFGS']
rows=[]
for p in index:
 b=p.read_bytes();s=b.decode(errors='replace')
 counts=[len(re.findall(t,s,re.I)) for t in pats]
 rows.append([str(p.relative_to(R)),hashlib.sha256(b).hexdigest(),*counts])
x=pd.DataFrame(rows,columns=['path','sha','abi','cycle','gfn','relax'])
x.to_csv('results/source_index.csv',index=False);x.query('abi+cycle>0').to_csv('results/shortlist.csv',index=False)
print(len(x),x.iloc[:,2:].gt(0).sum())
for file in [*list(A.glob('P*/P*/*Registry.csv')),*list(E.glob('innovation2-*/**/reports/*Registry.csv'))]:
 if file.stat().st_size>4e6:continue
 s=file.read_text(errors='replace')
 if any(re.search(t,s,re.I) for t in pats[:2]):print(str(file.relative_to(R)))
