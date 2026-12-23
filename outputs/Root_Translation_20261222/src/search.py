import os,sys,csv,re,hashlib
from pathlib import Path
R,G,P=[Path(os.environ[k]) for k in ['R','G','P']]
f={R/o['path']:o['sha'] for o in csv.DictReader(open(P/'results/source_index.csv'))}
n=len(f)
for z in (P,G):
 for p in [*z.glob('*.md'),*z.glob('src/*'),*z.glob('config/*.md')]:
  if p.is_file():f[p]=None
pats=[r'BatchEnum|multi.source.bfs|bit.parallel.(path|graph|enumer|cycle)|concurrent.{0,15}traversal|path.{0,12}shar(ing|ed)|多源遍历|跨根|多根共享|共同超序列',r'(translat|lifted|orbit|symmetr|periodic).{0,40}(cycl|ring |bitmap|enumerator|prefix shar|bitmask)|平移.{0,18}(共享|掩码|环枚举|环查询)|商图.{0,14}(遍历|原生|位移|短环)',r'getring36|chkrng|root.{0,8}mask|位切片|bit.?slic(ed|ing)|supersequence|variability.aware']
hist=[set(),set(),set()]
with open('results/hist.csv','w') as file:
 w=csv.writer(file);w.writerow(['idx','src','lineno','snippet'])
 for p,h in f.items():
  b=p.read_bytes();assert not h or hashlib.sha256(b).hexdigest()==h
  t=b.decode(errors='ignore')
  for j,pat in enumerate(pats):
   if re.search(pat,t,re.I) is None:continue
   hist[j].add(str(p.relative_to(R)))
   for k,line in enumerate(t.splitlines()):
    m=re.search(pat,line,re.I)
    if m:w.writerow([j,p.relative_to(R),k+1,line[max(0,m.start()-60):m.end()+75]])
print(n,len(f),list(map(len,hist)))
for a in hist:
 print(sorted({x.split('/')[-1] for x in a})[:40])

