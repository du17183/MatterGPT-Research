import os,csv,re,hashlib,sys
from pathlib import Path
P,R=[Path(os.environ[k]) for k in 'PR']
files={R/x['path']:x['sha'] for x in csv.DictReader(open(P/'results/source_index.csv'))}
base=len(files)
for p in [*P.glob('*.md'),*P.glob('src/*'),*P.glob('config/*.md')]:
 if p.is_file():files[p]=None
patterns=[r'getring36|chkrng|BS[-_]?DFS|Gupta.{0,12}Suzumura|PathEnum|bounded_cycle_search|CYCLE_SEARCH|SimpleSearch|Johnson.{0,16}cycl',r'环枚举|枚举.{0,4}(短环|简单环)|有界环|simple.cycles|bounded.{0,10}cycle|ring.{0,10}(enumer|search|prun|dedup)|短环|小环',r'(首轮|双限额).{0,20}(闭合|额度|剪枝|限额|首见|剩余)|逆向.{0,12}(闭合|两跳)']
hits=[set(),set()]
with open('results/recheck.csv','w') as f:
 w=csv.writer(f);w.writerow(['part','file','line','sha256','text'])
 for p,h in files.items():
  b=p.read_bytes();s=hashlib.sha256(b).hexdigest()
  assert h==None or h==s
  text=b.decode(errors='replace')
  if not any(re.search(q,text,re.I) for q in patterns):continue
  for i,l in enumerate(text.splitlines()):
   m=re.search('|'.join(patterns),l,re.I)
   if m:
    k=int(h==None);hits[k].add(p)
    w.writerow([k,str(p.relative_to(R)),i+1,s,l[max(m.start()-65,0):m.end()+85]])
print('pre',base,len(hits[0]),'last',len(files)-base,len(hits[1]))
for x in sorted(hits[0]):print(x.name)

